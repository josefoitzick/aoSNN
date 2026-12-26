// evoviz: pantalla Catálogo (sólo con --avanzado). Muestra todas las campañas de todas las máquinas, agrupadas por fase y estudio:
// qué hay, cómo va, qué está en este equipo. Desde aquí se descarga y se abre. Se incluye sólo desde app.cpp.
#pragma once
#include "app_state.hpp"

// Tarjeta de alto automático: el contenido se dibuja primero y el fondo se pone detrás al cerrar
struct CardScope {
    ImDrawList* dl; ImVec2 p0; float w, pad;
    CardScope(float width, float pad_ = 16.f) {
        dl = ImGui::GetWindowDrawList(); p0 = ImGui::GetCursorScreenPos(); w = width; pad = ui::px(pad_);
        dl->ChannelsSplit(2); dl->ChannelsSetCurrent(1);
        ImGui::SetCursorScreenPos(ImVec2(p0.x + pad, p0.y + pad)); ImGui::BeginGroup();
    }
    float inner() const { return w - 2 * pad; }
    float x0() const { return p0.x + pad; }
    void end(unsigned bg = ui::BG1, unsigned border = ui::LINE, float gap = 12.f) {
        ImGui::EndGroup(); const float y1 = ImGui::GetItemRectMax().y + pad;
        dl->ChannelsSetCurrent(0);
        dl->AddRectFilled(p0, ImVec2(p0.x + w, y1), ui::hex(bg), ui::px(12)); if (border) dl->AddRect(p0, ImVec2(p0.x + w, y1), ui::hex(border), ui::px(12), 0, 1.5f);
        dl->ChannelsMerge();
        ImGui::SetCursorScreenPos(ImVec2(p0.x, y1)); ImGui::Dummy(ImVec2(w, ui::px(gap)));
    }
};

struct StudyTotals { int folders = 0, runs = 0, done = 0, running = 0, stalled = 0, expected = 0, local = 0, outdated = 0; double bytes = 0, local_bytes = 0, last = 0; std::set<std::string> robots, conds; };

static StudyTotals studyTotals(const Catalog& c, const StudyInfo& s) {
    StudyTotals t;
    for (int i : s.folders) {
        const FolderInfo& f = c.folders[i];
        t.folders++; t.runs += f.n_runs; t.done += f.n_done; t.running += f.n_running; t.stalled += f.n_stalled; t.expected += f.expected;
        t.local += f.local; t.outdated += f.outdated(); t.bytes += f.packed ? f.packed_bytes : f.est_bytes; t.local_bytes += f.local_bytes; t.last = std::max(t.last, f.last_activity);
        for (auto& r : f.robots) t.robots.insert(r);
        for (auto& k : f.conds) t.conds.insert(k);
    }
    for (int i : s.optuna) { const OptunaInfo& o = c.optuna[i]; t.folders++; t.runs += o.target; t.expected += o.target; t.done += o.done; t.running += o.count("RUNNING"); t.last = std::max(t.last, o.last_activity); }
    return t;
}

static std::string lowerAscii(std::string s) { for (auto& ch : s) ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch))); return s; }

static bool studyMatches(const App& a, const Catalog& c, const StudyInfo& s, const StudyTotals& t) {
    if (!a.f_phase.empty() && s.phase != a.f_phase) return false;
    if (a.f_state == 1 && t.running == 0) return false;
    if (a.f_state == 2 && t.local == 0) return false;
    if (a.search[0]) {
        const std::string q = lowerAscii(a.search);
        bool hit = lowerAscii(s.title).find(q) != std::string::npos || lowerAscii(s.desc).find(q) != std::string::npos;
        for (int i : s.folders) if (!hit && lowerAscii(c.folders[i].name).find(q) != std::string::npos) hit = true;
        for (int i : s.optuna) if (!hit && lowerAscii(c.optuna[i].name).find(q) != std::string::npos) hit = true;
        if (!hit) return false;
    }
    return true;
}

// Estado de una carpeta o estudio como chip
static void stateChip(int done, int expected, int running, int stalled) {
    if (running > 0) ui::chipLive(ui::fmt("En curso  %d/%d", done, expected));
    else if (expected > 0 && done >= expected) ui::chipGood(ui::fmt("Completa  %d/%d", done, expected));
    else if (stalled > 0 || done < expected) ui::chipWarn(ui::fmt("Incompleta  %d/%d", done, expected));
    else ui::chip(ui::fmt("%d corridas", done));
}

// Etiqueta pequeña dibujada en una posición dada; devuelve su ancho
static float drawPill(ImDrawList* dl, ImVec2 p, const std::string& txt, unsigned fg = ui::MINT_HI, unsigned bg = ui::MINT_LO) {
    const ImVec2 ts = ui::textSize(ui::F.tiny, txt); const float w = ts.x + ui::px(14), h = ui::px(20);
    dl->AddRectFilled(ImVec2(p.x, p.y - h * 0.5f), ImVec2(p.x + w, p.y + h * 0.5f), ui::hex(bg), h * 0.5f);
    ui::drawText(dl, ui::F.tiny, ImVec2(p.x + ui::px(7), p.y - ts.y * 0.5f), ui::hex(fg), txt);
    return w;
}
static const char* CONSOLIDATED = ICON_FA_CHECK "  Consolidado";

