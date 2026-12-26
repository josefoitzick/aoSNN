// evoviz: la Tabla y el Estudio. La Tabla es la de la tesis en una pantalla (2 caminos × 3 casos × 3 fases en cada robot); cada casilla
// abre su Estudio: los robots con su red real, el resultado, el aprendizaje, los operadores y la red. En el Estudio también se puede pedir
// «todos» en cualquiera de los cuatro ejes: entonces compara las casillas del grupo. Números: evoviz/numeros/; corridas: la carpeta de datos.
#pragma once
#include "charts.hpp"
#include "exam.hpp"
#include "texto.hpp"
#include <set>
#include "view_story.hpp"


// ---------------------------------------------------------------- estado y avance

static void tablaInit(App& a) { std::snprintf(a.viewer_path, sizeof a.viewer_path, "%s", (videoDir() + "/visor.mp4").c_str()); a.tb.ok = a.tb.T.load(numerosDir() + "/tabla.json", datosDir() + "/corridas", a.tb.err); }

// Abre el Estudio con esa elección (0 o -1 = todos). Los episodios se leen en el próximo tick: cambiar de modelo recrea el contexto de MuJoCo
static void tablaGo(App& a, int path, int phase, int kase, int robot, int mix = 0) {
    if (a.view != View::Cell) a.remember();          // se llegó por un enlace: Esc vuelve
    TablaState& s = a.tb; s.path = path; s.phase = phase; s.kase = kase; s.robot = robot; s.mix = kase == 3 ? mix : 0; s.want = s.scroll_top = true; a.view = View::Cell;
}

static std::string verdictText(const std::string& v) { return v == "más" ? "rinde más" : v == "menos" ? "rinde menos" : "no se distingue"; }
static std::string ratioText(const TablaRatio& r) { return ui::fmt("×%.2f", r.r) + (std::isfinite(r.lo) ? ui::fmt("  [%.2f, %.2f]", r.lo, r.hi) : ""); }
static std::string valueText(double v, const TablaRobot& rb) { return ui::fmt("%.1f %s", v, rb.unit.c_str()); }

static void tablaApply(App& a) {
    TablaState& s = a.tb; if (!s.ok || !s.want) return; s.want = false;
    if (s.whole() && s.mix && !s.T.find(s.path, s.phase, s.kase, s.robot, s.mix)) s.mix = 0;          // el AOS con estado se corrió desde las mezclas 1, 3 y 5: desde la 2 o la 4 se muestran todas
    s.cur = nullptr; s.shown.clear(); s.order.clear(); s.trs.clear(); s.sel = 0; s.missing = 0; s.scene_err.clear(); s.genome_of = -1; s.genome_err.clear(); s.tel.reset(); s.t = 0; s.playing = true;
    if (!s.whole()) return;
    s.cur = s.T.find(s.path, s.phase, s.kase, s.robot, s.mix); if (!s.cur) return;
    const std::vector<TablaRun>& rs = s.cur->runs; std::vector<int> pick; const bool pooled = s.kase == 3 && s.mix == 0;
    if (pooled) {                                     // una corrida de cada mezcla: la más parecida a la media de esa mezcla
        std::map<int, std::vector<int>> by; for (size_t i = 0; i < rs.size(); i++) by[rs[i].mix].push_back(static_cast<int>(i));
        for (auto& kv : by) { double m = 0; for (int i : kv.second) m += rs[i].value / kv.second.size(); pick.push_back(*std::min_element(kv.second.begin(), kv.second.end(), [&](int x, int y) { return std::fabs(rs[x].value - m) < std::fabs(rs[y].value - m); })); }
    } else {                                          // hasta 10, repartidas de la mejor a la peor
        std::vector<int> o(rs.size()); for (size_t i = 0; i < o.size(); i++) o[i] = static_cast<int>(i); std::stable_sort(o.begin(), o.end(), [&](int x, int y) { return rs[x].value > rs[y].value; });
        const size_t n = std::min<size_t>(10, o.size()); for (size_t k = 0; k < n; k++) pick.push_back(o[n < 2 ? 0 : static_cast<size_t>(std::lround(k * (o.size() - 1.0) / (n - 1)))]);
    }
    s.trs.reserve(pick.size()); const unsigned col = ARM_COL[s.phase];
    for (int i : pick) {
        Trajectory tr; std::string e, src; const StoryTrack tk = Tabla::track(rs[i]);
        if (!loadTray(s.T.dir + "/" + tk.tray, tr, e, &src) || src != traySource(tk)) { s.missing++; continue; }
        tr.seed = rs[i].seed; tr.label = pooled ? ui::fmt("mezcla %d", rs[i].mix) : ui::fmt("s%d", rs[i].seed); tr.has_tint = true; for (int k = 0; k < 3; k++) tr.tint[k] = ((col >> (16 - 8 * k)) & 255) / 255.f; tr.tint[3] = 1.f;
        s.trs.push_back(std::move(tr)); s.shown.push_back(i);
    }
    for (auto& tr : s.trs) s.order.push_back(&tr);
    if (s.order.empty()) return;
    for (size_t i = 0; i < s.shown.size(); i++) if (std::fabs(rs[s.shown[i]].value - s.cur->mean) < std::fabs(rs[s.shown[s.sel]].value - s.cur->mean)) s.sel = static_cast<int>(i);      // de entrada, la más parecida al promedio
    const std::string old = s.scene.model(); std::string er;
    if (!s.scene.load(a.root, s.order[0]->model, static_cast<int>(s.order.size()), er)) { s.scene_err = er; s.order.clear(); return; }
    if (s.scene.model() != old || !s.scene.hasContext()) s.scene.makeContext();
    s.scene.snapCamera(); s.scene.user_zoom = 1; s.scene.user_azim = s.scene.user_elev = 0;
}

static void tablaTick(App& a, double dt) {
    TablaState& s = a.tb; tablaApply(a); if (s.order.empty()) return;
    if (s.playing) s.t += std::min(dt, 0.1) * s.speed;
    if (s.t > s.total() + s.hold * s.speed) s.t = 0;
}

// Red del robot elegido y, en segundo plano, los disparos de su episodio
static void tablaNet(App& a) {
    TablaState& s = a.tb; if (!s.cur || s.order.empty() || s.genome_of == s.sel) return;
    s.genome_of = s.sel; s.genome_err.clear(); s.tel.reset(); const StoryTrack tk = Tabla::track(s.cur->runs[s.shown[s.sel]]);
    if (!Story::openTrack(s.T.dir, tk, s.run, s.genome, s.genome_err)) return;
    s.genome_err.clear(); auto job = std::make_shared<TelJob>(); s.tel = job; const Run run = s.run; const neat::Genome g = s.genome; const std::string root = a.root; const Trajectory& tr = *s.order[s.sel];
    const uint64_t seed = examSeed(run.seed, tr.cand.empty() ? 0 : typicalEpisode(tr.cand, s.T.robots[s.robot].unit == "s"));
    Workers::get().post([job, run, g, root, seed]() { try { job->tel = telemetry(run, g, root, seed); job->ok = !job->tel.counts.empty(); } catch (const std::exception& e) { job->err = e.what(); } job->done = true; });
}

// Las corridas de la casilla en el Visor (más detalle: sensores, motores, disparos y diagnóstico)
static void openRunsInViewer(App& a, const std::string& campaign, const std::string& env, const std::vector<std::string>& arms, const std::vector<int>& seeds, const std::string& title) {
    std::error_code ec; if (!std::filesystem::is_directory(campaign, ec)) { a.toast("Esas corridas no están en este equipo: " + campaign, 2); return; }
    if (a.view != View::Viewer) a.remember();
    a.openDirs({campaign}, title); if (a.camp_load) { a.camp_load->want_env = env; a.camp_load->want_conds = arms; a.camp_load->want_seeds = seeds; }
}
// El título del Visor cuando se llega con un botón «Ver …» de una ficha o de un gráfico: su campaña y su robot, como en Campañas. Un texto que no empieza así ya es un título
static std::string runsTitle(const App& a, const std::string& folder, const std::string& env, const std::string& button) {
    if (!button.empty() && button.rfind("Ver ", 0) != 0) return button;
    for (auto& s : a.rn.C.sections) for (auto& c : s.campaigns) for (auto& r : c.robots) for (auto& z : r.arms) if (z.folder == folder && z.env == env) return c.name + " · " + r.name;
    return button.empty() ? folder : button;
}
// Para empezar en el Visor: cinco semillas de un robot con la mezcla uniforme, fija y con el AOS sin estado (recursos amplios)
static void viewerExample(App& a, int robot) {
    TablaState& s = a.tb; const TablaCell *f = s.T.find(1, 0, 1, robot), *m = s.T.find(1, 1, 1, robot); if (!f || f->runs.empty()) { a.toast("No hay corridas de ese robot en este equipo", 2); return; }
    auto up = [&](const TablaRun& r) { return (std::filesystem::path(s.T.dir) / r.dir).parent_path(); }; const std::filesystem::path d = up(f->runs[0]); std::vector<std::string> arms = {d.filename().string()}; std::set<int> have, both;
    if (m && !m->runs.empty() && up(m->runs[0]).parent_path() == d.parent_path()) { arms.push_back(up(m->runs[0]).filename().string()); for (auto& r : m->runs) have.insert(r.seed); }
    std::vector<int> seeds; for (auto& r : f->runs) both.insert(r.seed); const size_t most = robot == 0 ? 3 : 5; for (int q : both) if (seeds.size() < most && (have.empty() || have.count(q))) seeds.push_back(q);   // el péndulo va en una fila: con tres semillas se ve grande
    openRunsInViewer(a, d.parent_path().parent_path().string(), d.parent_path().filename().string(), arms, seeds, s.T.robots[robot].name + " · uniforme, recursos amplios");
}
static void tablaToViewer(App& a) {
    TablaState& s = a.tb; if (!s.cur || s.cur->runs.empty()) return; const TablaRun& r = s.cur->runs[s.shown.empty() ? 0 : s.shown[s.sel]]; const std::filesystem::path d = std::filesystem::path(s.T.dir) / r.dir;
    std::vector<int> seeds; for (int i : s.shown) if (std::filesystem::path(s.cur->runs[i].dir).parent_path() == std::filesystem::path(r.dir).parent_path() && seeds.size() < 6) seeds.push_back(s.cur->runs[i].seed);
    openRunsInViewer(a, d.parent_path().parent_path().parent_path().string(), d.parent_path().parent_path().filename().string(), {d.parent_path().filename().string()}, seeds, s.cur->title);
}

