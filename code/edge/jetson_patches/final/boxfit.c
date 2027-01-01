/* The three slow loops of the live box step, with the answers of the Python they replace. live_step.py compiles and calls this.
   fuse     fusefit.fit
   ground   label_free_teacher.refine_with_2d without LiDAR points (ground-plane boxes)
   cluster  the largest DBSCAN cluster, eps 0.9, min_samples 4, as scikit-learn numbers them
   project, inside, percentile   plain loops over a sweep
   Ties go to the first candidate in the order of the Python grid. */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#define MAXC 24

static double nll(double r, double miss, double wide) {
    return -log((1 - miss) / 2.5066 * exp(-.5 * fmin(r * r, 1400)) + miss / wide);
}

/* puts the k-th smallest of v[lo..n) at v[k], smaller ones before it */
static void nth(double *v, int lo, int n, int k) {
    int hi = n - 1;
    while (lo < hi) {
        double m = v[(lo + hi) / 2]; int i = lo, j = hi;
        while (i <= j) {
            while (v[i] < m) i++;
            while (v[j] > m) j--;
            if (i <= j) { double t = v[i]; v[i++] = v[j]; v[j--] = t; }
        }
        if (k <= j) hi = j; else if (k >= i) lo = i; else return;
    }
}

/* np.percentile(v, 100 * p), linear; everything below v[lo] is known to be smaller */
static double at(double *v, int lo, int n, double p) {
    double k = (n - 1) * p, t = k - floor(k), a, b;
    int i = (int)k;
    nth(v, lo, n, i); a = b = v[i];
    if (i + 1 < n) { b = v[i + 1]; for (int j = i + 2; j < n; j++) if (v[j] < b) b = v[j]; }
    return t < .5 ? a + (b - a) * t : b - (b - a) * (1 - t);
}

/* the 5th and 95th percentile of v, as at() gives them. With few points both lie among the few smallest and largest, found in one pass. */
static void ends(double *v, int n, double *lo, double *hi) {
    double k = (n - 1) * .05, K = (n - 1) * .95, a[10], b[10];
    const int i = (int)k, I = (int)K, m = i + 2, M = n - I;
    if (n < 24 || m > 10 || M > 10) { *lo = at(v, 0, n, .05); *hi = at(v, i, n, .95); return; }
    for (int j = 0; j < 10; j++) { a[j] = INFINITY; b[j] = -INFINITY; }
    for (int j = 0; j < n; j++) {
        double x = v[j]; int p;
        if (x < a[m - 1]) { for (p = m - 1; p > 0 && a[p - 1] > x; p--) a[p] = a[p - 1]; a[p] = x; }
        if (x > b[M - 1]) { for (p = M - 1; p > 0 && b[p - 1] < x; p--) b[p] = b[p - 1]; b[p] = x; }
    }
    double t = k - i, T = K - I, c = a[i], d = a[i + 1], C = b[M - 1], D = b[M - 2];
    *lo = t < .5 ? c + (d - c) * t : d - (d - c) * (1 - t); *hi = T < .5 ? C + (D - C) * T : D - (D - C) * (1 - T);
}

/* M: rows K[0] R, K[1] R, R[2] (3 x 3) and their offsets (3): u = row0 / depth, v = row1 / depth, depth = row2 */
typedef struct { const double *M; double W, H; } Cam;

/* left, top, right, bottom of the corners at (x, y), turned by the precomputed part; 0 if one is closer than 0.5 m */
static int extent(const Cam *c, double x, double y, const double *turn, int n, double *e) {
    const double *M = c->M;
    double a = M[0] * x + M[1] * y, b = M[3] * x + M[4] * y, d = M[6] * x + M[7] * y;
    e[0] = e[1] = 1e300; e[2] = e[3] = -1e300;
    for (int k = 0; k < n; k++) {
        double z = d + turn[3 * k + 2];
        if (!(z > .5)) return 0;
        double u = fmin(fmax((a + turn[3 * k]) / z, 0), c->W - 1), v = fmin(fmax((b + turn[3 * k + 1]) / z, 0), c->H - 1);
        if (u < e[0]) e[0] = u;
        if (v < e[1]) e[1] = v;
        if (u > e[2]) e[2] = u;
        if (v > e[3]) e[3] = v;
    }
    return 1;
}