// Fila de una carpeta dentro de la tarjeta de su estudio
static void folderRow(App& a, const Catalog& c, const FolderInfo& f, float x0, float w) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(38);
    ImGui::PushID(f.name.c_str());
    ImGui::SetCursorScreenPos(ImVec2(x0, p.y)); ImGui::InvisibleButton("row", ImVec2(w - ui::px(190), h));
    const bool hov = ImGui::IsItemHovered();
    if (hov) dl->AddRectFilled(ImVec2(x0 - ui::px(8), p.y), ImVec2(x0 + w + ui::px(8), p.y + h), ui::hex(ui::BG3, 0.6f), ui::px(6));
    dl->AddLine(ImVec2(x0, p.y), ImVec2(x0 + w, p.y), ui::hex(ui::LINE));
    const float cy = p.y + h * 0.5f;
    const std::string robots = joinRobots(f.robots);
    ui::drawText(dl, ui::F.bodyM, ImVec2(x0, cy - ui::F.bodyM->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.bodyM, robots, ui::px(140)));
    { const std::string nm = ui::ellipsize(ui::F.small, f.name, std::max(60.f, w - ui::px(770) - (f.consolidated ? ui::px(120) : 0.f)));
      ui::drawText(dl, ui::F.small, ImVec2(x0 + ui::px(150), cy - ui::F.small->FontSize * 0.5f), ui::hex(f.consolidated ? ui::TEXT2 : ui::TEXT3), nm);
      if (f.consolidated) drawPill(dl, ImVec2(x0 + ui::px(160) + ui::textSize(ui::F.small, nm).x, cy), CONSOLIDATED); }
    // avance
    const float xb = x0 + w - ui::px(600);
    ui::drawTextRight(dl, ui::F.small, ImVec2(xb - ui::px(10), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%d/%d", f.n_done, f.expected));
    const unsigned bar = f.n_running > 0 ? ui::ACCENT : f.complete() ? ui::GOOD : ui::WARN;
    ui::drawProgress(dl, ImVec2(xb, cy - ui::px(3)), static_cast<float>(f.progress), ui::px(110), ui::px(6), bar);
    std::string note;
    if (f.n_running > 0) note = ui::fmt("%d corriendo", f.n_running) + (f.eta_s > 0 ? " · fin en " + humanDuration(f.eta_s) : "");
    else if (f.n_stalled > 0) note = ui::fmt("%d detenidas", f.n_stalled);
    else note = ui::fmt("%zu brazos · %zu semillas · %d gens", f.conds.size(), f.seeds.size(), f.gens);
    ui::drawText(dl, ui::F.small, ImVec2(xb + ui::px(122), cy - ui::F.small->FontSize * 0.5f), ui::hex(f.n_stalled > 0 && f.n_running == 0 ? ui::WARN : ui::TEXT3), ui::ellipsize(ui::F.small, note, ui::px(270)));
    // acciones a la derecha
    auto job = a.lib.jobFor(c.machine, f.name);
    const float bx = x0 + w; const float by = p.y + (h - ui::px(28)) * 0.5f;
    if (job) {
        const float pr = job->progress.load();
        ui::drawSpinner(dl, ImVec2(bx - ui::px(176), cy), ui::px(7));
        ui::drawText(dl, ui::F.small, ImVec2(bx - ui::px(160), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), job->state.load() == Job::Queued ? std::string("en cola") : ui::fmt("descargando %d %%", pr < 0 ? 0 : static_cast<int>(pr * 100)));
        ImGui::SetCursorScreenPos(ImVec2(bx - ui::px(28), by)); if (ui::iconButton("cancel", ICON_FA_XMARK, "Cancelar", false, ui::px(28))) job->cancel = true;
    } else if (f.local) {
        float x = bx;
        const float wv = ui::px(104); x -= wv;
        ImGui::SetCursorScreenPos(ImVec2(x, by)); if (ui::button("view", "Ver robots", ui::BtnSecondary, ICON_FA_PLAY, wv, true, ui::px(28))) a.openFolders({{c.machine, f.name}}, f.name);
        if (f.outdated()) {
            x -= ui::px(36); ImGui::SetCursorScreenPos(ImVec2(x, by));
            if (ui::iconButton("upd", ICON_FA_ARROWS_ROTATE, "Hay datos más nuevos en " + c.machine + ": actualizar la copia", false, ui::px(28))) a.lib.download(c.machine, {f.name});
        }
        const Machine* m = a.lib.machine(c.machine);
        if (m && m->kind == "ssh" && (hov || ImGui::IsMouseHoveringRect(ImVec2(bx - ui::px(190), p.y), ImVec2(bx, p.y + h)))) {
            x -= ui::px(32); ImGui::SetCursorScreenPos(ImVec2(x, by));
            if (ui::iconButton("rm", ICON_FA_TRASH, "Quitar la copia de este equipo (" + humanBytes(f.local_bytes) + ")", false, ui::px(28))) a.lib.removeLocal(c.machine, f.name);
        }
        if (m && m->kind == "ssh") ui::drawTextRight(dl, ui::F.small, ImVec2(bx - ui::px(184), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), humanBytes(f.local_bytes));
    } else {
        const std::string lbl = "Descargar · " + humanBytes(f.packed ? f.packed_bytes : f.est_bytes);
        const float wd = ui::px(168);
        ImGui::SetCursorScreenPos(ImVec2(bx - wd, by)); if (ui::button("dl", lbl, ui::BtnSecondary, ICON_FA_DOWNLOAD, wd, true, ui::px(28))) a.lib.download(c.machine, {f.name});
    }
    if (hov && ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) a.openFolders({{c.machine, f.name}}, f.name);
    ImGui::PopID();
    ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h)); ImGui::Dummy(ImVec2(w, 0));
}

static void optunaRow(App& a, const Catalog& c, const OptunaInfo& o, float x0, float w) {
    (void)a;
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(38), cy = p.y + h * 0.5f;
    dl->AddLine(ImVec2(x0, p.y), ImVec2(x0 + w, p.y), ui::hex(ui::LINE));
    std::string robot = o.name.substr(o.name.rfind('_') == std::string::npos ? 0 : o.name.rfind('_') + 1);
    ui::drawText(dl, ui::F.bodyM, ImVec2(x0, cy - ui::F.bodyM->FontSize * 0.5f), ui::hex(ui::TEXT), robotName(robot));
    ui::drawText(dl, ui::F.small, ImVec2(x0 + ui::px(150), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), o.name);
    const float xb = x0 + w - ui::px(600); const int running = o.count("RUNNING");
    ui::drawTextRight(dl, ui::F.small, ImVec2(xb - ui::px(10), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%d/%d", o.done, o.target));
    ui::drawProgress(dl, ImVec2(xb, cy - ui::px(3)), o.target > 0 ? static_cast<float>(o.done) / o.target : 0.f, ui::px(110), ui::px(6), running > 0 ? ui::ACCENT : o.done >= o.target ? ui::GOOD : ui::WARN);
    std::string note = running > 0 ? ui::fmt("%d pruebas corriendo", running) + (o.eta_s > 0 ? " · fin en " + humanDuration(o.eta_s) : "") : o.done >= o.target ? "terminado" : "detenido";
    if (o.count("PRUNED")) note += ui::fmt(" · %d podadas", o.count("PRUNED"));
    if (o.count("FAIL")) note += ui::fmt(" · %d fallidas", o.count("FAIL"));
    float note_w = ui::px(470);
    if (const OptunaTrial* b = o.trial(o.best)) {
        const OptunaTrial* t0 = o.trial(0);
        std::string best = ui::fmt("mejor: prueba %d", b->n);
        if (t0 && t0->has_value && t0->value != 0 && b->n != 0) best += ui::fmt(" (×%.2f sobre las tasas por defecto)", b->value / t0->value);
        else if (b->n == 0) best += " (las tasas por defecto)";
        ui::drawTextRight(dl, ui::F.small, ImVec2(x0 + w, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), best);
        note_w = x0 + w - ui::textSize(ui::F.small, best).x - ui::px(18) - (xb + ui::px(122));
    }
    ui::drawText(dl, ui::F.small, ImVec2(xb + ui::px(122), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.small, note, std::max(ui::px(60), note_w)));
    (void)c;
    ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h)); ImGui::Dummy(ImVec2(w, 0));
}

