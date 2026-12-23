// evoviz: pestaña «Explicar», la que se abre por defecto. Una fila con los robots y cinco preguntas, la escena grande y un panel con la
// historia: qué se compara, el gráfico, la lectura y las razones con su intervalo. Todo viene ya preparado en evoviz/historia/.
#pragma once
#include "view_viewer.hpp"

// ---------------------------------------------------------------- estado y avance

// Pide una escena; se abre en el próximo tick (cambiar de modelo recrea el contexto de MuJoCo y eso va fuera del cuadro de ImGui)
static void storyGo(App& a, int robot, int question) { a.story.want_robot = robot; a.story.want_question = question; }

// Cierra el video en curso y avisa cómo quedó
static void storyStop(App& a, const std::string& msg, int level) {
    if (!a.recording) return; a.recording = a.rec_new = false;
    const bool ok = a.vw.close();
    if (ok && !a.vw.frames) { std::error_code ec; std::filesystem::remove(a.out_path, ec); a.toast("La grabación se detuvo antes del primer cuadro: no quedó ningún video", 1); }      // ffmpeg deja un archivo vacío
    else if (ok) a.toast(msg + ": " + a.out_path, level); else a.toast("No se pudo guardar el video. Revisar que ffmpeg esté instalado y que haya espacio en el disco.", 2);
}

static void storyApply(App& a) {
    StoryState& s = a.story; if (!s.ok || s.want_robot < 0) return;
    const int nr = static_cast<int>(s.st.robots.size()), nq = static_cast<int>(s.st.questions.size());
    const int r = std::max(0, std::min(nr - 1, s.want_robot)); int q = std::max(0, std::min(nq - 1, s.want_question)); s.want_robot = -1;
    while (q > 0 && !s.st.find(r, q)) q--;                                     // Ant no tiene todas las preguntas: la anterior que exista
    StoryScene* e = s.st.find(r, q); if (!e) return;
    storyStop(a, "Cambiaste de escena y el video quedó cortado ahí", 1); a.quality = std::min(2, a.quality + 1);      // si un rato lento quitó reflejos o sombras, vuelven de a uno
    s.robot = r; s.question = q; s.cur = e; s.err.clear(); s.order.clear(); s.label_pos.clear(); s.t = 0; s.playing = true; s.scroll_top = true;
    if (!s.st.ensure(*e)) { s.err = e->err; return; }
    for (size_t i = 0; i < e->tracks.size(); i++) {
        StoryTrack& t = e->tracks[i]; t.tr.has_tint = true; t.tr.tint[3] = 1.f;
        if (t.gen_frac >= 0) genColor(static_cast<float>(t.gen_frac), t.tr.tint); else for (int k = 0; k < 3; k++) t.tr.tint[k] = ((t.color >> (16 - 8 * k)) & 255) / 255.f;
        s.order.push_back(&t.tr);
    }
    const std::string old = s.scene.model(); std::string er;
    if (!s.scene.load(a.root, s.order[0]->model, static_cast<int>(s.order.size()), er)) { s.err = er; s.order.clear(); return; }
    if (s.scene.model() != old || !s.scene.hasContext()) s.scene.makeContext();
    s.scene.snapCamera(); s.scene.user_zoom = 1; s.scene.user_azim = s.scene.user_elev = 0;
}

static void storyInit(App& a) {
    StoryState& s = a.story; s.ok = s.st.load(std::string(EVOVIZ_DIR) + "/historia", s.err);
    if (s.ok) storyGo(a, 0, 0);
}

static void storyTick(App& a, double dt) {
    StoryState& s = a.story; storyApply(a);
    if (s.order.empty()) return;
    const double total = s.total();
    if (a.recording) dt = 1.0 / a.fps;
    if (s.playing || a.recording) s.t += std::min(dt, 0.1) * s.speed;
    if (s.t > total + s.hold * s.speed) {
        storyStop(a, "Video guardado", 3);
        s.t = 0; s.label_pos.clear();
    }
}

// Graba la escena desde el principio en ~/evoviz_videos; si ya hay un video con ese nombre, no lo pisa
static void storyRecord(App& a, const Layout& L, const std::string& name = "") {
    StoryState& s = a.story;
    if (a.recording) { storyStop(a, "Grabación detenida; quedó lo grabado hasta aquí", 1); return; }
    std::snprintf(a.out_path, sizeof a.out_path, "%s", freePath(videoDir() + "/" + (name.empty() ? s.cur->robot + "_" + s.cur->question : name) + ".mp4").c_str());
    std::string err; if (!a.vw.open(a.out_path, L.vw, L.vh, a.fps, err)) { a.toast(err, 2); return; }
    a.rec_w = L.vw; a.rec_h = L.vh; a.recording = a.rec_new = true; a.rec_view = View::Story; s.t = 0; s.playing = true; s.label_pos.clear(); s.scene.snapCamera();
}

// ---------------------------------------------------------------- escena

static bool drawStory(App& a, const Layout& L) {
    StoryState& s = a.story; if (s.order.empty() || !s.scene.hasContext()) return false;
    s.scene.setQuality(a.quality);
    SceneView v; v.aspect = static_cast<double>(L.vw) / L.vh;
    if (s.order.size() <= 3) v.lane_override = s.order[0]->model == "hopper.xml" || s.order[0]->model == "walker2d.xml" ? 2.4 : s.order[0]->model == "ant.xml" ? 4.0 : 0;      // son pocos: pistas más separadas, para que no se tapen
    s.scene.frame(s.order, std::min(s.t, s.total()), v);
    s.scene.render(L.vx, L.vy, L.vw, L.vh);
    return true;
}

// Etiqueta de un robot (nombre, lo que lleva recorrido y si ya terminó) y lo que hace falta para no confundirla con la de otro
struct StoryLabel { ImVec2 size, head, pos, b0, b1; bool left = false, body = false, set = false; std::string val, tail; float hn = 0, hv = 0; };

static float storyOverlap(ImVec2 a0, ImVec2 a1, ImVec2 b0, ImVec2 b1) { return std::max(0.f, std::min(a1.x, b1.x) - std::max(a0.x, b0.x)) * std::max(0.f, std::min(a1.y, b1.y) - std::max(a0.y, b0.y)); }

// Punto de la caja de donde sale la guía hacia la cabeza del robot
static ImVec2 storyTie(const StoryLabel& q, ImVec2 p) {
    const float in = ui::px(12); const bool side = q.head.y > p.y && q.head.y < p.y + q.size.y;
    if (side) return ImVec2(q.head.x < p.x ? p.x : p.x + q.size.x, q.head.y);
    return ImVec2(std::max(p.x + in, std::min(p.x + q.size.x - in, q.head.x)), q.head.y < p.y ? p.y : p.y + q.size.y);
}

