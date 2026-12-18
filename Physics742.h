#pragma once
#include <stddef.h>

#ifdef BUILD_PHYSICS742
#define P742 __declspec(dllexport)
#else
#define P742 __declspec(dllimport)
#endif

typedef struct {
    double low[3], high[3];
    double friction, elasticity;
    int can_collide;
} Box742;

typedef struct {
    double center[3], half[3], velocity[3];
    int grounded;
} Body742;

typedef struct {
    double gravity, walk_speed, jump_power, jump_height, max_slope_angle;
    int use_jump_power;
} Settings742;

typedef enum { IDLE742, RUNNING742, JUMPING742, FREEFALL742, LANDED742 } State742;
typedef struct {
    Body742 body;
    State742 state;
    int jump_held;
} Character742;

P742 Settings742 defaults742(void);
P742 int walkable742(const Settings742 *settings, const double normal[3]);
P742 int physics742(Body742 *body, const Box742 *world, size_t count,
                    double gravity, double seconds);
P742 int move742(Character742 *actor, const Box742 *world, size_t count,
                 const Settings742 *settings, double x, double z, int jump, double seconds);
