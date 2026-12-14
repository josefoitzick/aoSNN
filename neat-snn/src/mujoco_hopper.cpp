#include "neat/mujoco_hopper.hpp"
#include <mujoco/mujoco.h>
#include "neat/slope.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <sys/stat.h>
#ifndef NEAT_SOURCE_DIR
#define NEAT_SOURCE_DIR "."
#endif
namespace neat {
namespace {
bool exists(const std::string& p) { struct stat st; return ::stat(p.c_str(), &st) == 0; }
mjModel* loadModel() {
    const char* env = std::getenv("NEAT_MJHOPPER_XML");
    std::string c[] = { env ? std::string(env) : std::string(), "data/mujoco/hopper.xml", std::string(NEAT_SOURCE_DIR) + "/data/mujoco/hopper.xml" };
    for (const auto& p : c) {
        if (p.empty() || !exists(p)) continue;
        char err[512] = {0}; mjModel* m = mj_loadXML(p.c_str(), nullptr, err, sizeof err);
        if (!m) { std::fprintf(stderr, "mj_loadXML(%s): %s\n", p.c_str(), err); std::abort(); }
        applySlope(m); return m;
    }
    std::fprintf(stderr, "no se encuentra data/mujoco/hopper.xml\n"); std::abort();
}
bool healthy(const mjData* d) {
    double z = d->qpos[1], angle = d->qpos[2];
    for (int i = 2; i < MjHopperSim::NQ; i++) if (!(d->qpos[i] > -100.0 && d->qpos[i] < 100.0)) return false;   // state_vector()[2:] = qpos[2:] + qvel
    for (int i = 0; i < MjHopperSim::NV; i++) if (!(d->qvel[i] > -100.0 && d->qvel[i] < 100.0)) return false;
    return z > 0.7 && angle > -0.2 && angle < 0.2;
}
void observe(const mjData* d, MjHopperObs& o) {
    for (int i = 1; i < MjHopperSim::NQ; i++) o.s[i - 1] = d->qpos[i];
    for (int i = 0; i < MjHopperSim::NV; i++) o.s[5 + i] = std::max(-10.0, std::min(10.0, d->qvel[i]));
}
}
const mjModel_* MjHopperSim::model() { static mjModel* m = loadModel(); return m; }
MjHopperSim::MjHopperSim(int fs, double hr) : frame_skip(fs > 0 ? fs : FRAME_SKIP), healthy_reward(hr) { thread_local mjData* td = mj_makeData(const_cast<mjModel*>(model())); d = td; }
void MjHopperSim::initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const {
    const mjModel* m = model(); for (int i = 0; i < NQ; i++) qpos[i] = m->qpos0[i]; for (auto& v : qvel) v = 0.0;
}
MjHopperObs MjHopperSim::reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel) {
    const mjModel* m = model(); mj_resetData(m, d);
    for (int i = 0; i < NQ; i++) d->qpos[i] = qpos[i]; for (int i = 0; i < NV; i++) d->qvel[i] = qvel[i];
    mj_forward(m, d); MjHopperObs o; observe(d, o); return o;
}
MjHopperObs MjHopperSim::step(const std::array<double, NU>& ctrl) {
    const mjModel* m = model(); double x0 = d->qpos[0];
    for (int i = 0; i < NU; i++) d->ctrl[i] = std::max(-1.0, std::min(1.0, ctrl[i]));
    for (int i = 0; i < frame_skip; i++) mj_step(m, d);
    mj_rnePostConstraint(m, d);
    MjHopperObs o; observe(d, o);
    double dt = m->opt.timestep * frame_skip;
    o.x_velocity = (d->qpos[0] - x0) / dt;
    bool h = healthy(d); o.terminated = !h;
    double cc = 0; for (int i = 0; i < NU; i++) cc += d->ctrl[i] * d->ctrl[i];
    o.reward = (h ? healthy_reward : 0.0) + (g_forward_sign == 1.0 ? o.x_velocity : -o.x_velocity) - CTRL_COST * cc;   // _bk: hacia atras
    return o;
}
void MjHopperSim::state(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const { for (int i = 0; i < NQ; i++) qpos[i] = d->qpos[i]; for (int i = 0; i < NV; i++) qvel[i] = d->qvel[i]; }
std::vector<double> MjHopperSim::qposVec() const { const mjModel* m = model(); return std::vector<double>(d->qpos, d->qpos + m->nq); }
double MjHopperSim::dt() const { return model()->opt.timestep * frame_skip; }
}
