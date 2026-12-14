#include "neat/mujoco_idp.hpp"
#include <mujoco/mujoco.h>
#include "neat/slope.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <string>
#include <sys/stat.h>

#ifndef NEAT_SOURCE_DIR
#define NEAT_SOURCE_DIR "."
#endif

namespace neat {

namespace {
bool exists(const std::string& p) { struct stat st; return ::stat(p.c_str(), &st) == 0; }

mjModel* loadModel() {
    const char* env = std::getenv("NEAT_MJIDP_XML");
    std::string candidates[] = { env ? std::string(env) : std::string(),
                                 "data/mujoco/inverted_double_pendulum.xml",
                                 std::string(NEAT_SOURCE_DIR) + "/data/mujoco/inverted_double_pendulum.xml" };
    for (const auto& p : candidates) {
        if (p.empty() || !exists(p)) continue;
        char err[512] = {0};
        mjModel* m = mj_loadXML(p.c_str(), nullptr, err, sizeof err);
        if (!m) { std::fprintf(stderr, "mj_loadXML(%s): %s\n", p.c_str(), err); std::abort(); }
        applySlope(m); return m;
    }
    std::fprintf(stderr, "no se encuentra data/mujoco/inverted_double_pendulum.xml (cwd, NEAT_SOURCE_DIR o NEAT_MJIDP_XML)\n");
    std::abort();
}

MjIdpObs observe(const mjModel* m, mjData* d, bool after_step) {
    MjIdpObs o;
    auto clip10 = [](double v) { return std::max(-10.0, std::min(10.0, v)); };
    o.s[0] = d->qpos[0];
    o.s[1] = std::sin(d->qpos[1]); o.s[2] = std::sin(d->qpos[2]);
    o.s[3] = std::cos(d->qpos[1]); o.s[4] = std::cos(d->qpos[2]);
    o.s[5] = clip10(d->qvel[0]); o.s[6] = clip10(d->qvel[1]); o.s[7] = clip10(d->qvel[2]);
    o.s[8] = clip10(d->qfrc_constraint[0]);
    if (after_step) {
        double x = d->site_xpos[0], y = d->site_xpos[2];          // site "tip" (único site del modelo)
        o.terminated = y <= 1.0;
        double v1 = d->qvel[1], v2 = d->qvel[2];
        double dist_penalty = 0.01 * x * x + (y - 2.0) * (y - 2.0);
        double vel_penalty = 1e-3 * v1 * v1 + 5e-3 * v2 * v2;
        double alive = o.terminated ? 0.0 : MjIdpSim::HEALTHY_REWARD;
        o.reward = alive - dist_penalty - vel_penalty;
    }
    (void)m;
    return o;
}
} // namespace

void applySlope(mjModel_* m) {   // subida: gira la gravedad (ver neat/slope.hpp); con 0 no toca el modelo
    if (g_slope_deg == 0.0 && g_gravity_scale == 1.0) return;
    const double a = g_slope_deg * 3.14159265358979323846 / 180.0, g = -m->opt.gravity[2] * g_gravity_scale;
    m->opt.gravity[0] += -g * std::sin(a); m->opt.gravity[2] = -g * std::cos(a);
}

const mjModel_* MjIdpSim::model() {
    static mjModel* m = loadModel();    // inicialización estática: segura entre hilos en C++11
    return m;
}

MjIdpSim::MjIdpSim(int frame_skip_) : frame_skip(frame_skip_ > 0 ? frame_skip_ : FRAME_SKIP) {
    thread_local mjData* td = mj_makeData(const_cast<mjModel*>(model()));
    d = td;
}

MjIdpObs MjIdpSim::reset(const std::array<double, 3>& qpos, const std::array<double, 3>& qvel) {
    const mjModel* m = model();
    mj_resetData(m, d);
    for (int i = 0; i < 3; i++) { d->qpos[i] = qpos[i]; d->qvel[i] = qvel[i]; }
    mj_forward(m, d);                                   // MujocoEnv.set_state
    return observe(m, d, false);
}

MjIdpObs MjIdpSim::step(double ctrl) {
    const mjModel* m = model();
    d->ctrl[0] = std::max(-1.0, std::min(1.0, g_ctrl_sign == 1.0 ? ctrl : -ctrl));   // _inv: motor invertido
    for (int i = 0; i < frame_skip; i++) mj_step(m, d);   // mujoco.mj_step(model, data, nstep=frame_skip)
    mj_rnePostConstraint(m, d);                          // MujocoEnv._step_mujoco_simulation
    return observe(m, d, true);
}

void MjIdpSim::state(std::array<double, 3>& qpos, std::array<double, 3>& qvel) const {
    for (int i = 0; i < 3; i++) { qpos[i] = d->qpos[i]; qvel[i] = d->qvel[i]; }
}

} // namespace neat
