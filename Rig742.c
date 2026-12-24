#include "Render742.h"

/* Dense part slots. Roots retain their caller-supplied world frames.
   scratch needs count bytes. Discard output on failure. */
__declspec(dllexport) int rig742(int count, int edges, const int *parent,
    const int *child, const Frame742 *c0, const Frame742 *pose,
    const Frame742 *c1, Frame742 *world, unsigned char *scratch) {
    if (count <= 0 || edges < 0 || edges >= count || !world || !scratch ||
        (edges && (!parent || !child || !c0 || !pose || !c1))) return 0;
    for (int i=0; i<count; ++i) scratch[i]=0;
    for (int i=0; i<edges; ++i) {
        if (parent[i]<0 || parent[i]>=count || child[i]<0 ||
            child[i]>=count || scratch[child[i]]) return 0;
        scratch[child[i]]=1;
    }
    int pending=edges;
    while (pending) {
        int before=pending;
        for (int i=0; i<edges; ++i) {
            int a=parent[i], b=child[i];
            if (scratch[a] || !scratch[b]) continue;
            if (!joint742(world+a,c0+i,pose+i,c1+i,world+b)) return 0;
            scratch[b]=0;
            --pending;
        }
        if (pending==before) return 0;
    }
    return 1;
}