/* the part of the projection that depends on yaw only. S: corner offsets along, across, up in metres */
static void turned(const double *M, const double *S, int n, double yaw, double z, double *turn) {
    double c = cos(yaw), s = sin(yaw);
    for (int k = 0; k < n; k++) {
        double x = S[3 * k] * c - S[3 * k + 1] * s, y = S[3 * k] * s + S[3 * k + 1] * c, h = z + S[3 * k + 2];
        for (int r = 0; r < 3; r++) turn[3 * k + r] = M[3 * r] * x + M[3 * r + 1] * y + M[3 * r + 2] * h + M[9 + r];
    }
}

/* one axis of fusefit.face_cost: where the near and the far side of the box lie against the points' 5th and 95th percentile */
typedef struct { double ax, ay, half, lo, hi; } Side;
static double side(const Side *s, double x, double y, double margin, double fsd, double *far) {
    double p = x * s->ax + y * s->ay, front = p + s->half - s->hi, back = s->lo - (p - s->half);
    double f = p < 0 ? back : front;
    *far = (f < 0 ? f : 0) / fsd;
    return ((p < 0 ? front : back) - margin) / fsd;
}

/* Four numbers at once, for bounds only: every winner is computed again in double precision.
   A cost -log(A exp(-h) + B) is min(h - log A, -log B) - log(1 + exp(-d)), with d the distance of the two; the last term is never above MORE(d). */
#define MORE(d, one) (.6931472f * (one) / ((one) + (d) * (.7213f + .3f * (d))))
typedef float F4 __attribute__((vector_size(16)));
typedef int I4 __attribute__((vector_size(16)));
static inline F4 pick(I4 m, F4 a, F4 b) { return (F4)((m & (I4)a) | (~m & (I4)b)); }
static inline F4 low4(F4 a, F4 b) { return pick(a < b, a, b); }
static inline F4 high4(F4 a, F4 b) { return pick(a > b, a, b); }
static inline F4 all4(float v) { return (F4){v, v, v, v}; }

/* Adds to o[i] a lower bound of one side's cost at the places (gx[i], gy[i]) around (x, y); .01 covers the rounding.
   Returns 0 if a place lies so close to the line through the sensor that single precision cannot tell the near side. */
static int bounds(const Side *s, double x, double y, const F4 *gx, const F4 *gy, int n4, double margin, double fsd, double in, double la, double lb, F4 *o) {
    const double p0 = x * s->ax + y * s->ay, slack = .01;
    const F4 ax = all4(s->ax), ay = all4(s->ay), p1 = all4(p0), front = all4(p0 + s->half - s->hi), back = all4(s->lo - (p0 - s->half)), m = all4(margin), k = all4(1 / fsd), half = all4(.5f), one = all4(1), i0 = all4(in - .01), a0 = all4(la - slack), b0 = all4(lb - slack), zero = all4(0);
    F4 close = all4(1e9f);
    for (int i = 0; i < n4; i++) {
        F4 g = gx[i] * ax + gy[i] * ay, p = p1 + g, f = front + g, b = back - g; I4 behind = p < zero;
        F4 r = (pick(behind, f, b) - m) * k, far = low4(pick(behind, b, f), zero) * k, h = half * r * r;
        F4 e = h + a0, d = e - b0; o[i] += half * far * far + pick(r > zero, low4(e, b0) - MORE(high4(d, -d), one), h + i0); close = low4(close, high4(p, -p));
    }
    for (int j = 0; j < 4; j++) if (close[j] < 1e-4f) return 0;
    return 1;
}

/* A lower bound of the 2D edges' cost at (x, y), or infinity if a corner is too close to the camera. tu, tv, tz: turn, by column. */
static double edges(const Cam *c, double x, double y, const F4 *tu, const F4 *tv, const F4 *tz, int n4, const double *q, const double *sd, int hard, double ea, double eb) {
    const double *M = c->M;
    const F4 a = all4(M[0] * x + M[1] * y), b = all4(M[3] * x + M[4] * y), d = all4(M[6] * x + M[7] * y), zero = all4(0), W = all4(c->W - 1), H = all4(c->H - 1), near = all4(.4999f);
    F4 u0 = W, v0 = H, u1 = zero, v1 = zero, z0 = all4(1e9f); double e[4] = {1e9, 1e9, -1e9, -1e9}, cost = 0, z = 1e9;
    for (int k = 0; k < n4; k++) {
        F4 z = d + tz[k], i = all4(1) / high4(z, near), u = low4(high4((a + tu[k]) * i, zero), W), v = low4(high4((b + tv[k]) * i, zero), H);
        u0 = low4(u0, u); u1 = high4(u1, u); v0 = low4(v0, v); v1 = high4(v1, v); z0 = low4(z0, z);
    }
    for (int j = 0; j < 4; j++) { e[0] = fmin(e[0], u0[j]); e[1] = fmin(e[1], v0[j]); e[2] = fmax(e[2], u1[j]); e[3] = fmax(e[3], v1[j]); z = fmin(z, z0[j]); }
    if (z < .4999) return INFINITY;
    for (int r = 0; r < 4; r += 1 + hard) { double h = fmax(fabs(e[r] - q[r]) - .02, 0) / sd[r]; h = .5 * h * h + ea; cost += (h < eb ? h : eb) - MORE(fabs(h - eb), 1); }
    return cost;
}