static bool storyCross(ImVec2 a, ImVec2 b, ImVec2 c0, ImVec2 c1) {         // ¿el segmento a-b pasa por la caja?
    float t0 = 0, t1 = 1; const float d[2] = {b.x - a.x, b.y - a.y}, o[2] = {a.x, a.y}, lo[2] = {c0.x, c0.y}, hi[2] = {c1.x, c1.y};
    for (int k = 0; k < 2; k++) {
        if (std::fabs(d[k]) < 1e-3f) { if (o[k] < lo[k] || o[k] > hi[k]) return false; continue; }
        float u = (lo[k] - o[k]) / d[k], v = (hi[k] - o[k]) / d[k]; if (u > v) std::swap(u, v); t0 = std::max(t0, u); t1 = std::min(t1, v);
    }
    return t0 < t1;
}

// Dónde va cada etiqueta: sobre la cabeza de su robot; si ahí tapa a otra etiqueta o a otro robot, o queda pegada a otra cabeza, corrida a un
// lado o más arriba. `last` es el lugar del cuadro anterior: sólo se cambia si el nuevo es claramente mejor, para que no salten.
static void storyPlace(std::vector<StoryLabel>& q, std::vector<int>& last, ImVec2 mn, ImVec2 mx) {
    static const float DX[] = {0.f, -0.16f, 0.16f, -0.32f, 0.32f, -0.48f, 0.48f, -0.66f, 0.66f, -0.85f, 0.85f, -1.05f, 1.05f}; constexpr int NX = 13, NY = 8; const float g = ui::px(6);
    auto at = [&](const StoryLabel& l, int c) {
        const float x = l.head.x + (DX[c % NX] - 0.5f) * l.size.x, y = l.head.y - ui::px(16) - l.size.y - (c / NX) * (l.size.y + g);
        return ImVec2(std::max(mn.x, std::min(mx.x - l.size.x, x)), std::max(mn.y, std::min(mx.y - l.size.y, y)));
    };
    auto cost = [&](size_t i, int c) {
        const StoryLabel& l = q[i]; const ImVec2 p = at(l, c), e(p.x + l.size.x, p.y + l.size.y), tie = storyTie(l, p);
        float z = 14.f * (c / NX) + 30.f * std::fabs(DX[c % NX]) + (c == last[i] ? 0.f : 14.f);
        for (size_t j = 0; j < q.size(); j++) {
            const StoryLabel& o = q[j];
            if (o.body) { const float f = storyOverlap(p, e, o.b0, o.b1) / std::max(1.f, (o.b1.x - o.b0.x) * (o.b1.y - o.b0.y)); if (f > 0) z += 30.f + 200.f * f; }
            if (j == i) continue;
            if (o.set) {
                const ImVec2 oe(o.pos.x + o.size.x, o.pos.y + o.size.y);
                if (storyOverlap(ImVec2(p.x - g, p.y - g), ImVec2(e.x + g, e.y + g), o.pos, oe) > 0) z += 500.f;
                if (storyCross(tie, l.head, o.pos, oe)) z += 220.f;
                if (!o.left && storyCross(storyTie(o, o.pos), o.head, p, e)) z += 220.f;
            }
            if (!o.left && o.head.x > p.x && o.head.x < e.x && o.head.y > p.y && o.head.y < e.y + ui::px(36)) z += 60.f;
        }
        return z;
    };
    for (int pass = 0; pass < 3; pass++) for (size_t i = 0; i < q.size(); i++) if (!q[i].left) {
        int best = 0; float bz = 1e30f; for (int c = 0; c < NX * NY; c++) { const float z = cost(i, c); if (z < bz) { bz = z; best = c; } }
        q[i].set = true; q[i].pos = at(q[i], best); if (pass == 2) last[i] = best;
    }
}

