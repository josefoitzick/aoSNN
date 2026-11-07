// Entornos NEAT sobre MjGymSim: mjip / mjip_p (InvertedPendulum-v5) y mjswimmer / mjswimmer_p (Swimmer-v5), sufijo opcional _fs<k>.
#include "neat/environment.hpp"
#include "neat/mujoco_gym.hpp"
#include <algorithm>
#include <cmath>
#include <random>
namespace neat {
namespace {
double clip(double v) { return std::max(-1.0, std::min(1.0, v)); }
class MjIpEnv : public Environment {
    MjGymSpec spec;
public:
    explicit MjIpEnv(const MjGymSpec& sp) : spec(sp) {}
    std::string name() const override { std::string n = spec.pos_only ? "mjip_p" : "mjip"; if (spec.frame_skip != MjIpSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip); if (spec.reset_noise >= 0) n += "_rn" + std::to_string((int)std::lround(spec.reset_noise * 100)); return n; }
    int obsDim() const override { return spec.pos_only ? 2 : 4; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return spec.max_steps; }
    double solvedThreshold() const override { return spec.max_steps * 0.95; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        double rn = spec.reset_noise >= 0 ? spec.reset_noise : MjIpSim::RESET_NOISE;
        std::mt19937_64 rng(seed); std::uniform_real_distribution<double> u(-rn, rn);
        MjIpSim sim(spec.frame_skip); std::vector<double> qp, qv; sim.initState(qp, qv);
        for (auto& q : qp) q += u(rng); for (auto& v : qv) v += u(rng);
        MjIpObs o = sim.reset(qp, qv); SnnController ctrl(net, cfg); ctrl.reset(); if (g_trace) { g_trace_meta = { "inverted_pendulum.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        double total = 0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            std::vector<double> in = { clip(o.s[0]), clip(o.s[1] / 0.2) };
            if (!spec.pos_only) { in.push_back(clip(o.s[2] / 5.0)); in.push_back(clip(o.s[3] / 5.0)); }
            auto r = ctrl.act(in); o = sim.step((r[0] - r[1]) * MjIpSim::CTRL_MAX); total += o.reward; if (g_trace) g_trace->push_back(sim.qposVec());
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
class MjSwimmerEnv : public Environment {
    MjGymSpec spec;
public:
    explicit MjSwimmerEnv(const MjGymSpec& sp) : spec(sp) {}
    std::string name() const override { std::string n = spec.pos_only ? "mjswimmer_p" : "mjswimmer"; if (spec.frame_skip != MjSwimmerSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip); if (spec.reset_noise >= 0) n += "_rn" + std::to_string((int)std::lround(spec.reset_noise * 100)); return n; }
    int obsDim() const override { return spec.pos_only ? 3 : 8; }
    int numOutputs() const override { return 4; }
    double maxFitness() const override { return 360.0 * spec.max_steps / 1000.0; }   // PPO ≈ 360 (Gymnasium reward_threshold)
    double solvedThreshold() const override { return 360.0 * spec.max_steps / 1000.0; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        double rn = spec.reset_noise >= 0 ? spec.reset_noise : MjSwimmerSim::RESET_NOISE;
        std::mt19937_64 rng(seed); std::uniform_real_distribution<double> u(-rn, rn);
        MjSwimmerSim sim(spec.frame_skip); std::vector<double> qp, qv; sim.initState(qp, qv);
        for (auto& q : qp) q += u(rng); for (auto& v : qv) v += u(rng);
        MjSwimmerObs o = sim.reset(qp, qv); SnnController ctrl(net, cfg); ctrl.reset(); if (g_trace) { g_trace_meta = { "swimmer.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        double total = 0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            std::vector<double> in;
            double rot = std::remainder(o.s[0], 2 * M_PI);                     // rumbo en (−π, π]
            in.push_back(clip(rot / M_PI)); in.push_back(clip(o.s[1] / 1.75)); in.push_back(clip(o.s[2] / 1.75));   // articulaciones ±100°
            if (!spec.pos_only) for (int i = 3; i < 8; i++) in.push_back(clip(o.s[i] / 5.0));
            auto r = ctrl.act(in); o = sim.step({ r[0] - r[1], r[2] - r[3] }); total += o.reward; if (g_trace) g_trace->push_back(sim.qposVec());
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
class MjHalfCheetahEnv : public Environment {
    MjGymSpec spec;
public:
    explicit MjHalfCheetahEnv(const MjGymSpec& sp) : spec(sp) {}
    std::string name() const override { std::string n = spec.pos_only ? "mjhalfcheetah_p" : "mjhalfcheetah"; if (spec.frame_skip != MjHalfCheetahSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip); if (spec.reset_noise >= 0) n += "_rn" + std::to_string((int)std::lround(spec.reset_noise * 100)); return n; }
    int obsDim() const override { return spec.pos_only ? 8 : 17; }
    int numOutputs() const override { return 12; }
    double maxFitness() const override { return 4800.0 * spec.max_steps / 1000.0; }   // reward_threshold de Gymnasium
    double solvedThreshold() const override { return 4800.0 * spec.max_steps / 1000.0; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        double rn = spec.reset_noise >= 0 ? spec.reset_noise : MjHalfCheetahSim::RESET_NOISE;
        std::mt19937_64 rng(seed); std::uniform_real_distribution<double> u(-rn, rn); std::normal_distribution<double> g(0.0, 1.0);
        MjHalfCheetahSim sim(spec.frame_skip); std::vector<double> qp, qv; sim.initState(qp, qv);
        for (auto& q : qp) q += u(rng); for (auto& v : qv) v += rn * g(rng);
        MjHalfCheetahObs o = sim.reset(qp, qv); SnnController ctrl(net, cfg); ctrl.reset(); if (g_trace) { g_trace_meta = { "half_cheetah.xml", sim.dt() }; g_trace->push_back(sim.qposVec()); }
        double total = 0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            std::vector<double> in = { clip(o.s[0] * 2.0), clip(o.s[1] / 1.5) };               // altura del tronco (~±0.5), ángulo del tronco
            for (int i = 2; i < 8; i++) in.push_back(clip(o.s[i] / 1.5));                        // 6 articulaciones (rangos hasta ±1.3 rad)
            if (!spec.pos_only) for (int i = 8; i < 17; i++) in.push_back(clip(o.s[i] / 10.0));
            auto r = ctrl.act(in); std::vector<double> a(6); for (int k = 0; k < 6; k++) a[k] = r[2 * k] - r[2 * k + 1];
            o = sim.step(a); total += o.reward; if (g_trace) g_trace->push_back(sim.qposVec());
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
// Reacher-v5: 4 salidas = 2 torques (push-pull); -P quita las 2 velocidades articulares (obs 8). Fitness = retorno de la
// librería (≤ 0; Gymnasium reward_threshold −3.75 en 50 pasos). El objetivo es nuevo en cada episodio: no memorizable por construcción.
class MjReacherEnv : public Environment {
    MjGymSpec spec;
public:
    explicit MjReacherEnv(const MjGymSpec& sp) : spec(sp) {}
    std::string name() const override { std::string n = spec.pos_only ? "mjreacher_p" : "mjreacher"; if (spec.frame_skip != MjReacherSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip); if (spec.reset_noise >= 0) n += "_rn" + std::to_string((int)std::lround(spec.reset_noise * 100)); return n; }
    int obsDim() const override { return spec.pos_only ? 8 : 10; }
    int numOutputs() const override { return 4; }
    double maxFitness() const override { return 0.0; }
    double solvedThreshold() const override { return -3.75 * spec.max_steps / 50.0; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        double rn = spec.reset_noise >= 0 ? spec.reset_noise : MjReacherSim::RESET_NOISE;
        std::mt19937_64 rng(seed); std::uniform_real_distribution<double> u(-rn, rn), ug(-MjReacherSim::GOAL_RADIUS, MjReacherSim::GOAL_RADIUS), uv(-MjReacherSim::VEL_NOISE, MjReacherSim::VEL_NOISE);
        MjReacherSim sim(spec.frame_skip); std::vector<double> qp, qv; sim.initState(qp, qv);
        for (auto& q : qp) q += u(rng);
        for (;;) { double gx = ug(rng), gy = ug(rng); if (std::sqrt(gx * gx + gy * gy) < MjReacherSim::GOAL_RADIUS) { qp[2] = gx; qp[3] = gy; break; } }
        for (auto& v : qv) v += uv(rng); qv[2] = 0; qv[3] = 0;
        MjReacherObs o = sim.reset(qp, qv); SnnController ctrl(net, cfg); ctrl.reset();
        double total = 0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            std::vector<double> in = { o.s[0], o.s[1], o.s[2], o.s[3], clip(o.s[4] / 0.2), clip(o.s[5] / 0.2) };   // cos, sin, objetivo (±0.2)
            if (!spec.pos_only) { in.push_back(clip(o.s[6] / 10.0)); in.push_back(clip(o.s[7] / 10.0)); }          // θ̇ (rad/s)
            in.push_back(clip(o.s[8] / 0.4)); in.push_back(clip(o.s[9] / 0.4));                                     // punta − objetivo (±0.4)
            auto r = ctrl.act(in); o = sim.step({ r[0] - r[1], r[2] - r[3] }); total += o.reward;
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
// Pusher-v5: 14 salidas = 7 torques (push-pull, escala 2 = ctrlrange). Entradas: 7 ángulos (/2.3), 7 velocidades (/10; -P las quita),
// punta (3) y objeto (x, y) relativos a la meta fija y /0.5 (la meta y la z del objeto son constantes en la librería: no se pasan a la red).
// Fitness = retorno de la librería (≤ 0; quieto ≈ −45 en 100 pasos; reward_threshold 0). Objeto nuevo en cada episodio.
class MjPusherEnv : public Environment {
    MjGymSpec spec;
public:
    explicit MjPusherEnv(const MjGymSpec& sp) : spec(sp) {}
    std::string name() const override { std::string n = spec.pos_only ? "mjpusher_p" : "mjpusher"; if (spec.frame_skip != MjPusherSim::FRAME_SKIP) n += "_fs" + std::to_string(spec.frame_skip); return n; }
    int obsDim() const override { return spec.pos_only ? 12 : 19; }
    int numOutputs() const override { return 14; }
    double maxFitness() const override { return 0.0; }
    double solvedThreshold() const override { return -1e-9; }
    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed); std::uniform_real_distribution<double> ux(-0.3, 0.0), uy(-0.2, 0.2), uv(-MjPusherSim::VEL_NOISE, MjPusherSim::VEL_NOISE);
        MjPusherSim sim(spec.frame_skip); std::vector<double> qp, qv; sim.initState(qp, qv);
        for (;;) { double cx = ux(rng), cy = uy(rng); if (std::sqrt(cx * cx + cy * cy) > 0.17) { qp[7] = cx; qp[8] = cy; break; } }
        qp[9] = 0; qp[10] = 0;
        for (auto& v : qv) v += uv(rng); for (int i = 7; i < 11; i++) qv[i] = 0;
        MjPusherObs o = sim.reset(qp, qv); SnnController ctrl(net, cfg); ctrl.reset();
        double total = 0; int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            std::vector<double> in;
            for (int i = 0; i < 7; i++) in.push_back(clip(o.s[i] / 2.3));
            if (!spec.pos_only) for (int i = 7; i < 14; i++) in.push_back(clip(o.s[i] / 10.0));
            for (int j = 0; j < 3; j++) in.push_back(clip((o.s[14 + j] - o.s[20 + j]) / 0.5));
            for (int j = 0; j < 2; j++) in.push_back(clip((o.s[17 + j] - o.s[20 + j]) / 0.5));
            auto r = ctrl.act(in); std::vector<double> a(7); for (int i = 0; i < 7; i++) a[i] = 2.0 * (r[2 * i] - r[2 * i + 1]);
            o = sim.step(a); total += o.reward;
        }
        ctrl.finalizeStats(); if (stats) { *stats = ctrl.getStats(); stats->steps = steps; } return total;
    }
};
}
std::unique_ptr<Environment> makeMjPusher(const MjGymSpec& spec) { return std::make_unique<MjPusherEnv>(spec); }
std::unique_ptr<Environment> makeMjReacher(const MjGymSpec& spec) { return std::make_unique<MjReacherEnv>(spec); }
std::unique_ptr<Environment> makeMjHalfCheetah(const MjGymSpec& spec) { return std::make_unique<MjHalfCheetahEnv>(spec); }
std::unique_ptr<Environment> makeMjIp(const MjGymSpec& spec) { return std::make_unique<MjIpEnv>(spec); }
std::unique_ptr<Environment> makeMjSwimmer(const MjGymSpec& spec) { return std::make_unique<MjSwimmerEnv>(spec); }
}