/* best: x, y, yaw, in and out. q: 2D box, sd: spread of its edges. margin, fsd: the near side's margin and spread.
   lean: nl rows heading, spread, weight (fusefit.heading_cost). hard: only the left and right edge count.
   Near-side costs need exp and log. They lie within log 2 below cap = min(r^2 / 2 - log A, -log B), so most places are ruled out without them. */
#define GRID (25 * 25)
#define GRID4 ((GRID + 3) / 4)
#define LOW(a, i) (((const float *)low4_[a])[i])
void fuse(const double *pts, int n, const double *q, const double *sd, double z, double w, double l, const double *S, int ns,
          const double *M, double W, double H, double margin, double fsd, double missf, double misse, const double *lean, int nl, int hard, double *best) {
    static const double span[3] = {3., .3, .1}, step[3] = {.25, .1, .025}, y0[3] = {0, -5, -1}, dy[3] = {5, 1.25, .5};
    static const int nx[3] = {25, 7, 9}, na[3] = {36, 9, 5};
    const Cam cam = {M, W, H};
    const double in = .92 - log(1 - missf), la = -log((1 - missf) / 2.5066), lb = -log(missf / (4 / fsd)), floors = (hard ? -2 : -4) * log((1 - misse) / 2.5066 + misse / 20.);      /* floors: the least the 2D edges can cost */
    double top = INFINITY, turn[36][3 * MAXC], *v = malloc(n * sizeof *v);
    const double ea = -log((1 - misse) / 2.5066), eb = -log(misse / 20.);      /* as la and lb, for the 2D edges */
    F4 low4_[36][GRID4], gx[GRID4], gy[GRID4], tu[36][MAXC / 4], tv[36][MAXC / 4], tz[36][MAXC / 4]; const int ns4 = (ns + 3) / 4;      /* low4_: lower bound of the side costs */
    Side sides[36][2]; double prior[36], sum = 0;
    for (int i = 0; i < nl; i++) sum += lean[3 * i + 2];
    for (int g = 0; g < 3; g++) {
        const int A = na[g], N = nx[g], NN = N * N;
        const int N4 = (NN + 3) / 4; double X[GRID], Y[GRID], value = INFINITY, least = INFINITY; float cap = INFINITY; int win = -1, first = 0;
        for (int i = 0; i < NN; i++) { X[i] = best[0] + (-span[g] + (i / N) * step[g]); Y[i] = best[1] + (-span[g] + (i % N) * step[g]); ((float *)gx)[i] = X[i] - best[0]; ((float *)gy)[i] = Y[i] - best[1]; }
        for (int a = 0; a < A; a++) {
            double yaw = best[2] + (y0[g] + a * dy[g]) * (M_PI / 180), c = cos(yaw), s = sin(yaw); F4 *o = low4_[a];
            turned(M, S, ns, yaw, z, turn[a]);
            for (int k = 0; k < 4 * ns4; k++) { const double *t = turn[a] + 3 * (k < ns ? k : ns - 1); ((float *)tu[a])[k] = t[0]; ((float *)tv[a])[k] = t[1]; ((float *)tz[a])[k] = t[2]; }
            double p = 0;
            for (const double *t = lean; t < lean + 3 * nl; t += 3) {
                double d = fmod(yaw - t[0] + M_PI / 2, M_PI); if (d < 0) d += M_PI;
                d = (d - M_PI / 2) / t[1]; p += t[2] / sum * exp(-.5 * d * d) / (t[1] * 2.5066);
            }
            prior[a] = nl ? -log(.9 * p + .1 / M_PI) : 0;
            for (int i = 0; i < N4; i++) o[i] = all4(prior[a]);
            for (int k = 0; k < 2; k++) {
                Side *t = &sides[a][k]; *t = (Side){k ? -s : c, k ? c : s, (k ? w : l) / 2, 0, 0};
                for (int i = 0; i < n; i++) v[i] = pts[2 * i] * t->ax + pts[2 * i + 1] * t->ay;
                ends(v, n, &t->lo, &t->hi);
                if (!bounds(t, best[0], best[1], gx, gy, N4, margin, fsd, in, la, lb, o)) for (int i = 0; i < N4; i++) o[i] = all4(-1e9f);
            }
            for (int i = 0; i < NN; i++) if (LOW(a, i) < cap && LOW(a, i) > -1e8f) { cap = LOW(a, i); first = i * A + a; }
        }
#define COST(k, c) do { c = 0; for (int s_ = 0; s_ < 2; s_++) { double far, r = side(&sides[(k) % A][s_], X[(k) / A], Y[(k) / A], margin, fsd, &far); \
                        c += (r > 0 ? nll(r, missf, 4 / fsd) : .5 * r * r + in) + .5 * far * far; } c += prior[(k) % A]; } while (0)
        COST(first, least);                                         /* the cheapest sides: exact among those whose bound allows it */
        for (int a = 0; a < A; a++) for (int i = 0; i < NN; i++) if (LOW(a, i) < least) { double c; COST(i * A + a, c); if (c < least || (c == least && i * A + a < first)) { least = c; first = i * A + a; } }
        for (int t = -1; t < A * NN; t++) {
            int a = t < 0 ? first % A : t / NN, i = t < 0 ? first / A : t % NN, k = i * A + a; double c, e[4];
            if (t >= 0 && (LOW(a, i) >= least + 17.2 || LOW(a, i) + floors > value + 1e-9 || LOW(a, i) + edges(&cam, X[i], Y[i], tu[a], tv[a], tz[a], ns4, q, sd, hard, ea, eb) > value + 1e-9)) continue;
            COST(k, c);
            if (!(c < least + 17.2) || !extent(&cam, X[i], Y[i], turn[a], ns, e)) continue;
            for (int r = 0; r < 4; r += 1 + hard) c += nll((e[r] - q[r]) / sd[r], misse, 20.);
            if (c < value || (c == value && k < win)) { value = c; win = k; }
        }
        if (win >= 0 && value < top) { top = value; best[0] = X[win / A]; best[1] = Y[win / A]; best[2] += (y0[g] + (win % A) * dy[g]) * (M_PI / 180); }
    }
    free(v);
}