static void studyCard(App& a, const Catalog& c, const StudyInfo& s, const StudyTotals& t, float width, bool detail = false) {
    ImGui::PushID((c.machine + "/" + s.id).c_str());
    CardScope card(width);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float x0 = card.x0(), w = card.inner();
    // cabecera: título + estado; a la derecha, acciones del estudio
    const ImVec2 p = ImGui::GetCursorScreenPos();
    ui::drawText(dl, ui::F.h3, p, ui::hex(ui::TEXT), ui::ellipsize(ui::F.h3, s.title, w - ui::px(420)));
    float bx = x0 + w;
    const bool has_summary = !s.folders.empty() || !s.optuna.empty();
    if (has_summary) {
        const float wb = ui::px(104); bx -= wb; ImGui::SetCursorScreenPos(ImVec2(bx, p.y - ui::px(4)));
        if (ui::button("sum", "Resumen", ui::BtnPrimary, ICON_FA_CHART_LINE, wb, true, ui::px(28))) a.openStudy(c.machine, s.id);
    }
    if (!s.folders.empty() && s.folders.size() <= 12) {
        std::vector<std::pair<std::string, std::string>> items; for (int i : s.folders) items.push_back({c.machine, c.folders[i].name});
        const bool all_local = t.local == static_cast<int>(s.folders.size());
        const std::string lbl = all_local ? "Ver robots" : "Descargar todo · " + humanBytes(t.bytes);
        const float wb = all_local ? ui::px(104) : ui::px(196); bx -= wb + ui::px(8); ImGui::SetCursorScreenPos(ImVec2(bx, p.y - ui::px(4)));
        if (ui::button("all", lbl, ui::BtnSecondary, all_local ? ICON_FA_PLAY : ICON_FA_DOWNLOAD, wb, true, ui::px(28))) {
            if (all_local) a.openFolders(items, s.title);
            else { std::vector<std::string> names; for (int i : s.folders) if (!c.folders[i].local) names.push_back(c.folders[i].name); a.lib.download(c.machine, names); }
        }
    }
    ImGui::SetCursorScreenPos(ImVec2(x0, p.y + ui::px(26)));
    stateChip(t.done, t.expected, t.running, t.stalled);
    ImGui::SameLine(0, ui::px(6)); ui::chip(c.machine, ui::TEXT2, ui::BG3, ICON_FA_SERVER);
    if (!t.robots.empty()) { std::vector<std::string> rs(t.robots.begin(), t.robots.end()); ImGui::SameLine(0, ui::px(6)); ui::chip(ui::ellipsize(ui::F.tiny, joinRobots(rs), ui::px(300)), ui::TEXT2, ui::BG3, ICON_FA_ROBOT); }
    if (t.conds.size() > 1) { ImGui::SameLine(0, ui::px(6)); ui::chip(ui::fmt("%zu brazos", t.conds.size())); }
    if (t.last > 0) { ImGui::SameLine(0, ui::px(10)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(2)); ui::text(ui::F.small, ui::TEXT3, "última actividad " + humanAgo(nowUnix() - t.last)); }
    if (!s.desc.empty()) { ImGui::SetCursorScreenPos(ImVec2(x0, ImGui::GetCursorScreenPos().y + ui::px(2))); ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + w - ui::px(8)); ui::textWrapped(ui::F.small, ui::TEXT2, s.desc); ImGui::PopTextWrapPos(); }
    ui::vspace(4);
    // carpetas
    const std::string key = c.machine + "/" + s.id;
    const size_t n = s.folders.size() + s.optuna.size(); const bool open = a.expanded.count(key) > 0 || a.search[0] != 0;
    const size_t limit = open ? n : std::min<size_t>(n, 4);
    size_t shown = 0;
    for (int i : s.optuna) { if (shown++ >= limit) break; ImGui::SetCursorScreenPos(ImVec2(x0, ImGui::GetCursorScreenPos().y)); optunaRow(a, c, c.optuna[i], x0, w); }
    for (int i : s.folders) { if (shown++ >= limit) break; ImGui::SetCursorScreenPos(ImVec2(x0, ImGui::GetCursorScreenPos().y)); folderRow(a, c, c.folders[i], x0, w); }
    if (n > 4 && !a.search[0]) {
        ImGui::SetCursorScreenPos(ImVec2(x0, ImGui::GetCursorScreenPos().y + ui::px(4)));
        if (ui::button("more", open ? "Mostrar menos" : ui::fmt("Ver las %zu carpetas", n), ui::BtnGhost, open ? ICON_FA_CHEVRON_DOWN : ICON_FA_CHEVRON_RIGHT)) { if (open) a.expanded.erase(key); else a.expanded.insert(key); }
    }
    card.end(ui::BG1, detail ? ui::ACCENT : ui::LINE);
    ImGui::PopID();
}

// ---------------------------------------------------------------- grilla de estudios (tarjetas con miniatura)

