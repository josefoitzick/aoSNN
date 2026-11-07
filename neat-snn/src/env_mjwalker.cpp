// Entorno NEAT para Gymnasium Walker2d-v5 (MuJoCo; física en mujoco_walker.cpp).
//   mjwalker   : observación completa (17): z, ángulo del torso, 6 ángulos articulares, 9 velocidades.
//   mjwalker_p : sólo posiciones (8): máscara -P de Ni et al. 2022 (Walker-P, benchmark POMDP).
// Sufijos (argumentos del constructor de la librería): _h0 healthy_reward = 0 (sólo avance, termina al caer), _fs<k> frame_skip,
// _rn<k> reset_noise_scale = k/1000 (librería: 5e-3 = _rn5).
// Fitness = retorno de la librería, tope 1000 pasos (TimeLimit). Acciones: 6 torques = (r0−r1, …, r10−r11) ∈ [−1,1].
#include "neat/environment.hpp"
#include "neat/mujoco_walker.hpp"
#include <algorithm>
#include <random>
namespace neat {
namespace {
class MjWalkerEnv : public Environment {
    MjWalkerSpec spec;
    std::vector<double> normalize(const std::array<double, 17>& s) const {
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        std::vector<double> o = { clip((s[0] - 1.25) * 2.0) };
        for (int i = 1; i < 8; i++) o.push_back(clip(s[i] / 3.0));
        if (!spec.pos_only) for (int i = 8; i < 17; i++) o.push_back(s[i] / 10.0);
        return o;
    }
public:
    explicit MjWalkerEnv(const MjWalkerSpec& sp) : spec(sp) {}
    std::string name() const override {
        std::string n = spec.pos_only ? "mjwalker_p" : "mjwalker";
        if (spec.healthy_reward == 0.0) n += "_h0";
        if (spec.frame_skip != MjWalkerSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip);
        if (spec.reset_noise != MjWalkerSim::RESET_NOISE) n += "_rn" + std::to_string((int)(spec.reset_noise * 1000 + 0.5));
        return n;
    }
    int obsDim() const override { return spec.pos_only ? 8 : 17; }
    int numOutputs() const override { return 12; }
    double maxFitness() const override { return 5.0 * spec.max_steps; }   // PPO/SAC ≈ 3000–5000
    double solvedThreshold() const override { return 3000.0 * spec.max_steps / 1000.0; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-spec.reset_noise, spec.reset_noise);
        MjWalkerSim sim(spec.frame_skip, spec.healthy_reward);
        std::array<double, MjWalkerSim::NQ> qpos; std::array<double, MjWalkerSim::NV> qvel;
        sim.initState(qpos, qvel);
        for (auto& q : qpos) q += u(rng);
        for (auto& v : qvel) v += u(rng);
        MjWalkerObs o = sim.reset(qpos, qvel); if (g_trace) { g_trace_meta = { "walker2d.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        SnnController ctrl(net, cfg); ctrl.reset();
        double total = 0.0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            auto r = ctrl.act(normalize(o.s));
            o = sim.step({ r[0] - r[1], r[2] - r[3], r[4] - r[5], r[6] - r[7], r[8] - r[9], r[10] - r[11] }); if (g_trace) g_trace->push_back(sim.qposVec());
            total += o.reward;
        }
        ctrl.finalizeStats();
        if (stats) { *stats = ctrl.getStats(); stats->steps = steps; }
        return total;
    }
};
}
std::unique_ptr<Environment> makeMjWalker(const MjWalkerSpec& spec) { return std::make_unique<MjWalkerEnv>(spec); }
}