// ---------------------------------------------------------------- la tabla

// Una casilla: nivel, barra con la marca azul de la mezcla afinada de su tanda y la razón. Devuelve si se hizo clic
static bool tableCell(App& a, ImVec2 p, ImVec2 z, int path, int phase, int kase, int robot) {
    TablaState& s = a.tb; ImDrawList* dl = ImGui::GetWindowDrawList(); const TablaCell* c = s.T.find(path, phase, kase, robot); const TablaRobot& rb = s.T.robots[robot]; const ImVec2 e(p.x + z.x, p.y + z.y);
    ImGui::SetCursorScreenPos(p); ImGui::PushID(path * 1000 + phase * 100 + kase * 10 + robot); ImGui::InvisibleButton("c", z); ImGui::PopID(); const bool hov = c && ImGui::IsItemHovered(), click = c && ImGui::IsItemClicked();
    if (!c) {
        dl->AddRect(p, e, ui::hex(ui::LINE), ui::px(8)); const bool never = rb.id == "ant" && phase == 2;
        if (never || z.y < ui::px(44)) ui::drawTextCentered(dl, ui::F.tiny, ImVec2((p.x + e.x) * 0.5f, (p.y + e.y) * 0.5f), ui::hex(ui::TEXT4), never ? "no se corrió" : "en curso");
        else ui::drawTextCentered(dl, ui::F.tiny, ImVec2((p.x + e.x) * 0.5f, (p.y + e.y) * 0.5f), ui::hex(ui::TEXT4), "en curso");
        if (never) ui::tooltip("La fase 2 no se corrió en Ant."); else ui::tooltip("Faltan corridas por terminar en los clusters.");
        return false;
    }
    const TablaRatio* r = s.versus == 0 ? (c->has_level ? &c->level : nullptr) : c->ratio("fija"); const bool up = r && r->verdict == "más", dn = r && r->verdict == "menos";
    dl->AddRectFilled(p, e, ui::hex(up ? 0x10311f : dn ? 0x391b1d : ui::BG2), ui::px(8)); if (hov) { dl->AddRect(p, e, ui::hex(ui::ACCENT_HI), ui::px(8), 0, ui::px(1.6f)); ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); }
    const float in = ui::px(9), xl = p.x + in, xr = e.x - in; ImFont *fv = z.y >= ui::px(72) ? ui::F.h3 : ui::F.bodyM, *fr = z.y >= ui::px(47) ? ui::F.smallM : ui::F.tiny; const float gap = std::max(ui::px(2), (z.y - fv->FontSize - ui::px(6) - fr->FontSize) / 4.f); float y = p.y + gap;
    const std::string v = ui::fmt("%.1f", c->mean); ui::drawText(dl, fv, ImVec2(xl, y), ui::hex(ui::TEXT), v); ui::drawText(dl, ui::F.small, ImVec2(xl + ui::textSize(fv, v).x + ui::px(4), y + fv->FontSize - ui::F.small->FontSize - ui::px(1)), ui::hex(ui::TEXT3), rb.unit);
    if (!c->partial.empty()) { const float vx = xl + ui::textSize(fv, v).x + ui::px(4) + ui::textSize(ui::F.small, rb.unit).x; const std::string t = xr - vx > ui::textSize(ui::F.tiny, c->partial).x + ui::px(8) ? c->partial : "*"; if (t == "*") s.star = c->partial; ui::drawTextRight(dl, ui::F.tiny, ImVec2(xr, y + fv->FontSize - ui::F.tiny->FontSize - ui::px(1.5f)), ui::hex(ui::WARN), t); }
    y += fv->FontSize + gap; const float bh = ui::px(6), top = static_cast<float>(rb.max > 0 ? rb.max : rb.axis), bw = xr - xl;
    dl->AddRectFilled(ImVec2(xl, y), ImVec2(xr, y + bh), ui::hex(ui::INK, 0.09f), bh * 0.5f); dl->AddRectFilled(ImVec2(xl, y), ImVec2(xl + std::max(bh, bw * std::min(1.f, static_cast<float>(c->mean) / top)), y + bh), ui::hex(ARM_COL[phase]), bh * 0.5f);
    if (std::isfinite(c->tuned)) { const float x = xl + bw * std::min(1.f, static_cast<float>(c->tuned) / top); dl->AddRectFilled(ImVec2(x - ui::px(2.4f), y - ui::px(4)), ImVec2(x + ui::px(2.4f), y + bh + ui::px(4)), ui::hex(up ? 0x10311f : dn ? 0x391b1d : ui::BG2)); dl->AddRectFilled(ImVec2(x - ui::px(1.2f), y - ui::px(3)), ImVec2(x + ui::px(1.2f), y + bh + ui::px(3)), ui::hex(TUNED_COL)); }
    y += bh + gap;
    if (r) { const std::string t = ui::fmt("×%.2f", r->r); ui::drawText(dl, fr, ImVec2(xl, y), ui::hex(up ? 0x9cecbf : dn ? 0xffb0ac : ui::TEXT2), t); const std::string w = up ? "más" : dn ? "menos" : "no claro"; if (bw > ui::textSize(fr, up || dn ? t : "×0.88").x + ui::textSize(ui::F.tiny, w).x + ui::px(up || dn ? 6 : 10)) ui::drawTextRight(dl, ui::F.tiny, ImVec2(xr, y + fr->FontSize - ui::F.tiny->FontSize), ui::hex(up ? 0x9cecbf : dn ? 0xffb0ac : ui::TEXT3), w); }
    else { const std::string t = s.versus == 0 ? (bw > ui::px(74) ? "referencia" : "refer.") : bw > ui::px(74) ? "es la fija" : "fija"; ui::drawText(dl, ui::F.tiny, ImVec2(xl, y + fr->FontSize - ui::F.tiny->FontSize), ui::hex(s.versus == 0 ? 0x9cc6ff : ui::TEXT3), t); }
    if (hov) chart::tip(rb.name + " · " + s.T.paths[path - 1].name + "\n" + c->title + ui::fmt(": %.1f %s (%zu corridas)", c->mean, rb.unit.c_str(), c->runs.size()) + "\n" + c->reading + (c->partial.empty() ? "" : "\nVan " + c->partial + " corridas por mezcla: " + rb.name + " sigue corriendo.") + "\nClic: abrir su estudio.");
    return click;
}

// El nombre de una fase en el ancho de su columna: entero; si no cabe, «(anterior)» debajo; y si no, «AOS» en una línea aparte
static std::vector<std::string> phaseLines(const std::string& name, float w) {
    auto fits = [&](const std::string& t) { return ui::textSize(ui::F.tiny, t).x <= w; }; if (fits(name)) return {name};
    const size_t par = name.find(" ("); const std::string base = name.substr(0, par); std::vector<std::string> v; const size_t sp = base.find(' ');
    if (fits(base) || sp == std::string::npos) v = {base}; else v = {base.substr(0, sp), base.substr(sp + 1)};
    if (par != std::string::npos) v.push_back(name.substr(par + 1));
    return v;
}

static void tableMatrix(App& a, ImVec2 p, ImVec2 z) {
    TablaState& s = a.tb; ImDrawList* dl = ImGui::GetWindowDrawList(); const int nr = static_cast<int>(s.T.robots.size()), np = static_cast<int>(s.T.phases.size());
    const float lw = std::max(ui::px(104), std::min(ui::px(150), z.x * 0.085f)), gr = ui::px(16), gc = ui::px(5), cw = (z.x - lw - gr * nr - gc * (np - 1) * nr) / (nr * np), h1 = ui::px(30), hp = ui::px(z.y < ui::px(470) ? 27.f : 32.f);
    std::vector<std::vector<std::string>> heads; size_t most = 1; for (auto& f : s.T.phases) { heads.push_back(phaseLines(f.name, cw - ui::px(22))); most = std::max(most, heads.back().size()); }
    const float h2 = ui::px(most == 1 ? 22.f : 6.f + 14.f * most), rh = std::max(ui::px(45), std::min(ui::px(118), (z.y - h1 - h2 - 2 * hp - ui::px(8)) / 6.f - gc));
    auto X = [&](int r, int f) { return p.x + lw + gr * (r + 1) + r * (np * cw + (np - 1) * gc) + f * (cw + gc); }; const ImVec2 m = ImGui::GetIO().MousePos; (void)m;
    auto link = [&](const char* id, ImVec2 q, ImVec2 w, const std::string& t) { ImGui::SetCursorScreenPos(q); ImGui::InvisibleButton(id, w); const bool h = ImGui::IsItemHovered(); if (h) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); ui::tooltip(t); return std::make_pair(h, ImGui::IsItemClicked()); };
    float y = p.y;
    for (int r = 0; r < nr; r++) {          // robots y, debajo, las fases
        const float x0 = X(r, 0), w = np * cw + (np - 1) * gc; ImGui::PushID(r); const auto k = link("rb", ImVec2(x0, y), ImVec2(w, h1), "Ver todo lo de " + s.T.robots[r].name); ImGui::PopID(); if (k.second) tablaGo(a, 0, -1, 0, r);
        ui::drawText(dl, ui::F.h3, ImVec2(x0 + ui::px(2), y + ui::px(3)), ui::hex(k.first ? ui::ACCENT_HI : ui::TEXT), s.T.robots[r].name); const float tw = ui::textSize(ui::F.h3, s.T.robots[r].name).x;
        const std::string lv = s.T.robots[r].unit == "s" ? "segundos, de 50" : s.T.robots[r].id == "ant" ? "metros en 50 s" : "metros en 8 s"; if (w - tw > ui::textSize(ui::F.tiny, lv).x + ui::px(14)) ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 + w - ui::px(2), y + ui::px(9)), ui::hex(ui::TEXT3), lv);
        dl->AddLine(ImVec2(x0, y + h1), ImVec2(x0 + w, y + h1), ui::hex(ui::LINE2));
        for (int f = 0; f < np; f++) {
            const float x = X(r, f); ImGui::PushID(r * 10 + f); const auto q = link("ph", ImVec2(x, y + h1), ImVec2(cw, h2), s.T.phases[f].name + " en " + s.T.robots[r].name + ": comparar sus casillas" + (isOlder(s.T.phases[f].name) ? std::string("\n") + OLDER_NOTE : "")); ImGui::PopID(); if (q.second) tablaGo(a, 0, f, 0, r);
            const ImU32 col = ui::hex(q.first ? ui::ACCENT_HI : ui::TEXT2); dl->AddCircleFilled(ImVec2(x + ui::px(6), y + h1 + ui::px(12)), ui::px(4), ui::hex(ARM_COL[f]), 14);
            for (size_t k = 0; k < heads[f].size(); k++) ui::drawText(dl, ui::F.tiny, ImVec2(x + ui::px(14), y + h1 + ui::px(4.f + 14.f * k)), col, heads[f][k]);
        }
    }
    y += h1 + h2;
    for (int c = 1; c <= 2; c++) {
        const TablaItem& it = s.T.paths[c - 1]; ImGui::PushID(100 + c); const auto k = link("path", ImVec2(p.x, y), ImVec2(z.x, hp), "Comparar todas las casillas de este camino"); ImGui::PopID(); if (k.second) tablaGo(a, c, -1, 0, -1);
        ui::drawText(dl, ui::F.bodyM, ImVec2(p.x, y + hp - ui::px(24)), ui::hex(k.first ? ui::ACCENT_HI : ui::TEXT), it.name); ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::textSize(ui::F.bodyM, it.name).x + ui::px(12), y + hp - ui::px(22.5f)), ui::hex(ui::TEXT3), it.detail);
        y += hp;
        for (int q = 1; q <= 3; q++) {
            ImGui::PushID(200 + c * 10 + q); const auto e = link("case", ImVec2(p.x, y), ImVec2(lw, rh), "Comparar este caso en los cuatro robots"); ImGui::PopID(); if (e.second) tablaGo(a, c, -1, q, -1);
            const TablaItem& cs = s.T.cases[q - 1]; const bool two = rh >= ui::px(56) && lw >= ui::px(116); ui::drawText(dl, ui::F.smallM, ImVec2(p.x, y + rh * 0.5f - (two ? ui::F.smallM->FontSize + ui::px(1) : ui::F.smallM->FontSize * 0.5f)), ui::hex(e.first ? ui::ACCENT_HI : ui::TEXT), cs.name);
            if (two) ui::drawText(dl, ui::F.tiny, ImVec2(p.x, y + rh * 0.5f + ui::px(3)), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.tiny, q == 1 ? "todos por igual" : q == 2 ? "la de Optuna" : "sorteadas", lw));
            for (int r = 0; r < nr; r++) for (int f = 0; f < np; f++) if (tableCell(a, ImVec2(X(r, f), y), ImVec2(cw, rh), c, f, q, r)) tablaGo(a, c, f, q, r);
            y += rh + gc;
        }
    }
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(z.x, y - p.y));
}

