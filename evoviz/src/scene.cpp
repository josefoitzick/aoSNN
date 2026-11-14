#include "scene.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>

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

// Aspecto de la escena (sólo el modelo de dibujo; la física de los episodios usa el XML original sin tocar):
// cielo en degradé oscuro, piso con grilla de 1 m, robots lisos sin la textura moteada de la librería.
static std::string restyleXml(std::string xml) {
    // fuera el skybox de la librería (sólo puede haber uno)
    for (size_t p = xml.find("<texture"); p != std::string::npos; p = xml.find("<texture", p)) {
        const size_t e = xml.find("/>", p); if (e == std::string::npos) break;
        if (xml.substr(p, e - p).find("skybox") != std::string::npos) xml.erase(p, e + 2 - p);
        else p = e;
    }
    const std::string assets =
        "<asset>"
        "<texture name=\"evz_sky\" type=\"skybox\" builtin=\"gradient\" rgb1=\"0.07 0.13 0.22\" rgb2=\"0.012 0.016 0.026\" width=\"256\" height=\"1536\"/>"
        "<texture name=\"evz_grid\" type=\"2d\" builtin=\"flat\" rgb1=\"0.12 0.13 0.16\" width=\"512\" height=\"512\"/>"
        "<material name=\"evz_floor\" texture=\"evz_grid\" texrepeat=\"1 1\" reflectance=\"0.10\" specular=\"0.15\" shininess=\"0.2\"/>"
        "</asset>";
    const size_t end = xml.rfind("</mujoco>");
    if (end != std::string::npos) xml.insert(end, assets);
    return xml;
}

static void paintGrid(mjModel* m, int tex) {
    const int w = m->tex_width[tex], h = m->tex_height[tex], nc = m->tex_nchannel[tex];
    mjtByte* px = m->tex_data + m->tex_adr[tex];
    const int cell = w / 2;                                   // la textura cubre 2 m x 2 m: celdas de 1 m
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        const bool odd = ((x / cell) + (y / cell)) % 2;
        float c[3] = {odd ? 0.060f : 0.072f, odd ? 0.078f : 0.092f, odd ? 0.110f : 0.128f};
        const int dx = std::min(x % cell, cell - x % cell), dy = std::min(y % cell, cell - y % cell);
        const float d = static_cast<float>(std::min(dx, dy));
        const float t = d < 1.f ? 1.f : d < 3.f ? (3.f - d) / 2.f : 0.f;      // línea de ~1.5 cm con borde suave
        const float line[3] = {0.16f, 0.40f, 0.72f};
        for (int k = 0; k < 3 && k < nc; k++) px[(static_cast<size_t>(y) * w + x) * nc + k] = static_cast<mjtByte>(255.f * (c[k] * (1 - t) + line[k] * t));
    }
}