static void storyOverlay(App& a, const Layout& L, bool drawn) {
    StoryState& s = a.story; ImDrawList* dl = ImGui::GetBackgroundDrawList(); const ImVec2 mn = L.smin, mx = L.smax;
    dl->PushClipRect(mn, mx, true);
    if (!drawn) {
        dl->AddRectFilled(mn, mx, ui::hex(ui::BG0));
        if (!s.err.empty()) ui::drawTextCentered(dl, ui::F.body, ImVec2((mn.x + mx.x) * 0.5f, (mn.y + mx.y) * 0.5f), ui::hex(ui::WARN), s.err);
        dl->PopClipRect(); return;
    }
    floorNumbers(s.scene, L, dl);
    const StoryRobot& rb = s.st.robots[s.robot]; const bool pend = rb.unit == "s"; const double tnow = std::min(s.t, s.total()); const size_t n = s.order.size(); float top = mn.y + ui::px(12);
    if (a.recording) {     // el video se entiende solo: robot, pregunta y tiempo
        const std::string t = rb.name + "  ·  " + s.st.questions[s.question].name + ui::fmt("  ·  %.1f s", tnow) + (s.speed != 1.f ? ui::fmt("  (%g×)", s.speed) : ""); const ImVec2 ts = ui::textSize(ui::F.h3, t);
        dl->AddRectFilled(ImVec2(mn.x + ui::px(12), top), ImVec2(mn.x + ui::px(40) + ts.x, top + ui::px(12) + ts.y), ui::hex(ui::BG0, 0.8f), ui::px(8)); ui::drawText(dl, ui::F.h3, ImVec2(mn.x + ui::px(26), top + ui::px(5)), ui::hex(ui::TEXT), t); top += ts.y + ui::px(20);
    }
    const bool fresh = s.label_pos.size() != n; if (fresh) { s.label_pos.assign(n, ImVec2(0, 0)); s.label_box.assign(n, ImVec2(0, 0)); s.label_at.assign(n, 0); }
    ImFont *fn = ui::F.bodyM, *fv = ui::F.h2, *ft = ui::F.smallM; std::vector<StoryLabel> q(n); const float ph = ui::px(34); float ycol = top;
    for (size_t i = 0; i < n; i++) {
        const Trajectory* tr = s.order[i]; StoryLabel& l = q[i]; double rx, ry; rootXY(tr->model, tr->at(tnow), rx, ry);
        const bool ended = s.t >= tr->duration() - 1e-9 && tr->steps < 999; l.val = pend ? ui::fmt("%.1f s", std::min(tnow, tr->duration())) : ui::fmt("%.1f m", std::fabs(rx) < 0.05 ? 0.0 : rx);
        l.tail = !ended ? "" : pend ? "cayó" : tr->model == "hopper.xml" && std::fabs(tr->at(tr->duration())[2]) >= 0.2 ? "se inclinó" : "se cayó";      // Hopper: con el torso a 0.2 rad (11 grados) la librería termina el episodio, y se ve todavía de pie
        l.hn = ui::textSize(fn, s.cur->tracks[i].name).x; l.hv = std::max(ui::textSize(fv, l.val).x, ui::textSize(fv, "00.0 m").x);
        l.size = ImVec2(ui::px(30) + l.hn + ui::px(12) + l.hv + (l.tail.empty() ? 0.f : ui::textSize(ft, l.tail).x + ui::px(10)) + ui::px(14), ph);
        double p[3]; s.scene.robotAnchor(i, p); float sx = 0, sy = 0, bx[4], tip[2]; const bool front = s.scene.project(p, L.vw, L.vh, sx, sy);
        l.head = front ? ImVec2(mn.x + sx / L.fsx, mn.y + sy / L.fsy) : ImVec2(mn.x - 100, (mn.y + mx.y) * 0.5f);
        if ((l.body = front && s.scene.robotBox(i, L.vw, L.vh, bx, tip))) { if (pend) l.head = ImVec2(mn.x + tip[0] / L.fsx, mn.y + tip[1] / L.fsy - ui::px(12)); l.b0 = ImVec2(mn.x + bx[0] / L.fsx, mn.y + bx[1] / L.fsy); l.b1 = ImVec2(mn.x + bx[2] / L.fsx, mn.y + bx[3] / L.fsy); }
        l.left = l.head.x < mn.x + ui::px(4); if (l.left) { l.body = false; l.set = true; l.pos = ImVec2(mn.x + ui::px(12), ycol); ycol += ph + ui::px(6); }      // quedó atrás, fuera de cuadro: en una columna aparte
    }
    std::vector<ImVec2> head(n); for (size_t i = 0; i < n; i++) { head[i] = q[i].head; ImVec2& sm = s.label_pos[i]; if (fresh || q[i].left) sm = q[i].head; else { sm.x += 0.35f * (q[i].head.x - sm.x); sm.y += 0.2f * (q[i].head.y - sm.y); } q[i].head = sm; }
    storyPlace(q, s.label_at, ImVec2(mn.x + ui::px(12), top), ImVec2(mx.x - ui::px(12), mx.y - ui::px(60)));
    for (size_t i = 0; i < n; i++) { ImVec2& b = s.label_box[i]; if (fresh) b = q[i].pos; else { b.x += 0.2f * (q[i].pos.x - b.x); b.y += 0.2f * (q[i].pos.y - b.y); } q[i].pos = ImVec2(std::max(mn.x + ui::px(12), std::min(mx.x - ui::px(12) - q[i].size.x, b.x)), std::max(mn.y + ui::px(12), b.y)); q[i].head = head[i]; }
    for (size_t i = 0; i < n; i++) if (!q[i].left && storyOverlap(q[i].pos, ImVec2(q[i].pos.x + q[i].size.x, q[i].pos.y + ph), q[i].head, ImVec2(q[i].head.x + 1, q[i].head.y + 1)) <= 0) {      // guía del color de la etiqueta
        const ImVec2 t = storyTie(q[i], q[i].pos); dl->AddLine(t, q[i].head, ui::hex(ui::BG0, 0.75f), ui::px(5)); dl->AddLine(t, q[i].head, ui::rgbf(s.order[i]->tint), ui::px(2.6f));
    }
    for (size_t i = n; i-- > 0;) {
        const StoryLabel& l = q[i]; const ImVec2 b1(l.pos.x + l.size.x, l.pos.y + ph); const ImU32 col = ui::rgbf(s.order[i]->tint); float x = l.pos.x + ui::px(18); const float cy = l.pos.y + ph * 0.5f;
        dl->AddRectFilled(l.pos, b1, ui::hex(ui::BG0, 0.94f), ui::px(9)); dl->AddRectFilled(l.pos, ImVec2(l.pos.x + ui::px(6), b1.y), col, ui::px(9), ImDrawFlags_RoundCornersLeft);
        if (l.left) dl->AddTriangleFilled(ImVec2(x - ui::px(3), cy), ImVec2(x + ui::px(5), cy - ui::px(6)), ImVec2(x + ui::px(5), cy + ui::px(6)), ui::hex(ui::TEXT2)); else dl->AddCircleFilled(ImVec2(x + ui::px(1), cy), ui::px(5), col, 16);
        x += ui::px(14); ui::drawText(dl, fn, ImVec2(x, cy - fn->FontSize * 0.5f), ui::hex(ui::TEXT), s.cur->tracks[i].name);
        x += l.hn + ui::px(12) + l.hv; ui::drawTextRight(dl, fv, ImVec2(x, cy - fv->FontSize * 0.5f), ui::hex(0xffffff), l.val);
        if (!l.tail.empty()) ui::drawText(dl, ft, ImVec2(x + ui::px(10), cy - ft->FontSize * 0.5f), ui::hex(ui::SERIOUS), l.tail);
    }
    for (size_t i = 0; i < n; i++) if (!q[i].left) { dl->AddCircleFilled(q[i].head, ui::px(7), ui::hex(ui::BG0, 0.9f), 20); dl->AddCircleFilled(q[i].head, ui::px(5), ui::rgbf(s.order[i]->tint), 20); }      // el mismo color, sobre la cabeza
    dl->PopClipRect();
}

// ---------------------------------------------------------------- gráficos del panel

static double niceStep(double range, int want) { const double raw = range / std::max(1, want), m = std::pow(10.0, std::floor(std::log10(std::max(1e-12, raw)))), f = raw / m; return m * (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10); }
static ImU32 mixCol(unsigned c, float a) { return ui::hex(c, a); }

// Barras horizontales: media de cada opción, un punto por corrida y el máximo posible si la tarea tiene uno
static float chartBars(ImDrawList* dl, ImVec2 p, float w, const StoryChart& c, const StoryRobot& rb, bool low) {
    double top = rb.max > 0 ? rb.max : rb.axis; if (rb.max <= 0) for (auto& q : c.series) { top = std::max(top, q.mean); for (double v : q.values) top = std::max(top, v); }      // el mismo eje en todas las preguntas del robot
    const float row = ui::px(low ? 51 : 58), x0 = p.x, bw = w; float y = p.y;
    for (auto& q : c.series) {
        ui::drawText(dl, ui::F.bodyM, ImVec2(x0, y + ui::px(3)), ui::hex(ui::TEXT), q.name);
        ui::drawTextRight(dl, ui::F.h2, ImVec2(x0 + w, y - ui::px(3)), ui::hex(ui::TEXT), ui::fmt("%.1f %s", q.mean, rb.unit.c_str()));
        const float by = y + ui::px(28), bh = ui::px(18), len = bw * static_cast<float>(std::max(0.0, std::min(1.0, q.mean / top)));
        dl->AddRectFilled(ImVec2(x0, by), ImVec2(x0 + bw, by + bh), ui::hex(ui::BG3), ui::px(4));
        dl->AddRectFilled(ImVec2(x0, by), ImVec2(x0 + std::max(ui::px(3), len), by + bh), mixCol(q.color, 0.80f), ui::px(4));
        for (size_t i = 0; i < q.values.size(); i++) { const float x = x0 + bw * static_cast<float>(std::max(0.0, std::min(1.0, q.values[i] / top))), dy = (static_cast<int>(i * 7 % 5) - 2) * ui::px(2.6f); dl->AddCircleFilled(ImVec2(x, by + bh * 0.5f + dy), ui::px(3.4f), ui::hex(ui::BG0, 0.85f), 12); dl->AddCircleFilled(ImVec2(x, by + bh * 0.5f + dy), ui::px(2.4f), ui::hex(0xffffff), 12); }
        y += row;
    }
    ui::drawText(dl, ui::F.tiny, ImVec2(x0, y - ui::px(6)), ui::hex(ui::TEXT3), "0"); ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 + w, y - ui::px(6)), ui::hex(ui::TEXT3), ui::fmt(rb.max > 0 ? "máximo posible: %g %s" : "%g %s", top, rb.unit.c_str()));
    return y + ui::px(14) - p.y;
}

