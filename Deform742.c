#include "Render742.h"
#include <math.h>

/* Include in the same library as Rig742.c. */
int rig742(int, int, const int *, const int *, const Frame742 *,
           const Frame742 *, const Frame742 *, Frame742 *, unsigned char *);

/* Compose rest-local transforms and animated deltas, then convert bind-world
   coordinates into posed coordinates. All outputs have n elements. */
__declspec(dllexport) int deformation742(int n, int m, const int *parents,
    const int *children, const Frame742 *a, const Frame742 *rest,
    const Frame742 *animated, const Frame742 *b, Frame742 *bind_world,
    Frame742 *posed_world, Frame742 *deform, unsigned char *scratch) {
    Frame742 unit = {{1,0,0,0,1,0,0,0,1},{0,0,0}};
    if (!deform || !rig742(n,m,parents,children,a,rest,b,bind_world,scratch) ||
        !rig742(n,m,parents,children,a,animated,b,posed_world,scratch)) return 0;
    for (int i=0; i<n; ++i)
        if (!joint742(posed_world+i,&unit,&unit,bind_world+i,deform+i)) return 0;
    return 1;
}

__declspec(dllexport) int headview742(const Frame742 *base, const Frame742 *head,
                                     int locked, float scale, Frame742 *out) {
    if (!base || !out) return 0;
    if (!locked) { *out=*base; return 1; }
    if (!head || !(scale>0) || !isfinite(scale)) return 0;
    Frame742 unit = {{1,0,0,0,1,0,0,0,1},{0,0,0}}, local=*head;
    local.p.x*=scale;
    local.p.y*=scale;
    local.p.z*=scale;
    return joint742(base,&unit,&local,&unit,out);
}
