// Acrobot swing-up (Sutton & Barto 1998; mismas constantes y RK4 que la versión de Gym).
// Dos eslabones, torque continuo en la articulación del codo, a = (r0 - r1) ∈ [-1, 1].
// Fitness en [0,100]: por paso, rampa pequeña 0.2*(h+2)/3 por debajo de la línea objetivo (h <= 1) y
// 0.2 + 0.8*(h-1) por encima; h = altura de la punta en [-2,2]. Colgando = 0, molino ≈ 20, invertido
// sostenido = 100. (Una fitness de altura media premiaba el molino: ~50 para todos.)
// `acrobot_nv` observa sólo los ángulos (no markoviano).
#include "neat/environment.hpp"
#include <cmath>
#include <random>

namespace neat {

namespace {

constexpr double LINK_LENGTH_1 = 1.0, LINK_MASS_1 = 1.0, LINK_COM_POS_1 = 0.5, LINK_MOI = 1.0;
constexpr double LINK_LENGTH_2 = 1.0, LINK_MASS_2 = 1.0, LINK_COM_POS_2 = 0.5;
constexpr double MAX_VEL_1 = 4 * M_PI, MAX_VEL_2 = 9 * M_PI;
constexpr double G = 9.8, DT = 0.2;

struct State { double t1, t2, d1, d2; };

class AcrobotEnv : public Environment {
    AcrobotSpec spec;

    void derivs(const State& s, double torque, State& d) const {
        double m1 = LINK_MASS_1, m2 = LINK_MASS_2, l1 = LINK_LENGTH_1;
        double lc1 = LINK_COM_POS_1, lc2 = LINK_COM_POS_2, I1 = LINK_MOI, I2 = LINK_MOI;
        double t1 = s.t1, t2 = s.t2, d1 = s.d1, d2 = s.d2;
        double dd1 = m1 * lc1 * lc1 + m2 * (l1 * l1 + lc2 * lc2 + 2 * l1 * lc2 * std::cos(t2)) + I1 + I2;
        double dd2 = m2 * (lc2 * lc2 + l1 * lc2 * std::cos(t2)) + I2;
        double phi2 = m2 * lc2 * G * std::cos(t1 + t2 - M_PI / 2);
        double phi1 = -m2 * l1 * lc2 * d2 * d2 * std::sin(t2) - 2 * m2 * l1 * lc2 * d2 * d1 * std::sin(t2)
                      + (m1 * lc1 + m2 * l1) * G * std::cos(t1 - M_PI / 2) + phi2;
        double ddt2 = (torque + dd2 / dd1 * phi1 - m2 * l1 * lc2 * d1 * d1 * std::sin(t2) - phi2)
                      / (m2 * lc2 * lc2 + I2 - dd2 * dd2 / dd1);
        double ddt1 = -(dd2 * ddt2 + phi1) / dd1;
        d = State{d1, d2, ddt1, ddt2};
    }

    void rk4(State& s, double torque) const {
        auto add = [](const State& a, const State& b, double h) {
            return State{a.t1 + h * b.t1, a.t2 + h * b.t2, a.d1 + h * b.d1, a.d2 + h * b.d2};
        };
        State k1, k2, k3, k4;
        derivs(s, torque, k1);
        derivs(add(s, k1, DT / 2), torque, k2);
        derivs(add(s, k2, DT / 2), torque, k3);
        derivs(add(s, k3, DT), torque, k4);
        s.t1 += DT / 6 * (k1.t1 + 2 * k2.t1 + 2 * k3.t1 + k4.t1);
        s.t2 += DT / 6 * (k1.t2 + 2 * k2.t2 + 2 * k3.t2 + k4.t2);
        s.d1 += DT / 6 * (k1.d1 + 2 * k2.d1 + 2 * k3.d1 + k4.d1);
        s.d2 += DT / 6 * (k1.d2 + 2 * k2.d2 + 2 * k3.d2 + k4.d2);
        auto wrap = [](double a) { a = std::fmod(a + M_PI, 2 * M_PI); if (a < 0) a += 2 * M_PI; return a - M_PI; };
        s.t1 = wrap(s.t1); s.t2 = wrap(s.t2);
        s.d1 = std::max(-MAX_VEL_1, std::min(MAX_VEL_1, s.d1));
        s.d2 = std::max(-MAX_VEL_2, std::min(MAX_VEL_2, s.d2));
    }

    // altura de la punta respecto al pivote, en [-2, 2]
    static double tipHeight(const State& s) { return -std::cos(s.t1) - std::cos(s.t1 + s.t2); }

    std::vector<double> observe(const State& s) const {
        std::vector<double> o{ std::cos(s.t1), std::sin(s.t1), std::cos(s.t2), std::sin(s.t2) };
        if (spec.velocities) { o.push_back(s.d1 / MAX_VEL_1); o.push_back(s.d2 / MAX_VEL_2); }
        return o;
    }

public:
    explicit AcrobotEnv(const AcrobotSpec& sp) : spec(sp) {}
    std::string name() const override { return std::string(spec.balance ? "acrobot_bal" : "acrobot") + (spec.velocities ? "" : "_nv"); }
    int obsDim() const override { return spec.velocities ? 6 : 4; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return spec.balance ? spec.max_steps : 100.0; }
    double solvedThreshold() const override { return spec.balance ? spec.max_steps : 80.0; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-0.1, 0.1);
        State s{u(rng), u(rng), u(rng), u(rng)};
        if (spec.balance) s.t1 += M_PI;   // invertido, con perturbación
        SnnController ctrl(net, cfg);
        ctrl.reset();
        double sum = 0.0;
        int steps = 0;
        for (; steps < spec.max_steps; steps++) {
            auto rates = ctrl.act(observe(s));
            double torque = rates[0] - rates[1];
            rk4(s, torque);
            if (spec.balance) { if (tipHeight(s) < 1.5) break; continue; }
            double h = tipHeight(s);   // [-2, 2]; línea objetivo en h = 1
            sum += h <= 1.0 ? 0.2 * (h + 2.0) / 3.0 : 0.2 + 0.8 * std::min(1.0, h - 1.0);
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        if (spec.balance) return static_cast<double>(steps);
        return 100.0 * sum / spec.max_steps;
    }
};

} // namespace

std::unique_ptr<Environment> makeAcrobot(const AcrobotSpec& spec) { return std::make_unique<AcrobotEnv>(spec); }

} // namespace neat