static unsigned mixCol(unsigned a, unsigned b, float t) {
    auto ch = [&](int sh) { const float x = static_cast<float>((a >> sh) & 255), y = static_cast<float>((b >> sh) & 255); return static_cast<unsigned>(x + (y - x) * t + 0.5f) << sh; };
    return ch(16) | ch(8) | ch(0);
}
// Color e icono de un estudio según su fase (identidad de la tarjeta; no es un color de estado)
static unsigned phaseTint(const StudyInfo& s) { return s.phase.rfind("Fase 1", 0) == 0 ? ui::ACCENT : s.phase.rfind("Fase 0", 0) == 0 ? ui::MINT : 0x6f8098; }
static const char* studyIcon(const StudyInfo& s) { return s.kind == "optuna" ? ICON_FA_FLASK : s.phase.rfind("Fase 1", 0) == 0 ? ICON_FA_DNA : s.phase.rfind("Fase 0", 0) == 0 ? ICON_FA_BRAIN : ICON_FA_DATABASE; }

// Etiqueta redondeada en una posición dada (esquina superior izquierda); devuelve su ancho
static float tagPill(ImDrawList* dl, ImVec2 p, const std::string& txt, unsigned fg = ui::TEXT2, unsigned bg = ui::BG3, float bga = 1.f, float h_ = 22.f) {
    const ImVec2 ts = ui::textSize(ui::F.tiny, txt); const float h = ui::px(h_), w = ts.x + ui::px(16);
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(bg, bga), h * 0.5f);
    ui::drawText(dl, ui::F.tiny, ImVec2(p.x + ui::px(8), p.y + (h - ts.y) * 0.5f), ui::hex(fg), txt);
    return w;
}

// Miniatura: las curvas de aprendizaje reales del estudio (una línea por brazo) o, en Optuna, las pruebas y el mejor valor
static void studyThumb(ImDrawList* dl, ImVec2 p, ImVec2 sz, const Catalog& c, const StudyInfo& s, const StudyTotals& t, unsigned tint) {
    const float r = ui::px(10);
    ui::gradRect(dl, p, ImVec2(p.x + sz.x, p.y + sz.y), r, mixCol(ui::BG1, tint, 0.05f), mixCol(ui::BG1, tint, 0.30f), 1.f, true);
    dl->AddRect(p, ImVec2(p.x + sz.x, p.y + sz.y), ui::hex(mixCol(ui::LINE, tint, 0.35f)), r);
    for (int k = 1; k < 4; k++) dl->AddLine(ImVec2(p.x + ui::px(12), p.y + sz.y * k / 4), ImVec2(p.x + sz.x - ui::px(12), p.y + sz.y * k / 4), ui::hex(ui::INK, 0.04f));
    const float x0 = p.x + ui::px(16), x1 = p.x + sz.x - ui::px(16), y0 = p.y + ui::px(42), y1 = p.y + sz.y - ui::px(44);
    std::string what; bool drawn = false;
    // carpeta con más brazos con curva
    const FolderInfo* best = nullptr; const std::map<std::string, Cell>* cells = nullptr; size_t nbest = 0;
    for (int i : s.folders) for (auto& e : c.folders[i].cells) {
        size_t n = 0; for (auto& kv : e.second) if (kv.second.curve_g.size() >= 2) n++;
        if (n > nbest) { nbest = n; best = &c.folders[i]; cells = &e.second; }
    }
    if (best) {
        double gmax = 1, lo = 1e300, hi = -1e300;
        for (auto& kv : *cells) { const Cell& ce = kv.second; if (ce.curve_g.size() < 2) continue;
            for (size_t k = 0; k < ce.curve_g.size(); k++) if (std::isfinite(ce.curve_mean[k])) { gmax = std::max(gmax, static_cast<double>(ce.curve_g[k])); lo = std::min(lo, ce.curve_mean[k]); hi = std::max(hi, ce.curve_mean[k]); } }
        if (hi > lo) {
            std::vector<std::pair<int, const std::string*>> order; for (auto& kv : *cells) if (kv.second.curve_g.size() >= 2) order.push_back({armOrder(kv.first), &kv.first});
            std::sort(order.begin(), order.end(), [](const auto& A, const auto& B) { return A.first > B.first; });      // la referencia se dibuja al final (encima)
            for (auto& o : order) {
                const Cell& ce = cells->at(*o.second); const ArmStyle st = armStyle(*o.second); std::vector<ImVec2> pts;
                for (size_t k = 0; k < ce.curve_g.size(); k++) if (std::isfinite(ce.curve_mean[k]))
                    pts.push_back(ImVec2(x0 + (x1 - x0) * static_cast<float>(ce.curve_g[k] / gmax), y1 - (y1 - y0) * static_cast<float>((ce.curve_mean[k] - lo) / (hi - lo))));
                if (pts.size() >= 2) { dl->AddPolyline(pts.data(), static_cast<int>(pts.size()), ui::rgbf(st.rgb, 0.13f), 0, ui::px(6)); dl->AddPolyline(pts.data(), static_cast<int>(pts.size()), ui::rgbf(st.rgb, order.size() > 6 ? 0.85f : 1.f), 0, ui::px(st.reference ? 2.4f : 1.8f)); dl->AddCircleFilled(pts.back(), ui::px(st.reference ? 3.2f : 2.6f), ui::rgbf(st.rgb)); }
            }
            drawn = true; if (s.folders.size() > 1) what = joinRobots(best->robots);
        }
    }
    if (!drawn) for (int i : s.optuna) {
        const OptunaInfo& o = c.optuna[i]; double lo = 1e300, hi = -1e300; int n = 0;
        for (auto& tr : o.trials) if (tr.state == "COMPLETE" && tr.has_value) { lo = std::min(lo, tr.value); hi = std::max(hi, tr.value); n++; }
        if (n < 2 || hi <= lo) continue;
        const double nmax = std::max(1, std::max(o.target - 1, o.trials.empty() ? 1 : o.trials.back().n)); double run = -1e300; std::vector<ImVec2> line;
        for (auto& tr : o.trials) if (tr.state == "COMPLETE" && tr.has_value) {
            const float x = x0 + (x1 - x0) * static_cast<float>(tr.n / nmax), y = y1 - (y1 - y0) * static_cast<float>((tr.value - lo) / (hi - lo));
            dl->AddCircleFilled(ImVec2(x, y), ui::px(2.4f), ui::hex(ui::INK, 0.42f));
            run = std::max(run, tr.value); const float yb = y1 - (y1 - y0) * static_cast<float>((run - lo) / (hi - lo));
            if (!line.empty()) line.push_back(ImVec2(x, line.back().y)); line.push_back(ImVec2(x, yb));
        }
        if (line.size() >= 2) dl->AddPolyline(line.data(), static_cast<int>(line.size()), ui::hex(ui::MINT_HI), 0, ui::px(2.2f));
        std::string robot = o.name.substr(o.name.rfind('_') == std::string::npos ? 0 : o.name.rfind('_') + 1);
        drawn = true; if (s.optuna.size() > 1) what = robotName(robot);
        break;
    }
    if (!drawn) ui::drawTextCentered(dl, ui::F.iconL, ImVec2(p.x + sz.x * 0.5f, p.y + sz.y * 0.5f), ui::hex(mixCol(ui::BG4, tint, 0.35f)), studyIcon(s));
    // estado (arriba a la izquierda), como el distintivo de un directo
    const ImVec2 b(p.x + ui::px(10), p.y + ui::px(10));
    if (t.running > 0) {
        const float pulse = 0.55f + 0.45f * std::sin(static_cast<float>(ImGui::GetTime()) * 3.2f);
        const ImVec2 ts = ui::textSize(ui::F.tiny, "En curso"); const float h = ui::px(24), w = ts.x + ui::px(30);
        dl->AddRectFilled(b, ImVec2(b.x + w, b.y + h), ui::hex(ui::ACCENT), h * 0.5f);
        dl->AddCircleFilled(ImVec2(b.x + ui::px(12), b.y + h * 0.5f), ui::px(3.5f), ui::hex(0xffffff, pulse));
        ui::drawText(dl, ui::F.tiny, ImVec2(b.x + ui::px(21), b.y + (h - ts.y) * 0.5f), ui::hex(0xffffff), "En curso");
    } else if (t.expected > 0 && t.done >= t.expected) tagPill(dl, b, ICON_FA_CHECK "  Completa", ui::MINT_HI, ui::BG0, 0.6f, 24);
    else if (t.stalled > 0 || (t.expected > 0 && t.done < t.expected)) tagPill(dl, b, ICON_FA_TRIANGLE_EXCLAMATION "  Incompleta", ui::WARN_TX, ui::BG0, 0.6f, 24);
    // cuánto hay (abajo a la izquierda) y de qué robot son las curvas (abajo a la derecha)
    const bool opt = s.kind == "optuna"; const float yb = p.y + sz.y - ui::px(33);
    tagPill(dl, ImVec2(p.x + ui::px(10), yb), t.expected > 0 ? ui::fmt("%d / %d %s", t.done, t.expected, opt ? "pruebas" : "corridas") : ui::fmt("%d corridas", t.done), ui::TEXT, ui::BG0, 0.55f);
    if (!what.empty()) { const float w = ui::textSize(ui::F.tiny, what).x + ui::px(16); tagPill(dl, ImVec2(p.x + sz.x - ui::px(10) - w, yb), what, ui::TEXT2, ui::BG0, 0.55f); }
    if (t.running > 0 && t.expected > 0) {      // avance, como la barra de un video a medio ver
        const float fr = std::min(1.f, static_cast<float>(t.done) / t.expected), y = p.y + sz.y - ui::px(4);
        dl->AddRectFilled(ImVec2(p.x + r, y), ImVec2(p.x + sz.x - r, y + ui::px(4)), ui::hex(ui::LIGHT ? ui::LINE2 : 0x000000, 0.45f));
        ui::gradRect(dl, ImVec2(p.x + r, y), ImVec2(p.x + r + std::max(ui::px(4), (sz.x - 2 * r) * fr), y + ui::px(4)), ui::px(2));
    }
}

