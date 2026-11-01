// Validación de la física de dpole_nv contra el código original de NEAT 1.2.1 (Stanley, 2001; la física
// del doble péndulo la escribió Faustino Gomez a partir de Wieland 1991; Apache 2.0, Univ. of Texas at Austin).
// Las funciones del namespace `orig` están transcritas de experiments.cpp/experiments.h (CartPole::step,
// rk4, performAction rama RK4, outsideBounds); las de `ours` de src/env_cartpole.cpp.
// Compilar y correr (no forma parte del CMake):  g++ -O2 -std=c++17 -o /tmp/vd tests/validate_dpole_vs_stanley.cpp && /tmp/vd
// Resultado esperado (2026-10-31): casos 0-3 coinciden a ~1e-16 y fallan en el mismo paso; caso 5 diverge
// exponencialmente desde 1e-16 (caos numérico), igual que el caso 6 (la original contra sí misma +1 ulp).
// Ver docs/notes/dpole-validation.md.
#include <cmath>
#include <cstdio>
#include <random>
#include <algorithm>

// ---------------- ORIGINAL (NEAT 1.2.1, experiments.h / experiments.cpp) ----------------
namespace orig {
const double MUP = 0.000002, GRAVITY = -9.8, MASSCART = 1.0, MASSPOLE_1 = 0.1, LENGTH_1 = 0.5;
const double FORCE_MAG = 10.0, TAU = 0.01, thirty_six_degrees = 0.628329;
double LENGTH_2 = 0.05, MASSPOLE_2 = 0.01;
double state[6];

void step(double action, double *st, double *derivs) {
    double force, costheta_1, costheta_2, sintheta_1, sintheta_2,
           gsintheta_1, gsintheta_2, temp_1, temp_2, ml_1, ml_2, fi_1, fi_2, mi_1, mi_2;
    force = (action - 0.5) * FORCE_MAG * 2;
    costheta_1 = cos(st[2]); sintheta_1 = sin(st[2]); gsintheta_1 = GRAVITY * sintheta_1;
    costheta_2 = cos(st[4]); sintheta_2 = sin(st[4]); gsintheta_2 = GRAVITY * sintheta_2;
    ml_1 = LENGTH_1 * MASSPOLE_1;
    ml_2 = LENGTH_2 * MASSPOLE_2;
    temp_1 = MUP * st[3] / ml_1;
    temp_2 = MUP * st[5] / ml_2;
    fi_1 = (ml_1 * st[3] * st[3] * sintheta_1) + (0.75 * MASSPOLE_1 * costheta_1 * (temp_1 + gsintheta_1));
    fi_2 = (ml_2 * st[5] * st[5] * sintheta_2) + (0.75 * MASSPOLE_2 * costheta_2 * (temp_2 + gsintheta_2));
    mi_1 = MASSPOLE_1 * (1 - (0.75 * costheta_1 * costheta_1));
    mi_2 = MASSPOLE_2 * (1 - (0.75 * costheta_2 * costheta_2));
    derivs[1] = (force + fi_1 + fi_2) / (mi_1 + mi_2 + MASSCART);
    derivs[3] = -0.75 * (derivs[1] * costheta_1 + gsintheta_1 + temp_1) / LENGTH_1;
    derivs[5] = -0.75 * (derivs[1] * costheta_2 + gsintheta_2 + temp_2) / LENGTH_2;
}

void rk4(double f, double y[], double dydx[], double yout[]) {
    int i; double hh, h6, dym[6], dyt[6], yt[6];
    hh = TAU * 0.5; h6 = TAU / 6.0;
    for (i = 0; i <= 5; i++) yt[i] = y[i] + hh * dydx[i];
    step(f, yt, dyt);
    dyt[0] = yt[1]; dyt[2] = yt[3]; dyt[4] = yt[5];
    for (i = 0; i <= 5; i++) yt[i] = y[i] + hh * dyt[i];
    step(f, yt, dym);
    dym[0] = yt[1]; dym[2] = yt[3]; dym[4] = yt[5];
    for (i = 0; i <= 5; i++) { yt[i] = y[i] + TAU * dym[i]; dym[i] += dyt[i]; }
    step(f, yt, dyt);
    dyt[0] = yt[1]; dyt[2] = yt[3]; dyt[4] = yt[5];
    for (i = 0; i <= 5; i++) yout[i] = y[i] + h6 * (dydx[i] + dyt[i] + 2.0 * dym[i]);
}

void performAction(double output) {   // rama RK4 (la activa en la original: const bool RK4 = true)
    double dydx[6];
    for (int i = 0; i < 2; ++i) {
        dydx[0] = state[1]; dydx[2] = state[3]; dydx[4] = state[5];
        step(output, state, dydx);
        rk4(output, state, dydx, state);
    }
}

bool outsideBounds() {
    const double failureAngle = thirty_six_degrees;
    return state[0] < -2.4 || state[0] > 2.4 || state[2] < -failureAngle || state[2] > failureAngle ||
           state[4] < -failureAngle || state[4] > failureAngle;
}
} // namespace orig

