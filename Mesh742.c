#include "Render742.h"
#include <stddef.h>

typedef struct {
    uint32_t count, faces, stride, levels, start[6];
    const unsigned char *vertices, *indices;
} Mesh742;

static uint32_t read32(const unsigned char *p) {
    return p[0] | p[1]<<8 | p[2]<<16 | (uint32_t)p[3]<<24;
}

static float real32(const unsigned char *p) {
    union { uint32_t u; float f; } word = {read32(p)};
    return word.f;
}

/* Only the layouts present in the 45 standalone meshes of build 742. */
__declspec(dllexport) int mesh742(const unsigned char *data, size_t size, Mesh742 *out) {
    if (!data || !out || size<25) return 0;
    int newer=data[8]=='4';
    const char *tag=newer?"version 4.01\n":"version 2.00\n";
    for (int i=0;i<13;i++) if (data[i]!=tag[i]) return 0;
    const unsigned char *p=data+13;
    uint32_t h=newer?24:12, stride=newer?40:p[2];
    if (size<13+h || p[0]!=h || p[1]) return 0;
    if (newer) {
        if (p[2]!=4 || p[3] || read32(p+12)!=6 || read32(p+16) ||
            p[20] || p[21] || p[23]) return 0;
    } else if (p[3]!=12 || (stride!=36 && stride!=40)) return 0;
    uint32_t n=read32(p+4), f=read32(p+8);
    size_t bytes=(size_t)n*stride, triangles=(size_t)f*12;
    if (!n || !f || size!=13+h+bytes+triangles+(newer?24:0)) return 0;
    const unsigned char *v=p+h, *idx=v+bytes;
    for (size_t i=0;i<bytes;i+=stride)
        for (int j=0;j<32;j+=4)
            if ((read32(v+i+j)&0x7f800000)==0x7f800000) return 0;
    for (size_t i=0;i<triangles;i+=4) if (read32(idx+i)>=n) return 0;
    out->levels=newer?5:1;
    for (unsigned i=0;i<=out->levels;i++) {
        uint32_t x=newer?read32(idx+triangles+4*i):(i?f:0);
        if ((!i && x) || (i && x<=out->start[i-1]) || x>f) return 0;
        out->start[i]=x;
    }
    if (out->start[out->levels]!=f) return 0;
    out->count=n; out->faces=f; out->stride=stride;
    out->vertices=v; out->indices=idx;
    return 1;
}

/* Input must be a successful mesh742 result backed by unchanged bytes. */
__declspec(dllexport) int drawmesh742(const Mesh742 *m, unsigned level,
    const Camera742 *camera, uint32_t color, uint32_t *pixels, float *depth) {
    if (!m || level>=m->levels || !camera || !pixels || !depth) return -1;
    int visible=0;
    for (size_t i=m->start[level];i<m->start[level+1];i++) {
        Vec742 points[3];
        for (int j=0;j<3;j++) {
            size_t k=read32(m->indices+i*12+4*j);
            const unsigned char *p=m->vertices+k*m->stride;
            points[j]=(Vec742){real32(p),real32(p+4),real32(p+8)};
        }
        int writes=triangle742(camera,points,color,pixels,depth);
        if (writes<0) return -1;
        visible+=writes>0;
    }
    return visible;
}