static void tableRuns(App& a, float w);          // «Campañas» (view_corridas.hpp)

static void viewTable(App& a, ImVec2 pos, ImVec2 size) {
    TablaState& s = a.tb; ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(22), ui::px(14)));
    ImGui::Begin("##table", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    if (!s.ok) { ui::emptyState(ICON_FA_TABLE_CELLS, "Faltan los números de la tabla", s.err + "\nSe calculan con: python3 evoviz/tools/evoviz_datos.py"); ImGui::End(); ImGui::PopStyleVar(); return; }
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x; const ImVec2 p = ImGui::GetCursorScreenPos(); const float hh = ui::px(40);
    if (s.part == 1) { tableRuns(a, w); ImGui::End(); ImGui::PopStyleVar(); return; }                      // «Campañas», que se elige en la barra de arriba
    static const char* vs[] = {"la mezcla afinada", "la misma mezcla, fija"}; const float vw = ui::px(334), lx = p.x + w - vw; ImGui::SetCursorScreenPos(ImVec2(lx, p.y + ui::px(2))); ui::segmented("versus", vs, 2, &s.versus, vw);
    ui::drawTextRight(dl, ui::F.small, ImVec2(lx - ui::px(10), p.y + ui::px(10)), ui::hex(ui::TEXT2), "Comparar con");
    const float room = lx - ui::px(26) - ui::textSize(ui::F.small, "Comparar con").x - p.x;
    for (const char* hint : {"Un clic en una casilla abre su estudio.  «Anterior»: el AOS con estado de la tesis es hoy el Q-learning tabular.", "Un clic en una casilla abre su estudio."}) if (room > ui::textSize(ui::F.small, hint).x) { ui::drawText(dl, ui::F.small, ImVec2(p.x, p.y + ui::px(10)), ui::hex(ui::TEXT3), hint); break; }
    const float foot = ui::px(30), mh = size.y - ui::px(28) - hh - foot; s.star.clear(); tableMatrix(a, ImVec2(p.x, p.y + hh + ui::px(2)), ImVec2(w, mh));
    {   // cómo se lee
        const ImVec2 q = ImGui::GetCursorScreenPos(); float x = p.x; const float y = q.y + ui::px(4); auto put = [&](const std::string& t, unsigned c) { ui::drawText(dl, ui::F.small, ImVec2(x, y), ui::hex(c), t); x += ui::textSize(ui::F.small, t).x + ui::px(16); };
        auto box = [&](unsigned c) { dl->AddRectFilled(ImVec2(x, y + ui::px(2)), ImVec2(x + ui::px(16), y + ui::px(15)), ui::hex(c), ui::px(4)); x += ui::px(22); };
        box(0x14452a); put("rinde más", ui::TEXT2); box(0x5a2629); put("rinde menos", ui::TEXT2); box(ui::BG4); put("no claro: el intervalo de 95 % incluye el 1", ui::TEXT2);
        dl->AddRectFilled(ImVec2(x + ui::px(2), y + ui::px(1)), ImVec2(x + ui::px(4.4f), y + ui::px(16)), ui::hex(TUNED_COL)); x += ui::px(11); put(w > ui::px(1250) ? "mezcla afinada de la misma tanda (corrida junto a ellas: mismas semillas y cluster)" : "mezcla afinada de la misma tanda", ui::TEXT2);
        if (!s.star.empty()) put("* van " + s.star + " corridas", ui::WARN);
        ImGui::Dummy(ImVec2(w, ui::px(22)));
    }
    ImGui::End(); ImGui::PopStyleVar();
}

// ---------------------------------------------------------------- Estudio: los cuatro selectores

static bool tablaHas(const TablaState& s, int path, int phase, int kase, int robot) {
    for (auto& c : s.T.cells) if (c.mix == 0 && (path <= 0 || c.path == path) && (phase < 0 || c.phase == phase) && (kase <= 0 || c.kase == kase) && (robot < 0 || c.robot == s.T.robots[robot].id)) return true;
    return false;
}

static void tablaSide(App& a, ImVec2 pos, ImVec2 size) {
    TablaState& s = a.tb; const bool low = size.y < ui::px(780); ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(12), ui::px(low ? 8 : 14))); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(4), ui::px(low ? 1.5f : 3)));
    ImGui::Begin("##cellside", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(low ? 28 : 32); dl->AddLine(ImVec2(pos.x + size.x - 1, pos.y), ImVec2(pos.x + size.x - 1, pos.y + size.y), ui::hex(ui::LINE));
    auto row = [&](int id, const std::string& n, bool sel, bool ok, unsigned dot, const std::string& tipx) {
        const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::PushID(id); ImGui::InvisibleButton("s", ImVec2(w, h)); ImGui::PopID(); const bool hov = ok && ImGui::IsItemHovered(), click = ok && ImGui::IsItemClicked(); if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (sel) { dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO), ui::px(7)); dl->AddRectFilled(p, ImVec2(p.x + ui::px(4), p.y + h), ui::hex(ui::ACCENT), ui::px(7), ImDrawFlags_RoundCornersLeft); } else if (hov) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(7));
        float x = p.x + ui::px(13); if (dot) { dl->AddCircleFilled(ImVec2(x + ui::px(4), p.y + h * 0.5f), ui::px(4.6f), ui::hex(dot, ok ? 1.f : 0.4f), 16); x += ui::px(15); }
        const float room = p.x + w - ui::px(4) - x; ImFont* f = sel ? ui::F.bodyM : ui::F.body;                                                         // el nombre más largo, en letra más chica
        if (ui::textSize(ui::F.bodyM, n).x > room) f = sel ? ui::F.smallM : ui::F.small; if (ui::textSize(ui::F.smallM, n).x > room) f = ui::F.tiny;
        ui::drawText(dl, f, ImVec2(x, p.y + (h - f->FontSize) * 0.5f), ui::hex(!ok ? ui::TEXT4 : sel ? ui::TEXT : hov ? ui::TEXT : ui::TEXT2), n); if (!tipx.empty()) ui::tooltip(tipx);
        return click;
    };
    auto head = [&](const char* t) { ui::vspace(low ? 3 : 7); ui::text(ui::F.tiny, ui::TEXT3, t); }; const int nr = static_cast<int>(s.T.robots.size());
    head("CAMINO"); if (row(1, "Los dos", s.path == 0, true, 0, "")) tablaGo(a, 0, s.phase, s.kase, s.robot);
    for (int c = 1; c <= 2; c++) if (row(1 + c, s.T.paths[c - 1].name, s.path == c, tablaHas(s, c, s.phase, s.kase, s.robot), 0, s.T.paths[c - 1].text)) tablaGo(a, c, s.phase, s.kase, s.robot, s.mix);
    head("FASE"); if (row(10, "Las tres", s.phase < 0, true, 0, "")) tablaGo(a, s.path, -1, s.kase, s.robot);
    for (int f = 0; f < 3; f++) if (row(11 + f, s.T.phases[f].name, s.phase == f, tablaHas(s, s.path, f, s.kase, s.robot), ARM_COL[f], s.T.phases[f].text)) tablaGo(a, s.path, f, s.kase, s.robot, s.mix);
    head("CASO: LA MEZCLA DE PARTIDA"); if (row(20, "Los tres", s.kase == 0, true, 0, "")) tablaGo(a, s.path, s.phase, 0, s.robot);
    for (int q = 1; q <= 3; q++) if (row(20 + q, s.T.cases[q - 1].name, s.kase == q, tablaHas(s, s.path, s.phase, q, s.robot), 0, s.T.cases[q - 1].text)) tablaGo(a, s.path, s.phase, q, s.robot);
    head("ROBOT"); if (row(30, "Los cuatro", s.robot < 0, true, 0, "")) tablaGo(a, s.path, s.phase, s.kase, -1);
    for (int r = 0; r < nr; r++) if (row(31 + r, s.T.robots[r].name, s.robot == r, tablaHas(s, s.path, s.phase, s.kase, r), 0, s.T.robots[r].text)) tablaGo(a, s.path, s.phase, s.kase, r, s.mix);
    ImGui::End(); ImGui::PopStyleVar(2);
}