// ---------------- NUESTRA (neat-snn/src/env_cartpole.cpp) ----------------
namespace ours {
constexpr double GRAVITY = -9.8, MASSCART = 1.0, MASSPOLE1 = 0.1, LENGTH1 = 0.5, MASSPOLE2 = 0.01;
constexpr double FORCE_MAG = 10.0, MUP = 0.000002, TAU = 0.01, X_LIMIT = 2.4;
struct State { double x, xd, t1, t1d, t2, t2d; };
struct Spec { bool double_pole = true; double pole2_half = 0.05; };
struct Env {
    Spec spec;
    double theta_limit() const { return spec.double_pole ? 36.0 * M_PI / 180.0 : 12.0 * M_PI / 180.0; }
    void derivs(const State& s, double force, State& d) const {
        double m2 = spec.double_pole ? MASSPOLE2 : 0.0;
        const double LENGTH2 = spec.pole2_half;
        double c1 = std::cos(s.t1), s1 = std::sin(s.t1);
        double c2 = std::cos(s.t2), s2 = std::sin(s.t2);
        double g1 = GRAVITY * s1, g2 = GRAVITY * s2;
        double tmp1 = MUP * s.t1d / (MASSPOLE1 * LENGTH1);
        double tmp2 = m2 > 0 ? MUP * s.t2d / (m2 * LENGTH2) : 0.0;
        double f1 = MASSPOLE1 * LENGTH1 * s.t1d * s.t1d * s1 + 0.75 * MASSPOLE1 * c1 * (tmp1 + g1);
        double f2 = m2 * LENGTH2 * s.t2d * s.t2d * s2 + 0.75 * m2 * c2 * (tmp2 + g2);
        double mm1 = MASSPOLE1 * (1.0 - 0.75 * c1 * c1);
        double mm2 = m2 * (1.0 - 0.75 * c2 * c2);
        double xacc = (force + f1 + f2) / (MASSCART + mm1 + mm2);
        d.x = s.xd; d.xd = xacc;
        d.t1 = s.t1d; d.t1d = -0.75 * (xacc * c1 + g1 + tmp1) / LENGTH1;
        d.t2 = s.t2d; d.t2d = m2 > 0 ? -0.75 * (xacc * c2 + g2 + tmp2) / LENGTH2 : 0.0;
    }
    void rk4(State& s, double force) const {
        auto add = [](const State& a, const State& b, double h) {
            return State{a.x + h * b.x, a.xd + h * b.xd, a.t1 + h * b.t1,
                         a.t1d + h * b.t1d, a.t2 + h * b.t2, a.t2d + h * b.t2d};
        };
        State k1, k2, k3, k4;
        derivs(s, force, k1);
        derivs(add(s, k1, TAU / 2), force, k2);
        derivs(add(s, k2, TAU / 2), force, k3);
        derivs(add(s, k3, TAU), force, k4);
        s.x   += TAU / 6 * (k1.x + 2 * k2.x + 2 * k3.x + k4.x);
        s.xd  += TAU / 6 * (k1.xd + 2 * k2.xd + 2 * k3.xd + k4.xd);
        s.t1  += TAU / 6 * (k1.t1 + 2 * k2.t1 + 2 * k3.t1 + k4.t1);
        s.t1d += TAU / 6 * (k1.t1d + 2 * k2.t1d + 2 * k3.t1d + k4.t1d);
        s.t2  += TAU / 6 * (k1.t2 + 2 * k2.t2 + 2 * k3.t2 + k4.t2);
        s.t2d += TAU / 6 * (k1.t2d + 2 * k2.t2d + 2 * k3.t2d + k4.t2d);
    }
    bool failed(const State& s) const {
        double tl = theta_limit();
        return std::fabs(s.x) > X_LIMIT || std::fabs(s.t1) > tl || std::fabs(s.t2) > tl;
    }
};
} // namespace ours