bool Scene::load(const std::string& root, const std::string& model, int n_robots, std::string& err) {
    n_robots = std::max(1, n_robots);
    if (model != xml) {
        freeAll();
        const std::string path = (std::filesystem::path(root) / "data" / "mujoco" / model).string();
        char e[512] = {0};
        {   // primero con el retoque visual desde memoria; si algo falla, el XML tal cual
            std::ifstream f(path, std::ios::binary);
            std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
            if (!text.empty()) {
                const std::string styled = restyleXml(text);
                mjVFS vfs; mj_defaultVFS(&vfs);
                if (mj_addBufferVFS(&vfs, "evz_model.xml", styled.data(), static_cast<int>(styled.size())) == 0) m = mj_loadXML("evz_model.xml", &vfs, e, sizeof e);
                mj_deleteVFS(&vfs);
            }
        }
        if (!m) m = mj_loadXML(path.c_str(), nullptr, e, sizeof e);
        if (!m) { err = std::string("mj_loadXML: ") + e; return false; }
        xml = model;
        for (int i = 0; i < 3; i++) { m->vis.headlight.ambient[i] = 0.48f; m->vis.headlight.diffuse[i] = 0.58f; m->vis.headlight.specular[i] = 0.10f; }
        const float haze[4] = {0.030f, 0.045f, 0.075f, 1.f};
        for (int i = 0; i < 4; i++) m->vis.rgba.haze[i] = haze[i];
        m->vis.quality.shadowsize = quality >= 2 ? 4096 : 2048;
        const int grid = mj_name2id(m, mjOBJ_TEXTURE, "evz_grid"), floor_mat = mj_name2id(m, mjOBJ_MATERIAL, "evz_floor");
        if (grid >= 0) paintGrid(m, grid);
        for (int g = 0; g < m->ngeom; g++) {
            float* rgba = m->geom_rgba + 4 * g;
            if (m->geom_type[g] == mjGEOM_PLANE && m->geom_bodyid[g] == 0) {
                // piso 60x más grande (robots que avanzan cientos de metros), con la grilla de 1 m
                if (m->geom_size[3 * g] > 0) { m->geom_size[3 * g] *= 60; m->geom_size[3 * g + 1] *= 60; }
                if (floor_mat >= 0) {
                    m->geom_matid[g] = floor_mat; rgba[0] = rgba[1] = rgba[2] = rgba[3] = 1.f;
                    m->mat_texrepeat[2 * floor_mat] = static_cast<float>(m->geom_size[3 * g]);          // mosaico de 2 m
                    m->mat_texrepeat[2 * floor_mat + 1] = static_cast<float>(m->geom_size[3 * g + 1]);
                }
                if (model == "inverted_double_pendulum.xml" || model == "inverted_pendulum.xml") m->geom_pos[3 * g + 2] = -0.13;   // el piso de la librería queda 3 m abajo
            } else if (m->geom_bodyid[g] == 0) {
                m->geom_matid[g] = -1; rgba[0] = 0.22f; rgba[1] = 0.27f; rgba[2] = 0.34f; rgba[3] = 1.f;      // riel y otros fijos
            } else {
                m->geom_matid[g] = -1; rgba[0] = 0.80f; rgba[1] = 0.82f; rgba[2] = 0.86f; rgba[3] = 1.f;      // cuerpo del robot: liso, lo tiñe el brazo
            }
        }
        m->vis.global.offwidth = std::max(m->vis.global.offwidth, 1920);
        m->vis.global.offheight = std::max(m->vis.global.offheight, 1080);
        mjv_defaultOption(&opt); mjv_defaultPerturb(&pert); mjv_defaultFreeCamera(m, &cam);
        mjv_defaultScene(&scn); mjv_makeScene(m, &scn, 2500 + 300 * n_robots); scn_ok = true;
        cam_init = false;
    } else if (scn_ok && scn.maxgeom < 2500 + 300 * n_robots) {
        mjv_freeScene(&scn); mjv_defaultScene(&scn); mjv_makeScene(m, &scn, 2500 + 300 * n_robots);
    }
    while (static_cast<int>(datas.size()) < n_robots) datas.push_back(mj_makeData(m));
    return true;
}

void Scene::setQuality(int q) {
    q = std::max(0, std::min(2, q));
    if (q == quality) return;
    const bool remake = (q >= 2) != (quality >= 2);      // cambia el tamaño del mapa de sombras
    quality = q;
    if (m) { m->vis.quality.shadowsize = q >= 2 ? 4096 : 2048; if (remake && ctx_ok) makeContext(); }
}

void Scene::makeContext() {
    if (!m) return;
    if (ctx_ok) mjr_freeContext(&con);
    mjr_defaultContext(&con);
    mjr_makeContext(m, &con, mjFONTSCALE_150);
    ctx_ok = true;
}

static bool locomotion(const std::string& model) {
    return model == "hopper.xml" || model == "walker2d.xml" || model == "half_cheetah.xml" || model == "ant.xml" || model == "swimmer.xml";
}