void ground(const double *q, double z, const double *S, int ns, const double *M, double W, double H, double *best) {
    static const double span[2] = {4., .3}, step[2] = {.25, .05}, y0[2] = {0, -4}, dy[2] = {15, 2};
    static const int nx[2] = {33, 13}, na[2] = {12, 5};
    const Cam cam = {M, W, H};
    const double bw = fmax(q[2] - q[0], 1), bh = fmax(q[3] - q[1], 1);
    double top = INFINITY, turn[12][3 * MAXC], e[4];
    for (int g = 0; g < 2; g++) {
        const double bx = best[0], by = best[1], ba = g ? best[2] : 0;
        double value = INFINITY; int win = -1, k = 0;
        for (int a = 0; a < na[g]; a++) turned(M, S, ns, ba + (y0[g] + a * dy[g]) * (M_PI / 180), z, turn[a]);
        for (int i = 0; i < nx[g]; i++) for (int j = 0; j < nx[g]; j++) for (int a = 0; a < na[g]; a++, k++) {
            if (!extent(&cam, bx + (-span[g] + i * step[g]), by + (-span[g] + j * step[g]), turn[a], ns, e)) continue;
            double c = (fabs(e[0] - q[0]) + fabs(e[2] - q[2])) / bw + (fabs(e[1] - q[1]) + fabs(e[3] - q[3])) / bh;
            if (c < value) { value = c; win = k; }
        }
        if (win >= 0 && value < top) {
            int a = win % na[g], ij = win / na[g];
            top = value; best[0] = bx + (-span[g] + (ij / nx[g]) * step[g]); best[1] = by + (-span[g] + (ij % nx[g]) * step[g]);
            best[2] = ba + (y0[g] + a * dy[g]) * (M_PI / 180);
        }
    }
}

