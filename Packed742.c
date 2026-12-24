/* Standalone translation unit including the shared math and light helpers. */
#include "Render742.c"

typedef struct { float clip[4]; Vec742 color, eye; } VertexOut742;
typedef struct { Vec742 direction; float lod, fog; } Request742;

static Vec742 xyz742(const float *p) { return (Vec742){p[0],p[1],p[2]}; }

R742 Vec742 oct742(uint8_t a, uint8_t b) {
    /* Round before sign selection, including the center code 127. */
    volatile float ax=a*(1.f/127), by=b*(1.f/127);
    float x=ax-1, y=by-1, z=1-fabsf(x)-fabsf(y);
    float t=saturate(-z);
    return (Vec742){x+(x>=0?-t:t), y+(y>=0?-t:t), z};
}

R742 int packed742(const uint8_t *input, const float cb[61][4],
                    const float rows[384][4], unsigned instance, VertexOut742 *out) {
    if (!input || !cb || !rows || !out || instance>=128) return 0;
    Vec742 p=add(scale((Vec742){input[0],input[1],input[2]},1.f/255),
                 (Vec742){-.5f,-.5f,-.5f});
    Vec742 n=oct742(input[3],input[4]);
    float wp[3], wn[3];
    for (int i=0;i<3;i++) {
        const float *row=rows[3*instance+i];
        wp[i]=dot(xyz742(row),p)+row[3];
        wn[i]=dot(xyz742(row),n);
    }
    Vec742 world=xyz742(wp);
    for (int i=0;i<4;i++) out->clip[i]=dot(world,xyz742(cb[i]))+cb[i][3];
    Light742 light={xyz742(cb[13]),xyz742(cb[14]),xyz742(cb[15]),
                    xyz742(cb[17]),xyz742(cb[16])};
    out->color=shade742(&light,xyz742(wn),input+5);
    out->eye=add(xyz742(cb[11]),scale(world,-1));
    return 1;
}

R742 Request742 request742(const float cb[61][4], Vec742 eye) {
    float f=saturate(exp2f(cb[18][2]*sqrtf(dot(eye,eye))+cb[18][0])-cb[18][3]);
    Vec742 d=eye;
    if (cb[58][0]!=2 && cb[58][3]!=0)
        d=add(add(scale(xyz742(cb[58]),eye.x),scale(xyz742(cb[59]),eye.y)),
              scale(xyz742(cb[60]),eye.z));
    return (Request742){scale(d,-1),5*fmaxf(cb[18][1],f),f};
}

R742 Vec742 fragment742(const float cb[61][4], Vec742 color, Vec742 env, float fog) {
    Vec742 bg=cb[18][3]!=0?xyz742(cb[19]):env;
    Vec742 v=scale(add(scale(bg,1-fog),scale(color,fog)),cb[20][1]);
    return (Vec742){sqrtf(saturate(v.x)),sqrtf(saturate(v.y)),sqrtf(saturate(v.z))};
}

