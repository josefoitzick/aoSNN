#include "neat/mujoco_dmc.hpp"
#include "neat/mujoco_gym.hpp"
#include <mujoco/mujoco.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
namespace neat {
double dmcTolerance(double x, double lo, double hi, double margin, double value_at_margin, bool quadratic) {
    bool in = lo <= x && x <= hi;
    if (margin == 0) return in ? 1.0 : 0.0;
    if (in) return 1.0;
    double dd = (x < lo ? lo - x : x - hi) / margin;
    if (quadratic) { double scale = std::sqrt(1 - value_at_margin), sx = dd * scale; return std::fabs(sx) < 1 ? 1 - sx * sx : 0.0; }
    double scale = std::sqrt(-2 * std::log(value_at_margin)); return std::exp(-0.5 * (dd * scale) * (dd * scale));
}
DmcSim::DmcSim(const std::string& xml, int n_sub_steps) : n_sub(n_sub_steps > 0 ? n_sub_steps : 1) {
    const mjModel* shared = MjGymSim::model(xml);                 // carga única (sólo lectura)
    thread_local std::map<std::string, std::pair<mjModel*, mjData*>> td;
    auto it = td.find(xml);
    if (it == td.end()) { mjModel* mc = mj_copyModel(nullptr, shared); it = td.emplace(xml, std::make_pair(mc, mj_makeData(mc))).first; }
    m = it->second.first; d = it->second.second;
}
void DmcSim::forwardNoActuation() { int save = m->opt.disableflags; m->opt.disableflags |= mjDSBL_ACTUATION; mj_forward(m, d); m->opt.disableflags = save; }
void DmcSim::resetData() { mj_resetData(m, d); forwardNoActuation(); }
void DmcSim::step(const std::vector<double>& c) {
    for (int i = 0; i < m->nu; i++) d->ctrl[i] = c[i];
    if (m->opt.integrator != mjINT_RK4) { mj_step2(m, d); for (int k = 1; k < n_sub; k++) mj_step(m, d); }
    else for (int k = 0; k < n_sub; k++) mj_step(m, d);
    mj_step1(m, d);
}
int DmcSim::nq() const { return m->nq; } int DmcSim::nv() const { return m->nv; } int DmcSim::nu() const { return m->nu; } double DmcSim::timestep() const { return m->opt.timestep; }
double DmcSim::qpos(int i) const { return d->qpos[i]; } double DmcSim::qvel(int i) const { return d->qvel[i]; } double DmcSim::ctrl(int i) const { return d->ctrl[i]; }
void DmcSim::setQpos(int i, double v) { d->qpos[i] = v; } void DmcSim::setQvel(int i, double v) { d->qvel[i] = v; }
int DmcSim::bodyId(const char* n) const { return mj_name2id(m, mjOBJ_BODY, n); } int DmcSim::geomId(const char* n) const { return mj_name2id(m, mjOBJ_GEOM, n); }
int DmcSim::siteId(const char* n) const { return mj_name2id(m, mjOBJ_SITE, n); } int DmcSim::ncon() const { return d->ncon; }
double DmcSim::bodyXpos(int b, int k) const { return d->xpos[3 * b + k]; } double DmcSim::siteXpos(int s, int k) const { return d->site_xpos[3 * s + k]; } double DmcSim::siteSize(int s, int k) const { return m->site_size[3 * s + k]; }
double DmcSim::bodyXmat(int b, int k) const { return d->xmat[9 * b + k]; } double DmcSim::geomXpos(int g, int k) const { return d->geom_xpos[3 * g + k]; }
double* DmcSim::geomPos(int g) { return m->geom_pos + 3 * g; } double* DmcSim::geomSize(int g) { return m->geom_size + 3 * g; } double* DmcSim::wrapPrm(int k) { return m->wrap_prm + k; }
int DmcSim::nbody() const { return m->nbody; } double DmcSim::bodyXipos(int b, int k) const { return d->xipos[3 * b + k]; }
int DmcSim::sensorAdr(const char* n) const { int id = mj_name2id(m, mjOBJ_SENSOR, n); return id < 0 ? -1 : m->sensor_adr[id]; }
double DmcSim::sensorData(int adr) const { return d->sensordata[adr]; }
int DmcSim::njnt() const { return m->njnt; } int DmcSim::jntType(int j) const { return m->jnt_type[j]; } bool DmcSim::jntLimited(int j) const { return m->jnt_limited[j] != 0; }
double DmcSim::jntRange(int j, int k) const { return m->jnt_range[2 * j + k]; } int DmcSim::jntQposAdr(int j) const { return m->jnt_qposadr[j]; }

// ---- cartpole
DmcCartpole::DmcCartpole(bool su, bool sp) : DmcSim("dmc/cartpole.xml", 1), swing_up(su), sparse(sp) { b_pole = bodyId("pole_1"); }
void DmcCartpole::initialize(const std::vector<double>& qp, const std::vector<double>& qv) {
    resetData(); for (int i = 0; i < nq(); i++) setQpos(i, qp[i]); for (int i = 0; i < nv(); i++) setQvel(i, qv[i]); forwardNoActuation();
}
DmcObs DmcCartpole::observe() const { DmcObs o; o.s = { qpos(0), bodyXmat(b_pole, 8), bodyXmat(b_pole, 2), qvel(0), qvel(1) }; return o; }
double DmcCartpole::reward() const {
    double x = qpos(0), cz = bodyXmat(b_pole, 8);
    if (sparse) return dmcTolerance(x, -.25, .25, 0) * dmcTolerance(cz, .995, 1, 0);
    double upright = (cz + 1) / 2;
    double centered = (1 + dmcTolerance(x, 0, 0, 2)) / 2;
    double small_control = (4 + dmcTolerance(ctrl(0), 0, 0, 1, 0.0, true)) / 5;
    double small_velocity = (1 + dmcTolerance(qvel(1), 0, 0, 5)) / 2;
    return upright * small_control * small_velocity * centered;
}
// ---- point_mass
DmcPointMass::DmcPointMass(bool hard) : DmcSim("dmc/point_mass.xml", 1), randomize_gains(hard) { g_mass = geomId("pointmass"); g_target = geomId("target"); }
void DmcPointMass::initialize(const std::vector<double>& qp, const std::vector<double>& gains) {
    resetData();
    if (randomize_gains && gains.size() == 4) for (int k = 0; k < 4; k++) *wrapPrm(k) = gains[k];
    for (int i = 0; i < nq(); i++) setQpos(i, qp[i]); forwardNoActuation();
}
DmcObs DmcPointMass::observe() const { DmcObs o; o.s = { qpos(0), qpos(1), qvel(0), qvel(1) }; return o; }
double DmcPointMass::reward() const {
    double dx = geomXpos(g_target, 0) - geomXpos(g_mass, 0), dy = geomXpos(g_target, 1) - geomXpos(g_mass, 1), dz = geomXpos(g_target, 2) - geomXpos(g_mass, 2);
    double dist = std::sqrt(dx * dx + dy * dy + dz * dz), ts = m->geom_size[3 * g_target];
    double near = dmcTolerance(dist, 0, ts, ts);
    double cr = 0; for (int i = 0; i < nu(); i++) cr += dmcTolerance(ctrl(i), 0, 0, 1, 0.0, true); cr /= nu();
    return near * (cr + 4) / 5;
}
// ---- reacher
DmcReacher::DmcReacher(bool hard) : DmcSim("dmc/reacher.xml", 1), target_size(hard ? .015 : .05) { g_finger = geomId("finger"); g_target = geomId("target"); }
void DmcReacher::initialize(const std::vector<double>& qp, double tx, double ty) {
    resetData(); geomSize(g_target)[0] = target_size; geomPos(g_target)[0] = tx; geomPos(g_target)[1] = ty;
    for (int i = 0; i < nq(); i++) setQpos(i, qp[i]); forwardNoActuation();
}
DmcObs DmcReacher::observe() const {
    DmcObs o; o.s = { qpos(0), qpos(1), geomXpos(g_target, 0) - geomXpos(g_finger, 0), geomXpos(g_target, 1) - geomXpos(g_finger, 1), qvel(0), qvel(1) }; return o;
}
double DmcReacher::reward() const {
    double dx = geomXpos(g_target, 0) - geomXpos(g_finger, 0), dy = geomXpos(g_target, 1) - geomXpos(g_finger, 1);
    double radii = m->geom_size[3 * g_target] + m->geom_size[3 * g_finger];
    return dmcTolerance(std::sqrt(dx * dx + dy * dy), 0, radii, 0);
}

// ---- ball_in_cup
DmcBallInCup::DmcBallInCup() : DmcSim("dmc/ball_in_cup.xml", 10) { b_ball = bodyId("ball"); s_target = siteId("target"); g_ball = geomId("ball"); }
bool DmcBallInCup::initialize(double bx, double bz) {
    resetData(); setQpos(2, bx); setQpos(3, bz); forwardNoActuation(); return ncon() == 0;
}
DmcObs DmcBallInCup::observe() const { DmcObs o; for (int i = 0; i < 4; i++) o.s.push_back(qpos(i)); for (int i = 0; i < 4; i++) o.s.push_back(qvel(i)); return o; }
double DmcBallInCup::reward() const {
    double dx = std::fabs(siteXpos(s_target, 0) - bodyXpos(b_ball, 0)), dz = std::fabs(siteXpos(s_target, 2) - bodyXpos(b_ball, 2));
    double bs = m->geom_size[3 * g_ball];
    return (dx < siteSize(s_target, 0) - bs && dz < siteSize(s_target, 2) - bs) ? 1.0 : 0.0;
}
// ---- hopper stand
DmcHopper::DmcHopper() : DmcSim("dmc/hopper.xml", 4) { b_torso = bodyId("torso"); b_foot = bodyId("foot"); s_toe = sensorAdr("touch_toe"); s_heel = sensorAdr("touch_heel"); }
void DmcHopper::initialize(const std::vector<double>& qp) { resetData(); for (int i = 0; i < nq(); i++) setQpos(i, qp[i]); forwardNoActuation(); }
double DmcHopper::height() const { return bodyXipos(b_torso, 2) - bodyXipos(b_foot, 2); }
DmcObs DmcHopper::observe() const {
    DmcObs o; for (int i = 1; i < nq(); i++) o.s.push_back(qpos(i)); for (int i = 0; i < nv(); i++) o.s.push_back(qvel(i));
    o.s.push_back(std::log1p(sensorData(s_toe))); o.s.push_back(std::log1p(sensorData(s_heel))); return o;
}
double DmcHopper::reward() const {
    double standing = dmcTolerance(height(), 0.6, 2, 0);
    double sc = 0; for (int i = 0; i < nu(); i++) sc += dmcTolerance(ctrl(i), 0, 0, 1, 0.0, true); sc /= nu();
    return standing * (sc + 4) / 5;
}
// ---- walker stand
DmcWalker::DmcWalker() : DmcSim("dmc/walker.xml", 10) { b_torso = bodyId("torso"); }
void DmcWalker::initialize(const std::vector<double>& qp) { resetData(); for (int i = 0; i < nq(); i++) setQpos(i, qp[i]); forwardNoActuation(); }
double DmcWalker::height() const { return bodyXpos(b_torso, 2); }
DmcObs DmcWalker::observe() const {
    DmcObs o; for (int b = 1; b < nbody(); b++) { o.s.push_back(bodyXmat(b, 0)); o.s.push_back(bodyXmat(b, 2)); }
    o.s.push_back(height()); for (int i = 0; i < nv(); i++) o.s.push_back(qvel(i)); return o;
}
double DmcWalker::reward() const {
    double standing = dmcTolerance(height(), 1.2, 1e300, 0.6);
    double upright = (1 + bodyXmat(b_torso, 8)) / 2;
    return (3 * standing + upright) / 4;
}
}
