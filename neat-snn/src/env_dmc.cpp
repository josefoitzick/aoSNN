// Entornos NEAT sobre las tareas de dm_control: dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse}, dmc_pointmass_{easy,hard},
// dmc_reacher_{easy,hard}, dmc_ballincup_catch, dmc_hopper_stand, dmc_walker_stand; sufijo _p = sólo posiciones (sin velocidades).
// 1000 pasos, fitness = retorno (máximo 1000).
#include "neat/environment.hpp"
#include "neat/mujoco_dmc.hpp"
#include <algorithm>
#include <cmath>
#include <random>
namespace neat {
namespace {
double clip(double v) { return std::max(-1.0, std::min(1.0, v)); }
class DmcEnv : public Environment {
    DmcSpec spec;
public:
    explicit DmcEnv(const DmcSpec& sp) : spec(sp) {}
    std::string name() const override { return "dmc_" + spec.task + (spec.pos_only ? "_p" : ""); }
    int obsDim() const override {
        if (spec.task.rfind("cartpole", 0) == 0) return spec.pos_only ? 3 : 5;
        if (spec.task.rfind("hopper", 0) == 0) return spec.pos_only ? 8 : 15;    // qpos[1:] (6) + toque (2) [+ qvel (7)]
        if (spec.task.rfind("walker", 0) == 0) return spec.pos_only ? 15 : 24;   // orientaciones (14) + altura [+ qvel (9)]
        if (spec.task.rfind("ballincup", 0) == 0) return spec.pos_only ? 4 : 8;
        if (spec.task.rfind("pointmass", 0) == 0) return spec.pos_only ? 2 : 4;
        return spec.pos_only ? 4 : 6;   // reacher
    }
    int numOutputs() const override {
        if (spec.task.rfind("hopper", 0) == 0) return 8;     // 4 motores × 2
        if (spec.task.rfind("walker", 0) == 0) return 12;    // 6 motores × 2
        return spec.task.rfind("cartpole", 0) == 0 ? 2 : 4;
    }
    double maxFitness() const override { return spec.max_steps; }
    double solvedThreshold() const override { return 0.9 * spec.max_steps; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed); std::normal_distribution<double> N(0.0, 1.0); std::uniform_real_distribution<double> U(0.0, 1.0);
        auto uni = [&](double lo, double hi) { return lo + (hi - lo) * U(rng); };
        SnnController ctrl(net, cfg); ctrl.reset(); double total = 0; int steps = 0;
        if (spec.task.rfind("cartpole", 0) == 0) {
            bool su = spec.task.find("swingup") != std::string::npos, sp = spec.task.find("sparse") != std::string::npos;
            DmcCartpole sim(su, sp); std::vector<double> qp(2), qv(2);
            if (su) { qp[0] = .01 * N(rng); qp[1] = M_PI + .01 * N(rng); } else { qp[0] = uni(-.1, .1); qp[1] = uni(-.034, .034); }
            for (auto& v : qv) v = 0.01 * N(rng);
            sim.initialize(qp, qv); DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in = { clip(o.s[0] / 1.8), o.s[1], o.s[2] };
                if (!spec.pos_only) { in.push_back(clip(o.s[3] / 5.0)); in.push_back(clip(o.s[4] / 10.0)); }
                auto r = ctrl.act(in); sim.step({ r[0] - r[1] }); total += sim.reward(); o = sim.observe();
            }
        } else if (spec.task.rfind("hopper", 0) == 0) {
            // observación de la librería en su orden: qpos[1:] (rootz, rooty, 4 articulaciones), qvel (7), toque (2). Escalas a mano
            // sólo para acotar a [-1, 1]; la normalización calibrada (--obs-norm) va después, como en los demás robots.
            DmcHopper sim; sim.initializeRandom([&] { return U(rng); }); DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in = { clip(o.s[0] / 1.5), clip(std::remainder(o.s[1], 2 * M_PI) / M_PI) };
                for (int i = 2; i < 6; i++) in.push_back(clip(o.s[i] / 3.0));
                if (!spec.pos_only) for (int i = 6; i < 13; i++) in.push_back(clip(o.s[i] / 10.0));
                in.push_back(clip(o.s[13] / 5.0)); in.push_back(clip(o.s[14] / 5.0));
                auto r = ctrl.act(in); sim.step({ r[0] - r[1], r[2] - r[3], r[4] - r[5], r[6] - r[7] }); total += sim.reward(); o = sim.observe();
            }
        } else if (spec.task.rfind("walker", 0) == 0) {
            // observación de la librería en su orden: orientaciones (14, ya en [-1, 1]), altura del torso, qvel (9).
            DmcWalker sim; sim.initializeRandom([&] { return U(rng); }); DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in; for (int i = 0; i < 14; i++) in.push_back(clip(o.s[i]));
                in.push_back(clip(o.s[14] / 1.5));
                if (!spec.pos_only) for (int i = 15; i < 24; i++) in.push_back(clip(o.s[i] / 10.0));
                auto r = ctrl.act(in); std::vector<double> u(6); for (int k = 0; k < 6; k++) u[k] = r[2 * k] - r[2 * k + 1];
                sim.step(u); total += sim.reward(); o = sim.observe();
            }
        } else if (spec.task.rfind("pointmass", 0) == 0) {
            bool hard = spec.task.find("hard") != std::string::npos;
            DmcPointMass sim(hard); std::vector<double> qp = { uni(-.29, .29), uni(-.29, .29) }, gains;
            if (hard) {
                double a0 = N(rng), a1 = N(rng), na = std::sqrt(a0 * a0 + a1 * a1); a0 /= na; a1 /= na;
                double b0, b1; for (;;) { b0 = N(rng); b1 = N(rng); double nb = std::sqrt(b0 * b0 + b1 * b1); b0 /= nb; b1 /= nb; if (std::fabs(a0 * b0 + a1 * b1) <= 0.9) break; }
                gains = { a0, a1, b0, b1 };
            }
            sim.initialize(qp, gains); DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in = { clip(o.s[0] / 0.3), clip(o.s[1] / 0.3) };
                if (!spec.pos_only) { in.push_back(clip(o.s[2] / 0.5)); in.push_back(clip(o.s[3] / 0.5)); }
                auto r = ctrl.act(in); sim.step({ r[0] - r[1], r[2] - r[3] }); total += sim.reward(); o = sim.observe();
            }
        } else if (spec.task.rfind("ballincup", 0) == 0) {
            DmcBallInCup sim;
            while (!sim.initialize(uni(-.2, .2), uni(.2, .5))) {}
            DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in = { clip(o.s[0] / 0.3), clip(o.s[1] / 0.3), clip(o.s[2] / 0.5), clip(o.s[3] / 0.6) };   // copa x,z; bola x,z
                if (!spec.pos_only) for (int i = 4; i < 8; i++) in.push_back(clip(o.s[i] / 3.0));
                auto r = ctrl.act(in); sim.step({ r[0] - r[1], r[2] - r[3] }); total += sim.reward(); o = sim.observe();
            }
        } else {
            bool hard = spec.task.find("hard") != std::string::npos;
            DmcReacher sim(hard); std::vector<double> qp = { uni(-M_PI, M_PI), uni(-2.792526803190927, 2.792526803190927) };
            double ang = uni(0, 2 * M_PI), rad = uni(.05, .20);
            sim.initialize(qp, rad * std::sin(ang), rad * std::cos(ang)); DmcObs o = sim.observe();
            for (; steps < spec.max_steps; steps++) {
                std::vector<double> in = { clip(std::remainder(o.s[0], 2 * M_PI) / M_PI), clip(o.s[1] / 2.8), clip(o.s[2] / 0.44), clip(o.s[3] / 0.44) };
                if (!spec.pos_only) { in.push_back(clip(o.s[4] / 10.0)); in.push_back(clip(o.s[5] / 10.0)); }
                auto r = ctrl.act(in); sim.step({ r[0] - r[1], r[2] - r[3] }); total += sim.reward(); o = sim.observe();
            }
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
}
std::unique_ptr<Environment> makeDmc(const DmcSpec& spec) { return std::make_unique<DmcEnv>(spec); }
}
