// Entorno NEAT para Gymnasium Hopper-v5 (MuJoCo; física en mujoco_hopper.cpp).
//   mjhopper   : observación completa (11): z, ángulo del torso, 3 ángulos articulares, 6 velocidades.
//   mjhopper_p : sólo posiciones (5): máscara -P de Ni et al. 2022 (Hopper-P, benchmark POMDP).
// Fitness = retorno de la librería (1 por paso sano + velocidad de avance − costo de control), tope 1000 (TimeLimit).
// Acciones: 3 torques continuos = (r0−r1, r2−r3, r4−r5) ∈ [−1,1]. Entradas al controlador en [−1,1]:
//   (z − 1.25)·2, ángulos/3 (rangos articulares hasta −2.6 rad), velocidades/10 (ya recortadas a ±10).
#include "neat/environment.hpp"
#include "neat/mujoco_hopper.hpp"
#include <algorithm>
#include <random>
namespace neat {
namespace {
class MjHopperEnv : public Environment {
    MjHopperSpec spec;
    std::vector<double> normalize(const std::array<double, 11>& s) const {
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        std::vector<double> o = { clip((s[0] - 1.25) * 2.0), clip(s[1] / 3.0), clip(s[2] / 3.0), clip(s[3] / 3.0), clip(s[4] / 3.0) };
        if (!spec.pos_only) for (int i = 5; i < 11; i++) o.push_back(s[i] / 10.0);
        return o;
    }
public:
    explicit MjHopperEnv(const MjHopperSpec& sp) : spec(sp) {}
    std::string name() const override {
        std::string n = spec.pos_only ? "mjhopper_p" : "mjhopper";
        if (spec.healthy_reward == 0.0) n += "_h0";
        return spec.frame_skip == MjHopperSim::FRAME_SKIP ? n : n + "_fs" + std::to_string(spec.frame_skip);
    }
    int obsDim() const override { return spec.pos_only ? 5 : 11; }
    int numOutputs() const override { return 6; }
    double maxFitness() const override { return 4.0 * spec.max_steps; }      // ~1 sano + ~2-3 de avance por paso (PPO ≈ 3000)
    double solvedThreshold() const override { return 3800.0 * spec.max_steps / 1000.0; }   // reward_threshold de Gymnasium
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-MjHopperSim::RESET_NOISE, MjHopperSim::RESET_NOISE);
        MjHopperSim sim(spec.frame_skip, spec.healthy_reward);
        std::array<double, MjHopperSim::NQ> qpos; std::array<double, MjHopperSim::NV> qvel;
        sim.initState(qpos, qvel);
        for (auto& q : qpos) q += u(rng);
        for (auto& v : qvel) v += u(rng);
        MjHopperObs o = sim.reset(qpos, qvel); if (g_trace) { g_trace_meta = { "hopper.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        SnnController ctrl(net, cfg); ctrl.reset();
        double total = 0.0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            auto r = ctrl.act(normalize(o.s));
            o = sim.step({ r[0] - r[1], r[2] - r[3], r[4] - r[5] }); if (g_trace) g_trace->push_back(sim.qposVec());
            total += o.reward;
        }
        ctrl.finalizeStats();
        if (stats) { *stats = ctrl.getStats(); stats->steps = steps; }
        return total;
    }
};
}
std::unique_ptr<Environment> makeMjHopper(const MjHopperSpec& spec) { return std::make_unique<MjHopperEnv>(spec); }
}
