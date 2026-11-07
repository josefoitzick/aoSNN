#include "scene.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <filesystem>

namespace evoviz {

CamPreset camPreset(const std::string& model) {
    if (model == "hopper.xml")                   return {3.2, 0.9, -12, 90, 1.0};
    if (model == "walker2d.xml")                 return {3.8, 0.9, -12, 90, 1.1};
    if (model == "half_cheetah.xml")             return {4.2, 0.35, -12, 90, 1.4};
    if (model == "ant.xml")                      return {7.0, 0.3, -30, 120, 3.0};
    if (model == "inverted_double_pendulum.xml") return {3.4, 0.55, -6, 90, 1.0};
    if (model == "inverted_pendulum.xml")        return {2.6, 0.3, -8, 90, 1.2};
    if (model == "swimmer.xml")                  return {3.5, 0.0, -70, 90, 1.5};
    return {4.0, 0.5, -15, 90, 1.5};
}

void rootXY(const std::string& model, const std::vector<double>& q, double& x, double& y) {
    x = q.empty() ? 0.0 : q[0];
    y = (model == "ant.xml" && q.size() > 1) ? q[1] : 0.0;
}

static void blend(float* rgba, float r, float g, float b, float a) {
    rgba[0] = rgba[0] * (1 - a) + r * a; rgba[1] = rgba[1] * (1 - a) + g * a; rgba[2] = rgba[2] * (1 - a) + b * a;
}

void Scene::freeAll() {
    if (ctx_ok) { mjr_freeContext(&con); ctx_ok = false; }
    if (scn_ok) { mjv_freeScene(&scn); scn_ok = false; }
    for (auto* d : datas) mj_deleteData(d);
    datas.clear();
    if (m) { mj_deleteModel(m); m = nullptr; }
    xml.clear();
}

bool Scene::load(const std::string& root, const std::string& model, int n_robots, std::string& err) {
    n_robots = std::max(1, n_robots);
    if (model != xml) {
        freeAll();
        std::string path = (std::filesystem::path(root) / "data" / "mujoco" / model).string();
        char e[512] = {0};
        m = mj_loadXML(path.c_str(), nullptr, e, sizeof e);
        if (!m) { err = std::string("mj_loadXML: ") + e; return false; }
        xml = model;
        // Escena más clara que la de la librería y piso 60x más grande (robots que avanzan cientos de metros)
        for (int i = 0; i < 3; i++) { m->vis.headlight.ambient[i] = 0.35f; m->vis.headlight.diffuse[i] = 0.65f; }
        for (int g = 0; g < m->ngeom; g++) {
            if (m->geom_type[g] == mjGEOM_PLANE && m->geom_bodyid[g] == 0 && m->geom_size[3 * g] > 0) {
                m->geom_size[3 * g] *= 60; m->geom_size[3 * g + 1] *= 60;
                int mat = m->geom_matid[g];
                if (mat >= 0 && !m->mat_texuniform[mat]) { m->mat_texrepeat[2 * mat] *= 60; m->mat_texrepeat[2 * mat + 1] *= 60; }
            }
        }
        m->vis.global.offwidth = std::max(m->vis.global.offwidth, 1920);
        m->vis.global.offheight = std::max(m->vis.global.offheight, 1080);
        mjv_defaultOption(&opt); mjv_defaultPerturb(&pert); mjv_defaultFreeCamera(m, &cam);
        mjv_defaultScene(&scn); mjv_makeScene(m, &scn, 2000 + 200 * n_robots); scn_ok = true;
        cam_init = false;
    } else if (scn_ok && scn.maxgeom < 2000 + 200 * n_robots) {
        mjv_freeScene(&scn); mjv_defaultScene(&scn); mjv_makeScene(m, &scn, 2000 + 200 * n_robots);
    }
    while (static_cast<int>(datas.size()) < n_robots) datas.push_back(mj_makeData(m));
    return true;
}

void Scene::makeContext() {
    if (!m) return;
    if (ctx_ok) mjr_freeContext(&con);
    mjr_defaultContext(&con);
    mjr_makeContext(m, &con, mjFONTSCALE_150);
    ctx_ok = true;
}

void Scene::frame(const std::vector<const Trajectory*>& trs, double t, bool tint_groups, double lane_override) {
    if (!m || trs.empty()) return;
    const size_t n = std::min(trs.size(), datas.size());
    CamPreset cp = camPreset(xml);
    const double lane = lane_override > 0 ? lane_override : cp.lane;
    lanes_y.resize(n); anchor_x.resize(n); anchor_y.resize(n); anchor_z.resize(n);
    std::vector<double> xs; xs.reserve(n);
    std::vector<bool> ended(n);
    int groups_seen = 0; { std::vector<int> gs; for (auto* tr : trs) if (std::find(gs.begin(), gs.end(), tr->group) == gs.end()) gs.push_back(tr->group); groups_seen = static_cast<int>(gs.size()); }
    for (size_t i = 0; i < n; i++) {
        const Trajectory* tr = trs[i];
        lanes_y[i] = n > 1 ? (static_cast<double>(i) - (n - 1) / 2.0) * lane : 0.0;
        const auto& q = tr->at(t);
        ended[i] = tr->ended(t);
        mjData* d = datas[i];
        mj_resetData(m, d);
        for (int k = 0; k < m->nq && k < static_cast<int>(q.size()); k++) d->qpos[k] = q[k];
        mj_kinematics(m, d);
        double rx, ry; rootXY(xml, q, rx, ry);
        xs.push_back(rx);
        anchor_x[i] = rx; anchor_y[i] = ry + lanes_y[i];
        double top = 0; for (int b = 1; b < m->nbody; b++) top = std::max(top, d->xpos[3 * b + 2]);
        anchor_z[i] = top + 0.25;
    }
    // Cámara: sigue los percentiles 20–80 de x (suavizado), mira al centro de las pistas
    std::sort(xs.begin(), xs.end());
    double lo = xs[static_cast<size_t>(0.2 * (xs.size() - 1))], hi = xs[static_cast<size_t>(0.8 * (xs.size() - 1))];
    double span = (n - 1) * lane;
    double target_x = 0.5 * (lo + hi), target_dist = (cp.dist0 + 1.05 * span + 0.7 * (hi - lo)) * user_zoom;
    double ty = 0; if (n == 1) { double rx, ry; rootXY(xml, trs[0]->at(t), rx, ry); ty = ry; }
    if (!cam_init) { cx = target_x; cdist = target_dist; cz = ty; cam_init = true; }
    const double k = 0.08;
    cx += k * (target_x - cx); cdist += k * (target_dist - cdist); cz += k * (ty - cz);
    cam.type = mjCAMERA_FREE;
    cam.lookat[0] = cx; cam.lookat[1] = cz; cam.lookat[2] = cp.zlook;
    cam.distance = cdist;
    cam.azimuth = cp.azim + user_azim;
    cam.elevation = (n > 1 ? std::min(cp.elev, -22.0) : cp.elev) + user_elev;
    fovy = n > 1 ? 30.0 : 45.0;
    m->vis.global.fovy = static_cast<float>(fovy);

    // Geometría: robot 0 con todo (piso incluido), el resto sólo lo dinámico; luego desplazar y teñir cada pista
    mjv_updateScene(m, datas[0], &opt, &pert, &cam, mjCAT_ALL, &scn);
    std::vector<int> start(n + 1); start[0] = 0; start[1] = scn.ngeom;
    for (size_t i = 1; i < n; i++) { mjv_addGeoms(m, datas[i], &opt, &pert, mjCAT_DYNAMIC, &scn); start[i + 1] = scn.ngeom; }
    for (size_t i = 0; i < n; i++) {
        const Group& g = groupAt(trs[i]->group);
        for (int j = start[i]; j < start[i + 1]; j++) {
            mjvGeom& geom = scn.geoms[j];
            if (geom.category != mjCAT_DYNAMIC) continue;     // piso y luces: sin desplazar
            geom.pos[1] += static_cast<float>(lanes_y[i]);
            if (ended[i]) blend(geom.rgba, 0.45f, 0.45f, 0.45f, 0.8f);
            else if (tint_groups && groups_seen > 1) blend(geom.rgba, g.rgb[0], g.rgb[1], g.rgb[2], 0.55f);
        }
    }
}

void Scene::render(int x, int y, int w, int h) {
    if (!ctx_ok || !scn_ok) return;
    mjrRect vp{x, y, w, h};
    mjr_render(vp, &scn, &con);
}

void Scene::readPixels(std::vector<unsigned char>& rgb, int x, int y, int w, int h) {
    rgb.resize(static_cast<size_t>(w) * h * 3);
    mjrRect vp{x, y, w, h};
    mjr_readPixels(rgb.data(), nullptr, vp, &con);
}

bool Scene::project(const double p[3], int w, int h, float& sx, float& sy) const {
    if (!scn_ok) return false;
    mjtNum head[3], fwd[3], up[3];
    mjv_cameraInModel(head, fwd, up, &scn);
    mjtNum right[3] = {fwd[1] * up[2] - fwd[2] * up[1], fwd[2] * up[0] - fwd[0] * up[2], fwd[0] * up[1] - fwd[1] * up[0]};
    mjtNum rel[3] = {p[0] - head[0], p[1] - head[1], p[2] - head[2]};
    double z = rel[0] * fwd[0] + rel[1] * fwd[1] + rel[2] * fwd[2];
    if (z <= 0.05) return false;
    double px = (rel[0] * right[0] + rel[1] * right[1] + rel[2] * right[2]) / z;
    double py = (rel[0] * up[0] + rel[1] * up[1] + rel[2] * up[2]) / z;
    double tanv = std::tan(fovy * M_PI / 360.0), aspect = static_cast<double>(w) / h;
    sx = static_cast<float>((px / (tanv * aspect) * 0.5 + 0.5) * w);
    sy = static_cast<float>((0.5 - py / tanv * 0.5) * h);
    return true;
}

void Scene::robotAnchor(size_t i, double out[3]) const {
    if (i >= anchor_x.size()) { out[0] = out[1] = out[2] = 0; return; }
    out[0] = anchor_x[i]; out[1] = anchor_y[i]; out[2] = anchor_z[i];
}

} // namespace evoviz
