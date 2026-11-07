// Entorno NEAT para Gymnasium Ant-v5 (MuJoCo; física en mujoco_ant.cpp). Variantes de observación, todas argumentos de la librería:
//   mjant   : posiciones + velocidades (27) = include_cfrc_ext_in_observation=False.
//   mjant_p : sólo posiciones (13): máscara -P de Ni et al. 2022 (Ant-P).
//   mjant_c : observación por defecto de la librería (105, con fuerzas de contacto).
// Sufijos: _h0 healthy_reward = 0 (sólo avance − costos, termina al caer), _fs<k> frame_skip, _rn<k> reset_noise_scale = k/100
// (librería: 0.1 = _rn10). Fitness = retorno de la librería, tope 1000 pasos (50 s). Acciones: 8 torques = (r0−r1, …, r14−r15).
#include "neat/environment.hpp"
#include "neat/mujoco_ant.hpp"
#include <algorithm>
#include <random>
namespace neat {
namespace {
class MjAntEnv : public Environment {
    MjAntSpec spec;
    std::vector<double> normalize(const std::array<double, 105>& s) const {
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        std::vector<double> o = { clip((s[0] - 0.6) * 2.5) };          // z del torso (sano en [0.2, 1.0])
        for (int i = 1; i < 5; i++) o.push_back(clip(s[i]));            // cuaternión del torso
        for (int i = 5; i < 13; i++) o.push_back(clip(s[i] / 1.2));     // 8 ángulos articulares (rangos ≤ ±1.22 rad)
        if (spec.obs == 0) return o;
        for (int i = 13; i < 27; i++) o.push_back(clip(s[i] / 10.0));   // 14 velocidades
        if (spec.obs == 2) for (int i = 27; i < 105; i++) o.push_back(s[i]);   // fuerzas de contacto (ya en ±1)
        return o;
    }
public:
    explicit MjAntEnv(const MjAntSpec& sp) : spec(sp) {}
    std::string name() const override {
        std::string n = spec.obs == 0 ? "mjant_p" : spec.obs == 2 ? "mjant_c" : "mjant";
        if (spec.healthy_reward == 0.0) n += "_h0";
        if (spec.frame_skip != MjAntSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip);
        if (spec.reset_noise != MjAntSim::RESET_NOISE) n += "_rn" + std::to_string((int)(spec.reset_noise * 100 + 0.5));
        return n;
    }
    int obsDim() const override { return spec.obs == 0 ? 13 : spec.obs == 2 ? 105 : 27; }
    int numOutputs() const override { return 16; }
    double maxFitness() const override { return 8.0 * spec.max_steps; }   // SAC/TD3 ≈ 5000–6000 con bono
    double solvedThreshold() const override { return 6000.0 * spec.max_steps / 1000.0; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-spec.reset_noise, spec.reset_noise);
        std::normal_distribution<double> g(0.0, 1.0);
        MjAntSim sim(spec.frame_skip, spec.healthy_reward);
        std::array<double, MjAntSim::NQ> qpos; std::array<double, MjAntSim::NV> qvel;
        sim.initState(qpos, qvel);
        for (auto& q : qpos) q += u(rng);                          // librería: U(−ruido, ruido) en qpos
        for (auto& v : qvel) v += spec.reset_noise * g(rng);       // librería: ruido · N(0, 1) en qvel
        MjAntObs o = sim.reset(qpos, qvel); if (g_trace) { g_trace_meta = { "ant.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        SnnController ctrl(net, cfg); ctrl.reset();
        double total = 0.0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            auto r = ctrl.act(normalize(o.s));
            o = sim.step({ r[0] - r[1], r[2] - r[3], r[4] - r[5], r[6] - r[7], r[8] - r[9], r[10] - r[11], r[12] - r[13], r[14] - r[15] }); if (g_trace) g_trace->push_back(sim.qposVec());
            total += o.reward;
        }
        ctrl.finalizeStats();
        if (stats) { *stats = ctrl.getStats(); stats->steps = steps; }
        return total;
    }
};
}
std::unique_ptr<Environment> makeMjAnt(const MjAntSpec& spec) { return std::make_unique<MjAntEnv>(spec); }
}
