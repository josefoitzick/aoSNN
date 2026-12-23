// Icono de evoviz: el Ant de MuJoCo en metal líquido. Se compila y se dibuja todo con: bash hacer.sh
//
// evoviz icon: MuJoCo Ant in liquid chrome.
//
// A signed-distance-field ray marcher written from scratch: no meshes, no textures, no downloaded images.
//   * Shape   : one sphere (torso) + canal surfaces (cubic B-spline centre line with a B-spline radius) for legs,
//               threads and droplets, melted together with a C2 smooth minimum. Distances and gradients are analytic,
//               so the mirror reflections are perfectly smooth (no facets).
//   * Light   : one continuous studio (a colour ramp along a tilted, gently warped axis) plus soft strips behind the
//               figure that draw its outline. Everything is computed for NL wavelengths and every light is slightly
//               displaced per wavelength (dispersion), which turns the borders of the reflections into real spectral
//               fringes instead of a painted rainbow.
//   * Metal   : mirror reflection, Schlick Fresnel, thin film interference. Reflections of the figure in itself are
//               available ("metal ... maxBounce limbBounce") but switched off in scene.txt: the bands flow cleaner.
// Output: float32, 7 channels (display-linear premultiplied RGB, coverage, HDR premultiplied RGB for the bloom).
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

