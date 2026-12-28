#include <CoreGraphics/CoreGraphics.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef struct { CGDisplayModeRef m; size_t w,h,pw,ph; double rr; uint32_t flags; int32_t mid; } M;

static int same(const M *a, const M *b) {
    double d = a->rr > b->rr ? a->rr - b->rr : b->rr - a->rr;
    return a->w==b->w && a->h==b->h && a->pw==b->pw && a->ph==b->ph && a->flags==b->flags && d < 0.01;
}

int main(int argc, char **argv) {
    CGDirectDisplayID d = CGMainDisplayID();
    CFDictionaryRef opts = NULL;
    const void *ok[1] = { kCGDisplayShowDuplicateLowResolutionModes };
    const void *ov[1] = { kCFBooleanTrue };
    opts = CFDictionaryCreate(NULL, ok, ov, 1, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFArrayRef arr = CGDisplayCopyAllDisplayModes(d, opts);
    if (opts) CFRelease(opts);
    if (!arr) { fprintf(stderr, "no modes\n"); return 1; }
    int n = (int)CFArrayGetCount(arr);
    M *v = calloc(n, sizeof(M));
    for (int i = 0; i < n; i++) {
        CGDisplayModeRef m = (CGDisplayModeRef)CFArrayGetValueAtIndex(arr, i);
        v[i].m = (CGDisplayModeRef)CFRetain(m);
        v[i].w = CGDisplayModeGetWidth(m);
        v[i].h = CGDisplayModeGetHeight(m);
        v[i].pw = CGDisplayModeGetPixelWidth(m);
        v[i].ph = CGDisplayModeGetPixelHeight(m);
        v[i].rr = CGDisplayModeGetRefreshRate(m);
        v[i].flags = CGDisplayModeGetIOFlags(m);
        v[i].mid = CGDisplayModeGetIODisplayModeID(m);
    }
    CFRelease(arr);
    int dedup = 0, setidx = -1; long setid = -1;
    if (argc >= 2 && !strcmp(argv[1], "set1")) { dedup = 1; setidx = argc>=3 ? atoi(argv[2]) : -1; }
    else if (argc >= 2 && !strcmp(argv[1], "set")) { dedup = 0; setidx = argc>=3 ? atoi(argv[2]) : -1; }
    else if (argc >= 2 && !strcmp(argv[1], "setid")) { dedup = 0; setid = argc>=3 ? strtol(argv[2], NULL, 16) : -1; }
    int cw = (int)CGDisplayPixelsWide(d), ch = (int)CGDisplayPixelsHigh(d);
    printf("display 0x%x current pixels %dx%d, raw modes=%d\n", d, cw, ch, n);
    M *lst = calloc(n, sizeof(M)); int k = 0;
    for (int i = 0; i < n; i++) {
        if (dedup) {
            int dup = 0;
            for (int j = 0; j < k; j++) if (same(&v[i], &lst[j])) { dup = 1; break; }
            if (dup) continue;
        }
        lst[k++] = v[i];
    }
    for (int i = 0; i < k; i++) {
        printf("[%2d] %4zux%-4zu pixel %4zux%-4zu rr %.2f flags 0x%x id 0x%08x%s\n", i, lst[i].w, lst[i].h, lst[i].pw, lst[i].ph, lst[i].rr, lst[i].flags, (uint32_t)lst[i].mid,
            (lst[i].pw==(size_t)cw && lst[i].ph==(size_t)ch) ? "  <- current pixel size" : "");
    }
    if (setid >= 0) {
        for (int i = 0; i < k; i++) if ((uint32_t)lst[i].mid == (uint32_t)setid) { setidx = i; break; }
        if (setidx < 0) { fprintf(stderr, "mode id 0x%08x not found\n", (uint32_t)setid); return 1; }
    }
    if (setidx >= 0) {
        if (setidx >= k) { fprintf(stderr, "idx out of range (0..%d)\n", k-1); return 1; }
        CGDisplayConfigRef cfg;
        CGError e = CGBeginDisplayConfiguration(&cfg);
        if (e) { fprintf(stderr, "begin err %d\n", e); return 1; }
        e = CGConfigureDisplayWithDisplayMode(cfg, d, lst[setidx].m, NULL);
        if (e) { fprintf(stderr, "config err %d\n", e); CGCancelDisplayConfiguration(cfg); return 1; }
        e = CGCompleteDisplayConfiguration(cfg, kCGConfigureForSession);
        printf("set [%d] %zux%zu (pixel %zux%zu) -> CGError %d\n", setidx, lst[setidx].w, lst[setidx].h, lst[setidx].pw, lst[setidx].ph, e);
    }
    return 0;
}