static const float GRID_INFO_H = 96.f;
// Tarjeta de un estudio en la grilla: miniatura + título + etiquetas. Clic = abrir su detalle debajo; doble clic = resumen.
static void gridCard(App& a, const Catalog& c, const StudyInfo& s, const StudyTotals& t, float w) {
    const std::string key = c.machine + "/" + s.id;
    ImGui::PushID(key.c_str());
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float th = std::floor(w * 0.5f), h = th + ui::px(GRID_INFO_H); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton("card", ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(), sel = a.home_sel == key; const unsigned tint = phaseTint(s);
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    if (hov && ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) a.openStudy(c.machine, s.id);
    else if (ImGui::IsItemClicked()) a.home_sel = sel ? "" : key;
    // al pasar el ratón la miniatura se levanta y deja ver un bloque del color de la fase
    const float lift = hov || sel ? ui::px(5) : 0.f; const ImVec2 tp(p.x + lift, p.y + ui::px(6) - lift), tz(w - ui::px(6), th - ui::px(6));
    if (lift > 0) dl->AddRectFilled(ImVec2(p.x, p.y + ui::px(6)), ImVec2(p.x + tz.x, p.y + ui::px(6) + tz.y), ui::hex(sel ? ui::ACCENT : tint), ui::px(10));
    studyThumb(dl, tp, tz, c, s, t, tint);
    // identidad: círculo con icono, título y dónde está
    const float y = p.y + th + ui::px(12), ar = ui::px(20), tx = p.x + 2 * ar + ui::px(10), tw = w - 2 * ar - ui::px(14);
    dl->AddCircleFilled(ImVec2(p.x + ar, y + ar), ar, ui::hex(mixCol(ui::BG1, tint, 0.22f)), 32); dl->AddCircle(ImVec2(p.x + ar, y + ar), ar, ui::hex(tint, 0.8f), 32, ui::px(1.4f));
    ui::drawTextCentered(dl, ui::F.small, ImVec2(p.x + ar, y + ar), ui::hex(mixCol(tint, ui::INK, 0.45f)), studyIcon(s));
    ui::drawText(dl, ui::F.bodyM, ImVec2(tx, y - ui::px(3)), ui::hex(hov || sel ? ui::ACCENT_HI : ui::TEXT), ui::ellipsize(ui::F.bodyM, s.title, tw));
    std::string sub = c.machine; if (t.last > 0) sub += "  ·  " + humanAgo(nowUnix() - t.last);
    ui::drawText(dl, ui::F.small, ImVec2(tx, y + ui::px(21)), ui::hex(ui::TEXT2), ui::ellipsize(ui::F.small, sub, tw));
    // etiquetas
    float x = tx; const float ty = y + ui::px(48), xmax = p.x + w;
    auto tag = [&](const std::string& txt, unsigned fg = ui::TEXT2, unsigned bg = ui::BG3) { const float tw_ = ui::textSize(ui::F.tiny, txt).x + ui::px(16); if (x + tw_ > xmax) return; x += tagPill(dl, ImVec2(x, ty), txt, fg, bg) + ui::px(5); };
    if (t.local > 0) tag(t.local >= t.folders ? ICON_FA_CHECK "  En este equipo" : ui::fmt("%d de %d en este equipo", t.local, t.folders), ui::MINT_HI, ui::MINT_LO);
    for (auto& r : t.robots) tag(robotName(r));
    if (t.conds.size() > 1) tag(ui::fmt("%zu brazos", t.conds.size()));
    if (s.kind == "optuna") tag("Optuna");
    if (hov && !s.desc.empty()) { ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(12), ui::px(10))); ImGui::BeginTooltip(); ImGui::PushFont(ui::F.small); ImGui::PushTextWrapPos(ui::px(380));
        ImGui::TextUnformatted(s.desc.c_str()); ImGui::PushStyleColor(ImGuiCol_Text, ui::hex(ui::TEXT3)); ImGui::TextUnformatted("Clic: ver sus carpetas  ·  doble clic: resumen de resultados"); ImGui::PopStyleColor();
        ImGui::PopTextWrapPos(); ImGui::PopFont(); ImGui::EndTooltip(); ImGui::PopStyleVar(); }
    ImGui::PopID();
}

