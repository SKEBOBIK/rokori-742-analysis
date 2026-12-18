#define RENDER_BUILD
#include "Render742.h"
#include <math.h>

static Vec742 add(Vec742 a, Vec742 b) {
    return (Vec742){a.x+b.x,a.y+b.y,a.z+b.z};
}
static Vec742 scale(Vec742 a, float t) {
    return (Vec742){a.x*t,a.y*t,a.z*t};
}
static float dot(Vec742 a, Vec742 b) {
    return a.x*b.x+a.y*b.y+a.z*b.z;
}
static Vec742 cross(Vec742 a, Vec742 b) {
    return (Vec742){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
static Vec742 rotate(const Frame742 *f, Vec742 v) {
    const float *r = f->r;
    return (Vec742){r[0]*v.x+r[1]*v.y+r[2]*v.z,
                    r[3]*v.x+r[4]*v.y+r[5]*v.z,
                    r[6]*v.x+r[7]*v.y+r[8]*v.z};
}
static Frame742 compose(Frame742 a, Frame742 b) {
    Frame742 out = {0};
    for (int i=0; i<3; ++i)
        for (int j=0; j<3; ++j)
            for (int k=0; k<3; ++k)
                out.r[3*i+j] += a.r[3*i+k]*b.r[3*k+j];
    out.p = add(a.p, rotate(&a,b.p));
    return out;
}
static Frame742 inverse(Frame742 f) {
    Frame742 out;
    for (int i=0; i<3; ++i)
        for (int j=0; j<3; ++j)
            out.r[3*i+j] = f.r[3*j+i];
    out.p = scale(rotate(&out,f.p),-1);
    return out;
}

int rotation742(int code, Frame742 *frame) {
    static const Vec742 axes[] = {{1,0,0},{0,1,0},{0,0,1},{-1,0,0},{0,-1,0},{0,0,-1}};
    if (!frame || code < 1 || code > 36) return 0;
    Vec742 x = axes[(code-1)/6], y = axes[(code-1)%6];
    if (dot(x,y) != 0) return 0;
    Vec742 z = cross(x,y);
    *frame = (Frame742){{x.x,y.x,z.x,x.y,y.y,z.y,x.z,y.z,z.z},frame->p};
    return 1;
}

/* Shortest-arc interpolation of unit XYZW quaternions. */
int blend742(const float a[4], const float b[4], float t, Frame742 *pose) {
    if (!a || !b || !pose || !(t >= 0 && t <= 1)) return 0;
    float product = 0, aa = 0, bb = 0;
    for (int i=0; i<4; ++i) {
        product += a[i]*b[i];
        aa += a[i]*a[i];
        bb += b[i]*b[i];
    }
    if (!(fabsf(aa-1) < .0001f && fabsf(bb-1) < .0001f)) return 0;
    float u = 1-t, v = t;
    if (fabsf(product) < .9995f) {
        float angle = acosf(fabsf(product));
        u = sinf(u*angle)/sinf(angle);
        v = sinf(v*angle)/sinf(angle);
    }
    if (product < 0) v = -v;
    float q[4], length2 = 0;
    for (int i=0; i<4; ++i) {
        q[i] = u*a[i]+v*b[i];
        length2 += q[i]*q[i];
    }
    float x=q[0], y=q[1], z=q[2], w=q[3], k=2/length2;
    *pose = (Frame742){{1-k*(y*y+z*z), k*(x*y-z*w), k*(x*z+y*w),
                         k*(x*y+z*w), 1-k*(x*x+z*z), k*(y*z-x*w),
                         k*(x*z-y*w), k*(y*z+x*w), 1-k*(x*x+y*y)}, {0,0,0}};
    return 1;
}

int joint742(const Frame742 *parent, const Frame742 *c0, const Frame742 *pose,
             const Frame742 *c1, Frame742 *out) {
    if (!parent || !c0 || !pose || !c1 || !out) return 0;
    *out = compose(compose(compose(*parent,*c0),*pose),inverse(*c1));
    return 1;
}

int sample742(const Key742 *keys, int count, float time, int loop, float *result) {
    if (!keys || !result || count < 1 || !isfinite(time)) return 0;
    for (int i=0; i<count; ++i)
        if (!isfinite(keys[i].time) || !isfinite(keys[i].value) ||
            (i && keys[i].time <= keys[i-1].time)) return 0;
    if (loop && count > 1) {
        double span = (double)keys[count-1].time - keys[0].time;
        double phase = fmod((double)time-keys[0].time,span);
        time = (float)(keys[0].time + (phase < 0 ? phase+span : phase));
    }
    if (time <= keys[0].time) { *result = keys[0].value; return 1; }
    for (int i=1; i<count; ++i) {
        if (time > keys[i].time) continue;
        float factor = (time-keys[i-1].time)/(keys[i].time-keys[i-1].time);
        *result = (1-factor)*keys[i-1].value + factor*keys[i].value;
        return 1;
    }
    *result = keys[count-1].value;
    return 1;
}

static float saturate(float value) { return fminf(1,fmaxf(0,value)); }

/* Translations of the color expressions in 00032db8 and 00032783. */
Vec742 shade742(const Light742 *light, Vec742 normal, const uint8_t rgb[3]) {
    if (!light || !rgb) return (Vec742){0};
    float length = sqrtf(dot(normal,normal));
    float d = length > 0 ? -dot(normal,light->light_direction)/length : 0;
    Vec742 lamps = add(scale(light->front,saturate(d)),scale(light->back,saturate(-d)));
    Vec742 irradiance = add(add(lamps,light->ambient),light->sky);
    return (Vec742){irradiance.x*rgb[0]*rgb[0]/65025.f,
                    irradiance.y*rgb[1]*rgb[1]/65025.f,
                    irradiance.z*rgb[2]*rgb[2]/65025.f};
}

Vec742 fade742(Vec742 color, float weight, float distance, Vec742 params) {
    float blend = saturate(weight*2);
    float attenuation = saturate(exp2f(params.x*distance+params.y)-params.z);
    return scale(add(scale((Vec742){1,1,1},1-blend),scale(color,blend)),attenuation);
}

static int valid_camera(const Camera742 *c) {
    return c && c->width > 0 && c->height > 0 && c->width <= 32768 && c->height <= 32768
        && c->near_z > 0 && isfinite(c->near_z) && c->fov > 0 && c->fov < 180;
}

static Vec742 camera_space(const Frame742 *inv, Vec742 world) {
    Vec742 v = add(rotate(inv,world),inv->p);
    v.z = -v.z;
    return v;
}

static int project(const Camera742 *c, Vec742 v, Vec742 *out) {
    if (v.z < c->near_z || !isfinite(v.z)) return 0;
    float focal = 0.5f*c->height/tanf(c->fov*0.00872664626f);
    *out = (Vec742){0.5f*c->width+focal*v.x/v.z,0.5f*c->height-focal*v.y/v.z,v.z};
    return isfinite(out->x) && isfinite(out->y);
}

int project742(const Camera742 *c, Vec742 world, Vec742 *out) {
    if (!valid_camera(c) || !out) return 0;
    Frame742 inv = inverse(c->view);
    return project(c,camera_space(&inv,world),out);
}

static float edge(Vec742 a, Vec742 b, float x, float y) {
    return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);
}

static int raster(const Camera742 *c, Vec742 a, Vec742 b, Vec742 d,
                  uint32_t color, uint32_t *pixels, float *depth) {
    float area = edge(a,b,d.x,d.y);
    if (!isfinite(area) || fabsf(area) < 1e-8f) return 0;
    float left = fmaxf(0,fminf(a.x,fminf(b.x,d.x)));
    float top = fmaxf(0,fminf(a.y,fminf(b.y,d.y)));
    float right = fminf(c->width-1,fmaxf(a.x,fmaxf(b.x,d.x)));
    float bottom = fminf(c->height-1,fmaxf(a.y,fmaxf(b.y,d.y)));
    if (left > right+1 || top > bottom+1) return 0;
    int writes = 0;
    for (int y=(int)top; y<=bottom; ++y) {
        for (int x=(int)left; x<=right; ++x) {
            float u = edge(b,d,x+.5f,y+.5f)/area;
            float v = edge(d,a,x+.5f,y+.5f)/area;
            float w = edge(a,b,x+.5f,y+.5f)/area;
            if (u < 0 || v < 0 || w < 0) continue;
            float z = 1/(u/a.z+v/b.z+w/d.z);
            int index = y*c->width+x;
            if (z < depth[index]) {
                depth[index] = z;
                pixels[index] = color;
                ++writes;
            }
        }
    }
    return writes;
}

int triangle742(const Camera742 *c, const Vec742 vertices[3], uint32_t color,
                uint32_t *pixels, float *depth) {
    if (!valid_camera(c) || !vertices || !pixels || !depth) return -1;
    Frame742 inv = inverse(c->view);
    Vec742 clipped[4], projected[4];
    Vec742 a = camera_space(&inv,vertices[2]);
    int count = 0;
    for (int i=0; i<3; ++i) {
        Vec742 b = camera_space(&inv,vertices[i]);
        if ((a.z >= c->near_z) != (b.z >= c->near_z)) {
            float t = (c->near_z-a.z)/(b.z-a.z);
            Vec742 cut = add(scale(a,1-t),scale(b,t));
            cut.z = c->near_z;
            clipped[count++] = cut;
        }
        if (b.z >= c->near_z) clipped[count++] = b;
        a = b;
    }
    for (int i=0; i<count; ++i)
        if (!project(c,clipped[i],projected+i)) return 0;
    int writes = 0;
    for (int i=2; i<count; ++i)
        writes += raster(c,projected[0],projected[i-1],projected[i],color,pixels,depth);
    return writes;
}
