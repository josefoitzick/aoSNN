#include "neat/mujoco_ant.hpp"
#include <mujoco/mujoco.h>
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
    const char* env = std::getenv("NEAT_MJANT_XML");
    std::string c[] = { env ? std::string(env) : std::string(), "data/mujoco/ant.xml", std::string(NEAT_SOURCE_DIR) + "/data/mujoco/ant.xml" };
    for (const auto& p : c) {
        if (p.empty() || !exists(p)) continue;
        char err[512] = {0}; mjModel* m = mj_loadXML(p.c_str(), nullptr, err, sizeof err);
        if (!m) { std::fprintf(stderr, "mj_loadXML(%s): %s\n", p.c_str(), err); std::abort(); }
        return m;
    }
    std::fprintf(stderr, "no se encuentra data/mujoco/ant.xml\n"); std::abort();
}
double clip1(double v) { return std::max(-1.0, std::min(1.0, v)); }
bool healthy(const mjData* d) {
    for (int i = 0; i < MjAntSim::NQ; i++) if (!std::isfinite(d->qpos[i])) return false;
    for (int i = 0; i < MjAntSim::NV; i++) if (!std::isfinite(d->qvel[i])) return false;
    double z = d->qpos[2]; return z >= 0.2 && z <= 1.0;
}
void observe(const mjData* d, MjAntObs& o) {
    int k = 0;
    for (int i = 2; i < MjAntSim::NQ; i++) o.s[k++] = d->qpos[i];
    for (int i = 0; i < MjAntSim::NV; i++) o.s[k++] = d->qvel[i];
    for (int b = 1; b < MjAntSim::NBODY; b++) for (int j = 0; j < 6; j++) o.s[k++] = clip1(d->cfrc_ext[6 * b + j]);
}
}
const mjModel_* MjAntSim::model() { static mjModel* m = loadModel(); return m; }
MjAntSim::MjAntSim(int fs, double hr) : frame_skip(fs > 0 ? fs : FRAME_SKIP), healthy_reward(hr) { thread_local mjData* td = mj_makeData(const_cast<mjModel*>(model())); d = td; }
void MjAntSim::initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const {
    const mjModel* m = model(); for (int i = 0; i < NQ; i++) qpos[i] = m->qpos0[i]; for (auto& v : qvel) v = 0.0;
}
MjAntObs MjAntSim::reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel) {
    const mjModel* m = model(); mj_resetData(m, d);
    for (int i = 0; i < NQ; i++) d->qpos[i] = qpos[i]; for (int i = 0; i < NV; i++) d->qvel[i] = qvel[i];
    mj_forward(m, d); MjAntObs o; observe(d, o); return o;
}
MjAntObs MjAntSim::step(const std::array<double, NU>& ctrl) {
    const mjModel* m = model(); double x0 = d->xpos[3 * 1 + 0];   // main_body = 1 (torso), como la librería
    for (int i = 0; i < NU; i++) d->ctrl[i] = ctrl[i];
    for (int i = 0; i < frame_skip; i++) mj_step(m, d);
    mj_rnePostConstraint(m, d);
    MjAntObs o; observe(d, o);
    o.x_velocity = (d->xpos[3 * 1 + 0] - x0) / (m->opt.timestep * frame_skip);
    bool h = healthy(d); o.terminated = !h;
    double cc = 0; for (int i = 0; i < NU; i++) cc += ctrl[i] * ctrl[i];
    double kc = 0; for (int i = 0; i < 6 * NBODY; i++) { double f = clip1(d->cfrc_ext[i]); kc += f * f; }
    o.reward = o.x_velocity + (h ? healthy_reward : 0.0) - CTRL_COST * cc - CONTACT_COST * kc;
    return o;
}
std::vector<double> MjAntSim::qposVec() const { const mjModel* m = model(); return std::vector<double>(d->qpos, d->qpos + m->nq); }
double MjAntSim::dt() const { return model()->opt.timestep * frame_skip; }
}