// ---------------------------------------------------------------- Estudio de una casilla: escena

static bool drawTabla(App& a, const Layout& L) {
    TablaState& s = a.tb; if (s.order.empty() || !s.scene.hasContext() || !s.whole()) return false;
    s.scene.setQuality(a.quality); SceneView v; v.aspect = static_cast<double>(L.vw) / L.vh; v.selected = s.sel;
    s.scene.frame(s.order, std::min(s.t, s.total()), v); s.scene.render(L.vx, L.vy, L.vw, L.vh); return true;
}

static void tablaOverlay(App& a, const Layout& L, bool drawn) {
    TablaState& s = a.tb; ImDrawList* dl = ImGui::GetBackgroundDrawList(); const ImVec2 mn = L.smin, mx = L.smax, c((mn.x + mx.x) * 0.5f, (mn.y + mx.y) * 0.5f); dl->PushClipRect(mn, mx, true);
    if (!drawn) {
        dl->AddRectFilled(mn, mx, ui::hex(ui::BG0)); std::string t = "Leyendo los episodios", u;
        if (!s.want && !s.cur) { t = "Todavía no hay datos de esta casilla"; u = s.robot >= 0 && s.T.robots[s.robot].id == "ant" && s.phase == 2 ? "La fase 2 no se corrió en Ant." : "Sus corridas no han terminado en los clusters."; }
        else if (!s.scene_err.empty()) { t = "No se pudo dibujar la escena"; u = s.scene_err; } else if (std::error_code ec; !std::filesystem::is_directory(s.T.dir, ec)) { t = "La carpeta de datos no está en este equipo"; u = "Los números se ven igual; los robots necesitan " + s.T.dir + ". Se trae de los clusters con: python3 evoviz/tools/evoviz_datos.py"; }
        else if (s.missing) { t = "Faltan los episodios de esta casilla"; u = "Se simulan con: neat-snn/build/evoviz/evoviz_tabla"; }
        { const float w = mx.x - mn.x - ui::px(60), y = ui::drawTextBlock(dl, ui::F.h3, c, ui::hex(ui::TEXT), t, w); if (!u.empty()) ui::drawTextBlock(dl, ui::F.small, ImVec2(c.x, c.y + y + ui::px(2)), ui::hex(ui::TEXT3), u, w); } dl->PopClipRect(); return;
    }
    const TablaRobot& rb = s.T.robots[s.robot]; const bool pend = rb.unit == "s"; const double tnow = std::min(s.t, s.total());
    struct Tag { ImVec2 head, b0, b1; std::string n, v; bool on, ended, left; }; std::vector<Tag> q; float ycol = mn.y + ui::px(s.missing ? 72 : 50);
    for (size_t i = 0; i < s.order.size(); i++) {
        const Trajectory* tr = s.order[i]; double p[3]; s.scene.robotAnchor(i, p); float sx = 0, sy = 0; const bool front = s.scene.project(p, L.vw, L.vh, sx, sy); ImVec2 h = front ? ImVec2(mn.x + sx / L.fsx, mn.y + sy / L.fsy) : ImVec2(mn.x - ui::px(100), (mn.y + mx.y) * 0.5f); float bx[4], tp[2];
        if (front && pend && s.scene.robotBox(i, L.vw, L.vh, bx, tp)) h = ImVec2(mn.x + tp[0] / L.fsx, mn.y + tp[1] / L.fsy - ui::px(6)); if (h.x > mx.x + ui::px(20)) continue;
        double rx, ry; rootXY(tr->model, tr->at(tnow), rx, ry); Tag g; g.head = h; g.on = static_cast<int>(i) == s.sel; g.ended = s.t >= tr->duration() - 1e-9 && tr->steps < 999; g.n = tr->label; g.v = pend ? ui::fmt("%.1f s", std::min(tnow, tr->duration())) : ui::fmt("%.1f m", std::fabs(rx) < 0.05 ? 0.0 : rx);
        const float w = ui::textSize(ui::F.smallM, g.n).x + ui::textSize(ui::F.smallM, g.v).x + ui::px(38), ht = ui::px(24); g.b0 = ImVec2(std::max(mn.x + ui::px(4), std::min(mx.x - w - ui::px(4), h.x - w * 0.5f)), h.y - ht - ui::px(8)); g.left = h.x < mn.x + ui::px(4); if (g.left) { g.b0 = ImVec2(mn.x + ui::px(12), ycol); ycol += ht + ui::px(5); }      // quedó atrás, fuera de cuadro: en una columna aparte
        g.b1 = ImVec2(g.b0.x + w, g.b0.y + ht); q.push_back(g);
    }
    const size_t n = s.order.size(), N = s.cur->runs.size(); const bool pooled = s.kase == 3 && s.mix == 0;                                              // qué se ve, arriba a la izquierda
    const std::string what = pooled ? ui::fmt("%zu mezclas al azar: una corrida típica de cada una", n) : n < N ? ui::fmt("%zu de sus %zu corridas, de la mejor a la peor", n, N) : ui::fmt("Sus %zu corridas, de la mejor a la peor", n);
    const ImVec2 wp(mn.x + ui::px(12), mn.y + ui::px(12)), wq(wp.x + ui::textSize(ui::F.smallM, what).x + ui::px(24), wp.y + ui::px(28));
    Boxes fixed; for (auto& g : q) if (g.left) fixed.push_back({g.b0, g.b1});                                                                         // lo que no se mueve: la columna de los que quedaron atrás y el aviso de arriba
    auto aside = [&]() {                                                                                                                              // un rótulo que cae ahí se corre a su derecha
        for (auto& g : q) if (!g.left) for (auto& [o0, o1] : fixed) if (g.b0.x < o1.x + ui::px(4) && g.b1.x > o0.x && g.b0.y < o1.y + ui::px(3) && g.b1.y + ui::px(3) > o0.y) { const float d = o1.x + ui::px(4) - g.b0.x; g.b0.x += d; g.b1.x += d; }
    };
    aside(); spreadTags(q); fixed.push_back({wp, wq}); aside();
    { Boxes over{{wp, wq}}; for (auto& g : q) over.push_back({g.b0, g.b1}); floorNumbers(s.scene, L, dl, over); }
    for (auto& g : q) if (!g.left && g.b1.y < g.head.y - ui::px(12)) dl->AddLine(ImVec2(std::max(g.b0.x + ui::px(6), std::min(g.b1.x - ui::px(6), g.head.x)), g.b1.y), g.head, ui::hex(g.on ? ui::ACCENT_HI : ui::TEXT2, 0.6f), 1.4f);      // primero todas las guías: que ninguna cruce un texto
    for (int pass = 0; pass < 2; pass++) for (auto& g : q) if (g.on == (pass == 1)) {
        dl->AddRectFilled(g.b0, g.b1, ui::hex(g.on ? ui::ACCENT_LO : ui::BG0, g.on ? 1.f : 0.86f), ui::px(12)); if (g.on) dl->AddRect(g.b0, g.b1, ui::hex(ui::ACCENT_HI), ui::px(12), 0, ui::px(1.6f)); const float cy = (g.b0.y + g.b1.y) * 0.5f;
        if (g.left) dl->AddTriangleFilled(ImVec2(g.b0.x + ui::px(6), cy), ImVec2(g.b0.x + ui::px(14), cy - ui::px(5)), ImVec2(g.b0.x + ui::px(14), cy + ui::px(5)), ui::hex(ARM_COL[s.phase], g.ended ? 0.45f : 1.f)); else dl->AddCircleFilled(ImVec2(g.b0.x + ui::px(11), cy), ui::px(4), ui::hex(ARM_COL[s.phase], g.ended ? 0.45f : 1.f), 14);
        ui::drawText(dl, ui::F.smallM, ImVec2(g.b0.x + ui::px(20), cy - ui::F.smallM->FontSize * 0.5f), ui::hex(ui::TEXT2), g.n);
        ui::drawTextRight(dl, ui::F.smallM, ImVec2(g.b1.x - ui::px(10), cy - ui::F.smallM->FontSize * 0.5f), ui::hex(g.ended ? ui::TEXT2 : ui::INK), g.v);
    }
    {
        dl->AddRectFilled(wp, wq, ui::hex(ui::BG0, 0.82f), ui::px(8)); ui::drawText(dl, ui::F.smallM, ImVec2(wp.x + ui::px(12), wp.y + (ui::px(28) - ui::textSize(ui::F.smallM, what).y) * 0.5f), ui::hex(ui::TEXT), what);
        if (s.missing) { const std::string u = ui::fmt("A %zu les falta el episodio", s.missing); const ImVec2 q(wp.x, wp.y + ui::px(33)); dl->AddRectFilled(q, ImVec2(q.x + ui::textSize(ui::F.small, u).x + ui::px(24), q.y + ui::px(25)), ui::hex(ui::BG0, 0.86f), ui::px(8)); ui::drawText(dl, ui::F.small, ImVec2(q.x + ui::px(12), q.y + (ui::px(25) - ui::F.small->FontSize) * 0.5f), ui::hex(ui::WARN), u); }
    }
    dl->PopClipRect();
}

// ---------------------------------------------------------------- Estudio de una casilla: panel

static void readingBox(const std::string& t, float w, bool low) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = low ? ui::F.bodyM : ui::F.h3; const std::string rd = ui::wrapLines(f, t, w - ui::px(34)); const ImVec2 ts = ui::textSize(f, rd), p = ImGui::GetCursorScreenPos(); const float h = ts.y + ui::px(20);
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO, 0.75f), ui::px(9)); dl->AddRectFilled(p, ImVec2(p.x + ui::px(5), p.y + h), ui::hex(ui::ACCENT), ui::px(9), ImDrawFlags_RoundCornersLeft);
    dl->AddText(f, f->FontSize, ImVec2(std::floor(p.x + ui::px(19)), std::floor(p.y + ui::px(9))), ui::hex(ui::TEXT), rd.c_str()); ImGui::Dummy(ImVec2(w, h));
}

