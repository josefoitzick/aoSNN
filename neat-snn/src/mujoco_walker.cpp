#include "neat/mujoco_walker.hpp"
#include <mujoco/mujoco.h>
#include "neat/slope.hpp"
#include <algorithm>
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
    const char* env = std::getenv("NEAT_MJWALKER_XML");
    std::string c[] = { env ? std::string(env) : std::string(), "data/mujoco/walker2d.xml", std::string(NEAT_SOURCE_DIR) + "/data/mujoco/walker2d.xml" };
    for (const auto& p : c) {
        if (p.empty() || !exists(p)) continue;
        char err[512] = {0}; mjModel* m = mj_loadXML(p.c_str(), nullptr, err, sizeof err);
        if (!m) { std::fprintf(stderr, "mj_loadXML(%s): %s\n", p.c_str(), err); std::abort(); }
        applySlope(m); return m;
    }
    std::fprintf(stderr, "no se encuentra data/mujoco/walker2d.xml\n"); std::abort();
}
bool healthy(const mjData* d) { double z = d->qpos[1], a = d->qpos[2]; return z > 0.8 && z < 2.0 && a > -1.0 && a < 1.0; }
void observe(const mjData* d, MjWalkerObs& o) {
    for (int i = 1; i < MjWalkerSim::NQ; i++) o.s[i - 1] = d->qpos[i];
    for (int i = 0; i < MjWalkerSim::NV; i++) o.s[8 + i] = std::max(-10.0, std::min(10.0, d->qvel[i]));
}
}
const mjModel_* MjWalkerSim::model() { static mjModel* m = loadModel(); return m; }
MjWalkerSim::MjWalkerSim(int fs, double hr) : frame_skip(fs > 0 ? fs : FRAME_SKIP), healthy_reward(hr) { thread_local mjData* td = mj_makeData(const_cast<mjModel*>(model())); d = td; }
void MjWalkerSim::initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const {
    const mjModel* m = model(); for (int i = 0; i < NQ; i++) qpos[i] = m->qpos0[i]; for (auto& v : qvel) v = 0.0;
}
MjWalkerObs MjWalkerSim::reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel) {
    const mjModel* m = model(); mj_resetData(m, d);
    for (int i = 0; i < NQ; i++) d->qpos[i] = qpos[i]; for (int i = 0; i < NV; i++) d->qvel[i] = qvel[i];
    mj_forward(m, d); MjWalkerObs o; observe(d, o); return o;
}
MjWalkerObs MjWalkerSim::step(const std::array<double, NU>& ctrl) {
    const mjModel* m = model(); double x0 = d->qpos[0];
    for (int i = 0; i < NU; i++) d->ctrl[i] = std::max(-1.0, std::min(1.0, ctrl[i]));
    for (int i = 0; i < frame_skip; i++) mj_step(m, d);
    mj_rnePostConstraint(m, d);
    MjWalkerObs o; observe(d, o);
    o.x_velocity = (d->qpos[0] - x0) / (m->opt.timestep * frame_skip);
    bool h = healthy(d); o.terminated = !h;
    double cc = 0; for (int i = 0; i < NU; i++) cc += d->ctrl[i] * d->ctrl[i];
    o.reward = (h ? healthy_reward : 0.0) + (g_forward_sign == 1.0 ? o.x_velocity : -o.x_velocity) - CTRL_COST * cc;   // _bk: hacia atras
    return o;
}
std::vector<double> MjWalkerSim::qposVec() const { const mjModel* m = model(); return std::vector<double>(d->qpos, d->qpos + m->nq); }
double MjWalkerSim::dt() const { return model()->opt.timestep * frame_skip; }
}