// Fila de algo que está corriendo ahora (lista compacta)
[[maybe_unused]] static void liveRow(App& a, const std::string& machine, const std::string& study_id, const std::string& title, const std::string& sub, float frac, const std::string& line, int stalled, unsigned tint) {
    ImGui::PushID((machine + title).c_str());
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(46); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton("live", ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(); if (hov) { ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); dl->AddRectFilled(ImVec2(p.x - ui::px(8), p.y), ImVec2(p.x + w + ui::px(8), p.y + h), ui::hex(ui::BG3), ui::px(8)); }
    if (ImGui::IsItemClicked()) a.openStudy(machine, study_id);
    const float ar = ui::px(15), cy = p.y + h * 0.5f;
    dl->AddCircleFilled(ImVec2(p.x + ar, cy), ar, ui::hex(mixCol(ui::BG3, tint, 0.55f)), 28);
    ui::drawTextCentered(dl, ui::F.small, ImVec2(p.x + ar, cy), ui::hex(0xffffff), ICON_FA_ROBOT);
    const std::string pc = ui::fmt("%d %%", static_cast<int>(frac * 100 + 0.5f)); const float pw = ui::textSize(ui::F.small, pc).x;
    const float tx = p.x + 2 * ar + ui::px(9), tw = w - 2 * ar - ui::px(9) - pw - ui::px(22);
    ui::drawText(dl, ui::F.smallM, ImVec2(tx, cy - ui::px(16)), ui::hex(ui::TEXT), ui::ellipsize(ui::F.smallM, title, tw));
    ui::drawText(dl, ui::F.small, ImVec2(tx, cy + ui::px(1)), ui::hex(stalled ? ui::WARN : ui::TEXT3), ui::ellipsize(ui::F.small, sub, tw + pw + ui::px(16)));
    const float pulse = 0.55f + 0.45f * std::sin(static_cast<float>(ImGui::GetTime()) * 3.2f);
    dl->AddCircleFilled(ImVec2(p.x + w - pw - ui::px(10), cy - ui::px(8)), ui::px(3.5f), ui::hex(ui::MINT, pulse));
    ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + w, cy - ui::px(16)), ui::hex(ui::TEXT2), pc);
    ui::tooltip(title + "\n" + line + (stalled ? ui::fmt("\n%d corridas detenidas", stalled) : std::string()) + "\n" + machine);
    ImGui::PopID();
}