static void ratioRows(const std::vector<TablaRatio>& rs, float w, bool low) {          // qué se compara · razón · intervalo · veredicto
    ImDrawList* dl = ImGui::GetWindowDrawList(); auto verdict = [](const TablaRatio& r) { return std::string(r.verdict == "más" ? "gana" : r.verdict == "menos" ? "pierde" : "no claro"); };
    float vmax = 0, imax = 0; for (auto& r : rs) { vmax = std::max(vmax, ui::textSize(ui::F.tiny, verdict(r)).x + ui::px(20)); imax = std::max(imax, ui::textSize(ui::F.small, ui::fmt("[%.2f, %.2f]", r.lo, r.hi)).x); }
    for (auto& r : rs) {
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(low ? 25 : 27), cy = p.y + h * 0.5f, ix = p.x + w - vmax - ui::px(14), vx = p.x + w - vmax; const bool up = r.verdict == "más", dn = r.verdict == "menos";
        ui::drawTextRight(dl, ui::F.small, ImVec2(ix, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), ui::fmt("[%.2f, %.2f]", r.lo, r.hi)); const std::string t = ui::fmt("×%.2f", r.r); const float rx = ix - imax - ui::px(14); ui::drawTextRight(dl, ui::F.bodyM, ImVec2(rx, cy - ui::F.bodyM->FontSize * 0.5f), ui::hex(ui::TEXT), t);
        ui::drawText(dl, ui::F.small, ImVec2(p.x, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::ellipsize(ui::F.small, "contra " + r.text, rx - ui::textSize(ui::F.bodyM, t).x - ui::px(10) - p.x));
        dl->AddRectFilled(ImVec2(vx, cy - ui::px(11)), ImVec2(vx + vmax, cy + ui::px(11)), ui::hex(up ? ui::GOOD_BG : dn ? ui::CRIT_BG : ui::BG3), ui::px(11)); ui::drawTextCentered(dl, ui::F.tiny, ImVec2(vx + vmax * 0.5f, cy), ui::hex(up ? ui::GOOD_TX : dn ? ui::CRIT_TX : ui::TEXT2), verdict(r));
        ImGui::Dummy(ImVec2(w, h - ui::px(7)));
    }
}

static GrSeries seriesOf(const TablaCurve& c, const std::string& name, unsigned col, bool dashed = false, bool band = false) { GrSeries s; s.name = name; s.color = col; s.dashed = dashed; s.x = c.x; s.y = c.mean; if (band) { s.lo = c.lo; s.hi = c.hi; } return s; }

static void tabResult(App& a, float w, bool low) {
    TablaState& s = a.tb; const TablaCell& c = *s.cur; const TablaRobot& rb = s.T.robots[s.robot]; ImDrawList* dl = ImGui::GetWindowDrawList();
    ui::textWrapped(low ? ui::F.small : ui::F.body, ui::TEXT2, c.what); ui::vspace(2);
    {   // el número
        const ImVec2 p = ImGui::GetCursorScreenPos(); const std::string v = valueText(c.mean, rb); ui::drawText(dl, ui::F.h1, p, ui::hex(ui::TEXT), v); const float x = p.x + ui::textSize(ui::F.h1, v).x + ui::px(14);
        ui::drawText(dl, ui::F.small, ImVec2(x, p.y + ui::px(3)), ui::hex(ui::TEXT2), rb.level); ui::drawText(dl, ui::F.small, ImVec2(x, p.y + ui::px(20)), ui::hex(ui::TEXT3), ui::fmt("intervalo de 95 %%: %.1f a %.1f", c.lo, c.hi)); ImGui::Dummy(ImVec2(w, ui::F.h1->FontSize + ui::px(4)));
    }
    ui::caption("Examen de cada corrida: las tres fases con esta partida");
    std::vector<GrRow> R; double top = rb.max > 0 ? 0 : rb.axis; int pick = -1;
    for (int f = 0; f < 3; f++) {
        const TablaCell* q = s.T.find(s.path, f, s.kase, s.robot, s.mix); if (!q) continue; GrRow r; r.name = s.T.phases[f].name; r.on = f == s.phase; r.tag = f; r.tick = q->tuned; r.tip = q->title + ": " + valueText(q->mean, rb) + (f == s.phase ? "" : "\nClic: abrir esta casilla.");
        for (size_t i = 0; i < q->runs.size(); i++) { GrDot d; d.v = q->runs[i].value; d.color = ARM_COL[f]; d.size = 0.62f; const bool vis = f == s.phase && std::find(s.shown.begin(), s.shown.end(), static_cast<int>(i)) != s.shown.end(); d.alpha = f != s.phase ? 0.55f : vis ? 1.f : 0.6f; d.tag = vis ? static_cast<int>(i) : -1; d.tip = (q->runs[i].mix ? ui::fmt("mezcla %d, ", q->runs[i].mix) : "") + ui::fmt("semilla %d: ", q->runs[i].seed) + valueText(d.v, rb) + (vis ? "\nClic: elegir este robot." : ""); r.dots.push_back(d); top = std::max(top, d.v); }
        GrDot m; m.v = q->mean; m.color = ui::INK; m.shape = 2; m.size = 0.95f; m.tip = "media: " + valueText(q->mean, rb); r.dots.push_back(m); R.push_back(r);
    }
    GrAxis ax = chart::axisFrom0(top, 5, rb.unit, "", rb.max); { const ImVec2 p = ImGui::GetCursorScreenPos(); const chart::Hit h = chart::rows("phases", p, w, R, ax, ui::px(low ? 32 : 37)); if (h.clicked && h.row >= 0) { if (h.dot >= 0 && R[h.row].dots[h.dot].tag >= 0) pick = R[h.row].dots[h.dot].tag; else if (R[h.row].tag != s.phase) tablaGo(a, s.path, R[h.row].tag, s.kase, s.robot, s.mix); } ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h.height)); }
    if (pick >= 0) for (size_t i = 0; i < s.shown.size(); i++) if (s.shown[i] == pick) s.sel = static_cast<int>(i);
    { const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = chart::legend(dl, p, w, {{"una corrida", ARM_COL[s.phase], 0}, {"media", ui::INK, 2}, {"mezcla afinada de su tanda", TUNED_COL, 8}}, ui::F.tiny); ImGui::Dummy(ImVec2(w, h)); }
    ui::vspace(2); readingBox(c.reading, w, low); ui::vspace(1);
    if (!c.ratios.empty()) { ratioRows(c.ratios, w, low); ui::vspace(2); ui::textWrapped(ui::F.tiny, ui::TEXT3, std::string("Razón entre medias e intervalo de 95 %: si incluye el 1, la diferencia no es clara.") + (c.ratio("sin_estado") ? " Frente al AOS sin estado, además, tiene que verse al medir cada uno contra la afinada de su tanda." : "")); }
    ui::textWrapped(ui::F.tiny, ui::TEXT3, c.foot);
}

static void tabLearning(App& a, float w, bool low) {
    TablaState& s = a.tb; const TablaCell& c = *s.cur; const TablaRobot& rb = s.T.robots[s.robot]; const std::string me = c.phase == 0 ? "esta mezcla, fija" : s.T.phases[c.phase].name; const float h = low ? ui::px(205) : ui::px(262);
    auto draw = [&](const char* id, const TablaCurve& own, const TablaCurve& fx, const TablaCurve& tn, const std::string& unit, double cap) {
        std::vector<GrSeries> S; std::vector<GrKey> K; double top = 0;
        if (!tn.empty()) { S.push_back(seriesOf(tn, "mezcla afinada", TUNED_COL, true)); K.push_back({"mezcla afinada", TUNED_COL, 6}); } if (!fx.empty() && c.kase != 2 && !c.same) { S.push_back(seriesOf(fx, "la misma mezcla, fija", ARM_COL[0])); K.push_back({"la misma mezcla, fija", ARM_COL[0], 5}); }
        S.push_back(seriesOf(own, me, c.phase == 0 ? 0xD5DCE6 : ARM_COL[c.phase], false, !own.lo.empty())); K.insert(K.begin(), {me, S.back().color, 5}); for (auto& q : S) { for (double v : q.y) top = std::max(top, v); for (double v : q.hi) top = std::max(top, v); }
        GrAxis ax; ax.lo = 0; ax.hi = own.x.empty() ? 1 : own.x.back(); ax.ticks = chart::axisFrom0(ax.hi, 4).ticks; while (!ax.ticks.empty() && ax.ticks.back() > ax.hi * 1.001) ax.ticks.pop_back(); ax.name = "generación";
        ImDrawList* dl = ImGui::GetWindowDrawList(); ImVec2 p = ImGui::GetCursorScreenPos(); const float lh = chart::legend(dl, p, w, K); chart::lines(id, ImVec2(p.x, p.y + lh), ImVec2(w, h), S, ax, chart::axisFrom0(top, 4, unit, "", cap)); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + lh + h + ui::px(4)));
    };
    ui::caption(rb.unit == "s" ? "Cuánto aguanta el mejor controlador hasta ese momento" : "Cuánto avanza el mejor controlador hasta ese momento"); ui::textWrapped(ui::F.small, ui::TEXT3, "En episodios que no vio. La línea es la media de las corridas; la banda, la mitad central de ellas."); draw("curve", c.curve, c.curve_fixed, c.curve_tuned, rb.unit, rb.max);
    ui::vspace(6); ui::caption("Cuántas neuronas tienen las redes de la población"); draw("size", c.size, c.size_fixed, c.size_tuned, "", 0);
    ui::textWrapped(ui::F.tiny, ui::TEXT3, "Cuenta todas las neuronas: las de entrada, las de salida y las ocultas.");
}

