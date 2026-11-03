// Familia carro-péndulo (single/double pole, con o sin velocidades).
// Ecuaciones de Wieland (1991) tal como se usan en NEAT/ESP (Gomez), RK4,
// dos sub-pasos de 0.01 s por acción (0.02 s por paso de control).
#include "neat/environment.hpp"
#include <cmath>
#include <random>

namespace neat {

namespace {

constexpr double GRAVITY   = -9.8;
constexpr double MASSCART  = 1.0;
constexpr double MASSPOLE1 = 0.1;
constexpr double LENGTH1   = 0.5;    // media longitud
constexpr double MASSPOLE2 = 0.01;
constexpr double FORCE_MAG = 10.0;
constexpr double MUP       = 0.000002;
constexpr double TAU       = 0.01;
constexpr double X_LIMIT   = 2.4;

struct State { double x, xd, t1, t1d, t2, t2d; };

class CartPoleEnv : public Environment {
    CartPoleSpec spec;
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
        if (std::fabs(s.x) > X_LIMIT) return true;
        if (spec.swingup) return false;
        if (std::fabs(s.t1) > tl) return true;
        if (spec.double_pole && std::fabs(s.t2) > tl) return true;
        return false;
    }

    std::vector<double> observe(const State& s) const {
        double tl = theta_limit();
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        std::vector<double> o;
        o.push_back(clip(s.x / X_LIMIT));
        if (spec.velocities) o.push_back(clip(s.xd / (spec.swingup ? 3.0 : 1.5)));
        if (spec.swingup) { o.push_back(std::cos(s.t1)); o.push_back(std::sin(s.t1)); }
        else o.push_back(clip(s.t1 / tl));
        if (spec.velocities) o.push_back(clip(s.t1d / (spec.swingup ? 8.0 : 2.0)));
        if (spec.double_pole) {
            o.push_back(clip(s.t2 / tl));
            if (spec.velocities) o.push_back(clip(s.t2d / 4.0));
        }
        return o;
    }

public:
    explicit CartPoleEnv(const CartPoleSpec& sp) : spec(sp) {}

    std::string name() const override {
        if (spec.swingup && spec.balance) return std::string("cartpole_sb") + (spec.velocities ? "" : "_nv");
        if (spec.swingup) return std::string("cartpole_su") + (spec.velocities ? "" : "_nv");
        std::string n = std::string(spec.double_pole ? "dpole" : "cartpole") + (spec.velocities ? "" : "_nv");
        if (spec.obs_noise > 0)  n += "_n" + std::to_string(static_cast<int>(std::lround(spec.obs_noise * 10)));
        if (spec.gust_force > 0) n += "_g" + std::to_string(static_cast<int>(std::lround(spec.gust_force)));
        if (spec.gruau) n += "_gruau";
        if (spec.act_noise > 0)  n += "_a" + std::to_string(static_cast<int>(std::lround(spec.act_noise * 10)));
        return n;
    }
    int obsDim() const override {
        int n = spec.double_pole ? 3 : 2;
        if (spec.swingup) n = 3;   // x, cos θ, sin θ
        return spec.velocities ? 2 * n : n;
    }
    int numOutputs() const override { return 2; }   // push-pull: fuerza = (r0 - r1) * FORCE_MAG
    double maxFitness() const override { return (spec.swingup && !spec.balance) ? 100.0 : spec.max_steps; }
    double solvedThreshold() const override { return (spec.swingup && !spec.balance) ? 90.0 : spec.max_steps; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> ux(-0.1, 0.1), ut(-0.02, 0.02);
        State s{ux(rng), 0.0, (spec.double_pole ? 0.0785 : 0.0) + ut(rng), 0.0, ut(rng), 0.0};
        if (spec.swingup) s.t1 = M_PI + ut(rng);

        SnnController ctrl(net, cfg);
        ctrl.reset();
        int steps = 0, balanced = 0;
        bool reached = false;
        double upright = 0.0;
        const double UP = std::cos(12.0 * M_PI / 180.0), FALL = std::cos(36.0 * M_PI / 180.0);
        std::normal_distribution<double> gauss(0.0, 1.0);
        std::uniform_real_distribution<double> u01(0.0, 1.0);
        int gust_left = 0; double gust = 0.0;
        std::vector<double> wig; if (spec.gruau) wig.reserve(spec.max_steps);   // |x|+|ẋ|+|θ1|+|θ̇1| por paso (Gruau)
        for (; steps < spec.max_steps; steps++) {
            auto obs = observe(s);
            if (spec.obs_noise > 0)
                for (auto& v : obs) v = std::max(-1.0, std::min(1.0, v + spec.obs_noise * gauss(rng)));
            auto rates = ctrl.act(obs);
            double force = (rates[0] - rates[1]) * FORCE_MAG;
            if (spec.act_noise > 0) force += spec.act_noise * FORCE_MAG * gauss(rng);
            if (spec.gust_force > 0) {
                if (gust_left == 0 && u01(rng) < 0.02) { gust_left = 10; gust = (u01(rng) < 0.5 ? -1.0 : 1.0) * spec.gust_force; }
                if (gust_left > 0) { force += gust; gust_left--; }
            }
            rk4(s, force);
            rk4(s, force);
            if (g_trace) g_trace->push_back({ s.x, s.t1, s.t2, force });
            if (spec.gruau) wig.push_back(std::fabs(s.x) + std::fabs(s.xd) + std::fabs(s.t1) + std::fabs(s.t1d));
            if (failed(s)) break;
            double c = std::cos(s.t1);
            upright += c > 0 ? 0.2 + 0.8 * c : 0.2 * (1.0 + c);   // colgando 0, horizontal 0.2, vertical 1
            if (spec.balance) {   // supervivencia (ronda 4): cuenta pasos dentro de 12°; cae (> 36°) tras subir = fin
                if (c > UP) { balanced++; reached = true; }
                else if (reached && c < FALL) break;
            }
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        if (spec.swingup && spec.balance) return static_cast<double>(balanced);
        if (spec.swingup) return 100.0 * upright / spec.max_steps;
        if (spec.gruau) {   // Gruau et al. 1996 / Stanley 2002 (non-Markov double pole)
            double f1 = static_cast<double>(steps) / spec.max_steps, f2 = 0.0;
            if (steps >= 100) { double sum = 0.0; for (size_t i = wig.size() - 100; i < wig.size(); i++) sum += wig[i]; f2 = 0.75 / sum; }
            return 0.1 * f1 + 0.9 * f2;
        }
        return static_cast<double>(steps);
    }
};

} // namespace

std::unique_ptr<Environment> makeCartPole(const CartPoleSpec& spec) {
    return std::make_unique<CartPoleEnv>(spec);
}

} // namespace neat