int main() {
    std::mt19937_64 rng(7);
    std::uniform_real_distribution<double> uf(0.0, 1.0);
    ours::Env e;
    const char* nombre[] = {"inicio canonico (t1=0.07), accion aleatoria suave",
                            "inicio desplazado (x=0.1, t2=-0.02), accion aleatoria suave",
                            "inicio canonico, fuerza cero (caida libre)",
                            "inicio canonico, controlador PD de juguete (episodio largo)"};
    for (int caso = 0; caso < 4; caso++) {
        for (int i = 0; i < 6; i++) orig::state[i] = 0.0;
        orig::state[2] = 0.07;
        ours::State s{0, 0, 0.07, 0, 0, 0};
        if (caso == 1) { orig::state[0] = s.x = 0.1; orig::state[4] = s.t2 = -0.02; }
        double maxdiff = 0, a = 0.5; int steps = 0; bool desacuerdo = false;
        for (; steps < 100000; steps++) {
            if (caso == 0 || caso == 1) { if (steps % 5 == 0) a = uf(rng); }
            else if (caso == 2) a = 0.5;
            else { double u = 0.5 + 2.0 * orig::state[2] + 0.5 * orig::state[3] + 0.3 * orig::state[4] + 0.05 * orig::state[0]
                              + 0.1 * orig::state[1]; a = std::max(0.0, std::min(1.0, u)); }
            // original: salida sigmoide a en [0,1], fuerza = (a - 0.5) * 10 * 2.
            // nuestra: fuerza = (r0 - r1) * 10; con r0 = a, r1 = 1 - a es la misma fuerza en [-10, 10].
            double force_ours = (a - (1.0 - a)) * ours::FORCE_MAG;
            orig::performAction(a);
            e.rk4(s, force_ours); e.rk4(s, force_ours);
            double os[6] = {s.x, s.xd, s.t1, s.t1d, s.t2, s.t2d};
            for (int i = 0; i < 6; i++) maxdiff = std::max(maxdiff, std::fabs(os[i] - orig::state[i]));
            bool f_orig = orig::outsideBounds(), f_ours = e.failed(s);
            if (f_orig != f_ours) {
                std::printf("caso %d: DESACUERDO en el fallo, paso %d (orig %d, ours %d) x=%.5f t1=%.5f t2=%.5f\n",
                            caso, steps + 1, f_orig, f_ours, orig::state[0], orig::state[2], orig::state[4]);
                desacuerdo = true; break;
            }
            if (f_orig) break;
        }
        if (!desacuerdo)
            std::printf("caso %d [%s]: %d pasos hasta fallo en AMBAS; max |diff estado| = %.3e; final orig x=%.6f t1=%.6f t2=%.6f\n",
                        caso, nombre[caso], steps + 1, maxdiff, orig::state[0], orig::state[2], orig::state[4]);
    }
    // Caso 5: controlador lineal hallado por busqueda aleatoria sobre la fisica ORIGINAL (episodio largo),
    // luego se reproduce en ambas fisicas y se compara paso a paso.
    double bestk[6] = {0}; int bestlen = 0;
    std::normal_distribution<double> nd(0.0, 1.0);
    for (int trial = 0; trial < 20000 && bestlen < 100000; trial++) {
        double k[6]; for (double& v : k) v = nd(rng) * 2.0;
        for (int i = 0; i < 6; i++) orig::state[i] = 0.0;
        orig::state[2] = 0.07;
        int len = 0;
        for (; len < 100000; len++) {
            double u = 0.5; for (int i = 0; i < 6; i++) u += k[i] * orig::state[i];
            orig::performAction(std::max(0.0, std::min(1.0, u)));
            if (orig::outsideBounds()) break;
        }
        if (len > bestlen) { bestlen = len; for (int i = 0; i < 6; i++) bestk[i] = k[i]; }
    }
    std::printf("controlador lineal encontrado: sobrevive %d pasos en la original (k = %.2f %.2f %.2f %.2f %.2f %.2f)\n",
                bestlen, bestk[0], bestk[1], bestk[2], bestk[3], bestk[4], bestk[5]);
    {
        for (int i = 0; i < 6; i++) orig::state[i] = 0.0;
        orig::state[2] = 0.07;
        ours::State s{0, 0, 0.07, 0, 0, 0};
        double maxdiff = 0; int steps = 0;
        for (; steps < 100000; steps++) {
            double u = 0.5; for (int i = 0; i < 6; i++) u += bestk[i] * orig::state[i];
            double a = std::max(0.0, std::min(1.0, u));
            orig::performAction(a);
            double f = (a - (1.0 - a)) * ours::FORCE_MAG;
            e.rk4(s, f); e.rk4(s, f);
            double os[6] = {s.x, s.xd, s.t1, s.t1d, s.t2, s.t2d};
            double d = 0; for (int i = 0; i < 6; i++) d = std::max(d, std::fabs(os[i] - orig::state[i]));
            maxdiff = std::max(maxdiff, d);
            if (steps < 3 || (steps + 1) % 20 == 0) std::printf("   paso %4d: |diff| = %.3e  (orig t1=%+.4f t2=%+.4f x=%+.4f)\n", steps + 1, d, orig::state[2], orig::state[4], orig::state[0]);
            bool f_orig = orig::outsideBounds(), f_ours = e.failed(s);
            if (f_orig != f_ours) { std::printf("caso 5: DESACUERDO en el fallo, paso %d\n", steps + 1); break; }
            if (f_orig) break;
        }
        std::printf("caso 5 [controlador lineal, episodio largo]: %d pasos en AMBAS; max |diff estado| = %.3e\n", steps + 1, maxdiff);
    }
    // Caso 6: control de sensibilidad. La ORIGINAL contra si misma, con theta1 inicial perturbado en 1 ulp
    // (el menor cambio representable). Si diverge al mismo ritmo que el caso 5, la divergencia es caos numerico.
    {
        double sa[6] = {0, 0, 0.07, 0, 0, 0}, sb[6] = {0, 0, std::nextafter(0.07, 1.0), 0, 0, 0};
        std::printf("caso 6 [original vs original, theta1 + 1 ulp = %.3e]\n", sb[2] - sa[2]);
        int steps = 0;
        for (; steps < 100000; steps++) {
            double u = 0.5; for (int i = 0; i < 6; i++) u += bestk[i] * sa[i];
            double a = std::max(0.0, std::min(1.0, u));
            for (int i = 0; i < 6; i++) orig::state[i] = sa[i];
            orig::performAction(a); bool fa = orig::outsideBounds();
            for (int i = 0; i < 6; i++) sa[i] = orig::state[i];
            for (int i = 0; i < 6; i++) orig::state[i] = sb[i];
            orig::performAction(a); bool fb = orig::outsideBounds();
            for (int i = 0; i < 6; i++) sb[i] = orig::state[i];
            double d = 0; for (int i = 0; i < 6; i++) d = std::max(d, std::fabs(sa[i] - sb[i]));
            if ((steps + 1) % 20 == 0) std::printf("   paso %4d: |diff| = %.3e\n", steps + 1, d);
            if (fa != fb) { std::printf("   la original DISCREPA consigo misma en el fallo, paso %d\n", steps + 1); break; }
            if (fa) break;
        }
    }
    return 0;
}