// Una fila por mezcla de partida y un punto por opción; la línea une de dónde parte a dónde llega
static float chartDots(ImDrawList* dl, ImVec2 p, float w, const StoryChart& c, const StoryRobot& rb, bool low) {
    float x = p.x, y = p.y; const float lh = ui::px(22);
    for (auto& q : c.series) { dl->AddCircleFilled(ImVec2(x + ui::px(6), y + lh * 0.5f), ui::px(6), ui::hex(q.color), 18); ui::drawText(dl, ui::F.small, ImVec2(x + ui::px(17), y + (lh - ui::F.small->FontSize) * 0.5f), ui::hex(ui::TEXT), q.name); x += ui::px(33) + ui::textSize(ui::F.small, q.name).x; }
    const bool ref = std::isfinite(c.ref);
    if (ref) { for (int k = 0; k < 3; k++) dl->AddLine(ImVec2(x + ui::px(4), y + ui::px(4 + 6 * k)), ImVec2(x + ui::px(4), y + ui::px(7.5f + 6 * k)), ui::hex(0x4F9BFF), 2.f); ui::drawText(dl, ui::F.small, ImVec2(x + ui::px(13), y + (lh - ui::F.small->FontSize) * 0.5f), ui::hex(ui::TEXT), c.ref_name); }
    y += lh + ui::px(8);
    double vmax = ref ? c.ref : 0; for (auto& r : c.rows) for (double v : r.values) vmax = std::max(vmax, v);
    const bool full = rb.max > 0 && vmax > 0.5 * rb.max;            // si la tarea tiene un máximo y se anda cerca, el eje llega hasta él
    const double step = full ? niceStep(rb.max, 5) : niceStep(vmax * 1.08, 4), top = full ? rb.max : std::ceil(vmax * 1.04 / step) * step;
    const float row = ui::px(low ? 27 : 34), nw = ui::px(86), x0 = p.x + nw, x1 = p.x + w - ui::px(12); auto X = [&](double v) { return x0 + (x1 - x0) * static_cast<float>(v / top); };
    const float y0 = y, y1 = y + row * c.rows.size();
    for (double v = 0; v <= top + 1e-9; v += step) { dl->AddLine(ImVec2(X(v), y0), ImVec2(X(v), y1), ui::hex(0xffffff, 0.08f)); ui::drawTextCentered(dl, ui::F.tiny, ImVec2(X(v), y1 + ui::px(10)), ui::hex(ui::TEXT3), ui::fmt("%g", v) + (v + step > top + 1e-9 ? " " + rb.unit : "")); }
    for (auto& r : c.rows) {
        const float cy = y + row * 0.5f;
        if (r.chosen) dl->AddRectFilled(ImVec2(p.x - ui::px(8), y + ui::px(1)), ImVec2(p.x + w + ui::px(8), y + row - ui::px(1)), ui::hex(ui::BG3), ui::px(7));
        ui::drawText(dl, r.chosen ? ui::F.smallM : ui::F.small, ImVec2(p.x, cy - ui::F.small->FontSize * 0.5f), ui::hex(r.chosen ? ui::TEXT : ui::TEXT2), r.name);
        if (r.values.size() > 1) { const auto mm = std::minmax_element(r.values.begin(), r.values.end()); dl->AddLine(ImVec2(X(*mm.first), cy), ImVec2(X(*mm.second), cy), ui::hex(ui::TEXT4), 2.f); }
        y += row;
    }
    if (ref) for (float yy = y0; yy < y1; yy += ui::px(8)) dl->AddLine(ImVec2(X(c.ref), yy), ImVec2(X(c.ref), std::min(y1, yy + ui::px(5))), ui::hex(0x4F9BFF), 2.f);
    y = y0; for (auto& r : c.rows) { for (size_t k = 0; k < r.values.size() && k < c.series.size(); k++) { const ImVec2 q(X(r.values[k]), y + row * 0.5f); float g = 0; for (size_t j = k + 1; j < r.values.size(); j++) if (std::fabs(X(r.values[j]) - q.x) < ui::px(5)) g += ui::px(3.6f);      // tapado por otro: más grande, para que asome
            dl->AddCircleFilled(q, ui::px(8) + g, ui::hex(r.chosen ? ui::BG3 : ui::BG1), 24); dl->AddCircleFilled(q, ui::px(6.2f) + g, ui::hex(c.series[k].color), 24); } y += row; }
    return y1 + ui::px(20) - p.y;
}

