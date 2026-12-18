/* Native reconstruction of selected build 742 startup and resource routines. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <bcrypt.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

typedef struct {
    const unsigned char *next;
    size_t left;
} Cursor;

static const unsigned char *take(Cursor *in, size_t count) {
    if (count > in->left) return NULL;
    const unsigned char *result = in->next;
    in->next += count;
    in->left -= count;
    return result;
}

static int number(Cursor *in, size_t size, uint32_t *value) {
    const unsigned char *bytes = take(in, size);
    if (!bytes) return 0;
    *value = 0;
    memcpy(value, bytes, size); /* little-endian Windows */
    return 1;
}

static int digest(const unsigned char *data, DWORD size, char text[65]) {
    unsigned char hash[32];
    BCRYPT_ALG_HANDLE algorithm = NULL;
    if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, NULL, 0))
        return 0;
    NTSTATUS status = BCryptHash(algorithm, NULL, 0, (PUCHAR)data, size, hash, sizeof hash);
    BCryptCloseAlgorithmProvider(algorithm, 0);
    if (status != 0) return 0;
    for (size_t i = 0; i < sizeof hash; ++i)
        snprintf(text + 2*i, 3, "%02x", hash[i]);
    return 1;
}

static int file_digest(const wchar_t *path, char text[65]) {
    HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return 0;
    LARGE_INTEGER size;
    int ok = 0;
    if (GetFileSizeEx(file, &size) && size.QuadPart > 0 && size.QuadPart <= UINT32_MAX) {
        HANDLE mapping = CreateFileMappingW(file, NULL, PAGE_READONLY, 0, 0, NULL);
        if (mapping) {
            const unsigned char *view = MapViewOfFile(mapping, FILE_MAP_READ, 0, 0, 0);
            if (view) {
                ok = digest(view, size.LowPart, text);
                UnmapViewOfFile(view);
            }
            CloseHandle(mapping);
        }
    }
    CloseHandle(file);
    return ok;
}

/* FUN_140009090: extract BaseUrl from local AppSettings.xml. */
static void settings(void) {
    FILE *file = _wfopen(L"AppSettings.xml", L"rb");
    if (!file) return;
    char xml[16385];
    size_t length = fread(xml, 1, sizeof xml - 1, file);
    fclose(file);
    xml[length] = 0;
    const char *begin = strstr(xml, "<BaseUrl>");
    if (!begin) return;
    begin += strlen("<BaseUrl>");
    const char *end = strstr(begin, "</BaseUrl>");
    if (end && end - begin < 256 && strcspn(begin, "\r\n\033") >= (size_t)(end - begin))
        printf("BaseUrl: %.*s\n", (int)(end - begin), begin);
}

/* FUN_14000a950: resource 2, original/current/alternate SHA-256 fields. */
static int resources(int list, int compare) {
    HRSRC info = FindResourceW(NULL, MAKEINTRESOURCEW(2), MAKEINTRESOURCEW(10));
    if (!info) return 1;
    HGLOBAL loaded = LoadResource(NULL, info);
    if (!loaded) return 1;
    Cursor in = {LockResource(loaded), SizeofResource(NULL, info)};
    uint32_t magic, count;
    if (!in.next || !number(&in, 4, &magic) || magic != 0x32414b52 ||
        !number(&in, 4, &count) || count != 149) return 1;
    unsigned current = 0, known = 0, unknown = 0, missing = 0;
    for (uint32_t i = 0; i < count; ++i) {
        uint32_t length, blocks, size;
        if (!number(&in, 2, &length) || !length || length >= 1024) return 1;
        const unsigned char *path = take(&in, length);
        const unsigned char *base = take(&in, 64);
        const unsigned char *expected = take(&in, 64);
        if (!path || !base || !expected || !number(&in, 1, &blocks)) return 1;
        const unsigned char *alternates = take(&in, blocks * 64);
        if (!alternates || !number(&in, 4, &size)) return 1;
        const unsigned char *payload = take(&in, size);
        char hash[65];
        if (!payload || !digest(payload, size, hash) || memcmp(expected, hash, 64)) return 1;
        if (list) printf("%.*s\t%u\t%u\t%s\n", (int)length, (const char *)path, blocks, size, hash);
        if (!compare) continue;
        wchar_t name[1024];
        int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *)path,
                                    (int)length, name, 1023);
        if (!n) return 1;
        name[n] = 0;
        if (name[0] == '/' || wcspbrk(name, L":\\") || wcsstr(name, L"..")) return 1;
        if (!file_digest(name, hash)) {
            ++missing;
        } else if (!memcmp(hash, expected, 64)) {
            ++current;
        } else {
            int match = !memcmp(hash, base, 64);
            for (uint32_t j = 0; j < blocks && !match; ++j)
                match = !memcmp(hash, alternates + j * 64, 64);
            if (match) ++known;
            else ++unknown;
        }
    }
    if (in.left) return 1;
    if (!list) printf("RKA2: %u payloads verified\n", count);
    if (compare) printf("Current: %u, known baseline/alternate: %u, unknown: %u, unavailable: %u\n",
                        current, known, unknown, missing);
    return 0;
}

int wmain(int argc, wchar_t **argv) {
    SetConsoleTitleW(L"Rokori 742 - partial reconstruction");
    if (argc == 1) puts("Partial reconstruction: resource verification only. No game session.");
    if (argc > 2) return 2;
    const wchar_t *arg = argc == 2 ? argv[1] : L"--verify";
    /* FUN_140012410: recognize the prefix without logging session data. */
    if (!wcsncmp(arg, L"rokori:", 7) || !wcsncmp(arg, L"syblox:", 7)) {
        puts("Recognized protocol. Session launch unavailable.");
        return 3;
    }
    int compare = !wcscmp(arg, L"--compare");
    int list = !wcscmp(arg, L"--list");
    if (!list && !compare && wcscmp(arg, L"--verify")) {
        fputs("Options: --verify, --list, --compare\n", stderr);
        return 2;
    }
    if (compare) settings();
    int result = resources(list, compare);
    if (result) fputs("Invalid or missing RKA2 data\n", stderr);
    return result;
}