void Scene::frame(const std::vector<const Trajectory*>& trs, double t, bool tint_groups, const SceneView& view) {
    if (!m || trs.empty()) return;
    const size_t n = std::min(trs.size(), datas.size());
    CamPreset cp = camPreset(xml);
    const double lane = view.lane_override > 0 ? view.lane_override : cp.lane;
    lanes_y.resize(n); anchor_x.resize(n); anchor_y.resize(n); anchor_z.resize(n);
    std::vector<double> xs; xs.reserve(n);
    std::vector<bool> ended(n);
    int n_lanes = 1; bool shared = false;
    for (size_t i = 0; i < n; i++) { int li = trs[i]->lane >= 0 ? trs[i]->lane : static_cast<int>(i); n_lanes = std::max(n_lanes, li + 1); if (trs[i]->lane >= 0) shared = true; }
    if (!shared) n_lanes = static_cast<int>(n);
    double ymin = 1e300, ymax = -1e300;
    for (size_t i = 0; i < n; i++) {
        const Trajectory* tr = trs[i];
        const int li = tr->lane >= 0 ? tr->lane : static_cast<int>(i);
        lanes_y[i] = n_lanes > 1 ? (static_cast<double>(li) - (n_lanes - 1) / 2.0) * lane : 0.0;
        const auto& q = tr->at(t);
        ended[i] = tr->ended(t);
        mjData* d = datas[i];
        mj_resetData(m, d);
        for (int k = 0; k < m->nq && k < static_cast<int>(q.size()); k++) d->qpos[k] = q[k];
        mj_kinematics(m, d);
        double rx, ry; rootXY(xml, q, rx, ry);
        xs.push_back(rx);
        anchor_x[i] = rx; anchor_y[i] = ry + lanes_y[i];
        ymin = std::min(ymin, anchor_y[i]); ymax = std::max(ymax, anchor_y[i]);
        double top = 0; for (int b = 1; b < m->nbody; b++) top = std::max(top, d->xpos[3 * b + 2]);
        anchor_z[i] = top + 0.25;
    }
    const double span = (n_lanes - 1) * lane;
    ymin = std::min(ymin, -span / 2); ymax = std::max(ymax, span / 2);
    // Cámara: sigue los percentiles 20–80 de x (suavizado), mira al centro de las pistas
    std::vector<double> sx = xs; std::sort(sx.begin(), sx.end());
    double lo = sx[static_cast<size_t>(0.2 * (sx.size() - 1))], hi = sx[static_cast<size_t>(0.8 * (sx.size() - 1))];
    if (shared) { lo = sx.front(); hi = sx.back(); }   // carrera de generaciones: encuadrar desde el más lento hasta el líder
    double target_x = 0.5 * (lo + hi), target_dist = ((n_lanes > 1 || shared ? 1.5 : 1.0) * cp.dist0 + 1.3 * span + (shared ? 1.0 : 0.7) * (hi - lo)) * user_zoom;
    double ty = 0; if (n == 1) ty = anchor_y[0];
    double elev = (n_lanes > 1 ? std::min(cp.elev, -25.0) : cp.elev), azim = cp.azim;
    fovy = n_lanes > 1 ? 30.0 : 45.0;
    const bool sel_ok = view.selected >= 0 && view.selected < static_cast<int>(n);
    if (view.top) {
        // encuadra desde el origen hasta el robot más adelantado y todo el ancho ocupado
        fovy = 45.0;
        const double x0 = std::min(0.0, sx.front()) - 1.0, x1 = std::max(1.0, sx.back()) + 1.5, y0 = ymin - 1.5, y1 = ymax + 1.5;
        const double need = std::max(y1 - y0, (x1 - x0) / std::max(0.2, view.aspect));
        target_x = 0.5 * (x0 + x1); ty = 0.5 * (y0 + y1);
        target_dist = need / (2.0 * std::tan(fovy * M_PI / 360.0)) * user_zoom;
        elev = -89.9; azim = 90.0;
        if (view.follow && sel_ok) { target_x = anchor_x[view.selected]; ty = anchor_y[view.selected]; target_dist = cp.dist0 * 2.0 * user_zoom; }
    } else if (view.follow && sel_ok) {
        target_x = anchor_x[view.selected]; ty = anchor_y[view.selected]; target_dist = cp.dist0 * 1.3 * user_zoom; elev = cp.elev; fovy = 45.0;
    } else if (view.focus >= 0 && view.focus < static_cast<int>(n)) {
        // sigue a un robot a lo largo de la pista con todas las pistas a la vista: los rezagados quedan atrás
        target_x = anchor_x[view.focus];
        target_dist = ((n_lanes > 1 || shared ? 1.5 : 1.0) * cp.dist0 + 1.3 * span) * user_zoom;
    }
    if (!cam_init) { cx = target_x; cdist = target_dist; cz = ty; cam_init = true; }
    const double k = 0.08;
    cx += k * (target_x - cx); cdist += k * (target_dist - cdist); cz += k * (ty - cz);
    cam.type = mjCAMERA_FREE;
    cam.lookat[0] = cx; cam.lookat[1] = cz; cam.lookat[2] = view.top ? 0.0 : cp.zlook;
    cam.distance = cdist;
    cam.azimuth = azim + user_azim;
    cam.elevation = std::max(-89.9, std::min(89.9, elev + user_elev));
    m->vis.global.fovy = static_cast<float>(fovy);

    // Geometría: robot 0 con todo (piso incluido), el resto sólo lo dinámico; luego desplazar y teñir cada pista
    scn.flags[mjRND_SHADOW] = quality >= 1; scn.flags[mjRND_REFLECTION] = quality >= 2; scn.flags[mjRND_HAZE] = quality >= 1;
    mjv_updateScene(m, datas[0], &opt, &pert, &cam, mjCAT_ALL, &scn);
    std::vector<int> start(n + 1); start[0] = 0; start[1] = scn.ngeom;
    for (size_t i = 1; i < n; i++) { mjv_addGeoms(m, datas[i], &opt, &pert, mjCAT_DYNAMIC, &scn); start[i + 1] = scn.ngeom; }
    for (size_t i = 0; i < n; i++) {
        const float* g = trs[i]->rgb;
        const bool sel = static_cast<int>(i) == view.selected;
        for (int j = start[i]; j < start[i + 1]; j++) {
            mjvGeom& geom = scn.geoms[j];
            if (geom.category != mjCAT_DYNAMIC) continue;     // piso y luces: sin desplazar
            geom.pos[1] += static_cast<float>(lanes_y[i]);
            if (trs[i]->has_tint) { blend(geom.rgba, trs[i]->tint[0], trs[i]->tint[1], trs[i]->tint[2], 0.9f); geom.rgba[3] = trs[i]->tint[3]; if (ended[i]) blend(geom.rgba, 0.30f, 0.32f, 0.36f, 0.5f); }
            else {
                if (tint_groups) blend(geom.rgba, g[0], g[1], g[2], 0.78f);
                if (ended[i]) { blend(geom.rgba, 0.27f, 0.29f, 0.33f, 0.72f); geom.rgba[3] = sel ? 0.9f : 0.55f; }
            }
            geom.specular = 0.25f; geom.shininess = 0.4f;
        }
    }

    const mjtNum eye[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};
    auto add = [&]() -> mjvGeom* { return scn.ngeom < scn.maxgeom ? &scn.geoms[scn.ngeom++] : nullptr; };
    // Articulaciones: una rótula clara con su eje en cada articulación que mueve la red (las que tienen motor); las pasivas
    // (los ejes del péndulo) van más chicas y grises. Así se ve dónde actúa la SNN.
    if (view.joints) {
        std::vector<char> driven(m->njnt, 0);
        for (int a = 0; a < m->nu; a++) if (m->actuator_trntype[a] == mjTRN_JOINT && m->actuator_trnid[2 * a] >= 0) driven[m->actuator_trnid[2 * a]] = 1;
        for (size_t i = 0; i < n; i++) {
            const float alpha = trs[i]->has_tint ? trs[i]->tint[3] : ended[i] ? 0.5f : 1.f;
            for (int j = 0; j < m->njnt; j++) {
                if (m->jnt_type[j] != mjJNT_HINGE) continue;
                const int body = m->jnt_bodyid[j];
                if (!driven[j] && m->body_parentid[body] == 0) continue;          // ejes del cuerpo raíz: no son articulaciones del robot
                double r = 0.04;                                                  // grosor del eslabón que cuelga de la articulación
                for (int g = 0; g < m->ngeom; g++) if (m->geom_bodyid[g] == body && (m->geom_type[g] == mjGEOM_CAPSULE || m->geom_type[g] == mjGEOM_CYLINDER || m->geom_type[g] == mjGEOM_SPHERE)) { r = m->geom_size[3 * g]; break; }
                const mjtNum* an = datas[i]->xanchor + 3 * j; const mjtNum* ax = datas[i]->xaxis + 3 * j;
                const mjtNum pos[3] = {an[0], an[1] + lanes_y[i], an[2]};
                const float core[4] = {driven[j] ? 0.96f : 0.50f, driven[j] ? 0.98f : 0.54f, driven[j] ? 1.00f : 0.60f, alpha};
                const float pin[4] = {driven[j] ? 0.18f : 0.20f, driven[j] ? 0.86f : 0.24f, driven[j] ? 0.61f : 0.30f, alpha};      // verde de la interfaz
                if (mjvGeom* gm = add()) {
                    const mjtNum size[3] = {r * (driven[j] ? 1.22 : 1.1), 0, 0};
                    mjv_initGeom(gm, mjGEOM_SPHERE, size, pos, eye, core); gm->category = mjCAT_DECOR; gm->emission = driven[j] ? 0.35f : 0.f; gm->specular = 0.5f; gm->shininess = 0.8f;
                }
                if (driven[j]) if (mjvGeom* gm = add()) {
                    const double L = r * 1.7;
                    const mjtNum from[3] = {pos[0] - ax[0] * L, pos[1] - ax[1] * L, pos[2] - ax[2] * L}, to[3] = {pos[0] + ax[0] * L, pos[1] + ax[1] * L, pos[2] + ax[2] * L};
                    mjv_initGeom(gm, mjGEOM_CYLINDER, nullptr, nullptr, nullptr, pin); mjv_connector(gm, mjGEOM_CYLINDER, r * 0.6, from, to);
                    gm->category = mjCAT_DECOR; gm->emission = 0.45f;
                }
            }
        }
    }

    // Decoración: marcas de distancia, estelas y marcador del robot elegido (geoms sueltos, categoría decorativa)
    mark_x.clear(); mark_y = ymin - 0.6;
    const bool loco = locomotion(xml);
    if (view.marks && loco) {
        const double far = std::max(2.0, sx.back());
        const double step = far < 12 ? 1.0 : far < 40 ? 5.0 : far < 120 ? 10.0 : 25.0;
        const double halfw = 0.5 * (ymax - ymin) + 0.6, yc = 0.5 * (ymax + ymin);
        for (double x = 0; x <= far + step && mark_x.size() < 60; x += step) {
            mjvGeom* gm = add(); if (!gm) break;
            const mjtNum size[3] = {x == 0 ? 0.025 : 0.01, halfw, 0.002}, pos[3] = {x, yc, 0.003};
            const float rgba[4] = {0.78f, 0.82f, 0.90f, x == 0 ? 0.85f : 0.32f};
            mjv_initGeom(gm, mjGEOM_BOX, size, pos, eye, rgba);
            gm->category = mjCAT_DECOR;
            mark_x.push_back(x);
        }
    }
    if (view.trails && loco) {
        for (size_t i = 0; i < n; i++) {
            const Trajectory* tr = trs[i];
            if (tr->qpos.size() < 2 || tr->dt <= 0) continue;
            const size_t last = std::min(tr->qpos.size() - 1, static_cast<size_t>(std::max(0.0, t) / tr->dt));
            const size_t stride = std::max<size_t>(1, last / 60);
            float rgba[4] = {tr->rgb[0], tr->rgb[1], tr->rgb[2], 0.9f};
            if (tr->has_tint) { rgba[0] = tr->tint[0]; rgba[1] = tr->tint[1]; rgba[2] = tr->tint[2]; }
            const double zt = view.top ? 0.05 : 0.02, width = (view.top ? 0.012 : 0.006) * std::max(1.0, cdist / 6.0);
            double px, py; rootXY(xml, tr->qpos[0], px, py);
            for (size_t s = stride; ; s += stride) {
                const size_t idx = std::min(s, last);
                double qx, qy; rootXY(xml, tr->qpos[idx], qx, qy);
                if (std::fabs(qx - px) + std::fabs(qy - py) > 1e-4) {
                    mjvGeom* gm = add(); if (!gm) break;
                    const mjtNum from[3] = {px, py + lanes_y[i], zt}, to[3] = {qx, qy + lanes_y[i], zt};
                    mjv_initGeom(gm, mjGEOM_CAPSULE, nullptr, nullptr, nullptr, rgba);
                    mjv_connector(gm, mjGEOM_CAPSULE, width, from, to);
                    gm->category = mjCAT_DECOR;
                    px = qx; py = qy;
                }
                if (idx == last) break;
            }
        }
    }
    if (sel_ok && n > 1) {
        // robot elegido: aro en el piso (azul de la interfaz), visible también desde arriba
        const mjtNum r = view.top ? 0.55 : 0.38;
        const float ring[4] = {0.96f, 0.97f, 0.99f, 0.9f}, hole[4] = {0.07f, 0.09f, 0.125f, 1.f};
        if (mjvGeom* gm = add()) {
            const mjtNum size[3] = {r, 0.002, 0}, pos[3] = {anchor_x[view.selected], anchor_y[view.selected], 0.004};
            mjv_initGeom(gm, mjGEOM_CYLINDER, size, pos, eye, ring); gm->category = mjCAT_DECOR;
        }
        if (mjvGeom* gm = add()) {
            const mjtNum size[3] = {r * 0.86, 0.002, 0}, pos[3] = {anchor_x[view.selected], anchor_y[view.selected], 0.006};
            mjv_initGeom(gm, mjGEOM_CYLINDER, size, pos, eye, hole); gm->category = mjCAT_DECOR;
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