// ------------------------------------------------------------------------------------------------ vectors
struct V {
    float x, y, z;
};
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline float len(V a) { return std::sqrt(dot(a, a)); }
static inline V norm(V a) { return a * (1.0f / std::max(1e-12f, len(a))); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float smooth(float a, float b, float x) {
    float t = clampf((x - a) / (b - a), 0.f, 1.f);
    return t * t * (3.f - 2.f * t);
}

// ------------------------------------------------------------------------------------------------ scene
static const int NS = 32;  // coarse samples per tube (two AVX lanes of 16)
struct Seg {               // cubic polynomial of one B-spline span: position and radius
    V a, b, c, d;
    float ra, rb, rc, rd;
};
struct Tube {
    std::vector<Seg> seg;
    alignas(32) float sx[NS], sy[NS], sz[NS], sr[NS];
    V bc;      // bounding sphere
    float br, gap;  // gap: how much the coarse samples can overestimate the distance
    float k;   // smooth-union radius against what is already there
    float rip; // multiplier of the ripple on this tube
    int cut = -1;     // sample index of the knee (-1: none)
    float kk = 0;     // smooth-union radius of the two halves at the knee
    int grp = 0;      // leg this tube belongs to (0: loose pieces)
};
struct Light {
    V p, n, u, v;                 // centre, normal (towards the scene), axes
    float hw, hh, soft, rc, I;    // half width/height, edge softness, corner radius, intensity
    float col[3][3];              // colour stops along u
    float disp;                   // spectral displacement along v (world units, for the whole visible range)
    float g0, g1;                 // brightness gradient along v
    float wa, wf, wp;             // waviness of the strip
    float rin = 0, rout = 0;      // optional: seen only from points this close to the torso centre
};
static const int NLUT = 2048;
struct Ramp {                     // colour stops along the sky axis
    std::vector<float> su, sc[3][3];
    std::vector<float> lut;       // 3 palettes x 3 channels x NLUT
    void build();
    void at(float x, int L, float m, float c[3]) const;
};
struct Sky {                      // one continuous studio: colour ramp along a warped axis, three palettes blended sideways
    bool on = false;
    V A{0, 1, 0}, B{1, 0, 0};
    float off = 0, disp = 0.05f, I = 1;
    float w1 = 0, f1 = 2, p1 = 0, w2 = 0, f2 = 4, p2 = 0;
    float sw = 0.9f;              // sideways extent of the blend
    Ramp body, limb;              // the limbs may see a calmer version of the bright side
    float rin = 0, rout = 0;      // distance from the point C over which one turns into the other
    V C{0, 0, 0};
};
struct Ink {                      // organic black shapes in the studio: a slow wave field cut at a level
    float th, soft, op, f, p, disp;
    float rin, rout;              // fades out between these distances from the torso centre (0 0: everywhere)
    int side;                     // 1: only over the bright side of the sky, -1: only over the coloured side, 0: both
    float lw;                     // half width of a contour line; 0: filled shape
};
static std::vector<Ink> inks;
static Sky sky;
static float dw = 0, dwf = 2, dwp = 0;  // warp of the direction used for every light
static V torsoC{0, 0, 0};
static float torsoR = 0.3f;
static std::vector<Tube> tubes;
static std::vector<Light> lights;
static float camDist = 5.f, camHalf = 1.f, camX = 0.f, camY = 0.f;
static float ripA = 0.f, ripF = 6.f, ripTorso = 1.f, ripPh = 0.f;
static float F0 = 0.86f, filmD = 1100.f, filmS = 0.2f, filmP = 0.f;
static float expo = 1.f, contrast = 1.15f, satur = 1.1f, blackPt = 0.f;
static float amb0[3] = {0, 0, 0}, amb1[3] = {0, 0, 0};
static int maxBounce = 3, limbBounce = 1;  // reflections of the figure in itself; limbBounce 0: only the torso shows them
static float sceneR = 1.8f;
struct LimbSky {                  // how the studio turns along a limb, so that its bands flow from the hip to the claw
    float rot[3] = {0, 0, 0};     // radians: thigh, shin, claw
    float side = 0, off = 0;      // sideways shift (choice of palette) and shift along the axis
    int tube = -1;                // its main tube
};
static LimbSky lsky[8];
static float lr0 = 0.43f, lr1 = 0.65f;     // distance from the torso centre over which the torso sky turns into the limb sky
static float backBall = 0, backLimb = 0;   // 1: what lies behind the figure repeats the colour of its outline (the dark top of the ball reaches its edge)

static V bspl(const V& a, const V& b, const V& c, const V& d, int k) {
    // coefficients of the uniform cubic B-spline, power k
    switch (k) {
        case 0: return (a + b * 4.f + c) * (1.f / 6.f);
        case 1: return (c - a) * 0.5f;
        case 2: return (a - b * 2.f + c) * 0.5f;
        default: return (d - a + (b - c) * 3.f) * (1.f / 6.f);
    }
}
static float bsplf(float a, float b, float c, float d, int k) {
    switch (k) {
        case 0: return (a + 4.f * b + c) / 6.f;
        case 1: return (c - a) * 0.5f;
        case 2: return (a - 2.f * b + c) * 0.5f;
        default: return (d - a + 3.f * (b - c)) / 6.f;
    }
}
static Tube makeTube(std::vector<V> P, std::vector<float> R, float k, float rip) {
    // clamp the ends by repeating the first and last control points
    P.insert(P.begin(), 2, P.front());
    R.insert(R.begin(), 2, R.front());
    P.insert(P.end(), 2, P.back());
    R.insert(R.end(), 2, R.back());
    Tube t;
    t.k = k;
    t.rip = rip;
    for (size_t i = 0; i + 3 < P.size(); i++) {
        Seg s;
        s.a = bspl(P[i], P[i + 1], P[i + 2], P[i + 3], 0);
        s.b = bspl(P[i], P[i + 1], P[i + 2], P[i + 3], 1);
        s.c = bspl(P[i], P[i + 1], P[i + 2], P[i + 3], 2);
        s.d = bspl(P[i], P[i + 1], P[i + 2], P[i + 3], 3);
        s.ra = bsplf(R[i], R[i + 1], R[i + 2], R[i + 3], 0);
        s.rb = bsplf(R[i], R[i + 1], R[i + 2], R[i + 3], 1);
        s.rc = bsplf(R[i], R[i + 1], R[i + 2], R[i + 3], 2);
        s.rd = bsplf(R[i], R[i + 1], R[i + 2], R[i + 3], 3);
        t.seg.push_back(s);
    }
    V lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
    int n = (int)t.seg.size();
    for (int i = 0; i < NS; i++) {
        float u = (float)i / (NS - 1) * n;
        int j = std::min((int)u, n - 1);
        float w = u - j;
        const Seg& s = t.seg[j];
        V q = s.a + (s.b + (s.c + s.d * w) * w) * w;
        float r = s.ra + (s.rb + (s.rc + s.rd * w) * w) * w;
        t.sx[i] = q.x; t.sy[i] = q.y; t.sz[i] = q.z; t.sr[i] = r;
        lo = {std::min(lo.x, q.x), std::min(lo.y, q.y), std::min(lo.z, q.z)};
        hi = {std::max(hi.x, q.x), std::max(hi.y, q.y), std::max(hi.z, q.z)};
    }
    t.bc = (lo + hi) * 0.5f;
    t.br = 0;
    for (int i = 0; i < NS; i++) t.br = std::max(t.br, len(V{t.sx[i], t.sy[i], t.sz[i]} - t.bc) + t.sr[i]);
    t.br += 0.02f;
    t.gap = 0;
    for (int i = 0; i + 1 < NS; i++)
        t.gap = std::max(t.gap, 0.5f * (len(V{t.sx[i + 1] - t.sx[i], t.sy[i + 1] - t.sy[i], t.sz[i + 1] - t.sz[i]}) + std::fabs(t.sr[i + 1] - t.sr[i])));
    t.gap *= 1.15f;
    return t;
}

// distance to a canal surface: min over u of |p - B(u)| - r(u); 1-Lipschitz, gradient = unit vector from the centre line
static inline float tubePart(const Tube& T, const float* v, int i0, int i1, V p, V& g, float& rad) {
    int b = i0;
    float bv = v[i0];
    for (int i = i0 + 1; i <= i1; i++)
        if (v[i] < bv) { bv = v[i]; b = i; }
    if (bv > 0.24f) {  // far away: a safe lower bound is enough
        V c{T.sx[b], T.sy[b], T.sz[b]};
        g = norm(p - c);
        rad = T.sr[b];
        return bv - T.gap;
    }
    int n = (int)T.seg.size();
    float st = (float)n / (NS - 1);
    float U = b * st, lo = std::max(i0 * st, U - st), hi = std::min(i1 * st, U + st);
    V q{}, w{};
    float r = 0, L = 1;
    for (int it = 0;; it++) {  // Newton on d/du (|p - B(u)| - r(u)) = 0, kept inside a shrinking bracket
        int j = std::min((int)U, n - 1);
        float t = U - j;
        const Seg& s = T.seg[j];
        q = s.a + (s.b + (s.c + s.d * t) * t) * t;
        r = s.ra + (s.rb + (s.rc + s.rd * t) * t) * t;
        w = p - q;
        L = std::max(1e-6f, len(w));
        if (it == 10) break;
        V d1 = s.b + (s.c * 2.f + s.d * (3.f * t)) * t;
        V d2 = s.c * 2.f + s.d * (6.f * t);
        float r1 = s.rb + (2.f * s.rc + 3.f * s.rd * t) * t;
        float r2 = 2.f * s.rc + 6.f * s.rd * t;
        float wd = dot(w, d1) / L;
        float h = -wd - r1;
        float h1 = (dot(d1, d1) - dot(w, d2) - wd * wd) / L - r2;
        if (h > 0) hi = U; else lo = U;
        float un = h1 > 1e-6f ? U - h / h1 : -1.f;
        if (!(un > lo && un < hi)) un = 0.5f * (lo + hi);
        if (std::fabs(un - U) < 2e-5f) break;
        U = un;
    }
    g = w * (1.f / L);
    rad = r;
    return L - r;
}
static inline float smin3(float a, V& ga, float& ra, float b, V gb, float rb, float k) {  // C2 smooth minimum with gradient
    k = std::max(k, 1e-5f);
    float h = std::max(k - std::fabs(a - b), 0.f) / k, w = 0.5f * h * h, m = h * h * h * k * (1.f / 6.f);
    if (b < a) { ga = gb * (1.f - w) + ga * w; ra = rb * (1.f - w) + ra * w; return b - m; }
    ga = ga * (1.f - w) + gb * w; ra = ra * (1.f - w) + rb * w;
    return a - m;
}
static inline float tubeDist(const Tube& T, V p, V& g, float& rad) {
    alignas(32) float v[NS];
    for (int i = 0; i < NS; i++) {
        float dx = p.x - T.sx[i], dy = p.y - T.sy[i], dz = p.z - T.sz[i];
        v[i] = std::sqrt(dx * dx + dy * dy + dz * dz) - T.sr[i];
    }
    if (T.cut < 0) return tubePart(T, v, 0, NS - 1, p, g, rad);
    float a = tubePart(T, v, 0, T.cut, p, g, rad), rb;
    V gb;
    float b = tubePart(T, v, T.cut, NS - 1, p, gb, rb);
    return smin3(a, g, rad, b, gb, rb, T.kk);
}

static inline float ripple(V p, V& g) {
    // three slow crossed waves: the wobble of a liquid surface
    float f = ripF;
    V a1 = {0.82f * f, 0.45f * f, 0.35f * f}, a2 = {-0.38f * f, 0.95f * f, 0.52f * f}, a3 = {0.55f * f, -0.62f * f, 1.05f * f};
    float s1 = std::sin(dot(a1, p) + 0.7f + ripPh), c1 = std::cos(dot(a1, p) + 0.7f + ripPh);
    float s2 = std::sin(dot(a2, p) + 2.1f + ripPh * 1.7f), c2 = std::cos(dot(a2, p) + 2.1f + ripPh * 1.7f);
    float s3 = std::sin(dot(a3, p) + 4.4f - ripPh * 0.6f), c3 = std::cos(dot(a3, p) + 4.4f - ripPh * 0.6f);
    g = (a1 * c1 + a2 * c2 + a3 * c3) * 0.3333f;
    return (s1 + s2 + s3) * 0.3333f;
}

// full scene: distance and (unnormalised) gradient
static inline float sdf(V p, V& g, uint32_t mask, int& who) {
    V w = p - torsoC;
    float L = std::max(1e-6f, len(w));
    float d = L - torsoR;
    g = w * (1.f / L);
    float rad = torsoR * ripTorso, best = d;
    who = -1;
    for (const Tube& T : tubes) {
        if (!(mask >> T.grp & 1u)) continue;
        float lb = len(p - T.bc) - T.br;
        if (lb > d + T.k && lb > 0) {
            continue;
        }
        V gt;
        float rt;
        float e = tubeDist(T, p, gt, rt);
        rt *= T.rip;
        if (e < best) { best = e; who = T.grp; }
        if (T.k <= 0.f) {
            if (e < d) { d = e; g = gt; rad = rt; }
            continue;
        }
        d = smin3(d, g, rad, e, gt, rt, T.k);
    }
    if (ripA > 0.f && d < 0.25f) {
        V gr;
        float A = ripA * rad;
        d += A * ripple(p, gr);
        g = g + gr * A;
    }
    return d;
}

static bool march(V o, V d, float t0, float t1, float& tHit, V& n, int& who, uint32_t mask = ~0u) {
    float t = t0;
    V g;
    for (int i = 0; i < 140; i++) {
        V p = o + d * t;
        float s = sdf(p, g, mask, who);
        if (s < 0.00025f) {
            tHit = t;
            n = norm(g);
            return true;
        }
        t += std::max(s * 0.93f, 0.0002f);
        if (t > t1) return false;
    }
    if (sdf(o + d * t, g, mask, who) < 0.002f) {
        tHit = t;
        n = norm(g);
        return true;
    }
    return false;
}

// ------------------------------------------------------------------------------------------------ spectrum
static const int NL = 12;
struct Spectrum {
    float lam[NL], s[NL];     // wavelength, normalised position in [-1, 1]
    float cr[NL], cg[NL], cb[NL];  // sensor
    float br[NL], bg[NL], bb[NL];  // light colour basis (partition of unity)
};
static inline float gaussf(float x, float m, float s) { float t = (x - m) / s; return std::exp(-0.5f * t * t); }
static void makeSpectrum(Spectrum& S, float jitter) {
    float a = 0, b = 0, c = 0;
    for (int i = 0; i < NL; i++) {
        float l = 405.f + (i + jitter) * (285.f / NL);
        S.lam[i] = l;
        S.s[i] = (l - 547.f) / 142.f;
        S.cr[i] = gaussf(l, 612, 38) + 0.30f * gaussf(l, 422, 20);
        S.cg[i] = gaussf(l, 543, 34);
        S.cb[i] = gaussf(l, 456, 28);
        a += S.cr[i]; b += S.cg[i]; c += S.cb[i];
        float bl = 1.f - smooth(478, 516, l), rd = smooth(566, 602, l);
        S.bb[i] = bl; S.br[i] = rd; S.bg[i] = 1.f - bl - rd;
    }
    for (int i = 0; i < NL; i++) { S.cr[i] /= a; S.cg[i] /= b; S.cb[i] /= c; }
}
static const int NJ = 16;
static Spectrum specs[NJ];

void Ramp::build() {
    int n = (int)su.size();
    if (!n) return;
    lut.resize(3 * 3 * NLUT);
    for (int p = 0; p < 3; p++)
        for (int c = 0; c < 3; c++)
            for (int i = 0; i < NLUT; i++) {
                float u = -1.2f + 2.4f * i / (NLUT - 1);
                int k = 0;
                while (k < n && su[k] < u) k++;
                float v;
                if (k == 0) v = sc[p][c][0];
                else if (k == n) v = sc[p][c][n - 1];
                else {
                    float t = (u - su[k - 1]) / std::max(1e-6f, su[k] - su[k - 1]);
                    t = t * t * (3 - 2 * t);
                    v = sc[p][c][k - 1] + (sc[p][c][k] - sc[p][c][k - 1]) * t;
                }
                lut[(p * 3 + c) * NLUT + i] = v;
            }
}
// colour at table position x, blending palette L with the next one
inline void Ramp::at(float x, int L, float m, float c[3]) const {
    int j = (int)x;
    float t = x - j;
    for (int q = 0; q < 3; q++) {
        const float *a = &lut[(L * 3 + q) * NLUT + j], *b = a + 3 * NLUT;
        c[q] = (a[0] + (a[1] - a[0]) * t) * (1 - m) + (b[0] + (b[1] - b[0]) * t) * m;
    }
}
static inline float limbParam(const Tube& T, V p) {  // position along the limb (0 hip ... 1 tip), smooth in space
    float v[NS], m = 1e9f;
    for (int i = 0; i < NS; i++) {
        v[i] = len(p - V{T.sx[i], T.sy[i], T.sz[i]}) - T.sr[i];
        m = std::min(m, v[i]);
    }
    float a = 0, b = 0;
    for (int i = 0; i < NS; i++) {
        float w = std::exp(-(v[i] - m) * (1.f / 0.03f));
        a += w * i;
        b += w;
    }
    return a / (b * (NS - 1));
}
static void envLight(V o, V d, const Spectrum& S, float* E, V hit, int who) {
    const V d0 = d;
    float far = 0, dSide = 0, dOff = 0, back = backBall;
    if (who > 0 && who < 8 && lsky[who].tube >= 0) {
        const LimbSky& L = lsky[who];
        far = smooth(lr0, lr1, len(hit - torsoC));
        if (far > 0.f) {
            const Tube& T = tubes[L.tube];
            float s = limbParam(T, hit), k = (float)T.cut / (NS - 1);
            float r = L.rot[0] + (L.rot[1] - L.rot[0]) * smooth(k - 0.13f, k + 0.13f, s);
            r = (r + (L.rot[2] - r) * smooth(0.80f, 1.f, s)) * far;
            float c = std::cos(r), q = std::sin(r);
            d = V{c * d.x + q * d.y, c * d.y - q * d.x, d.z};
            dSide = L.side * far;
            dOff = L.off * far;
            back += (backLimb - backBall) * far;
        }
    }
    if (dw != 0.f) {
        V k = d * dwf;
        d = norm(d + V{std::sin(1.3f * k.y + 0.7f * k.z + dwp), std::sin(1.1f * k.z - 0.8f * k.x + 1.9f + dwp), std::sin(1.2f * k.x + 0.6f * k.y + 4.1f - dwp)} * dw);
    }
    float up = 0.5f + 0.5f * d.y;
    float A[3];
    for (int c = 0; c < 3; c++) A[c] = amb0[c] + (amb1[c] - amb0[c]) * up;
    for (int i = 0; i < NL; i++) E[i] = A[0] * S.br[i] + A[1] * S.bg[i] + A[2] * S.bb[i];
    float u = 0;
    if (sky.on) {
        V e = d;
        if (back > 0.f && e.z < 0.f) {
            e.z *= 1.f - back * smooth(0.f, 0.5f, -e.z);
            e = norm(e);
        }
        float side = dot(e, sky.B) + dSide;
        u = dot(e, sky.A) + sky.off + dOff + sky.w1 * std::sin(sky.f1 * side + sky.p1) + sky.w2 * std::sin(sky.f2 * side + 1.7f * d.z + sky.p2);
        float m = clampf(side / sky.sw, -1.f, 1.f);
        int L = m > 0 ? 1 : 0;
        m = m > 0 ? m : m + 1.f;
        m = m * m * (3.f - 2.f * m);
        if (sky.limb.lut.empty()) far = 0.f;
        for (int i = 0; i < NL; i++) {
            float x = clampf((u + sky.disp * S.s[i] + 1.2f) * (1.f / 2.4f), 0.f, 1.f) * (NLUT - 1.001f), c[3], c2[3];
            if (far < 1.f) sky.body.at(x, L, m, c);
            else c[0] = c[1] = c[2] = 0;
            if (far > 0.f) {
                sky.limb.at(x, L, m, c2);
                for (int q = 0; q < 3; q++) c[q] += (c2[q] - c[q]) * far;
            }
            E[i] += sky.I * (c[0] * S.br[i] + c[1] * S.bg[i] + c[2] * S.bb[i]);
        }
    }
    for (const Ink& k : inks) {
        float op = k.op;
        if (k.rout > 0) op *= 1.f - smooth(k.rin, k.rout, len(o - torsoC));
        if (k.side > 0) op *= smooth(-0.12f, -0.02f, u);
        if (k.side < 0) op *= 1.f - smooth(-0.30f, -0.12f, u);
        if (op <= 0.f) continue;
        float N = std::sin(k.f * (0.62f * d.x + 0.55f * d.y - 0.56f * d.z) + k.p) + 0.7f * std::sin(1.45f * k.f * (-0.70f * d.x + 0.42f * d.y + 0.58f * d.z) + 1.9f * k.p + 1.1f) +
                  0.45f * std::sin(2.1f * k.f * (0.25f * d.x - 0.81f * d.y + 0.53f * d.z) - k.p + 0.6f);
        for (int i = 0; i < NL; i++) {
            float v = N + k.disp * S.s[i] - k.th;
            if (k.lw > 0) v = k.lw - std::fabs(v);  // a thin contour line instead of a filled shape
            E[i] *= 1.f - op * smooth(-k.soft, k.soft, v);
        }
    }
    d = d0;
    for (const Light& Lg : lights) {
        float dn = dot(d, Lg.n);
        if (dn > -1e-4f) continue;
        float I = Lg.I;
        if (Lg.rout > 0) {
            I *= 1.f - smooth(Lg.rin, Lg.rout, len(o - torsoC));
            if (I == 0.f) continue;
        }
        float t = dot(Lg.p - o, Lg.n) / dn;
        if (t <= 0) continue;
        V q = o + d * t - Lg.p;
        float a = dot(q, Lg.u), b = dot(q, Lg.v);
        if (Lg.wa != 0.f) b += Lg.wa * std::sin(Lg.wf * a + Lg.wp);
        float ax = std::fabs(a) - Lg.hw + Lg.rc;
        if (ax > Lg.rc + Lg.soft) continue;
        float m = clampf(a / Lg.hw, -1.f, 1.f);
        float col[3];
        for (int c = 0; c < 3; c++)
            col[c] = m < 0 ? Lg.col[1][c] + (Lg.col[0][c] - Lg.col[1][c]) * (-m) : Lg.col[1][c] + (Lg.col[2][c] - Lg.col[1][c]) * m;
        float axp = std::max(ax, 0.f);
        for (int i = 0; i < NL; i++) {
            float bs = b + Lg.disp * S.s[i];
            float by = std::fabs(bs) - Lg.hh + Lg.rc;
            float byp = std::max(by, 0.f);
            float ds = std::sqrt(axp * axp + byp * byp) + std::min(std::max(ax, by), 0.f) - Lg.rc;
            float m2 = 1.f - smooth(-Lg.soft, Lg.soft, ds);
            float gr = Lg.g0 + (Lg.g1 - Lg.g0) * clampf(0.5f + 0.5f * bs / Lg.hh, 0.f, 1.f);
            if (I < 0) E[i] *= 1.f + I * m2 * gr;  // black flag in front of the previous lights
            else E[i] += I * m2 * gr * (col[0] * S.br[i] + col[1] * S.bg[i] + col[2] * S.bb[i]);
        }
    }
}

static void shade(V o, V d, float t, V n, int who, const Spectrum& S, float hdr[3]) {
    float T[NL];
    for (int i = 0; i < NL; i++) T[i] = 1.f;
    V p = o + d * t;
    for (int b = 0;; b++) {
        float c = clampf(-dot(d, n), 0.f, 1.f);
        float m = 1.f - c;
        float fr = m * m * m * m * m;
        float ct = std::sqrt(1.f - (1.f - c * c) / (1.45f * 1.45f));
        for (int i = 0; i < NL; i++) {
            float F = F0 + (1.f - F0) * fr;
            float film = (1.f + filmS * std::cos(6.2831853f * filmD * ct / S.lam[i] + filmP)) / (1.f + filmS);
            T[i] *= F * film;
        }
        V r = d + n * (2.f * c);
        o = p + n * 0.0015f;
        d = norm(r);
        if (b >= maxBounce) break;
        // leave the scene or hit it again
        float bq = dot(o, d), cq = dot(o, o) - sceneR * sceneR;
        float disc = bq * bq - cq;
        float tFar = disc > 0 ? -bq + std::sqrt(disc) : 0.f;
        float th;
        V nn;
        int w2;
        uint32_t mask = who < 0 ? ~0u : 0u;  // the torso mirrors every limb, a limb mirrors only the torso
        if (who >= 0 && !limbBounce) break;
        if (tFar <= 0 || !march(o, d, 0.002f, tFar, th, nn, w2, mask)) break;
        who = w2;
        p = o + d * th;
        n = nn;
    }
    float E[NL];
    envLight(o, d, S, E, p, who);
    hdr[0] = hdr[1] = hdr[2] = 0;
    for (int i = 0; i < NL; i++) {
        float e = E[i] * T[i];
        hdr[0] += e * S.cr[i];
        hdr[1] += e * S.cg[i];
        hdr[2] += e * S.cb[i];
    }
}

static inline void display(const float h[3], float o[3]) {
    float c[3];
    for (int i = 0; i < 3; i++) {
        c[i] = 1.f - std::exp(-expo * std::max(0.f, h[i] - blackPt));
        c[i] = std::pow(c[i], contrast);
    }
    float l = 0.2126f * c[0] + 0.7152f * c[1] + 0.0722f * c[2];
    for (int i = 0; i < 3; i++) o[i] = clampf(l + (c[i] - l) * satur, 0.f, 1.f);
}

// ------------------------------------------------------------------------------------------------ scene file
static void calibrateColours();
static bool loadScene(const char* fn) {
    std::ifstream f(fn);
    if (!f) { std::cerr << "cannot open " << fn << "\n"; return false; }
    std::string line;
    int grp = 0;
    while (std::getline(f, line)) {
        size_t h = line.find('#');
        if (h != std::string::npos) line.resize(h);
        std::istringstream is(line);
        std::string k;
        if (!(is >> k)) continue;
        if (k == "cam") is >> camDist >> camHalf >> camX >> camY;
        else if (k == "torso") is >> torsoC.x >> torsoC.y >> torsoC.z >> torsoR;
        else if (k == "ripple") is >> ripA >> ripF >> ripTorso >> ripPh;
        else if (k == "metal") is >> F0 >> filmD >> filmS >> filmP >> maxBounce >> limbBounce;
        else if (k == "ink") {
            Ink q{};
            is >> q.th >> q.soft >> q.op >> q.f >> q.p >> q.disp >> q.rin >> q.rout >> q.side >> q.lw;
            inks.push_back(q);
        }
        else if (k == "limbsky") {  // leg, degrees at the thigh / shin / claw, sideways shift, shift along the axis
            int i;
            is >> i;
            LimbSky& L = lsky[i & 7];
            for (float& r : L.rot) { is >> r; r *= 3.14159265f / 180.f; }
            is >> L.side >> L.off;
        }
        else if (k == "limbzone") is >> lr0 >> lr1;
        else if (k == "back") is >> backBall >> backLimb;
        else if (k == "limb") is >> grp;  // the tubes that follow belong to this limb
        else if (k == "warp") is >> dw >> dwf >> dwp;
        else if (k == "sky") {
            is >> sky.A.x >> sky.A.y >> sky.A.z >> sky.B.x >> sky.B.y >> sky.B.z >> sky.off >> sky.disp >> sky.I >> sky.w1 >> sky.f1 >> sky.p1 >> sky.w2 >> sky.f2 >> sky.p2 >> sky.sw;
        }
        else if (k == "stop" || k == "stoplimb") {
            float u, c[9];
            is >> u;
            for (float& x : c) is >> x;
            if (!is) { std::cerr << "bad stop: " << line << "\n"; return false; }
            Ramp& r = k == "stop" ? sky.body : sky.limb;
            r.su.push_back(u);
            for (int p = 0; p < 3; p++) for (int q = 0; q < 3; q++) r.sc[p][q].push_back(c[p * 3 + q]);
        }
        else if (k == "tone") is >> expo >> contrast >> satur >> blackPt;
        else if (k == "ambient") { for (float& a : amb0) is >> a; for (float& a : amb1) is >> a; }
        else if (k == "tube") {
            int n;
            float kk, rip;
            is >> n >> kk >> rip;
            float ku = -1, kj = 0;
            if (!(is >> ku >> kj)) ku = -1;
            std::vector<V> P;
            std::vector<float> R;
            while ((int)P.size() < n && std::getline(f, line)) {
                h = line.find('#');
                if (h != std::string::npos) line.resize(h);
                std::istringstream js(line);
                V q;
                float r;
                if (js >> q.x >> q.y >> q.z >> r) { P.push_back(q); R.push_back(r); }
            }
            tubes.push_back(makeTube(P, R, kk, rip));
            tubes.back().grp = grp;
            if (grp > 0 && grp < 8 && lsky[grp].tube < 0) lsky[grp].tube = (int)tubes.size() - 1;
            if (ku >= 0) {  // knee given as a control point index (two are repeated at the start)
                Tube& t = tubes.back();
                t.cut = (int)std::lround((ku + 1.f) / t.seg.size() * (NS - 1));
                t.kk = kj;
            }
        } else if (k == "light") {
            Light L;
            float roll;
            V tgt;
            is >> L.p.x >> L.p.y >> L.p.z >> tgt.x >> tgt.y >> tgt.z >> roll >> L.hw >> L.hh >> L.soft >> L.rc >> L.I;
            for (auto& c : L.col) for (float& x : c) is >> x;
            is >> L.disp >> L.g0 >> L.g1 >> L.wa >> L.wf >> L.wp;
            if (!is) { std::cerr << "bad light: " << line << "\n"; return false; }
            if (!(is >> L.rin >> L.rout)) L.rin = L.rout = 0;
            L.n = norm(tgt - L.p);
            V up = std::fabs(L.n.y) > 0.95f ? V{0, 0, -1} : V{0, 1, 0};
            V u0 = norm(cross(up, L.n)), v0 = cross(L.n, u0);
            float a = roll * 3.14159265f / 180.f;
            L.u = u0 * std::cos(a) + v0 * std::sin(a);
            L.v = v0 * std::cos(a) - u0 * std::sin(a);
            lights.push_back(L);
        } else std::cerr << "unknown keyword: " << k << "\n";
    }
    for (int j = 0; j < NJ; j++) makeSpectrum(specs[j], (j + 0.5f) / NJ);
    calibrateColours();
    sky.body.build();
    sky.limb.build();
    sky.on = !sky.body.lut.empty();
    sceneR = len(torsoC) + torsoR;
    for (auto& t : tubes)
        for (int i = 0; i < NS; i++) sceneR = std::max(sceneR, len(V{t.sx[i], t.sy[i], t.sz[i]}) + t.sr[i]);
    sceneR += 0.03f;
    return true;
}

// The sensor mixes neighbouring bands; undo it so that a colour written in the scene is the colour seen
static void calibrateColours() {
    float M[3][3] = {{0}};
    for (int j = 0; j < NJ; j++)
        for (int i = 0; i < NL; i++) {
            const Spectrum& S = specs[j];
            const float cs[3] = {S.cr[i], S.cg[i], S.cb[i]}, bs[3] = {S.br[i], S.bg[i], S.bb[i]};
            for (int a = 0; a < 3; a++) for (int b = 0; b < 3; b++) M[a][b] += cs[a] * bs[b] / NJ;
        }
    float (*m)[3] = M, I[3][3];
    float det = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
    for (int a = 0; a < 3; a++)
        for (int b = 0; b < 3; b++) {
            int a1 = (b + 1) % 3, a2 = (b + 2) % 3, b1 = (a + 1) % 3, b2 = (a + 2) % 3;
            I[a][b] = (m[a1][b1] * m[a2][b2] - m[a1][b2] * m[a2][b1]) / det;
        }
    auto fix = [&](float& r, float& g, float& b) {
        float v[3] = {r, g, b}, o[3];
        for (int a = 0; a < 3; a++) o[a] = I[a][0] * v[0] + I[a][1] * v[1] + I[a][2] * v[2];
        r = o[0]; g = o[1]; b = o[2];
    };
    for (int p = 0; p < 3; p++)
        for (Ramp* r : {&sky.body, &sky.limb})
            for (size_t i = 0; i < r->su.size(); i++) fix(r->sc[p][0][i], r->sc[p][1][i], r->sc[p][2][i]);
    for (Light& l : lights) for (auto& c : l.col) fix(c[0], c[1], c[2]);
}
static inline uint32_t hash(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
    return x;
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::cerr << "usage: metal scene.txt out.f32 size samples_per_side [y0 y1] [threads=2] [sil|-] [x0 x1]\n";
        return 1;
    }
    if (!loadScene(argv[1])) return 1;
    int W = std::atoi(argv[3]), ss = std::atoi(argv[4]);
    int y0 = argc > 6 ? std::atoi(argv[5]) : 0, y1 = argc > 6 ? std::atoi(argv[6]) : W;
    int nt = argc > 7 ? std::atoi(argv[7]) : 2;
    bool sil = argc > 8 && !std::strcmp(argv[8], "sil");
    int x0 = argc > 10 ? std::atoi(argv[9]) : 0, x1 = argc > 10 ? std::atoi(argv[10]) : W;
    std::vector<float> img((size_t)W * (y1 - y0) * 7, 0.f);
    std::atomic<int> row(y0);
    auto work = [&]() {
        for (int y; (y = row++) < y1;) {
            for (int x = x0; x < x1; x++) {
                float acc[7] = {0, 0, 0, 0, 0, 0, 0};
                for (int sy = 0; sy < ss; sy++)
                    for (int sx = 0; sx < ss; sx++) {
                        uint32_t h = hash((uint32_t)(x + 7919 * y) * 64u + (uint32_t)(sy * ss + sx));
                        float jx = (sx + (h & 0xffff) / 65536.f) / ss, jy = (sy + (h >> 16) / 65536.f) / ss;
                        float px = ((x + jx) / W * 2.f - 1.f) * camHalf + camX;
                        float py = (1.f - (y + jy) / W * 2.f) * camHalf + camY;
                        V o{camX, camY, camDist};
                        V d = norm(V{px, py, 0} - o);
                        float bq = dot(o, d), cq = dot(o, o) - sceneR * sceneR, disc = bq * bq - cq;
                        if (disc <= 0) continue;
                        float sq = std::sqrt(disc), t;
                        V n;
                        int who;
                        if (!march(o, d, std::max(0.f, -bq - sq), -bq + sq, t, n, who)) continue;
                        acc[3] += 1.f;
                        if (sil) { acc[0] += 1; acc[1] += 1; acc[2] += 1; continue; }
                        float hd[3], dd[3];
                        shade(o, d, t, n, who, specs[(sy * ss + sx + (h >> 7)) % NJ], hd);
                        display(hd, dd);
                        for (int c = 0; c < 3; c++) { acc[c] += dd[c]; acc[4 + c] += std::min(hd[c], 40.f); }
                    }
                float* q = &img[((size_t)(y - y0) * W + x) * 7];
                for (int c = 0; c < 7; c++) q[c] = acc[c] / (ss * ss);
            }
        }
    };
    std::vector<std::thread> th;
    for (int i = 0; i < nt; i++) th.emplace_back(work);
    for (auto& t : th) t.join();
    FILE* fo = std::fopen(argv[2], "wb");
    std::fwrite(img.data(), sizeof(float), img.size(), fo);
    std::fclose(fo);
    return 0;
}
