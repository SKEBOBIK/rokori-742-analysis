#pragma once
#include <stdint.h>

#ifdef RENDER_BUILD
#define R742 __declspec(dllexport)
#else
#define R742 __declspec(dllimport)
#endif

typedef struct { float x, y, z; } Vec742;
typedef struct { float r[9]; Vec742 p; } Frame742;
typedef struct { Frame742 view; float fov, near_z; int width, height; } Camera742;
typedef struct { Vec742 ambient, sky, front, back, light_direction; } Light742;
typedef struct { float time, value; } Key742;

R742 int rotation742(int code, Frame742 *frame);
R742 int blend742(const float a[4], const float b[4], float t, Frame742 *pose);
R742 int joint742(const Frame742 *parent, const Frame742 *c0, const Frame742 *pose,
                  const Frame742 *c1, Frame742 *out);
R742 int sample742(const Key742 *keys, int count, float time, int loop, float *result);
R742 int project742(const Camera742 *camera, Vec742 world, Vec742 *screen);
R742 Vec742 shade742(const Light742 *light, Vec742 normal, const uint8_t rgb[3]);
R742 Vec742 fade742(Vec742 color, float weight, float distance, Vec742 params);
R742 int triangle742(const Camera742 *camera, const Vec742 vertices[3], uint32_t color,
                     uint32_t *pixels, float *depth);
