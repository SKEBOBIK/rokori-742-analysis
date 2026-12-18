/* Behavioral reconstruction for Windows x64. No client dependency. */
#include <stddef.h>
#include <stdint.h>
#include <xmmintrin.h>

#define API __declspec(dllexport)

/* Original EXE data exports. */
API uint32_t AmdPowerXpressRequestHighPerformance = 1;
API uint32_t NvOptimusEnablement = 1;

/* Forward REP MOVSB. Overlapping ranges follow forward byte order. */
API void copy_forward742(unsigned char *dst, const unsigned char *src, size_t count) {
    for (size_t i = 0; i < count; ++i) dst[i] = src[i];
}

/* Scalar model of the backward copy path, with the destination made explicit. */
API void copy_reverse742(unsigned char *dst, const unsigned char *src, size_t count) {
    while (count != 0) {
        --count;
        dst[count] = src[count];
    }
}

/* The observed fill tail passes the fourth register back to its caller. */
API uintptr_t fill742(unsigned char *dst, int value, size_t count, uintptr_t result) {
    for (size_t i = 0; i < count; ++i) dst[i] = (unsigned char)value;
    return result;
}

API const unsigned char *find742(const unsigned char *src, int value, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (src[i] == (unsigned char)value) return src + i;
    return NULL;
}

API size_t length742(const unsigned char *src) {
    size_t i = 0;
    while (src[i]) ++i;
    return i;
}

API int compare742(const unsigned char *a, const unsigned char *b, size_t count) {
    for (size_t i = 0; i < count; ++i)
        if (a[i] != b[i]) return a[i] < b[i] ? -1 : 1;
    return 0;
}

API int compare_string742(const unsigned char *a, const unsigned char *b, size_t count) {
    for (size_t i = 0; i < count; ++i) {
        if (a[i] != b[i]) return a[i] < b[i] ? -1 : 1;
        if (!a[i]) break;
    }
    return 0;
}

API uint32_t read_mxcsr742(void) {
    return _mm_getcsr();
}
