/* The LiDAR detector around its 2D network, with the answers of the Python it replaces. pointpillars_trt.py compiles and calls this.
   crop     detect.in_image, and the heights moved so that our road lies where DAIR's does (detect.main)
   encode   pointpillars.pillars and PillarNet: points in, 64 numbers for every occupied cell out
   boxes    the rest of PointPillars.forward for its 100 best anchors: decoding, rotated NMS per class, the best 50
   Single precision where the GPU uses it. encode also copies the GPU's order of rounding: the TensorRT engine turns a change in the last digit into
   another box now and then. So compile without contraction (-ffp-contract=off); where the GPU rounds only once, it says fmaf. */
#include <math.h>
#include <string.h>

enum { NX = 432, NY = 496, MOST = 32, WIDE = 64, IN = 9 };
static const float LO[3] = {0.f, -39.68f, -3.f}, HI[3] = {69.12f, 39.68f, 1.f}, CELL = .16f;

/* P (n, 4): x, y, z, intensity. K, R (3 x 3), t: detect.calib. plane: a, b, c of the road height, source: DAIR's. Writes the kept points, returns their number. */
int crop(const float *P, int n, const double *K, const double *R, const double *t, const double *plane, double source, double W, double H, float *Q) {
    int m = 0;
    for (int i = 0; i < n; i++, P += 4) {
        double x = P[0], y = P[1], h = P[2], q[3];
        for (int k = 0; k < 3; k++) q[k] = R[3 * k] * x + R[3 * k + 1] * y + R[3 * k + 2] * h + t[k];
        if (!(q[2] > 1e-3 && q[2] < 100)) continue;
        double u = (K[0] * q[0] + K[1] * q[1] + K[2] * q[2]) / q[2], v = (K[3] * q[0] + K[4] * q[1] + K[5] * q[2]) / q[2];
        if (!(u >= 0 && u < W && v >= 0 && v < H)) continue;
        Q[0] = P[0]; Q[1] = P[1]; Q[2] = P[2] + (float)(source - (x * plane[0] + y * plane[1]) - plane[2]); Q[3] = P[3]; Q += 4; m++;
    }
    return m;
}

/* W (IN, WIDE): weights. norm (4, WIDE): the batch norm's mean, scale, 1 / sqrt(variance + eps) and shift. where (NY * NX): all 0 before and after.
   slot (n), num (n), sum (3 n): room. Writes the cell numbers and out (cells, WIDE); returns the number of cells. */
int encode(const float *Q, int n, const float *W, const float *norm, int *where, int *slot, int *num, float *sum, long long *cell, float *out) {
    const float *mean = norm, *scale = norm + WIDE, *root = norm + 2 * WIDE, *shift = norm + 3 * WIDE; float none[WIDE]; int m = 0;
    for (int k = 0; k < WIDE; k++) none[k] = fmaxf(fmaf((0 - mean[k]) * scale[k], root[k], shift[k]), 0);                 /* an empty slot is all zeros, and it does enter the maximum */
    for (int i = 0; i < n; i++) {
        const float *p = Q + 4 * i; slot[i] = -1;
        if (!(p[0] > LO[0] && p[0] < HI[0] && p[1] > LO[1] && p[1] < HI[1] && p[2] > LO[2] && p[2] < HI[2])) continue;
        int c = (int)((p[1] - LO[1]) * (1 / CELL)) * NX + (int)((p[0] - LO[0]) * (1 / CELL)), v;      /* the GPU divides by a number this way */
        if (c >= NX * NY) continue;                          /* y = 39.679996, the last number below the border, is rounded up into row 496. PyTorch fails there */
        v = where[c] - 1;
        if (v < 0) { v = m++; where[c] = m; cell[v] = c; num[v] = 0; sum[3 * v] = sum[3 * v + 1] = sum[3 * v + 2] = 0; }
        if (num[v] == MOST) continue;                       /* a pillar keeps its first 32 points */
        slot[i] = v; num[v]++;
        for (int k = 0; k < 3; k++) sum[3 * v + k] += p[k];
    }
    for (int v = 0; v < m; v++) {
        for (int k = 0; k < 3; k++) sum[3 * v + k] /= num[v];
        for (int k = 0; k < WIDE; k++) out[WIDE * v + k] = num[v] < MOST ? none[k] : 0;
        where[cell[v]] = 0;
    }
    for (int i = 0; i < n; i++) {
        const int v = slot[i]; if (v < 0) continue;
        const float *p = Q + 4 * i, *a = sum + 3 * v;
        const float dx = p[0] - ((float)(cell[v] % NX) + .5f) * CELL - LO[0], dy = p[1] - ((float)(cell[v] / NX) + .5f) * CELL - LO[1];
        const float f[IN] = {dx, dy, p[2], p[3], p[0] - a[0], p[1] - a[1], p[2] - a[2], dx, dy};
        float s[WIDE], *o = out + WIDE * v;
        for (int k = 0; k < WIDE; k++) s[k] = W[k] * f[0];
        for (int j = 1; j < IN; j++) for (int k = 0; k < WIDE; k++) s[k] = fmaf(W[WIDE * j + k], f[j], s[k]);
        for (int k = 0; k < WIDE; k++) { float z = fmaf((s[k] - mean[k]) * scale[k], root[k], shift[k]); o[k] = z > o[k] ? z : o[k]; }
    }
    return m;
}