// Curva media con su banda y, sobre ella, las generaciones que se ven en la escena (mismo color que su etiqueta)
static float chartCurve(ImDrawList* dl, ImVec2 p, float w, const StoryChart& c, const StoryRobot& rb, const std::vector<StoryTrack>& tracks) {
    const float h = ui::px(186), x0 = p.x + ui::px(38), x1 = p.x + w - ui::px(14), y0 = p.y + ui::px(6), y1 = p.y + h - ui::px(38); if (c.x.size() < 2) return h;
    double vmax = 0; for (double v : c.hi) vmax = std::max(vmax, v); const bool full = rb.max > 0 && vmax > 0.5 * rb.max; const double step = full ? niceStep(rb.max, 5) : niceStep(vmax, 3), top = full ? rb.max : std::ceil(vmax / step) * step, gmax = c.x.back();
    auto X = [&](double g) { return x0 + (x1 - x0) * static_cast<float>(g / gmax); }; auto Y = [&](double v) { return y1 - (y1 - y0) * static_cast<float>(v / top); };
    for (double v = 0; v <= top + 1e-9; v += step) { dl->AddLine(ImVec2(x0, Y(v)), ImVec2(x1, Y(v)), ui::hex(0xffffff, v == 0 ? 0.22f : 0.08f)); ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 - ui::px(7), Y(v) - ui::F.tiny->FontSize * 0.5f), ui::hex(ui::TEXT3), ui::fmt("%g", v) + (v + step > top + 1e-9 ? " " + rb.unit : "")); }
    for (double g : {0.0, 250.0, 500.0, 750.0, 1000.0}) if (g <= gmax) ui::drawTextCentered(dl, ui::F.tiny, ImVec2(X(g), y1 + ui::px(11)), ui::hex(ui::TEXT3), ui::fmt("%g", g));
    ui::drawTextCentered(dl, ui::F.tiny, ImVec2((x0 + x1) * 0.5f, y1 + ui::px(27)), ui::hex(ui::TEXT3), "generación");
    std::vector<ImVec2> l; for (size_t i = 0; i < c.x.size(); i++) l.push_back(ImVec2(X(c.x[i]), Y(c.mean[i])));
    for (size_t i = 0; i + 1 < c.x.size(); i++) dl->AddQuadFilled(ImVec2(X(c.x[i]), Y(c.lo[i])), ImVec2(X(c.x[i]), Y(c.hi[i])), ImVec2(X(c.x[i + 1]), Y(c.hi[i + 1])), ImVec2(X(c.x[i + 1]), Y(c.lo[i + 1])), ui::hex(ui::TEXT2, 0.16f));
    dl->AddPolyline(l.data(), static_cast<int>(l.size()), ui::hex(ui::TEXT2), 0, ui::px(2.4f));
    for (size_t k = 0; k < c.marks.size(); k++) {
        float rgb[3]; genColor(c.marks.size() < 2 ? 1.f : static_cast<float>(k) / (c.marks.size() - 1), rgb); ImVec2 q(X(c.marks[k]), y1);
        for (auto& t : tracks) if (t.gen == c.marks[k] && !t.tr.cand.empty()) { double m = 0; for (double v : t.tr.cand) m += v / t.tr.cand.size(); q.y = Y(m / rb.div); }      // generación 0: la curva parte en la 50; vale la media de sus 100 episodios
        for (size_t i = 0; i < c.x.size(); i++) if (static_cast<int>(c.x[i]) == c.marks[k]) q = l[i];
        dl->AddCircleFilled(q, ui::px(7), ui::hex(ui::BG1), 20); dl->AddCircleFilled(q, ui::px(5.4f), ui::rgbf(rgb), 20);
    }
    return h;
}

// ---------------------------------------------------------------- panel de la derecha

static void storyPanel(App& a, ImVec2 pos, ImVec2 size) {
    StoryState& s = a.story; const StoryScene& e = *s.cur; const StoryRobot& rb = s.st.robots[s.robot];
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    const bool low = size.y < ui::px(780);                            // ventana baja (1366x768): todo más junto, para no tener que desplazar el panel
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(low ? 20 : 26), ui::px(low ? 13 : 22))); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(8), ui::px(low ? 4 : 7)));
    ImGui::Begin("##storypanel", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    if (s.scroll_top) { ImGui::SetScrollY(0); s.scroll_top = false; }
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x;
    ui::textWrapped(low ? ui::F.h3 : ui::F.h2, ui::TEXT, e.title);
    ui::textWrapped(ui::F.small, ui::TEXT3, e.context);
    if (!e.notice.empty()) ui::chipWarn(e.notice);
    ui::vspace(2);
    for (auto& t : e.text) ui::textWrapped(low ? ui::F.small : ui::F.body, ui::TEXT2, t);
    ui::vspace(4);
    ui::caption(e.chart.title);
    { const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = e.chart.type == "barras" ? chartBars(dl, p, w, e.chart, rb, low) : e.chart.type == "puntos" ? chartDots(dl, p, w, e.chart, rb, low) : chartCurve(dl, p, w, e.chart, rb, e.tracks); ImGui::Dummy(ImVec2(w, h)); }
    {   // la lectura, en una frase
        const std::string rd = ui::wrapLines(low ? ui::F.bodyM : ui::F.h3, e.reading, w - ui::px(34)); const ImVec2 ts = ui::textSize(low ? ui::F.bodyM : ui::F.h3, rd);
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ts.y + ui::px(20);
        dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO, 0.75f), ui::px(9)); dl->AddRectFilled(p, ImVec2(p.x + ui::px(5), p.y + h), ui::hex(ui::ACCENT), ui::px(9), ImDrawFlags_RoundCornersLeft);
        ImFont* fr = low ? ui::F.bodyM : ui::F.h3; dl->AddText(fr, fr->FontSize, ImVec2(std::floor(p.x + ui::px(19)), std::floor(p.y + ui::px(9))), ui::hex(ui::TEXT), rd.c_str()); ImGui::Dummy(ImVec2(w, h));
    }
    if (!e.ratios.empty()) {
        auto verdict = [](const StoryRatio& r) { return std::string(r.verdict == "más" ? "gana" : r.verdict == "menos" ? "pierde" : "no claro"); };
        auto interval = [](const StoryRatio& r) { return ui::fmt("[%.2f, %.2f]", r.lo, r.hi); };
        float vmax = 0, imax = 0; for (auto& r : e.ratios) { vmax = std::max(vmax, ui::textSize(ui::F.tiny, verdict(r)).x + ui::px(20)); imax = std::max(imax, ui::textSize(ui::F.small, interval(r)).x); }
        if (!e.compare.empty()) ui::caption(e.compare);
        float tmax = 0, rmax = 0; for (auto& r : e.ratios) { tmax = std::max(tmax, ui::textSize(ui::F.small, r.text).x); rmax = std::max(rmax, ui::textSize(ui::F.bodyM, ui::fmt("×%.2f", r.r)).x); }
        const auto fits = [&](float g, float t) { return t + ui::px(10) + rmax + g + imax + g + vmax <= w; };    // el texto nunca queda pegado a la razón
        const float g = fits(ui::px(14), tmax) ? ui::px(14) : ui::px(8); ImFont* ft = fits(g, tmax) ? ui::F.small : ui::F.tiny;
        for (auto& r : e.ratios) {                       // qué se compara · razón · intervalo · veredicto
            const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(low ? 25 : 27), cy = p.y + h * 0.5f, ix = p.x + w - vmax - g, vx = p.x + w - vmax; const bool up = r.verdict == "más", dn = r.verdict == "menos";
            ui::drawText(dl, ft, ImVec2(p.x, cy - ft->FontSize * 0.5f), ui::hex(ui::TEXT2), r.text);
            ui::drawTextRight(dl, ui::F.small, ImVec2(ix, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), interval(r)); ui::drawTextRight(dl, ui::F.bodyM, ImVec2(ix - imax - g, cy - ui::F.bodyM->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("×%.2f", r.r));
            dl->AddRectFilled(ImVec2(vx, cy - ui::px(11)), ImVec2(vx + vmax, cy + ui::px(11)), ui::hex(up ? ui::GOOD_BG : dn ? ui::CRIT_BG : ui::BG3), ui::px(11)); ui::drawTextCentered(dl, ui::F.tiny, ImVec2(vx + vmax * 0.5f, cy), ui::hex(up ? 0xa6efc6 : dn ? 0xf2a9a6 : ui::TEXT2), verdict(r));
            ImGui::Dummy(ImVec2(w, h - ui::px(7)));
        }
        ui::vspace(1); ui::textWrapped(ui::F.tiny, ui::TEXT3, "Razón entre medias e intervalo de 95 %: si incluye el 1, la diferencia no es clara.");
    }
    ui::textWrapped(ui::F.tiny, ui::TEXT3, e.foot);
    ImGui::End(); ImGui::PopStyleVar(2);
}

