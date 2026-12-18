#include <math.h>
#include "geometry742.h"

#define API __declspec(dllexport)

/* Each cell uses cyclic corner order on the lower and upper Z planes.
   The caller provides room for five triangles (45 floats). */
API int polygonize742(const float values[8], float level, float output[45]) {
    static const int corners[8][3] = {
        {0,0,0}, {1,0,0}, {1,1,0}, {0,1,0},
        {0,0,1}, {1,0,1}, {1,1,1}, {0,1,1}
    };
    if (!values || !output || !isfinite(level)) return -1;
    unsigned mask = 0;
    for (unsigned i = 0; i < 8; ++i) {
        if (!isfinite(values[i])) return -1;
        if (values[i] < level) mask |= 1u << i;
    }
    int vertices = 0;
    const signed char *row = triangles[mask];
    while (vertices < 15 && row[vertices] >= 0) {
        const signed char *edge = edge_ends[(int)row[vertices]];
        int a = edge[0], b = edge[1];
        double t = ((double)level - values[a]) / ((double)values[b] - values[a]);
        for (int axis = 0; axis < 3; ++axis) {
            double start = corners[a][axis];
            output[3 * vertices + axis] = (float)(start + t * (corners[b][axis] - start));
        }
        ++vertices;
    }
    return vertices / 3;
}

/* This separate table numbers corners by XYZ bits, not cyclically. */
API int box_face742(unsigned face, const float half_size[3], float output[12]) {
    if (face >= 6 || !half_size || !output) return -1;
    for (int axis = 0; axis < 3; ++axis)
        if (!isfinite(half_size[axis]) || half_size[axis] < 0) return -1;
    for (int i = 0; i < 4; ++i) {
        int corner = cube_faces[face][i];
        for (int axis = 0; axis < 3; ++axis)
            output[3*i + axis] = (corner & (1 << axis)) ? half_size[axis] : -half_size[axis];
    }
    return 0;
}

API int direction742(unsigned index, float output[3]) {
    if (index >= 6 || !output) return -1;
    for (int i = 0; i < 3; ++i) output[i] = axis_vectors[index][i];
    return 0;
}