/* ---- overlap of two turned rectangles (x1, y1, x2, y2, angle), as mmdet3d's iou3d_kernel.cu computes it */
typedef struct { float x, y; } Point;
static float cross(Point a, Point b, Point o) { return (a.x - o.x) * (b.y - o.y) - (b.x - o.x) * (a.y - o.y); }
static Point turned(Point p, const float *b, float c, float s) {
    float x = (b[0] + b[2]) / 2, y = (b[1] + b[3]) / 2;
    return (Point){(p.x - x) * c + (p.y - y) * s + x, -(p.x - x) * s + (p.y - y) * c + y};
}
static int within(const float *b, Point p, float c, float s) {
    const float eps = 1e-5f; Point q = turned(p, b, c, -s);
    return q.x > b[0] - eps && q.x < b[2] + eps && q.y > b[1] - eps && q.y < b[3] + eps;
}
static int meet(Point p1, Point p0, Point q1, Point q0, Point *out) {
    if (!(fminf(p0.x, p1.x) <= fmaxf(q0.x, q1.x) && fminf(q0.x, q1.x) <= fmaxf(p0.x, p1.x) && fminf(p0.y, p1.y) <= fmaxf(q0.y, q1.y) && fminf(q0.y, q1.y) <= fmaxf(p0.y, p1.y))) return 0;
    float s1 = cross(q0, p1, p0), s2 = cross(p1, q1, p0), s3 = cross(p0, q1, q0), s4 = cross(q1, p1, q0), s5;
    if (!(s1 * s2 > 0 && s3 * s4 > 0)) return 0;
    s5 = cross(q1, p1, p0);
    if (fabsf(s5 - s1) > 1e-8f) { out->x = (s5 * q0.x - s1 * q1.x) / (s5 - s1); out->y = (s5 * q0.y - s1 * q1.y) / (s5 - s1); return 1; }
    float a0 = p0.y - p1.y, b0 = p1.x - p0.x, c0 = p0.x * p1.y - p1.x * p0.y, a1 = q0.y - q1.y, b1 = q1.x - q0.x, c1 = q0.x * q1.y - q1.x * q0.y, d = a0 * b1 - a1 * b0;
    out->x = (b0 * c1 - b1 * c0) / d; out->y = (a1 * c0 - a0 * c1) / d; return 1;
}
float overlap(const float *a, const float *b) {
    const float ca = cosf(a[4]), sa = sinf(a[4]), cb = cosf(b[4]), sb = sinf(b[4]);
    Point A[5] = {{a[0], a[1]}, {a[2], a[1]}, {a[2], a[3]}, {a[0], a[3]}}, B[5] = {{b[0], b[1]}, {b[2], b[1]}, {b[2], b[3]}, {b[0], b[3]}}, q[24], o = {0, 0}; float way[24], area = 0; int n = 0;
    for (int k = 0; k < 4; k++) { A[k] = turned(A[k], a, ca, sa); B[k] = turned(B[k], b, cb, sb); }
    A[4] = A[0]; B[4] = B[0];
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) n += meet(A[i + 1], A[i], B[j + 1], B[j], q + n);
    for (int k = 0; k < 4; k++) { if (within(a, B[k], ca, sa)) q[n++] = B[k]; if (within(b, A[k], cb, sb)) q[n++] = A[k]; }
    for (int i = 0; i < n; i++) { o.x += q[i].x; o.y += q[i].y; }
    for (int i = 0; i < n; i++) way[i] = atan2f(q[i].y - o.y / n, q[i].x - o.x / n);
    for (int i = 1; i < n; i++) for (int j = i; j > 0 && way[j - 1] > way[j]; j--) { Point p = q[j]; float w = way[j]; q[j] = q[j - 1]; way[j] = way[j - 1]; q[j - 1] = p; way[j - 1] = w; }
    for (int k = 0; k + 1 < n; k++) area += cross(q[k], q[k + 1], q[0]);
    area = fabsf(area) / 2;
    return area / fmaxf((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - area, 1e-8f);
}