static void viewHome(App& a, ImVec2 pos, ImVec2 size) {
    const float side = ui::px(250);
    // lo que corre ahora, en todas las máquinas
    struct Act { std::string machine, study, title, sub, line; float frac; int stalled; unsigned tint; };
    std::vector<Act> acts; int n_studies = 0; long n_done = 0;
    for (auto& kv : a.lib.catalogs) {
        const Catalog& c = kv.second; n_studies += static_cast<int>(c.studies.size());
        for (auto& f : c.folders) n_done += f.n_done;
        for (auto& f : c.folders) if (f.n_running > 0) {
            const StudyInfo* s = c.study(f.study);
            acts.push_back({c.machine, f.study, f.name, f.eta_s > 0 ? "termina en " + humanDuration(f.eta_s) : ui::fmt("%d corriendo", f.n_running),
                            (s ? s->title + "\n" : std::string()) + ui::fmt("%d/%d corridas · %d corriendo", f.n_done, f.expected, f.n_running), static_cast<float>(f.progress), f.n_stalled, s ? phaseTint(*s) : ui::ACCENT});
        }
        for (auto& o : c.optuna) if (o.count("RUNNING") > 0) {
            const StudyInfo* s = c.study(o.study);
            acts.push_back({c.machine, o.study, o.name, o.eta_s > 0 ? "termina en " + humanDuration(o.eta_s) : ui::fmt("%d pruebas corriendo", o.count("RUNNING")),
                            (s ? s->title + "\n" : std::string()) + ui::fmt("%d/%d pruebas · %d corriendo", o.done, o.target, o.count("RUNNING")), o.target > 0 ? static_cast<float>(o.done) / o.target : 0.f, 0, s ? phaseTint(*s) : ui::ACCENT});
        }
    }
    // ---- barra lateral: búsqueda, lo que corre ahora, fases
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(ImVec2(side, size.y));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG1));
    ImGui::Begin("##homeside", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    ImGui::PushStyleVar(ImGuiStyleVar_FrameRounding, ui::px(17)); ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(ui::px(14), ui::px(8)));
    ImGui::SetNextItemWidth(-1); ImGui::InputTextWithHint("##q", ICON_FA_MAGNIFYING_GLASS "  Buscar", a.search, sizeof a.search);
    ImGui::PopStyleVar(2);
    ui::vspace(8);
    ui::caption("Fases");
    std::vector<std::pair<std::string, int>> phases; int total = 0;
    for (auto& kv : a.lib.catalogs) for (auto& s : kv.second.studies) {
        total++; bool found = false;
        for (auto& ph : phases) if (ph.first == s.phase) { ph.second++; found = true; }
        if (!found) phases.push_back({s.phase, 1});
    }
    auto phaseRow = [&](const std::string& label, const std::string& value, int count) {
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(38); ImDrawList* dl = ImGui::GetWindowDrawList();
        ImGui::InvisibleButton(label.c_str(), ImVec2(w, h));
        const bool sel = a.f_phase == value, hov = ImGui::IsItemHovered();
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked()) a.f_phase = value;
        if (sel) dl->AddRectFilled(ImVec2(p.x - ui::px(8), p.y), ImVec2(p.x + w + ui::px(8), p.y + h), ui::hex(ui::ACCENT_LO), ui::px(8)); else if (hov) dl->AddRectFilled(ImVec2(p.x - ui::px(8), p.y), ImVec2(p.x + w + ui::px(8), p.y + h), ui::hex(ui::BG3), ui::px(8));
        ui::drawText(dl, sel ? ui::F.smallM : ui::F.small, ImVec2(p.x + ui::px(2), p.y + (h - ui::F.small->FontSize) * 0.5f), ui::hex(sel ? ui::TEXT : ui::TEXT2), ui::ellipsize(ui::F.smallM, label, w - ui::px(40)));
        ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + w - ui::px(2), p.y + (h - ui::F.small->FontSize) * 0.5f), ui::hex(ui::TEXT3), std::to_string(count));
    };
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, ui::px(2)));
    phaseRow("Todas", "", total);
    for (auto& ph : phases) phaseRow(ph.first, ph.first, ph.second);
    ImGui::PopStyleVar();
    ui::vspace(12); ui::caption("Mostrar");
    static const char* states[] = {"Todo", "En curso", "Descargado"};
    ui::segmented("st", states, 3, &a.f_state, side - 2 * ImGui::GetStyle().WindowPadding.x);
    ui::vspace(12);
    ui::text(ui::F.small, ui::TEXT3, ICON_FA_HARD_DRIVE "  " + humanBytes(a.lib.localBytes()) + " descargados");
    ImGui::End(); ImGui::PopStyleColor();

    // ---- contenido
    ImGui::SetNextWindowPos(ImVec2(pos.x + side, pos.y)); ImGui::SetNextWindowSize(ImVec2(size.x - side, size.y));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(30), ui::px(24)));
    ImGui::Begin("##homemain", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    const float W = std::min(ImGui::GetContentRegionAvail().x - ui::px(4), ui::px(1480));
    bool any_catalog = false; for (auto& kv : a.lib.catalogs) if (kv.second.ok) any_catalog = true;
    if (!any_catalog) {
        ui::emptyState(ICON_FA_SATELLITE_DISH, "Todavía no hay campañas",
                       a.lib.busy() ? "Leyendo las máquinas…" : "Pulsa Actualizar (arriba a la derecha) para leer las campañas de tus máquinas. Si es la primera vez, revisa la conexión en Máquinas.", 120);
        ui::vspace(18);
        const float bw = ui::px(180); ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (ImGui::GetContentRegionAvail().x - 2 * bw - ui::px(10)) * 0.5f);
        if (ui::button("upd0", "Actualizar ahora", ui::BtnPrimary, ICON_FA_ARROWS_ROTATE, bw, !a.lib.busy(), ui::px(36))) a.lib.refreshAll();
        ImGui::SameLine(0, ui::px(10));
        if (ui::button("cfg0", "Configurar máquinas", ui::BtnSecondary, ICON_FA_SERVER, bw, true, ui::px(36))) a.view = View::Settings;
        for (auto& kv : a.lib.catalogs) if (!kv.second.ok && kv.second.error.find("sin catálogo") == std::string::npos) { ui::vspace(10); ui::banner(kv.first + ": " + kv.second.error, 1); }
        ui::vspace(14);
        for (auto& m : a.lib.machines) {       // por qué no hay datos: el último intento con cada máquina
            std::shared_ptr<Job> last; for (auto& j : a.lib.jobs) if (j->machine == m.name && j->finished() && j->kind == "refresh") last = j;
            if (last && last->state.load() == Job::Failed) { ui::banner(m.name + ": " + friendlyError(last->error()), 2); ui::vspace(2); }
        }
    } else {
        {   // cabecera: resumen a la izquierda y, a la derecha, un anillo de avance por cada cosa que corre ahora
            ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(188);
            dl->AddRectFilled(p, ImVec2(p.x + W, p.y + h), ui::hex(ui::BG1), ui::px(16)); dl->AddRect(p, ImVec2(p.x + W, p.y + h), ui::hex(ui::LINE), ui::px(16));
            ui::gradRect(dl, ImVec2(p.x + ui::px(28), p.y), ImVec2(p.x + ui::px(150), p.y + ui::px(3)), ui::px(2));
            ui::drawText(dl, ui::F.h1, ImVec2(p.x + ui::px(28), p.y + ui::px(22)), ui::hex(ui::TEXT), "Catálogo");
            ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(28), p.y + ui::px(66)), ui::hex(ui::TEXT3), "Haz clic en una tarjeta para ver sus carpetas; doble clic para sus resultados.");
            auto stat = [&](float x, const std::string& v, const std::string& l) { ui::drawText(dl, ui::F.h2, ImVec2(x, p.y + ui::px(108)), ui::hex(ui::TEXT), v); ui::drawText(dl, ui::F.small, ImVec2(x, p.y + ui::px(140)), ui::hex(ui::TEXT3), l); };
            stat(p.x + ui::px(28), std::to_string(n_studies), "estudios"); stat(p.x + ui::px(140), std::to_string(n_done), "corridas terminadas"); stat(p.x + ui::px(320), humanBytes(a.lib.localBytes()), "en este equipo");
            const float cell = ui::px(158); const int nr = std::min(static_cast<int>(acts.size()), std::max(0, static_cast<int>((W - ui::px(520)) / cell)));
            if (acts.empty()) ui::drawTextRight(dl, ui::F.body, ImVec2(p.x + W - ui::px(28), p.y + h * 0.5f - ui::px(10)), ui::hex(ui::TEXT3), "Nada corriendo en este momento");
            else {
                const float xr = p.x + W - nr * cell - ui::px(14);
                dl->AddLine(ImVec2(xr - ui::px(8), p.y + ui::px(22)), ImVec2(xr - ui::px(8), p.y + h - ui::px(22)), ui::hex(ui::LINE));
                ui::drawText(dl, ui::F.tiny, ImVec2(xr + ui::px(10), p.y + ui::px(12)), ui::hex(ui::MINT), ui::fmt(ICON_FA_CIRCLE "  %zu corriendo ahora", acts.size()));
                for (int k = 0; k < nr; k++) {
                    const Act& x = acts[k]; const ImVec2 c(xr + k * cell + cell * 0.5f, p.y + ui::px(82));
                    ImGui::SetCursorScreenPos(ImVec2(xr + k * cell, p.y + ui::px(30))); ImGui::PushID(k); ImGui::InvisibleButton("ring", ImVec2(cell, h - ui::px(36))); ImGui::PopID();
                    const bool hov = ImGui::IsItemHovered(); if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
                    if (ImGui::IsItemClicked()) a.openStudy(x.machine, x.study);
                    ui::tooltip(x.title + "\n" + x.line + (x.stalled ? ui::fmt("\n%d corridas detenidas", x.stalled) : std::string()) + "\n" + x.machine);
                    if (hov) dl->AddCircleFilled(c, ui::px(46), ui::hex(ui::ACCENT, 0.08f), 48);
                    ui::drawRing(dl, c, ui::px(36), x.frac, ui::px(5), ui::fmt("%d%%", static_cast<int>(x.frac * 100 + 0.5f)), ui::F.h3);
                    std::string nm = x.title; if (nm.rfind("F1_", 0) == 0) nm = nm.substr(3);
                    ui::drawTextCentered(dl, ui::F.smallM, ImVec2(c.x, p.y + ui::px(138)), ui::hex(hov ? ui::ACCENT_HI : ui::TEXT), ui::ellipsize(ui::F.smallM, nm, cell - ui::px(12)));
                    ui::drawTextCentered(dl, ui::F.tiny, ImVec2(c.x, p.y + ui::px(160)), ui::hex(x.stalled ? ui::WARN : ui::TEXT3), ui::ellipsize(ui::F.tiny, x.sub, cell - ui::px(8)));
                }
            }
            ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(W, h)); ui::vspace(14);
        }
        const float gap = ui::px(20); const int cols = std::max(1, static_cast<int>((W + gap) / (ui::px(310) + gap))); const float cw = std::floor((W - gap * (cols - 1)) / cols), ch = std::floor(cw * 0.5f) + ui::px(GRID_INFO_H);
        struct Item { const Catalog* c; const StudyInfo* s; StudyTotals t; };
        std::vector<std::string> phase_order;
        for (auto& kv : a.lib.catalogs) for (auto& s : kv.second.studies) if (std::find(phase_order.begin(), phase_order.end(), s.phase) == phase_order.end()) phase_order.push_back(s.phase);
        int shown = 0;
        for (auto& ph : phase_order) {
            std::vector<Item> items;
            for (auto& kv : a.lib.catalogs) for (auto& s : kv.second.studies) { if (s.phase != ph) continue; const StudyTotals t = studyTotals(kv.second, s); if (studyMatches(a, kv.second, s, t)) items.push_back({&kv.second, &s, t}); }
            if (items.empty()) continue;
            // título de la sección: la fase resaltada con el acento
            { ui::vspace(shown ? 14 : 0); const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList(); const size_t k = ph.find(" · ");
              const std::string a1 = k == std::string::npos ? ph : ph.substr(0, k), a2 = k == std::string::npos ? std::string() : ph.substr(k + 4);
              ui::drawText(dl, ui::F.h2, p, ui::hex(ui::ACCENT_HI), a1); if (!a2.empty()) ui::drawText(dl, ui::F.h2, ImVec2(p.x + ui::textSize(ui::F.h2, a1).x + ui::px(8), p.y), ui::hex(ui::TEXT), a2);
              ImGui::Dummy(ImVec2(W, ui::F.h2->FontSize + ui::px(8))); }
            for (size_t i = 0; i < items.size(); i += cols) {
                const ImVec2 rp = ImGui::GetCursorScreenPos();
                for (size_t j = i; j < std::min(items.size(), i + cols); j++) { ImGui::SetCursorScreenPos(ImVec2(rp.x + (j - i) * (cw + gap), rp.y)); gridCard(a, *items[j].c, *items[j].s, items[j].t, cw); shown++; }
                ImGui::SetCursorScreenPos(ImVec2(rp.x, rp.y + ch)); ImGui::Dummy(ImVec2(W, ui::px(12)));
                for (size_t j = i; j < std::min(items.size(), i + cols); j++) if (a.home_sel == items[j].c->machine + "/" + items[j].s->id) { studyCard(a, *items[j].c, *items[j].s, items[j].t, W, true); ui::vspace(6); }
            }
        }
        if (!shown) ui::emptyState(ICON_FA_FILTER, "Nada coincide con el filtro", "Prueba con otra fase, otro estado u otra búsqueda.", 80);
        for (auto& kv : a.lib.catalogs) if (!kv.second.ok && kv.second.error.find("sin catálogo") == std::string::npos) ui::banner(kv.first + ": " + kv.second.error, 1);
    }
    ui::vspace(20);
    ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor();
}
