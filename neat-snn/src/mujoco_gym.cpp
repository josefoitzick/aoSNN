#include "neat/mujoco_gym.hpp"
#include <mujoco/mujoco.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <mutex>
#include <sys/stat.h>
#ifndef NEAT_SOURCE_DIR
#define NEAT_SOURCE_DIR "."
#endif
namespace neat {
namespace {
bool exists(const std::string& p) { struct stat st; return ::stat(p.c_str(), &st) == 0; }
std::mutex g_mu; std::map<std::string, mjModel*> g_models;
}
const mjModel_* MjGymSim::model(const std::string& xml) {
    std::lock_guard<std::mutex> lk(g_mu);
    auto it = g_models.find(xml); if (it != g_models.end()) return it->second;
    std::string c[] = { "data/mujoco/" + xml, std::string(NEAT_SOURCE_DIR) + "/data/mujoco/" + xml };
    for (const auto& p : c) {
        if (!exists(p)) continue;
        char err[512] = {0}; mjModel* mm = mj_loadXML(p.c_str(), nullptr, err, sizeof err);
        if (!mm) { std::fprintf(stderr, "mj_loadXML(%s): %s\n", p.c_str(), err); std::abort(); }
        g_models[xml] = mm; return mm;
    }
    std::fprintf(stderr, "no se encuentra data/mujoco/%s\n", xml.c_str()); std::abort();
}
MjGymSim::MjGymSim(const std::string& xml, int fs) : m(model(xml)), frame_skip(fs > 0 ? fs : 1) {
    thread_local std::map<const mjModel*, mjData*> td;
    auto it = td.find(m); if (it == td.end()) it = td.emplace(m, mj_makeData(const_cast<mjModel*>(m))).first;
    d = it->second;
}
int MjGymSim::nq() const { return m->nq; } int MjGymSim::nv() const { return m->nv; } int MjGymSim::nu() const { return m->nu; }
double MjGymSim::dt() const { return m->opt.timestep * frame_skip; }
std::vector<double> MjGymSim::qposVec() const { return std::vector<double>(d->qpos, d->qpos + m->nq); }
void MjGymSim::setState(const std::vector<double>& qpos, const std::vector<double>& qvel) {
    mj_resetData(m, d); for (int i = 0; i < m->nq; i++) d->qpos[i] = qpos[i]; for (int i = 0; i < m->nv; i++) d->qvel[i] = qvel[i]; mj_forward(m, d);
}
void MjGymSim::initState(std::vector<double>& qpos, std::vector<double>& qvel) const {
    qpos.assign(m->qpos0, m->qpos0 + m->nq); qvel.assign(m->nv, 0.0);
}
void MjGymSim::stepRaw(const std::vector<double>& ctrl) {
    for (int i = 0; i < m->nu; i++) d->ctrl[i] = std::max(m->actuator_ctrlrange[2 * i], std::min(m->actuator_ctrlrange[2 * i + 1], ctrl[i]));
    for (int i = 0; i < frame_skip; i++) mj_step(m, d);
    mj_rnePostConstraint(m, d);
}
double MjGymSim::qpos(int i) const { return d->qpos[i]; } double MjGymSim::qvel(int i) const { return d->qvel[i]; }

// ---- InvertedPendulum-v5
static MjIpObs ipObserve(const MjIpSim& s, bool after) {
    MjIpObs o; o.s = { s.qpos(0), s.qpos(1), s.qvel(0), s.qvel(1) };
    if (after) { bool fin = true; for (double v : o.s) if (!std::isfinite(v)) fin = false; o.terminated = !fin || std::fabs(o.s[1]) > 0.2; o.reward = o.terminated ? 0.0 : 1.0; }
    return o;
}
MjIpObs MjIpSim::reset(const std::vector<double>& qpos, const std::vector<double>& qvel) { setState(qpos, qvel); return ipObserve(*this, false); }
MjIpObs MjIpSim::step(double ctrl) { stepRaw({ ctrl }); return ipObserve(*this, true); }

// ---- Swimmer-v5
static void swObserve(const MjSwimmerSim& s, MjSwimmerObs& o) {
    o.s.clear(); for (int i = 2; i < s.nq(); i++) o.s.push_back(s.qpos(i)); for (int i = 0; i < s.nv(); i++) o.s.push_back(s.qvel(i));
}
MjSwimmerObs MjSwimmerSim::reset(const std::vector<double>& qpos, const std::vector<double>& qvel) { setState(qpos, qvel); MjSwimmerObs o; swObserve(*this, o); return o; }
MjSwimmerObs MjSwimmerSim::step(const std::vector<double>& ctrl) {
    double x0 = qpos(0); stepRaw(ctrl); MjSwimmerObs o; swObserve(*this, o);
    o.x_velocity = (qpos(0) - x0) / dt();
    double cc = 0; for (double c : ctrl) { double v = std::max(-1.0, std::min(1.0, c)); cc += v * v; }
    o.reward = o.x_velocity - CTRL_COST * cc; o.terminated = false; return o;
}

// ---- HalfCheetah-v5
static void hcObserve(const MjHalfCheetahSim& s, MjHalfCheetahObs& o) {
    o.s.clear(); for (int i = 1; i < s.nq(); i++) o.s.push_back(s.qpos(i)); for (int i = 0; i < s.nv(); i++) o.s.push_back(s.qvel(i));
}
MjHalfCheetahObs MjHalfCheetahSim::reset(const std::vector<double>& qpos, const std::vector<double>& qvel) { setState(qpos, qvel); MjHalfCheetahObs o; hcObserve(*this, o); return o; }
MjHalfCheetahObs MjHalfCheetahSim::step(const std::vector<double>& ctrl) {
    double x0 = qpos(0); stepRaw(ctrl); MjHalfCheetahObs o; hcObserve(*this, o);
    o.x_velocity = (qpos(0) - x0) / dt();
    double cc = 0; for (double c : ctrl) { double v = std::max(-1.0, std::min(1.0, c)); cc += v * v; }
    o.reward = o.x_velocity - CTRL_COST * cc; o.terminated = false; return o;
}

// ---- Reacher-v5
MjReacherSim::MjReacherSim(int fs) : MjGymSim("reacher.xml", fs) {
    b_tip = mj_name2id(m, mjOBJ_BODY, "fingertip"); b_target = mj_name2id(m, mjOBJ_BODY, "target");
}
void MjReacherSim::observe(MjReacherObs& o) const {
    o.s.clear();
    o.s.push_back(std::cos(qpos(0))); o.s.push_back(std::cos(qpos(1)));
    o.s.push_back(std::sin(qpos(0))); o.s.push_back(std::sin(qpos(1)));
    o.s.push_back(qpos(2)); o.s.push_back(qpos(3));
    o.s.push_back(qvel(0)); o.s.push_back(qvel(1));
    double dx = d->xpos[3 * b_tip] - d->xpos[3 * b_target], dy = d->xpos[3 * b_tip + 1] - d->xpos[3 * b_target + 1], dz = d->xpos[3 * b_tip + 2] - d->xpos[3 * b_target + 2];
    o.s.push_back(dx); o.s.push_back(dy); o.dist = std::sqrt(dx * dx + dy * dy + dz * dz);
}
MjReacherObs MjReacherSim::reset(const std::vector<double>& qp, const std::vector<double>& qv) { setState(qp, qv); MjReacherObs o; observe(o); return o; }
MjReacherObs MjReacherSim::step(const std::vector<double>& ctrl) {
    stepRaw(ctrl); MjReacherObs o; observe(o);
    double cc = 0; for (double c : ctrl) { double v = std::max(-1.0, std::min(1.0, c)); cc += v * v; }
    o.reward = -o.dist - CTRL_COST * cc; o.terminated = false; return o;
}

// ---- Pusher-v5
MjPusherSim::MjPusherSim(int fs) : MjGymSim("pusher_v5.xml", fs) {
    b_tip = mj_name2id(m, mjOBJ_BODY, "tips_arm"); b_obj = mj_name2id(m, mjOBJ_BODY, "object"); b_goal = mj_name2id(m, mjOBJ_BODY, "goal");
}
void MjPusherSim::observe(MjPusherObs& o) const {
    o.s.clear();
    for (int i = 0; i < 7; i++) o.s.push_back(qpos(i));
    for (int i = 0; i < 7; i++) o.s.push_back(qvel(i));
    for (int b : { b_tip, b_obj, b_goal }) for (int j = 0; j < 3; j++) o.s.push_back(d->xpos[3 * b + j]);
    double n2 = 0, d2 = 0;
    for (int j = 0; j < 3; j++) { double a = o.s[17 + j] - o.s[14 + j], b = o.s[17 + j] - o.s[20 + j]; n2 += a * a; d2 += b * b; }
    o.near = std::sqrt(n2); o.dist = std::sqrt(d2);
}
MjPusherObs MjPusherSim::reset(const std::vector<double>& qp, const std::vector<double>& qv) { setState(qp, qv); MjPusherObs o; observe(o); return o; }
MjPusherObs MjPusherSim::step(const std::vector<double>& ctrl) {
    stepRaw(ctrl); MjPusherObs o; observe(o);
    double cc = 0; for (double c : ctrl) cc += c * c;
    o.reward = -DIST_W * o.dist - CTRL_W * cc - NEAR_W * o.near; o.terminated = false; return o;
}
}