// ---------------------------------------------------------------- barras de arriba y de abajo

// Robots y preguntas en una fila, bajo la barra de pestañas
static void storyTop(App& a, const Layout& L) {
    StoryState& s = a.story; const float y0 = Layout::bar(), h = L.top - y0, cy = y0 + h * 0.5f;
    ImGui::SetNextWindowPos(ImVec2(0, y0)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(L.ww), h));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##storytop", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = ui::F.bodyM; float gap = ui::px(8), in = ui::px(14);
    auto width = [&](ImFont* q, float pad, float g) { float w = ui::px(16 + 16 + 25); for (auto& r : s.st.robots) w += ui::textSize(q, r.name).x + 2 * pad; for (auto& u : s.st.questions) w += ui::px(35) + ui::textSize(q, u.name).x + pad + g; return w; };
    if (width(f, in, gap) > L.ww) { f = ui::F.smallM; in = ui::px(11); gap = ui::px(6); }              // ventana angosta: letra un poco menor y todo más junto
    const bool only_open = width(f, in, gap) > L.ww;      // muy angosta: sólo la pregunta abierta muestra su nombre; las demás, su número
    const float qh = ui::px(32); float x = ui::px(16);
    {   // robots: un solo control
        float w = 0; for (auto& r : s.st.robots) w += ui::textSize(f, r.name).x + 2 * in; const ImVec2 p(x, cy - qh * 0.5f); dl->AddRect(p, ImVec2(p.x + w, p.y + qh), ui::hex(ui::LINE2), ui::px(8));
        for (size_t i = 0; i < s.st.robots.size(); i++) {
            const ImVec2 ts = ui::textSize(f, s.st.robots[i].name); const float rw = ts.x + 2 * in; const bool sel = static_cast<int>(i) == s.robot;
            ImGui::SetCursorScreenPos(ImVec2(x, p.y)); ImGui::PushID(static_cast<int>(i)); ImGui::InvisibleButton("r", ImVec2(rw, qh)); ImGui::PopID(); const bool hov = ImGui::IsItemHovered();
            if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); if (ImGui::IsItemClicked()) storyGo(a, static_cast<int>(i), s.question);
            if (sel) dl->AddRectFilled(ImVec2(x + ui::px(2), p.y + ui::px(2)), ImVec2(x + rw - ui::px(2), p.y + qh - ui::px(2)), ui::hex(ui::BG4), ui::px(7));
            ui::drawText(dl, f, ImVec2(x + in, cy - ts.y * 0.5f), ui::hex(sel ? ui::TEXT : hov ? ui::ACCENT_HI : ui::TEXT3), s.st.robots[i].name); x += rw;
        }
        x += ui::px(12); dl->AddLine(ImVec2(x, cy - qh * 0.36f), ImVec2(x, cy + qh * 0.36f), ui::hex(ui::LINE2)); x += ui::px(13);
    }
    for (size_t i = 0; i < s.st.questions.size(); i++) {         // preguntas, en el orden en que se cuentan
        const std::string t = ui::fmt("%zu", i + 1); const std::string& nm = s.st.questions[i].name; const bool ok = s.st.find(s.robot, i) != nullptr, sel = static_cast<int>(i) == s.question;
        const bool named = sel || !only_open; const ImVec2 ts = ui::textSize(f, nm); const float w = named ? ui::px(35) + ts.x + in : qh; const ImVec2 p(x, cy - qh * 0.5f);
        ImGui::SetCursorScreenPos(p); ImGui::PushID(100 + static_cast<int>(i)); ImGui::InvisibleButton("q", ImVec2(w, qh)); ImGui::PopID(); const bool hov = ok && ImGui::IsItemHovered();
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); if (ok && ImGui::IsItemClicked()) storyGo(a, s.robot, static_cast<int>(i));
        if (!ok) ui::tooltip("Todavía no hay datos de este caso en " + s.st.robots[s.robot].name); else if (!named) ui::tooltip(nm);
        dl->AddRectFilled(p, ImVec2(p.x + w, p.y + qh), ui::hex(sel ? ui::ACCENT : hov ? ui::BG4 : ui::BG3, ok ? 1.f : 0.45f), qh * 0.5f);
        const ImVec2 c(p.x + qh * 0.5f, cy); dl->AddCircleFilled(c, ui::px(10.5f), ui::hex(sel ? 0xffffff : ui::BG0, ok ? 1.f : 0.5f), 24); ui::drawTextCentered(dl, ui::F.smallM, c, ui::hex(sel ? ui::ACCENT_DOWN : ok ? ui::TEXT2 : ui::TEXT4), t);
        if (named) ui::drawText(dl, f, ImVec2(p.x + ui::px(35), cy - ts.y * 0.5f), ui::hex(!ok ? ui::TEXT4 : sel ? 0xffffff : ui::TEXT), nm);
        x += w + gap;
    }
    dl->AddLine(ImVec2(0, L.top - 1), ImVec2(static_cast<float>(L.ww), L.top - 1), ui::hex(ui::LINE));
    ImGui::End(); ImGui::PopStyleVar();
}