/* Row numbers by falling score, as torch.sort orders them on the GPU. The engine's half precision makes equal scores common, and then the order decides
   which of two boxes stays: up to 32 numbers go through a bitonic network that also swaps equal ones, more keep their order. */
void rank(const float *s, int n, int *order) {
    if (n > 32) {
        for (int i = 0; i < n; i++) { int j = i; while (j > 0 && s[order[j - 1]] < s[i]) { order[j] = order[j - 1]; j--; } order[j] = i; }
        return;
    }
    float key[32]; int at[32];
    for (int i = 0; i < 32; i++) { at[i] = i; key[i] = i < n ? s[i] : -1; }
    for (int size = 2; size <= 32; size *= 2)
        for (int step = size / 2; step; step /= 2)
            for (int t = 0; t < 16; t++) {
                int a = 2 * (t & ~(step - 1)) + (t & (step - 1)), b = a + step, up = (t & (size / 2)) != 0;
                if ((key[a] <= key[b]) != up) { float k = key[a]; int i = at[a]; key[a] = key[b]; key[b] = k; at[a] = at[b]; at[b] = i; }
            }
    for (int i = 0; i < n; i++) order[i] = at[i];
}

/* k best anchors: A (k, 7) the anchors, V (k, 12) their class scores (3), box (7) and direction (2) as the network gives them. out (most, 9): x y z w l h yaw score class. */
int boxes(const float *A, const float *V, int k, float least, float limit, int most, float *out) {
    float B[128][7], C[128][5], S[128][3]; float score[3 * 128]; int keep[3 * 128], kind[3 * 128], last[3 * 128], n = 0; const float pi = 3.14159265358979f;
    for (int i = 0; i < k; i++) {
        const float *a = A + 7 * i, *r = V + 12 * i + 3, d = hypotf(a[3], a[4]); float *b = B[i];
        for (int c = 0; c < 3; c++) S[i][c] = 1 / (1 + expf(-V[12 * i + c]));
        for (int j = 3; j < 6; j++) b[j] = a[j] * expf(r[j]);
        b[0] = r[0] * d + a[0]; b[1] = r[1] * d + a[1]; b[2] = r[2] * a[5] + a[2] + a[5] / 2 - b[5] / 2; b[6] = r[6] + a[6];
        for (int j = 0; j < 2; j++) { C[i][j] = b[j] - b[3 + j] / 2; C[i][2 + j] = b[j] + b[3 + j] / 2; }
        C[i][4] = b[6];
    }
    for (int c = 0; c < 3; c++) {
        int good[128], order[128], m = 0, from = n; float s[128];
        for (int i = 0; i < k; i++) if (S[i][c] > least) { good[m] = i; s[m++] = S[i][c]; }
        rank(s, m, order);
        for (int i = 0; i < m; i++) {
            int ok = 1, q = good[order[i]];
            for (int j = from; j < n && ok; j++) ok = !(overlap(C[keep[j]], C[q]) > limit);
            if (ok) { keep[n] = q; kind[n] = c; score[n++] = S[q][c]; }
        }
    }
    rank(score, n, last);
    if (n > most) n = most;
    for (int i = 0; i < n; i++) {
        const int e = last[i], q = keep[e]; const float *b = B[q], *w = V + 12 * q + 10; float *o = out + 9 * i;
        memcpy(o, b, 6 * sizeof *o); o[6] = b[6] - floorf(b[6] * (1 / pi) + 1) * pi + pi * (w[1] > w[0]); o[7] = score[e]; o[8] = kind[e];
    }
    return n;
}
