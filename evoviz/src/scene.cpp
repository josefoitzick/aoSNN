#include "scene.hpp"
#include <algorithm>
#include <cmath>
#include <filesystem>

namespace evoviz {

CamPreset camPreset(const std::string& model) {
    if (model == "hopper.xml")                   return {5.0, 0.75, -17, 112, 1.5, 11.0};
    if (model == "walker2d.xml")                 return {5.4, 0.75, -17, 112, 1.6, 11.0};
    if (model == "half_cheetah.xml")             return {5.4, 0.35, -17, 112, 1.6, 14.0};
    if (model == "ant.xml")                      return {8.0, 0.30, -28, 115, 3.0, 16.0};
    if (model == "inverted_double_pendulum.xml") return {3.6, 0.55, -6, 90, 2.5, 0.0};
    if (model == "inverted_pendulum.xml")        return {2.8, 0.30, -8, 90, 2.5, 0.0};
    if (model == "swimmer.xml")                  return {3.5, 0.0, -70, 90, 1.5, 8.0};
    return {4.0, 0.5, -15, 90, 1.5, 10.0};
}

bool isPendulum(const std::string& model) { return model == "inverted_double_pendulum.xml" || model == "inverted_pendulum.xml"; }
bool isLocomotion(const std::string& model) {
    return model == "hopper.xml" || model == "walker2d.xml" || model == "half_cheetah.xml" || model == "ant.xml" || model == "swimmer.xml";
}

void rootXY(const std::string& model, const std::vector<double>& q, double& x, double& y) {
    x = q.empty() ? 0.0 : q[0];
    y = (model == "ant.xml" && q.size() > 1) ? q[1] : 0.0;
}

void poseAt(const Trajectory& tr, double t, std::vector<double>& q) {
    if (tr.qpos.empty()) { q.clear(); return; }
    const double u = tr.dt > 0 && t > 0 ? t / tr.dt : 0.0; const size_t i = static_cast<size_t>(u);
    if (i + 1 >= tr.qpos.size()) { q = tr.qpos.back(); return; }
    const double f = u - static_cast<double>(i); const auto &a = tr.qpos[i], &b = tr.qpos[i + 1];
    q.resize(a.size());
    for (size_t k = 0; k < a.size(); k++) q[k] = a[k] + f * (b[k] - a[k]);
    if (tr.model == "ant.xml" && a.size() >= 7) {          // orientación: cuaternión, por el camino corto y normalizado
        double dot = 0; for (int k = 3; k < 7; k++) dot += a[k] * b[k];
        double n = 0; for (int k = 3; k < 7; k++) { q[k] = (1 - f) * a[k] + f * (dot < 0 ? -b[k] : b[k]); n += q[k] * q[k]; }
        n = std::sqrt(std::max(1e-12, n)); for (int k = 3; k < 7; k++) q[k] /= n;
    }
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
    const int maxgeom = 1000 + 60 * n_robots;
    if (model != xml) {
        freeAll();
        const std::string path = (std::filesystem::path(root) / "data" / "mujoco" / model).string();
        char e[512] = {0};
        m = mj_loadXML(path.c_str(), nullptr, e, sizeof e);
        if (!m) { err = std::string("mj_loadXML: ") + e; return false; }
        xml = model;
        if (isLocomotion(model)) {
            // El piso de la librería mide 40 u 80 m y Ant lo recorre entero: se agranda 10 veces, con la textura en la misma proporción (se ve igual)
            for (int g = 0; g < m->ngeom; g++) if (m->geom_type[g] == mjGEOM_PLANE && m->geom_bodyid[g] == 0 && m->geom_size[3 * g] > 0) {
                m->geom_size[3 * g] *= 10; m->geom_size[3 * g + 1] *= 10;
                const int mat = m->geom_matid[g];
                if (mat >= 0 && !m->mat_texuniform[mat]) { m->mat_texrepeat[2 * mat] *= 10; m->mat_texrepeat[2 * mat + 1] *= 10; }
            }
        }
        m->vis.global.offwidth = std::max(m->vis.global.offwidth, 1920);
        m->vis.global.offheight = std::max(m->vis.global.offheight, 1080);
        mjv_defaultOption(&opt); mjv_defaultPerturb(&pert); mjv_defaultFreeCamera(m, &cam);
        mjv_defaultScene(&scn); mjv_makeScene(m, &scn, maxgeom); scn_ok = true;
        cam_init = false;
    } else if (scn_ok && scn.maxgeom < maxgeom) {
        mjv_freeScene(&scn); mjv_defaultScene(&scn); mjv_makeScene(m, &scn, maxgeom);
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

void Scene::frame(const std::vector<const Trajectory*>& trs, double t, const SceneView& view) {
    if (!m || trs.empty()) return;
    const size_t n = std::min(trs.size(), datas.size());
    const CamPreset cp = camPreset(xml);
    const bool pend = isPendulum(xml), loco = isLocomotion(xml);
    const double lane = view.lane_override > 0 ? view.lane_override : cp.lane;
    lanes_x.assign(n, 0.0); lanes_y.assign(n, 0.0); lanes_z.assign(n, 0.0); anchor_x.resize(n); anchor_y.resize(n); anchor_z.resize(n);
    int n_lanes = 1;
    for (size_t i = 0; i < n; i++) n_lanes = std::max(n_lanes, (trs[i]->lane >= 0 ? trs[i]->lane : static_cast<int>(i)) + 1);
    // Los péndulos no avanzan. Desde cinco van en varias filas, con las columnas que los dejan más grandes en esta ventana
    int cols = n_lanes, rows = 1; const double row_h = 1.95, row_pad = 0.35, head = 0.15;             // alto de una fila (con su rótulo), margen, y la parte de arriba que ocupa el título
    if (pend && n_lanes > 4) { double best = 0; for (int c = 1; c <= n_lanes; c++) { const int r = (n_lanes + c - 1) / c; const double sc = std::min(std::max(0.4, view.aspect) / ((c - 1) * lane + 3.5), (1.0 - head) / (r * row_h + row_pad)); if (sc > best * 1.0001) { best = sc; cols = c; rows = r; } } }
    double ymin = 1e300, ymax = -1e300, xlo = 1e300, xhi = -1e300;
    std::vector<double> q;
    for (size_t i = 0; i < n; i++) {
        const Trajectory* tr = trs[i];
        const double off = (static_cast<double>(tr->lane >= 0 ? tr->lane : static_cast<int>(i)) - (n_lanes - 1) / 2.0) * lane;
        if (!pend) lanes_y[i] = off; else if (rows == 1) lanes_x[i] = off; else { const int l = tr->lane >= 0 ? tr->lane : static_cast<int>(i); lanes_x[i] = (l % cols - (cols - 1) / 2.0) * lane; lanes_z[i] = (rows - 1 - l / cols) * row_h; }
        poseAt(*tr, t, q);
        mjData* d = datas[i];
        mj_resetData(m, d);
        for (int k = 0; k < m->nq && k < static_cast<int>(q.size()); k++) d->qpos[k] = q[k];
        mj_kinematics(m, d); mj_comPos(m, d); mj_camlight(m, d);        // cuerpos, y las luces y cámaras del modelo
        double rx, ry; rootXY(xml, q, rx, ry);
        anchor_x[i] = rx + lanes_x[i]; anchor_y[i] = ry + lanes_y[i];
        double top = 0; for (int b = 1; b < m->nbody; b++) top = std::max(top, d->xpos[3 * b + 2]);
        anchor_z[i] = lanes_z[i] + top + (pend ? 0.70 : 0.30);
        if (!pend) { xlo = std::min(xlo, anchor_x[i]); xhi = std::max(xhi, anchor_x[i]); }
        ymin = std::min(ymin, anchor_y[i]); ymax = std::max(ymax, anchor_y[i]);
    }
    const double span = (n_lanes - 1) * lane;

    // Cámara. Robots: encuadra desde el último hasta el líder, hasta `cp.span` metros; más allá se queda con el líder.
    double tx, ty, tdist, elev = cp.elev, azim = cp.azim, zlook = cp.zlook;
    fovy = 35.0;
    const double tanh2 = std::tan(fovy * M_PI / 360.0) * std::max(0.4, view.aspect);       // mitad del ancho visible por metro de distancia
    const bool sel_ok = view.selected >= 0 && view.selected < static_cast<int>(n);
    if (pend) {
        tx = 0.0; ty = 0.0;
        if (rows == 1) tdist = std::max(cp.dist0, (span + 3.6) / (2.0 * tanh2));             // riel (±1 m) y lo que sobresale el péndulo al caer
        else {
            const double tanv = std::tan(fovy * M_PI / 360.0), hh = rows * row_h + row_pad;
            tdist = std::max({cp.dist0, ((cols - 1) * lane + 3.5) / (2.0 * tanh2), hh / (2.0 * tanv * (1.0 - head))});
            zlook = 0.5 * rows * row_h - 0.15 + head * tanv * tdist;                          // centro de la cuadrícula, corrido hacia abajo de la ventana para no quedar bajo el título
        }
    } else {
        // Distancia justa para que entren los robots a menos de `cp.span` metros del líder, con lugar para sus rótulos, y los números de la regla
        const double lo = std::max(xlo, xhi - cp.span), a = azim * M_PI / 180.0, e = elev * M_PI / 180.0, tanv = std::tan(fovy * M_PI / 360.0);
        tx = 0.5 * (lo + xhi); ty = 0.5 * (ymin + ymax); tdist = cp.dist0;
        const double fwd[3] = {std::cos(e) * std::cos(a), std::cos(e) * std::sin(a), std::sin(e)}, right[3] = {std::sin(a), -std::cos(a), 0.0}, up[3] = {-std::sin(e) * std::cos(a), -std::sin(e) * std::sin(a), std::cos(e)};
        auto fit = [&](double x, double y, double z, double kh, double kv) {
            const double r[3] = {x - tx, y - ty, z - zlook}; double f = 0, h = 0, v = 0; for (int k = 0; k < 3; k++) { f += r[k] * fwd[k]; h += r[k] * right[k]; v += r[k] * up[k]; }
            tdist = std::max(tdist, std::max(std::fabs(h) / (tanh2 * kh), std::fabs(v) / (tanv * kv)) - f);
        };
        const double r = xml == "ant.xml" ? 1.1 : 0.6, back = xml == "ant.xml" ? 1.1 : 1.5;      // lo que sobresale el cuerpo hacia adelante (Ant de lado, los otros caídos) y hacia atrás (el pie)
        for (size_t i = 0; i < n; i++) if (anchor_x[i] >= lo - 1e-9) { fit(anchor_x[i], anchor_y[i], 0.0, 0.84, 0.90); fit(anchor_x[i], anchor_y[i], anchor_z[i], 0.84, 0.74); fit(anchor_x[i] + r, anchor_y[i] - r, 0.0, 0.97, 0.96); fit(anchor_x[i] - back, anchor_y[i] + r, 0.0, 0.97, 0.96); }
        if (view.marks) fit(tx, std::min(ymin, -span / 2) - 0.9, 0.0, 1.0, 0.90);
    }
    if (view.follow && sel_ok) { tx = anchor_x[view.selected]; ty = anchor_y[view.selected]; zlook = cp.zlook + lanes_z[view.selected]; tdist = cp.dist0; }
    if (view.top && !pend) {
        const double x0 = std::min(0.0, xlo) - 1.0, x1 = std::max(1.0, xhi) + 1.5, y0 = std::min(ymin, -span / 2) - 1.5, y1 = std::max(ymax, span / 2) + 1.5;
        tx = 0.5 * (x0 + x1); ty = 0.5 * (y0 + y1); zlook = 0.0; elev = -89.9; azim = 90.0;
        tdist = std::max(y1 - y0, (x1 - x0) / std::max(0.2, view.aspect)) / (2.0 * std::tan(fovy * M_PI / 360.0));
    }
    tdist *= user_zoom;
    if (!cam_init) { cx = tx; cy = ty; cz = zlook; cdist = tdist; cam_init = true; }
    const double k = 0.10;
    cx += k * (tx - cx); cy += k * (ty - cy); cz += k * (zlook - cz); cdist += k * (tdist - cdist);
    cam.type = mjCAMERA_FREE;
    cam.lookat[0] = cx; cam.lookat[1] = cy; cam.lookat[2] = cz;
    cam.distance = cdist;
    cam.azimuth = azim + user_azim;
    cam.elevation = std::max(-89.9, std::min(-1.0, elev + user_elev));
    m->vis.global.fovy = static_cast<float>(fovy);

    // Geometría: robot 0 con todo; del resto, su cuerpo y lo fijo que le pertenece (el riel del péndulo), sin repetir el piso
    scn.flags[mjRND_SHADOW] = quality >= 1 && rows == 1;                 // en filas, la de arriba le haría sombra a la de abajo
    scn.flags[mjRND_REFLECTION] = quality >= 2;
    mjv_updateScene(m, datas[0], &opt, &pert, &cam, mjCAT_ALL, &scn);
    int from = 0;
    for (size_t i = 0; i < n; i++) {
        if (i > 0) {
            from = scn.ngeom;
            mjv_addGeoms(m, datas[i], &opt, &pert, mjCAT_ALL, &scn);
            int w = from;
            for (int j = from; j < scn.ngeom; j++) if (scn.geoms[j].type != mjGEOM_PLANE) { if (w != j) scn.geoms[w] = scn.geoms[j]; w++; }
            scn.ngeom = w;
        }
        for (int j = from; j < scn.ngeom; j++) {
            mjvGeom& g = scn.geoms[j];
            if (g.type == mjGEOM_PLANE) continue;
            g.pos[0] += static_cast<float>(lanes_x[i]); g.pos[1] += static_cast<float>(lanes_y[i]); g.pos[2] += static_cast<float>(lanes_z[i]);
        }
    }
    // Las sombras de una luz direccional sólo cubren un cuadrado alrededor de la luz: se la lleva con la cámara (no cambia la iluminación)
    for (int l = 0; l < scn.nlight; l++) if (!scn.lights[l].headlight && scn.lights[l].type == mjLIGHT_DIRECTIONAL) {
        scn.lights[l].pos[0] = static_cast<float>(cx); scn.lights[l].pos[1] = static_cast<float>(cy); scn.lights[l].pos[2] = 3.f;
    }
    con.shadowClip = static_cast<float>(std::max(6.0, 1.1 * cdist));

    // Regla de distancia: una línea blanca cada tantos metros, a lo ancho de las pistas
    mark_x.clear(); mark_y = std::min(ymin, -span / 2) - 0.9; mark_end = std::max(ymax, span / 2) + 0.6;
    if (view.marks && loco) {
        const mjtNum eye[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};
        const double far = std::max(2.0, std::max(xhi, cx + cdist)), near = std::max(0.0, std::min(xlo, cx - 1.5 * cdist)), step = xml == "ant.xml" ? 5.0 : 1.0;
        const double y0 = std::min(ymin, -span / 2) - 0.6, y1 = std::max(ymax, span / 2) + 0.6;
        for (double x = std::floor(near / step) * step; x <= far + step && mark_x.size() < 60; x += step) {
            if (scn.ngeom >= scn.maxgeom) break;
            mjvGeom* gm = &scn.geoms[scn.ngeom++];
            const bool strong = x == 0 || std::fmod(x, 5.0 * step) == 0;
            const mjtNum size[3] = {(strong ? 0.035 : 0.018) * (xml == "ant.xml" ? 1.8 : 1.0), 0.5 * (y1 - y0), 0.001}, pos[3] = {x, 0.5 * (y0 + y1), 0.002};
            const float rgba[4] = {1.f, 1.f, 1.f, strong ? 0.95f : 0.65f};
            mjv_initGeom(gm, mjGEOM_BOX, size, pos, eye, rgba);
            gm->category = mjCAT_DECOR; gm->emission = 0.6f;
            mark_x.push_back(x);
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

void Scene::robotMiddle(size_t i, double out[3]) const {
    robotAnchor(i, out); if (i < lanes_z.size()) out[2] = lanes_z[i] + 0.6 * (out[2] - lanes_z[i]);
}

bool Scene::robotBox(size_t i, int w, int h, float box[4], float tip[2]) const {
    if (!m || i >= datas.size() || i >= anchor_x.size()) return false;
    const mjData* d = datas[i]; bool any = false; box[0] = box[1] = 1e9f; box[2] = box[3] = -1e9f;
    for (int g = 0; g < m->ngeom; g++) {
        if (m->geom_bodyid[g] == 0 || m->geom_type[g] == mjGEOM_PLANE) continue;          // el piso y el riel no son del robot
        const bool rod = m->geom_type[g] == mjGEOM_CAPSULE || m->geom_type[g] == mjGEOM_CYLINDER; const double half = rod ? m->geom_size[3 * g + 1] : 0.0;
        for (int s = -1; s <= (rod ? 1 : -1); s += 2) {                                    // los dos extremos de la cápsula, cada uno con su radio
            double p[3]; for (int k = 0; k < 3; k++) p[k] = d->geom_xpos[3 * g + k] + s * half * d->geom_xmat[9 * g + 3 * k + 2];
            p[0] += lanes_x[i]; p[1] += lanes_y[i]; p[2] += lanes_z[i]; const double up[3] = {p[0], p[1], p[2] + m->geom_size[3 * g]};
            float x, y, u, v; if (!project(p, w, h, x, y) || !project(up, w, h, u, v)) continue; const float r = std::fabs(v - y); if (y - r < box[1]) { tip[0] = x; tip[1] = y - r; }
            box[0] = std::min(box[0], x - r); box[1] = std::min(box[1], y - r); box[2] = std::max(box[2], x + r); box[3] = std::max(box[3], y + r); any = true;
        }
    }
    return any;
}

} // namespace evoviz
