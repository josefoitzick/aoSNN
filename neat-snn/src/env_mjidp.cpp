// Entorno NEAT para Gymnasium InvertedDoublePendulum-v5 (MuJoCo; física en mujoco_idp.cpp).
//   mjidp    : observación completa de la librería (9 valores).
//   mjidp_p  : sólo posiciones (x, sin q1, sin q2, cos q1, cos q2): máscara "-P" de Ni et al. 2022 (pomdp-baselines),
//              el gemelo de librería de dpole_nv (velocidades ocultas de dos pértigas acopladas, tarea de supervivencia).
// Fitness = retorno de la librería (≈ 9.3 por paso vivo − penalizaciones), tope 1000 pasos (TimeLimit) → máximo ≈ 9360;
// umbral "resuelto" de Gymnasium 9100. Acción continua = (r0 − r1) ∈ [-1, 1] (empuje-tira, como dpole).
// Entradas al controlador en [-1, 1]: x (el riel limita a ±1), sin/cos tal cual, qvel/10, qfrc/10.
#include "neat/environment.hpp"
#include "neat/mujoco_idp.hpp"
#include <algorithm>
#include <random>

namespace neat {

namespace {

class MjIdpEnv : public Environment {
    MjIdpSpec spec;

    std::vector<double> normalize(const std::array<double, 9>& s) const {
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        if (spec.pos_only) return { clip(s[0]), s[1], s[2], s[3], s[4] };
        return { clip(s[0]), s[1], s[2], s[3], s[4], s[5] / 10, s[6] / 10, s[7] / 10, s[8] / 10 };
    }

public:
    explicit MjIdpEnv(const MjIdpSpec& sp) : spec(sp) {}
    std::string name() const override {
        std::string n = spec.pos_only ? "mjidp_p" : "mjidp";
        return spec.frame_skip == MjIdpSim::FRAME_SKIP ? n : n + "_fs" + std::to_string(spec.frame_skip);
    }
    int obsDim() const override { return spec.pos_only ? 5 : 9; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return 9.36 * spec.max_steps; }
    double solvedThreshold() const override { return 9100.0 * spec.max_steps / 1000.0; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-MjIdpSim::RESET_NOISE, MjIdpSim::RESET_NOISE);
        std::normal_distribution<double> g(0.0, 1.0);
        std::array<double, 3> qpos, qvel;
        for (auto& q : qpos) q = u(rng);
        for (auto& v : qvel) v = MjIdpSim::RESET_NOISE * g(rng);

        MjIdpSim sim(spec.frame_skip);
        MjIdpObs o = sim.reset(qpos, qvel);
        if (g_trace) g_trace_meta = { "inverted_double_pendulum.xml", 0.01 * spec.frame_skip };   // timestep 0.01 del XML
        SnnController ctrl(net, cfg);
        ctrl.reset();
        double total = 0.0;
        int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            auto rates = ctrl.act(normalize(o.s));
            o = sim.step(rates[0] - rates[1]);
            total += o.reward;
            if (g_trace) { std::array<double, 3> qp, qv; sim.state(qp, qv); g_trace->push_back({ qp[0], qp[1], qp[2], rates[0] - rates[1] }); }
        }
        ctrl.finalizeStats();
        if (stats) { *stats = ctrl.getStats(); stats->steps = steps; }
        return total;
    }
};

} // namespace

std::unique_ptr<Environment> makeMjIdp(const MjIdpSpec& spec) {
    return std::make_unique<MjIdpEnv>(spec);
}

} // namespace neat