static void tabOperators(App& a, float w, bool low) {
    TablaState& s = a.tb; const TablaCell& c = *s.cur; ImDrawList* dl = ImGui::GetWindowDrawList(); const bool many = c.mixes.size() > 1; const size_t no = s.T.ops.size(); double top = 0; std::vector<GrRow> R;
    ui::textWrapped(ui::F.small, ui::TEXT2, c.phase == 0 ? (many ? "Con qué probabilidad se elige cada operador, en cada una de las mezclas sorteadas. No cambia en toda la corrida." : "Con qué probabilidad se elige cada operador. No cambia en toda la corrida.") : many ? "Dónde termina cada mezcla (media del último tercio de sus corridas). Si los puntos quedan juntos, la partida se olvidó." : "De dónde parte y dónde termina la mezcla (media del último tercio de las corridas).");
    for (size_t o : s.T.op_order) {
        GrRow r; r.name = s.T.ops[o].name; const unsigned col = OP_GROUP_COL[s.T.ops[o].group];
        for (auto& m : c.mixes) { if (o >= m.end.size()) continue; const double e = 100 * m.end[o], b = 100 * m.start[o]; top = std::max(top, std::max(e, c.phase ? b : 0.0)); if (c.phase && !many) { GrDot d; d.v = b; d.color = ui::TEXT3; d.shape = 4; d.tip = r.name + ui::fmt(": parte en %.1f %%", b); r.dots.push_back(d); r.join = true; }
            if (c.phase == 0 && !many) { r.bar = e; r.bar_color = col; r.value = ui::fmt("%.0f %%", e); } else { GrDot d; d.v = e; d.color = col; d.alpha = many ? 0.9f : 1.f; d.tip = (many ? ui::fmt("mezcla %d, ", m.k) : "") + r.name + ui::fmt(": termina en %.1f %%", e) + (c.phase ? ui::fmt(" (partió en %.1f %%)", b) : ""); r.dots.push_back(d); } }
        if (c.phase && !many && !c.mixes.empty() && o < c.mixes[0].end.size()) r.value = ui::fmt("%.0f %%", 100 * c.mixes[0].end[o]); R.push_back(r);
    }
    const GrAxis ax = chart::axisFrom0(top, 4, "%"); { const ImVec2 p = ImGui::GetCursorScreenPos(); const chart::Hit h = chart::rows("ops", p, w, R, ax, ui::px(low ? 23.5f : 28)); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h.height + ui::px(4))); }
    std::vector<GrKey> K; for (size_t g = 0; g < OP_GROUPS.size(); g++) K.push_back({OP_GROUPS[g], OP_GROUP_COL[g], 7}); { const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::Dummy(ImVec2(w, chart::legend(dl, p, w, K, ui::F.small))); }
    if (c.phase && c.ops_x.size() > 1) {
        ui::vspace(4); ui::caption(many ? "Probabilidad de cada grupo en la corrida (media)" : "Probabilidad de cada grupo en la corrida"); std::vector<std::vector<double>> v(c.ops_p.size(), std::vector<double>(OP_GROUPS.size(), 0.0)); for (size_t i = 0; i < v.size(); i++) for (size_t o = 0; o < no && o < c.ops_p[i].size(); o++) v[i][s.T.ops[o].group] += c.ops_p[i][o];
        const ImVec2 p = ImGui::GetCursorScreenPos(); const ImVec2 z(w, ui::px(low ? 165 : 210)); chart::areas("mixarea", p, z, c.ops_x, v, OP_GROUPS, OP_GROUP_COL, "generación"); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + z.y));
    }
}

static void tabNet(App& a, float w, bool low) {
    TablaState& s = a.tb; ImDrawList* dl = ImGui::GetWindowDrawList(); if (s.order.empty()) { ui::textWrapped(ui::F.small, ui::TEXT3, "Los episodios de esta casilla todavía no están en este equipo."); return; } tablaNet(a);
    const TablaRun& r = s.cur->runs[s.shown[s.sel]]; const TablaRobot& rb = s.T.robots[s.robot]; const Trajectory& tr = *s.order[s.sel]; const int n = static_cast<int>(s.order.size());
    {   // qué robot
        const ImVec2 p = ImGui::GetCursorScreenPos(); if (ui::iconButton("prev", ICON_FA_CHEVRON_LEFT, "Robot anterior", false, ui::px(30))) s.sel = (s.sel + n - 1) % n; ImGui::SetCursorScreenPos(ImVec2(p.x + w - ui::px(30), p.y)); if (ui::iconButton("next", ICON_FA_CHEVRON_RIGHT, "Robot siguiente", false, ui::px(30))) s.sel = (s.sel + 1) % n;
        ui::drawTextCentered(dl, ui::F.bodyM, ImVec2(p.x + w * 0.5f, p.y + ui::px(15)), ui::hex(ui::TEXT), (r.mix ? ui::fmt("Mezcla %d · ", r.mix) : "") + ui::fmt("Semilla %d · ", r.seed) + valueText(r.value, rb) + " en el examen"); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + ui::px(34)));
    }
    if (!s.genome_err.empty()) { ui::banner(s.genome_err, 1); return; }
    const bool live = s.tel && s.tel->done && s.tel->ok; const size_t k = live && tr.dt > 0 ? std::min(s.tel->tel.counts.size() - 1, static_cast<size_t>(std::min(s.t, tr.duration()) / tr.dt)) : 0; drawNetwork(s.genome, live ? &s.tel->tel.counts[k] : nullptr, ui::px(low ? 230 : 300));
    ui::textWrapped(ui::F.small, ui::TEXT2, ui::fmt("%d %s y %d %s. ", r.hidden, r.hidden == 1 ? "neurona oculta" : "neuronas ocultas", r.conns, r.conns == 1 ? "conexión activa" : "conexiones activas") + (live ? "Las que se agrandan están disparando en ese momento de la escena." : s.tel && s.tel->done ? "" : "Leyendo los disparos…"));
    if (s.tel && s.tel->done && !s.tel->ok) ui::text(ui::F.small, ui::WARN, "No se pudieron leer los disparos: " + s.tel->err);
    if (!tr.cand.empty()) {          // los 100 episodios del examen
        ui::vspace(6); ui::caption("Los 100 episodios de su examen"); double top = 0, mean = 0; for (double v : tr.cand) { top = std::max(top, v / rb.div); mean += v / rb.div / tr.cand.size(); } const GrAxis ax = chart::axisFrom0(top, 5, rb.unit, "", rb.max); const int nb = 25; std::vector<int> cnt(nb, 0); for (double v : tr.cand) cnt[std::max(0, std::min(nb - 1, static_cast<int>(v / rb.div / ax.hi * nb)))]++;
        const int mc = std::max(1, *std::max_element(cnt.begin(), cnt.end())); const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(low ? 92 : 118), y1 = p.y + h - ui::px(22), x0 = p.x + ui::px(2), x1 = p.x + w - ui::px(18); ImGui::InvisibleButton("hist", ImVec2(w, h)); const bool in = ImGui::IsItemHovered(); const float mxp = ImGui::GetIO().MousePos.x;
        for (int b = 0; b < nb; b++) { const float a0 = x0 + (x1 - x0) * b / nb, a1 = x0 + (x1 - x0) * (b + 1) / nb - ui::px(2), hb = (y1 - p.y - ui::px(6)) * cnt[b] / mc; if (cnt[b]) dl->AddRectFilled(ImVec2(a0, y1 - std::max(ui::px(2), hb)), ImVec2(a1, y1), ui::hex(ARM_COL[s.phase], 0.9f), ui::px(2), ImDrawFlags_RoundCornersTop); if (in && mxp >= a0 && mxp < a1 + ui::px(2) && cnt[b]) chart::tip(ui::fmt("%d %s entre %.1f y %.1f %s", cnt[b], cnt[b] == 1 ? "episodio" : "episodios", ax.hi * b / nb, ax.hi * (b + 1) / nb, rb.unit.c_str())); }
        dl->AddLine(ImVec2(x0, y1), ImVec2(x1, y1), ui::hex(ui::INK, 0.2f)); for (size_t i = 0; i < ax.ticks.size(); i++) ui::drawTextCentered(dl, ui::F.tiny, ImVec2(chart::at(ax, ax.ticks[i], x0, x1) + (i ? 0.f : ui::px(3)), y1 + ui::px(11)), ui::hex(ui::TEXT3), chart::tickText(ax, ax.ticks[i], i + 1 == ax.ticks.size()));
        const float xm = chart::at(ax, mean, x0, x1); dl->AddLine(ImVec2(xm, p.y), ImVec2(xm, y1), ui::hex(ui::INK, 0.9f), ui::px(1.6f)); const std::string t = ui::fmt("media %.1f", mean); const float tw = ui::textSize(ui::F.tiny, t).x; const bool rt = xm + tw + ui::px(8) > x1; dl->AddRectFilled(ImVec2(rt ? xm - tw - ui::px(8) : xm + ui::px(2), p.y - ui::px(1)), ImVec2(rt ? xm - ui::px(2) : xm + tw + ui::px(8), p.y + ui::px(15)), ui::hex(ui::BG1, 0.85f), ui::px(3)); if (rt) ui::drawTextRight(dl, ui::F.tiny, ImVec2(xm - ui::px(5), p.y), ui::hex(ui::TEXT), t); else ui::drawText(dl, ui::F.tiny, ImVec2(xm + ui::px(5), p.y), ui::hex(ui::TEXT), t);
        std::string note = rb.unit == "s" ? "Cada episodio parte de una posición distinta. En la escena se ve el del medio." : "Cada episodio parte de una posición distinta. En la escena se ve el más parecido a la media.";
        if (std::fabs(mean - r.value) > std::max(0.05, 0.004 * r.value)) note += " Se repitieron en este computador: otro procesador cambia los últimos decimales y la media queda en " + ui::fmt("%.1f %s, no en %.1f.", mean, rb.unit.c_str(), r.value);
        ui::textWrapped(ui::F.tiny, ui::TEXT3, note);
    }
    ui::vspace(6); if (ui::button("toviewer", "Abrir en el Visor", ui::BtnSecondary, ICON_FA_BINOCULARS, 0, true, ui::px(32))) tablaToViewer(a); ui::tooltip("Sensores, motores, disparos en el tiempo y diagnóstico de estas corridas");
}

