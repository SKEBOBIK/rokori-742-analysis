/* Independent model constrained by serialized build 742 settings.
   Coordinates use Y up. Collision targets are stationary axis-aligned boxes. */
#define BUILD_PHYSICS742
#include "Physics742.h"
#include <math.h>

static const double epsilon = 1e-10;

Settings742 defaults742(void) {
    return (Settings742){196.2, 16, 50, 7.2, 89, 1};
}

int walkable742(const Settings742 *s, const double n[3]) {
    if (!s || !n || !(s->max_slope_angle >= 0 && s->max_slope_angle <= 90)) return 0;
    double length = hypot(hypot(n[0], n[2]), n[1]);
    return isfinite(length) && length > 0 && n[1] > 0 &&
           n[1] / length + epsilon >= cos(s->max_slope_angle * 0.017453292519943295);
}

static int valid(const Body742 *b, const Box742 *world, size_t count, double g, double dt) {
    if (!b || (!world && count) || !(dt > 0 && dt <= 1) || !isfinite(g) || g < 0) return 0;
    for (int i = 0; i < 3; ++i)
        if (!isfinite(b->center[i]) || !isfinite(b->velocity[i]) ||
            !isfinite(b->half[i]) || b->half[i] <= 0) return 0;
    for (size_t j = 0; j < count; ++j) {
        const Box742 *box = world + j;
        if (!box->can_collide) continue;
        if (!(box->friction >= 0 && isfinite(box->friction)) ||
            !(box->elasticity >= 0 && box->elasticity <= 1)) return 0;
        int overlapping = 1;
        for (int i = 0; i < 3; ++i) {
            if (!isfinite(box->low[i]) || !isfinite(box->high[i]) ||
                box->low[i] >= box->high[i]) return 0;
            if (b->center[i] + b->half[i] <= box->low[i] + epsilon ||
                b->center[i] - b->half[i] >= box->high[i] - epsilon) overlapping = 0;
        }
        if (overlapping) return 0;
    }
    return 1;
}

/* Sweep a point against the obstacle expanded by the moving half extents. */
static int sweep(const Body742 *b, const Box742 *box, double *time) {
    double enter = -INFINITY, leave = INFINITY;
    int axis = -1;
    for (int i = 0; i < 3; ++i) {
        double low = box->low[i] - b->half[i] - b->center[i];
        double high = box->high[i] + b->half[i] - b->center[i];
        double speed = b->velocity[i];
        if (speed == 0) {
            if (low >= -epsilon || high <= epsilon) return -1;
            continue;
        }
        double first = (speed > 0 ? low : high) / speed;
        double last = (speed > 0 ? high : low) / speed;
        if (first > enter) {
            enter = first;
            axis = i;
        }
        leave = fmin(leave, last);
    }
    if (enter < -epsilon || enter > *time || leave <= fmax(enter, 0)) return -1;
    *time = fmax(0, enter);
    return axis;
}

static int support(const Body742 *b, const Box742 *world, size_t count) {
    if (b->velocity[1] > 0) return 0;
    for (size_t j = 0; j < count; ++j) {
        const Box742 *box = world + j;
        if (!box->can_collide || fabs(b->center[1] - b->half[1] - box->high[1]) > epsilon)
            continue;
        if (b->center[0]+b->half[0] > box->low[0] && b->center[0]-b->half[0] < box->high[0] &&
            b->center[2]+b->half[2] > box->low[2] && b->center[2]-b->half[2] < box->high[2])
            return 1;
    }
    return 0;
}

static int integrate(Body742 *b, const Box742 *world, size_t count, double g,
                     double seconds, int character) {
    int steps = (int)ceil(seconds * 240);
    double dt = seconds / steps;
    for (int step = 0; step < steps; ++step) {
        /* Midpoint velocity integrates constant acceleration exactly in free flight.
           A gravity-supported contact receives the full step's normal impulse. */
        int supported = b->velocity[1] == 0 && support(b, world, count);
        b->velocity[1] -= g * dt * (supported ? 1.0 : 0.5);
        double remaining = dt;
        for (int contacts = 0; remaining > 0; ++contacts) {
            if (contacts >= 16) return 0;
            double time = remaining;
            int axis = -1;
            const Box742 *hit = NULL;
            for (size_t j = 0; j < count; ++j) {
                if (!world[j].can_collide) continue;
                int candidate = sweep(b, world+j, &time);
                if (candidate >= 0) {
                    axis = candidate;
                    hit = world+j;
                }
            }
            for (int i = 0; i < 3; ++i) {
                b->center[i] += b->velocity[i] * time;
                if (!isfinite(b->center[i])) return 0;
            }
            if (!hit) break;
            remaining -= time;
            double incoming = b->velocity[axis];
            b->center[axis] = incoming > 0 ? hit->low[axis] - b->half[axis]
                                           : hit->high[axis] + b->half[axis];
            double rebound = character ? 0 : -incoming * hit->elasticity;
            if (axis == 1 && fabs(rebound) <= g*dt) rebound = 0;
            b->velocity[axis] = 0;
            if (!character) {
                double tangent = hypot(hypot(b->velocity[0], b->velocity[2]), b->velocity[1]);
                double reduction = hit->friction * fabs(incoming - rebound);
                if (tangent > 0)
                    for (int i = 0; i < 3; ++i)
                        b->velocity[i] *= fmax(0, 1 - reduction / tangent);
            }
            b->velocity[axis] = rebound;
        }
        if (!supported && !support(b, world, count)) b->velocity[1] -= 0.5*g*dt;
    }
    b->grounded = support(b, world, count);
    return 1;
}

int physics742(Body742 *body, const Box742 *world, size_t count, double g, double dt) {
    if (!valid(body, world, count, g, dt)) return 0;
    Body742 next = *body;
    if (!integrate(&next, world, count, g, dt, 0)) return 0;
    *body = next;
    return 1;
}

int move742(Character742 *actor, const Box742 *world, size_t count, const Settings742 *s,
            double x, double z, int jump, double dt) {
    if (!actor || !s || !valid(&actor->body, world, count, s->gravity, dt) ||
        !isfinite(x) || !isfinite(z) || !isfinite(s->walk_speed) || s->walk_speed < 0 ||
        !isfinite(s->jump_power) || s->jump_power < 0 ||
        !isfinite(s->jump_height) || s->jump_height < 0) return 0;
    Body742 b = actor->body;
    int standing = support(&b, world, count);
    double scale = s->walk_speed / fmax(1, hypot(x,z));
    b.velocity[0] = x * scale;
    b.velocity[2] = z * scale;
    if (standing && jump && !actor->jump_held)
        b.velocity[1] = s->use_jump_power ? s->jump_power : sqrt(2*s->gravity*s->jump_height);
    if (!integrate(&b, world, count, s->gravity, dt, 1)) return 0;
    actor->body = b;
    actor->jump_held = !!jump;
    if (!b.grounded) actor->state = b.velocity[1] > 0 ? JUMPING742 : FREEFALL742;
    else if (!standing) actor->state = LANDED742;
    else actor->state = hypot(b.velocity[0], b.velocity[2]) > epsilon ? RUNNING742 : IDLE742;
    return 1;
}