// Reproducción de una escena: pausa, desde el principio, barra con la marca de dónde terminó cada robot, velocidad y (en Explicar) video.
// Devuelve true si se pidió volver al principio.
static bool playBar(App& a, const Layout& L, const char* id, const std::vector<const Trajectory*>& order, const std::vector<std::string>& names, double total, double& t, float& speed, bool& playing, bool video) {
    const ImVec2 pos(L.left, L.smax.y), size(L.smax.x - L.left, L.wh - L.smax.y - L.status); bool restart = false;
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin(id, nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float cy = pos.y + size.y * 0.5f, xr = pos.x + size.x, vw = video ? ui::px(50) : ui::px(4);
    dl->AddLine(pos, ImVec2(xr, pos.y), ui::hex(ui::LINE));
    ImGui::SetCursorScreenPos(ImVec2(pos.x + ui::px(14), cy - ui::px(19))); if (ui::iconButton("play", playing ? ICON_FA_PAUSE : ICON_FA_PLAY, playing ? "Pausa (espacio)" : "Reproducir (espacio)", false, ui::px(38))) { if (!playing && t >= total) t = 0; playing = !playing; }
    ImGui::SetCursorScreenPos(ImVec2(pos.x + ui::px(54), cy - ui::px(19))); if (ui::iconButton("again", ICON_FA_ROTATE_LEFT, "Desde el principio (R)", false, ui::px(38))) { t = 0; restart = true; }
    if (video) { ImGui::SetCursorScreenPos(ImVec2(xr - ui::px(50), cy - ui::px(18))); if (ui::iconButton("video", a.recording ? ICON_FA_STOP : ICON_FA_VIDEO, a.recording ? "Detener la grabación" : "Guardar esta escena como video (carpeta evoviz_videos)", a.recording, ui::px(36))) storyRecord(a, L); }
    static const char* sp[] = {"½×", "1×", "2×", "4×"}; static const float sv[] = {0.5f, 1.f, 2.f, 4.f}; int si = 1; for (int i = 0; i < 4; i++) if (std::fabs(speed - sv[i]) < 1e-3) si = i;
    const float x0 = pos.x + ui::px(108); const bool speeds = xr - vw - ui::px(188 + 138) - x0 >= ui::px(90);     // en una escena angosta se guardan las velocidades: que quepan la barra y el tiempo
    if (speeds) { ImGui::SetCursorScreenPos(ImVec2(xr - vw - ui::px(188), cy - ui::px(16))); if (ui::segmented("speed", sp, 4, &si, ui::px(176))) speed = sv[si]; }
    const float x1 = std::max(x0 + ui::px(40), xr - vw - ui::px((speeds ? 188 : 12) + 138));
    ImGui::SetCursorScreenPos(ImVec2(x0, cy - ui::px(15))); ImGui::InvisibleButton("bar", ImVec2(x1 - x0, ui::px(30)));
    if (ImGui::IsItemActive() && total > 0 && !a.recording) t = std::max(0.0, std::min(total, static_cast<double>((ImGui::GetIO().MousePos.x - x0) / (x1 - x0)) * total));
    if (ImGui::IsItemHovered()) {
        ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); std::string tip; const float mxp = ImGui::GetIO().MousePos.x;
        for (size_t i = 0; i < order.size(); i++) if (total > 0 && order[i]->steps < 999 && std::fabs(mxp - (x0 + (x1 - x0) * static_cast<float>(order[i]->duration() / total))) < ui::px(6)) tip += (tip.empty() ? "" : "\n") + (i < names.size() ? names[i] : std::string()) + ui::fmt(": termina a los %.1f s", order[i]->duration());
        if (!tip.empty()) ui::tooltip(tip);
    }
    const float fr = total > 0 ? static_cast<float>(std::min(t, total) / total) : 0.f, hh = ui::px(3);
    dl->AddRectFilled(ImVec2(x0, cy - hh), ImVec2(x1, cy + hh), ui::hex(ui::BG4), hh); dl->AddRectFilled(ImVec2(x0, cy - hh), ImVec2(x0 + (x1 - x0) * fr, cy + hh), ui::hex(ui::ACCENT), hh);
    for (auto* tr : order) if (total > 0 && tr->steps < 999 && tr->duration() < total - 1e-6) { const float x = x0 + (x1 - x0) * static_cast<float>(tr->duration() / total); dl->AddLine(ImVec2(x, cy - ui::px(9)), ImVec2(x, cy + ui::px(9)), ui::rgbf(tr->tint), ui::px(2.5f)); }
    dl->AddCircleFilled(ImVec2(x0 + (x1 - x0) * fr, cy), ui::px(8), ui::hex(0xffffff), 24);
    ui::drawText(dl, ui::F.bodyM, ImVec2(x1 + ui::px(18), cy - ui::F.bodyM->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("%.1f de %.1f s", std::min(t, total), total));
    ImGui::End(); ImGui::PopStyleVar();
    return restart;
}

static void storyBottom(App& a, const Layout& L) {
    StoryState& s = a.story; std::vector<std::string> names; for (auto& t : s.cur->tracks) names.push_back(t.name);
    if (playBar(a, L, "##storybottom", s.order, names, s.total(), s.t, s.speed, s.playing, true)) { s.label_pos.clear(); s.scene.snapCamera(); }
}

static void viewStory(App& a, const Layout& L, bool drawn) {
    StoryState& s = a.story; if (!s.cur) return;
    storyOverlay(a, L, drawn);
    storyTop(a, L);
    storyPanel(a, ImVec2(L.smax.x, L.top), ImVec2(L.ww - L.smax.x, L.wh - L.top));
    storyBottom(a, L);
}

// Teclas de la pantalla: números y flechas a los lados para la pregunta, flechas arriba y abajo para el robot
static void storyKeys(App& a, const Layout& L) {
    StoryState& s = a.story; if (!s.ok || !s.cur) return; ImGuiIO& io = ImGui::GetIO();
    if (!io.WantTextInput) {
        const int nq = static_cast<int>(s.st.questions.size()), nr = static_cast<int>(s.st.robots.size());
        auto hit = [](int k) { return ImGui::IsKeyPressed(static_cast<ImGuiKey>(k), false); };      // sin repetición: una pulsación larga cuenta una vez
        if (hit(ImGuiKey_RightArrow) || hit(ImGuiKey_PageDown)) for (int q = s.question + 1; q < nq; q++) if (s.st.find(s.robot, q)) { storyGo(a, s.robot, q); break; }
        if (hit(ImGuiKey_LeftArrow) || hit(ImGuiKey_PageUp)) for (int q = s.question - 1; q >= 0; q--) if (s.st.find(s.robot, q)) { storyGo(a, s.robot, q); break; }
        if (hit(ImGuiKey_DownArrow)) storyGo(a, std::min(nr - 1, s.robot + 1), s.question);
        if (hit(ImGuiKey_UpArrow)) storyGo(a, std::max(0, s.robot - 1), s.question);
        for (int i = 0; i < nq && i < 9; i++) if ((hit(ImGuiKey_1 + i) || hit(ImGuiKey_Keypad1 + i)) && s.st.find(s.robot, i)) storyGo(a, s.robot, i);
        if (hit(ImGuiKey_Space)) { if (!s.playing && s.t >= s.total()) s.t = 0; s.playing = !s.playing; }
        if (hit(ImGuiKey_R)) { s.t = 0; s.label_pos.clear(); s.scene.snapCamera(); }
        if (hit(ImGuiKey_Equal) || hit(ImGuiKey_RightBracket) || hit(ImGuiKey_KeypadAdd)) s.speed = std::min(4.f, s.speed * 2.f);      // RightBracket: ahí está el + en el teclado latinoamericano
        if (hit(ImGuiKey_Minus) || hit(ImGuiKey_KeypadSubtract)) s.speed = std::max(0.5f, s.speed / 2.f);
    }
    const bool in = io.MousePos.x >= L.smin.x && io.MousePos.x < L.smax.x && io.MousePos.y >= L.smin.y && io.MousePos.y < L.smax.y;
    if (!io.WantCaptureMouse && in) {
        if (ImGui::IsMouseDragging(ImGuiMouseButton_Left, 3.f)) { s.scene.user_azim += io.MouseDelta.x * 0.3; s.scene.user_elev = std::max(-85.0, std::min(85.0, s.scene.user_elev - io.MouseDelta.y * 0.3)); }
        if (io.MouseWheel != 0) s.scene.user_zoom = std::max(0.3, std::min(4.0, s.scene.user_zoom * std::pow(0.9, io.MouseWheel)));
        if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { s.scene.user_azim = s.scene.user_elev = 0; s.scene.user_zoom = 1; }
    }
}

// Autoprueba (evoviz --probar): recorre todas las escenas, pantalla completa, un video corto, las demás pestañas y una imagen del Visor. true = terminó
static bool storyProbe(App& a, const Layout& L, double dt) {
    static size_t i = 0; static int stage = 0, frames = 0, bad = 0; static double t = 0, sum = 0, worst = 0; static bool fresh = true;
    StoryState& s = a.story; if (!s.ok) { std::printf("MAL: %s\n", s.err.c_str()); return true; }
    auto next = [&]() { t = sum = worst = 0; frames = 0; fresh = true; };
    t += dt; if (t > 0.25) { sum += dt; worst = std::max(worst, dt); frames++; }
    auto report = [&](const std::string& what) { std::printf("%-34s %4dx%-4d  %5.1f ms por cuadro, el peor %5.1f  (calidad %d)\n", what.c_str(), L.ww, L.wh, 1000 * sum / std::max(1, frames), 1000 * worst, a.quality); std::fflush(stdout); };
    if (stage == 0) {
        const StoryScene& e = s.st.scenes[i]; int r = 0, q = 0;
        for (size_t k = 0; k < s.st.robots.size(); k++) if (s.st.robots[k].id == e.robot) r = static_cast<int>(k);
        for (size_t k = 0; k < s.st.questions.size(); k++) if (s.st.questions[k].id == e.question) q = static_cast<int>(k);
        if (fresh) { fresh = false; storyGo(a, r, q); s.speed = 4; return false; }
        if (t < 1.0) return false;
        const bool ok = s.cur == &e && s.err.empty() && !s.order.empty(); bad += !ok; report((ok ? "" : "MAL ") + e.robot + " · " + e.question); if (!ok) std::printf("    %s\n", s.err.c_str());
        next(); if (++i == s.st.scenes.size()) { stage = 1; a.toggle_full = true; }
    } else if (stage == 1) { if (t < 1.5) return false; bad += !a.fullscreen; report(a.fullscreen ? "pantalla completa" : "MAL pantalla completa"); a.toggle_full = true; next(); stage = 2; }
    else if (stage == 2) { if (t < 1.0) return false; bad += a.fullscreen; report(a.fullscreen ? "MAL no volvió de pantalla completa" : "de vuelta en la ventana"); storyGo(a, 1, 0); next(); stage = 3; }
    else if (stage == 3) { if (t < 0.5) return false; s.speed = 4; storyRecord(a, L, "prueba"); bad += !a.recording; next(); stage = 4; }
    else if (stage == 4) {
        if (a.recording && t < 60) return false;
        std::error_code ec; const auto sz = std::filesystem::file_size(a.out_path, ec); bad += ec || sz < 10000; std::printf("%s video %s (%.1f MB)\n", ec || sz < 10000 ? "MAL" : "", a.out_path, ec ? 0.0 : sz / 1e6); std::filesystem::remove(a.out_path, ec);
        next(); stage = 5;
    } else if (stage == 8) {                     // Visor: un ejemplo de verdad, con sus robots recién simulados
        static double since = 0; if (fresh) { fresh = false; since = 0; a.view = View::Viewer; viewerExample(a, 1); return false; }
        const bool ready = a.hasCamps() && !a.camp_load && !a.job && !a.order.empty(); if (!ready && t < 25) { since = t; sum = worst = 0; frames = 0; return false; }
        if (t < since + 1.0) return false; bad += !ready; report(ready ? "Visor" : "MAL Visor: no abrió el ejemplo"); if (ready) std::printf("    %d robots, listos en %.1f s\n", static_cast<int>(a.order.size()), since);
        next(); stage = 9;
    } else if (stage == 9) {                     // y una imagen de esa escena
        static std::string png; if (fresh) { fresh = false; png = freePath(std::filesystem::path(a.viewer_path).replace_extension(".png").string()); a.want_png = true; return false; }
        if (t < 0.4) return false; std::error_code ec; const auto sz = std::filesystem::file_size(png, ec); const bool ok = !ec && sz > 10000; bad += !ok; std::printf("%s imagen %s (%.1f MB)\n", ok ? "" : "MAL", png.c_str(), ec ? 0.0 : sz / 1e6); if (!ec) std::filesystem::remove(png, ec);
        next(); stage = 10;
    } else if (stage >= 5 && stage < 11) {       // las demás pestañas
        static const View vs[] = {View::Graphs, View::Table, View::Cell, View::Viewer, View::Viewer, View::Story}; static const char* nm[] = {"Gráficos", "Biblioteca", "Estudio", "", "", "de vuelta en Explicar"}; const int k = stage - 5;
        if (fresh) { fresh = false; if (k == 2) { a.tb.path = 2; a.tb.phase = 1; a.tb.kase = 1; a.tb.robot = 0; a.tb.mix = 0; a.tb.want = true; } a.view = vs[k]; return false; }
        if (t < 1.0) return false; const bool ok = k == 0 ? a.gr.ok : k == 1 ? a.tb.ok : k == 2 ? a.tb.ok && !a.tb.order.empty() : true; bad += !ok; report((ok ? "" : "MAL ") + std::string(nm[k])); if (!ok) std::printf("    %s\n", k == 0 ? a.gr.err.c_str() : k == 1 ? a.tb.err.c_str() : a.tb.missing ? "faltan episodios" : a.tb.scene_err.c_str());
        next(); stage++;
    } else { std::printf(bad ? "\n%d COSAS MAL\n" : "\nTodo bien\n", bad); return true; }
    return false;
}