static void tablaPanel(App& a, ImVec2 pos, ImVec2 size) {
    TablaState& s = a.tb; ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); const bool low = size.y < ui::px(800);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(low ? 18 : 24), ui::px(low ? 11 : 18))); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(8), ui::px(low ? 4 : 7)));
    ImGui::Begin("##cellpanel", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    if (s.scroll_top) { ImGui::SetScrollY(0); s.scroll_top = false; } const float w = ImGui::GetContentRegionAvail().x; ImDrawList* dl = ImGui::GetWindowDrawList(); dl->AddLine(pos, ImVec2(pos.x, pos.y + size.y), ui::hex(ui::LINE));
    if (!s.cur && s.want) { ImGui::End(); ImGui::PopStyleVar(2); return; }          // recién elegida: sus datos se leen en el cuadro que viene
    if (!s.cur) { ui::textWrapped(ui::F.h3, ui::TEXT, "Sin datos todavía"); ui::textWrapped(ui::F.body, ui::TEXT2, s.robot >= 0 && s.T.robots[s.robot].id == "ant" && s.phase == 2 ? "Esta versión del AOS con estado se entrenaba antes, con corridas del mismo robot, y en Ant no se hizo." : "Estas corridas no han terminado en los clusters. Cuando terminen, se traen con: python3 evoviz/tools/evoviz_datos.py"); ImGui::End(); ImGui::PopStyleVar(2); return; }
    const TablaCell& c = *s.cur; ui::textWrapped(low ? ui::F.h3 : ui::F.h2, ui::TEXT, c.title); ui::textWrapped(ui::F.small, ui::TEXT3, s.T.robots[s.robot].name + " · " + s.T.paths[s.path - 1].name + " · " + s.T.paths[s.path - 1].detail);
    if (isOlder(c.title)) ui::textWrapped(ui::F.small, ui::TEXT3, OLDER_NOTE);
    if (s.kase == 3) {          // cuál de las mezclas aleatorias
        ui::vspace(1); std::vector<int> ks; for (int k = 1; k <= 5; k++) if (s.T.find(s.path, s.phase, 3, s.robot, k)) ks.push_back(k); std::vector<std::string> n = {"Todas"}; for (int k : ks) n.push_back("Mezcla " + std::to_string(k)); std::vector<const char*> it; for (auto& q : n) it.push_back(q.c_str()); int cur = 0; for (size_t i = 0; i < ks.size(); i++) if (ks[i] == s.mix) cur = static_cast<int>(i) + 1;
        if (ui::segmented("mix", it.data(), static_cast<int>(it.size()), &cur, w)) { tablaGo(a, s.path, s.phase, 3, s.robot, cur ? ks[cur - 1] : 0); }
    }
    ui::vspace(2); static const char* tabs[] = {"Resultado", "Aprendizaje", "Operadores", "Red"}; {       // pestañas del panel
        const ImVec2 p = ImGui::GetCursorScreenPos(); float x = p.x; const float h = ui::px(32); for (int i = 0; i < 4; i++) { const float tw = ui::textSize(ui::F.bodyM, tabs[i]).x, bw = tw + ui::px(22); ImGui::SetCursorScreenPos(ImVec2(x, p.y)); ImGui::InvisibleButton(tabs[i], ImVec2(bw, h)); const bool hv = ImGui::IsItemHovered(); if (hv) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); if (ImGui::IsItemClicked()) { s.tab = i; s.scroll_top = true; } ui::drawText(dl, ui::F.bodyM, ImVec2(x + ui::px(11), p.y + (h - ui::F.bodyM->FontSize) * 0.5f), ui::hex(s.tab == i ? ui::ACCENT_HI : hv ? ui::TEXT : ui::TEXT2), tabs[i]); if (s.tab == i) dl->AddRectFilled(ImVec2(x + ui::px(11), p.y + h - ui::px(3)), ImVec2(x + bw - ui::px(11), p.y + h), ui::hex(ui::ACCENT_HI), ui::px(2)); x += bw; }
        dl->AddLine(ImVec2(p.x, p.y + h), ImVec2(p.x + w, p.y + h), ui::hex(ui::LINE)); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h + ui::px(6)));
    }
    if (s.tab == 0) tabResult(a, w, low); else if (s.tab == 1) tabLearning(a, w, low); else if (s.tab == 2) tabOperators(a, w, low); else tabNet(a, w, low);
    ImGui::End(); ImGui::PopStyleVar(2);
}

// ---------------------------------------------------------------- Estudio de un grupo de casillas

static std::string cellName(const TablaState& s, const TablaCell& c, bool path, bool robot, bool kase) {
    std::string t; auto add = [&](const std::string& u) { t += (t.empty() ? "" : " · ") + u; }; if (robot) for (auto& r : s.T.robots) if (r.id == c.robot) add(r.name); if (kase) add(c.kase == 3 && c.mix ? ui::fmt("Aleatoria %d", c.mix) : s.T.cases[c.kase - 1].name); if (path) add(s.T.paths[c.path - 1].name); return t;
}