/* the nearest place at or after k (before, for way -1) that no cluster has taken yet; n or -1 if there is none */
static int untaken(int *to, int k, int n) {
    int e = k, t;
    while (e >= 0 && e < n && to[e] != e) e = to[e];
    while (k >= 0 && k < n && to[k] != k) { t = to[k]; to[k] = e; k = t; }
    return e;
}

/* P (n, 3); order: indices sorted by x. keep[i] = 1 for the largest cluster; returns its size, 0 if there is none.
   Every point is claimed once and then skipped, and the search for 4 neighbours stops at 4: dense cars cost little more than thin ones. */
int cluster(const double *P, const int *order, int n, unsigned char *keep) {
    const double eps = .9;
    int *label = malloc((6 * n + 1) * sizeof *label), *pos = label + n, *stack = pos + n, *dense = stack + n, *to[2] = {dense + n, dense + 2 * n}, labels = 0, best = 0, most = 0;
    for (int k = 0; k < n; k++) { pos[order[k]] = to[0][k] = to[1][k] = k; label[k] = dense[k] = -1; }
#define NEAR(i, j, far) (x = P[3 * (j)] - P[3 * (i)], y = P[3 * (j) + 1] - P[3 * (i) + 1], z = P[3 * (j) + 2] - P[3 * (i) + 2], far = fabs(x) > eps, !far && !(x * x + y * y + z * z > eps * eps))
    for (int i = 0; i < n; i++) {
        int top = 0, size = 0; double x, y, z;
        if (label[i] != -1) continue;
        stack[top++] = i;
        while (top) {
            int a = stack[--top], far, seen = 0;
            if (dense[a] < 0) {
                for (int w = -1; w <= 1; w += 2) for (int k = pos[a] + (w > 0 ? 0 : -1); k >= 0 && k < n && seen < 4; k += w) { seen += NEAR(a, order[k], far); if (far) break; }
                dense[a] = seen >= 4;
            }
            if (label[a] == -1) {                                   /* the first point of a cluster must be dense */
                if (!dense[a]) break;
                label[a] = labels; to[0][pos[a]] = pos[a] - 1; to[1][pos[a]] = pos[a] + 1;
            }
            size++;
            if (!dense[a]) continue;
            for (int w = 0; w < 2; w++) for (int k = untaken(to[w], pos[a], n); k >= 0 && k < n; k = untaken(to[w], w ? k + 1 : k - 1, n)) {
                int j = order[k];
                if (NEAR(a, j, far)) { label[j] = labels; to[0][k] = k - 1; to[1][k] = k + 1; stack[top++] = j; } else if (far) break;
            }
        }
        if (size > most) { most = size; best = labels; }
        labels += size > 0;
    }
    for (int i = 0; i < n; i++) keep[i] = most && label[i] == best;
    free(label);
    return most;
}

double percentile(const double *v, int n, int stride, double p, double *room) {
    for (int i = 0; i < n; i++) room[i] = v[i * stride];
    return at(room, 0, n, p);
}

/* which points (n, 3) fall on the picture, and where. idx and uv (2 per point) have room for all; returns how many */
int project(const double *P, int n, const double *M, double W, double H, int *idx, double *uv) {
    int k = 0;
    for (int i = 0; i < n; i++) {
        const double *p = P + 3 * i; double z = M[6] * p[0] + M[7] * p[1] + M[8] * p[2] + M[11];
        if (!(z > .5)) continue;
        double u = (M[0] * p[0] + M[1] * p[1] + M[2] * p[2] + M[9]) / z, v = (M[3] * p[0] + M[4] * p[1] + M[5] * p[2] + M[10]) / z;
        if (u >= 0 && u <= W && v >= 0 && v <= H) { idx[k] = i; uv[2 * k] = u; uv[2 * k + 1] = v; k++; }
    }
    return k;
}

/* points (n, 3) closer than along / across to the axes of a box at x, y, yaw */
int inside(const double *P, int n, double x, double y, double yaw, double along, double across, int *idx) {
    const double c = cos(yaw), s = sin(yaw), reach = sqrt(along * along + across * across) + 1e-6; int k = 0;
    for (int i = 0; i < n; i++) {
        double a = P[3 * i] - x, b = P[3 * i + 1] - y;
        if (fabs(a) < reach && fabs(b) < reach && fabs(a * c + b * s) < along && fabs(b * c - a * s) < across) idx[k++] = i;
    }
    return k;
}