static void tablaGroup(App& a, ImVec2 pos, ImVec2 size) {
    TablaState& s = a.tb; ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(30), ui::px(18)));
    ImGui::Begin("##cellgroup", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    if (s.scroll_top) { ImGui::SetScrollY(0); s.scroll_top = false; } ImDrawList* dl = ImGui::GetWindowDrawList(); const float W = ImGui::GetContentRegionAvail().x, w = std::min(W, ui::px(1180));
    std::string title; auto add = [&](const std::string& u) { title += (title.empty() ? "" : " · ") + u; }; if (s.phase >= 0) add(s.T.phases[s.phase].name); if (s.kase > 0) add("partida " + std::string(s.kase == 1 ? "uniforme" : s.kase == 2 ? "afinada" : "aleatoria")); if (s.robot >= 0) add(s.T.robots[s.robot].name); if (s.path > 0) add(s.T.paths[s.path - 1].name); if (title.empty()) title = "Toda la tabla"; title[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(title[0])));
    ui::text(ui::F.h1, ui::TEXT, title); std::string d; if (s.phase >= 0) d += s.T.phases[s.phase].text + " " + (isOlder(s.T.phases[s.phase].name) ? std::string(OLDER_NOTE) + " " : ""); if (s.kase > 0) d += s.T.cases[s.kase - 1].text + " "; if (s.robot >= 0) d += s.T.robots[s.robot].text + " "; if (s.path > 0) d += s.T.paths[s.path - 1].text;
    if (d.empty()) d = "Todas las casillas, contra la mezcla afinada de su propia tanda. Un clic en un punto abre su estudio."; { const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::BeginChild("##gd", ImVec2(w, ui::textSize(ui::F.body, ui::wrapLines(ui::F.body, d, w - ui::px(6))).y + ui::px(6)), false, ImGuiWindowFlags_NoScrollbar); ui::textWrapped(ui::F.body, ui::TEXT2, d); ImGui::EndChild(); (void)p; }
    ui::vspace(4); auto in = [&](const TablaCell& c) { return (s.path <= 0 || c.path == s.path) && (s.phase < 0 || c.phase == s.phase) && (s.kase <= 0 || c.kase == s.kase) && (s.robot < 0 || c.robot == s.T.robots[s.robot].id); };
    {   // resumen por fase, con cada partida por separado
        int nt = 0; for (int f = 0; f < 3; f++) nt += s.phase < 0 || s.phase == f; const ImVec2 p = ImGui::GetCursorScreenPos(); const float g = ui::px(14), tw = std::min(ui::px(480), (w - g * (nt - 1)) / nt), th = ui::px(104); int k = 0;
        for (int f = 0; f < 3; f++) { if (s.phase >= 0 && s.phase != f) continue; int n = 0, under = 0, over = 0; const TablaCell* worst = nullptr; for (auto& c : s.T.cells) { if (c.phase != f || !c.has_level || (c.kase == 3) != (c.mix > 0) || !in(c) || (c.kase == 2 && c.same && s.kase != 2)) continue;          // same: la afinada es la uniforme y son las mismas corridas, se cuentan una vez
                n++; under += c.level.verdict == "menos"; over += c.level.verdict == "más"; const auto exact = [](const TablaCell& q) { return q.mean / q.tuned; }; if (!worst || c.level.r < worst->level.r || (c.level.r == worst->level.r && exact(c) < exact(*worst))) worst = &c; }      // con la misma razón redondeada decide la razón sin redondear
            const ImVec2 q(p.x + k * (tw + g), p.y); k++; dl->AddRectFilled(q, ImVec2(q.x + tw, q.y + th), ui::hex(ui::BG2), ui::px(10)); dl->AddRectFilled(q, ImVec2(q.x + ui::px(5), q.y + th), ui::hex(ARM_COL[f]), ui::px(10), ImDrawFlags_RoundCornersLeft); const float x = q.x + ui::px(20);
            ui::drawText(dl, ui::F.smallM, ImVec2(x, q.y + ui::px(10)), ui::hex(ui::TEXT2), s.T.phases[f].name);
            { const std::string t = std::string(f == 2 && n && (s.kase <= 0 || s.kase == 3) ? "sin las aleatorias 2 y 4" : "") + (f == 2 && n && s.robot < 0 ? (s.kase <= 0 || s.kase == 3 ? " ni Ant" : "sin Ant") : ""); const float x1 = q.x + tw - ui::px(14); if (!t.empty() && x1 - x > ui::textSize(ui::F.smallM, s.T.phases[f].name).x + ui::textSize(ui::F.tiny, t).x + ui::px(12)) ui::drawTextRight(dl, ui::F.tiny, ImVec2(x1, q.y + ui::px(12)), ui::hex(ui::TEXT3), t); }
            if (!n) { ui::drawText(dl, ui::F.small, ImVec2(x, q.y + ui::px(38)), ui::hex(ui::TEXT3), f == 0 && s.kase == 2 ? "Es la referencia." : "Sin datos en esta selección."); continue; }
            // una sola casilla: su razón y qué significa; varias: cuántas rinden menos (las rojas de la tabla) y la peor
            const std::string big = n == 1 ? ui::fmt("×%.2f", worst->level.r) : ui::fmt("%d de %d", under, n); ui::drawText(dl, ui::F.h2, ImVec2(x, q.y + ui::px(30)), ui::hex(ui::TEXT), big);
            const std::string says = n == 1 ? (under ? "rinde menos que la afinada" : over ? "rinde más que la afinada" : "no se distingue de la afinada") : under == 1 ? "rinde menos que la afinada" : "rinden menos que la afinada";
            const float sx = x + ui::textSize(ui::F.h2, big).x + ui::px(9), room = q.x + tw - ui::px(8) - sx, most = tw - ui::px(37) - ui::textSize(ui::F.h2, "88 de 88").x; ImFont* fs = ui::textSize(ui::F.small, says).x <= most ? ui::F.small : ui::F.tiny;      // la misma letra en las tres
            ui::drawText(dl, fs, ImVec2(sx, q.y + ui::px(38) + (ui::F.small->FontSize - fs->FontSize) * 0.7f), ui::hex(ui::TEXT2), ui::ellipsize(fs, says, room));
            const std::string where = swapAll(cellName(s, *worst, s.path <= 0, s.robot < 0, true), "Aleatoria ", "Aleatoria\u00a0"), last = n == 1 ? where + ui::fmt(" · intervalo de 95 %%: %.2f a %.2f", worst->level.lo, worst->level.hi) : ui::fmt("Peor caso: ×%.2f, ", worst->level.r) + where;
            const bool fits = ui::textSize(ui::F.small, last).x <= tw - ui::px(34); ImFont* fl = fits ? ui::F.small : ui::F.tiny;                       // si no cabe en una línea, dos en letra más chica
            ui::drawLines(dl, fl, ImVec2(x, q.y + ui::px(fits ? 66 : 64)), ui::hex(ui::TEXT3), ui::wrapLines(fl, last, tw - ui::px(30)), 1.2f); }
        ImGui::Dummy(ImVec2(w, th));
    }
    ui::vspace(6); std::vector<GrRow> R; std::vector<const TablaCell*> tags; double lo = 1, hi = 1; const int nr = static_cast<int>(s.T.robots.size());
    for (int c = 1; c <= 2; c++) { if (s.path > 0 && s.path != c) continue; bool any = false; GrRow h; h.head = true; h.name = s.T.paths[c - 1].name; h.note = s.T.paths[c - 1].detail; const size_t at = R.size(); R.push_back(h);
        for (int r = 0; r < nr; r++) { if (s.robot >= 0 && s.robot != r) continue; for (int q = 1; q <= 3; q++) { if (s.kase > 0 && s.kase != q) continue; std::vector<int> ms = {0}; if (q == 3 && s.robot >= 0) { ms.clear(); for (int k = 1; k <= 5; k++) ms.push_back(k); }
            const TablaCell* twin = s.T.find(c, 0, 2, r, 0); const bool same = twin && twin->same; if (q == 2 && same && s.kase <= 0) continue;      // la afinada es la uniforme: las mismas corridas, una sola fila
            for (int m : ms) { GrRow u; u.name = s.robot >= 0 ? (m ? ui::fmt("Aleatoria %d", m) : s.T.cases[q - 1].name) : s.T.robots[r].name + (s.kase > 0 ? "" : " · " + s.T.cases[q - 1].name); bool ref = false; std::string part;
                for (int f = 0; f < 3; f++) { if (s.phase >= 0 && s.phase != f) continue; const TablaCell* e = s.T.find(c, f, q, r, m); if (!e) continue; if (!e->partial.empty()) part = e->partial; if (!e->has_level) { ref = true; continue; } GrDot o; o.v = e->level.r; o.lo = e->level.lo; o.hi = e->level.hi; o.color = ARM_COL[f]; o.tag = static_cast<int>(tags.size()); tags.push_back(e); o.tip = e->title + " · " + s.T.robots[r].name + "\n" + valueText(e->mean, s.T.robots[r]) + ", " + ratioText(e->level) + " de la afinada: " + verdictText(e->level.verdict) + (e->partial.empty() ? "" : "\nVan " + e->partial + " corridas por mezcla.") + "\nClic: abrir su estudio."; lo = std::min(lo, o.lo); hi = std::max(hi, o.hi); u.dots.push_back(o); }
                if (u.dots.empty() && !ref) continue; if (q == 1 && same) u.note = "también es la afinada"; else if (q == 2 && same) u.note = "es la uniforme"; else if (u.dots.empty()) u.note = "es la referencia"; else if (!part.empty()) u.note = "van " + part + " corridas"; any = true; R.push_back(u); } } }
        if (!any) R.resize(at); }
    if (!tags.empty()) {
        std::vector<GrKey> K; for (int f = 0; f < 3; f++) if (s.phase < 0 || s.phase == f) K.push_back({s.T.phases[f].name, ARM_COL[f], 0}); K.push_back({"nivel de la mezcla afinada", TUNED_COL, 6}); K.push_back({"línea: intervalo de 95 %", ui::TEXT2, 5}); const ImVec2 p = ImGui::GetCursorScreenPos(); const float lh = chart::legend(dl, p, w, K) + ui::px(4); GrAxis ax = chart::axisRatio(lo, hi, "Rendimiento respecto de la mezcla afinada (1 = igual)");
        int nh = 0; for (auto& r : R) nh += r.head; const float room = pos.y + size.y - p.y - lh - ui::px(40 + 34) - nh * ui::px(30), rowh = std::max(ui::px(19.5f), std::min(ui::px(s.phase < 0 ? 46 : 38), room / std::max<size_t>(1, R.size() - nh)));
        const chart::Hit h = chart::rows("forest", ImVec2(p.x, p.y + lh), w, R, ax, rowh); ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + lh + h.height)); ImGui::Dummy(ImVec2(w, ui::px(6)));
        if (h.clicked && h.dot >= 0 && R[h.row].dots[h.dot].tag >= 0) { const TablaCell* e = tags[R[h.row].dots[h.dot].tag]; int rb = 0; for (int r = 0; r < nr; r++) if (s.T.robots[r].id == e->robot) rb = r; tablaGo(a, e->path, e->phase, e->kase, rb, e->mix); }
    } else ui::textWrapped(ui::F.body, ui::TEXT3, "No hay comparaciones en esta selección.");
    ImGui::End(); ImGui::PopStyleVar();
}

static void viewCell(App& a, const Layout& L, bool drawn) {
    TablaState& s = a.tb; if (!s.ok) { viewTable(a, ImVec2(0, L.top), ImVec2(static_cast<float>(L.ww), L.wh - L.top)); return; }
    tablaSide(a, ImVec2(0, L.top), ImVec2(L.left, L.wh - L.top));
    if (!s.whole()) { tablaGroup(a, ImVec2(L.left, L.top), ImVec2(L.ww - L.left, L.wh - L.top)); return; }
    tablaOverlay(a, L, drawn); tablaPanel(a, ImVec2(L.smax.x, L.top), ImVec2(L.ww - L.smax.x, L.wh - L.top));
    std::vector<std::string> names; for (auto* tr : s.order) names.push_back(tr->label); if (playBar(a, L, "##cellbar", s.order, names, s.total(), s.t, s.speed, s.playing, false)) s.scene.snapCamera();
}

// Teclas del Estudio: flechas a los lados la fase, arriba y abajo el robot simulado, espacio, R, + y −
static void tablaKeys(App& a, const Layout& L) {
    TablaState& s = a.tb; if (!s.ok || !s.whole()) return; ImGuiIO& io = ImGui::GetIO(); auto hit = [](int k) { return ImGui::IsKeyPressed(static_cast<ImGuiKey>(k), false); }; const int n = static_cast<int>(s.order.size());
    if (!io.WantTextInput) {
        if (hit(ImGuiKey_RightArrow)) for (int f = s.phase + 1; f < 3; f++) if (s.T.find(s.path, f, s.kase, s.robot)) { tablaGo(a, s.path, f, s.kase, s.robot, s.T.find(s.path, f, s.kase, s.robot, s.mix) ? s.mix : 0); break; }
        if (hit(ImGuiKey_LeftArrow)) for (int f = s.phase - 1; f >= 0; f--) if (s.T.find(s.path, f, s.kase, s.robot)) { tablaGo(a, s.path, f, s.kase, s.robot, s.T.find(s.path, f, s.kase, s.robot, s.mix) ? s.mix : 0); break; }
        if (n && hit(ImGuiKey_DownArrow)) s.sel = (s.sel + 1) % n; if (n && hit(ImGuiKey_UpArrow)) s.sel = (s.sel + n - 1) % n;
        if (hit(ImGuiKey_Space)) { if (!s.playing && s.t >= s.total()) s.t = 0; s.playing = !s.playing; } if (hit(ImGuiKey_R)) { s.t = 0; s.scene.snapCamera(); }
        if (hit(ImGuiKey_Equal) || hit(ImGuiKey_RightBracket) || hit(ImGuiKey_KeypadAdd)) s.speed = std::min(4.f, s.speed * 2.f); if (hit(ImGuiKey_Minus) || hit(ImGuiKey_KeypadSubtract)) s.speed = std::max(0.5f, s.speed / 2.f);
    }
    if (io.WantCaptureMouse || io.MousePos.x < L.smin.x || io.MousePos.x >= L.smax.x || io.MousePos.y < L.smin.y || io.MousePos.y >= L.smax.y) return;
    if (ImGui::IsMouseDragging(ImGuiMouseButton_Left, 3.f)) { s.scene.user_azim += io.MouseDelta.x * 0.3; s.scene.user_elev = std::max(-85.0, std::min(85.0, s.scene.user_elev - io.MouseDelta.y * 0.3)); }
    if (io.MouseWheel != 0) s.scene.user_zoom = std::max(0.3, std::min(4.0, s.scene.user_zoom * std::pow(0.9, io.MouseWheel)));
    if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { s.scene.user_azim = s.scene.user_elev = 0; s.scene.user_zoom = 1; return; }
    const ImVec2 d = ImGui::GetMouseDragDelta(ImGuiMouseButton_Left, 0.f); if (!ImGui::IsMouseReleased(ImGuiMouseButton_Left) || std::fabs(d.x) + std::fabs(d.y) > 4 || !s.scene.hasContext()) return;
    float best = ui::px(60); int pick = -1; for (size_t i = 0; i < s.order.size(); i++) { double p[3]; s.scene.robotMiddle(i, p); float sx, sy; if (!s.scene.project(p, L.vw, L.vh, sx, sy)) continue; const float q = std::hypot(L.smin.x + sx / L.fsx - io.MousePos.x, L.smin.y + sy / L.fsy - io.MousePos.y); if (q < best) { best = q; pick = static_cast<int>(i); } } if (pick >= 0) s.sel = pick;
}
