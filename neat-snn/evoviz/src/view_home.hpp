// evoviz: pantalla Biblioteca. Catálogo de todas las campañas de todas las máquinas, agrupadas por fase y estudio:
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
    void end(unsigned bg = ui::BG2, unsigned border = ui::LINE, float gap = 12.f) {
        ImGui::EndGroup(); const float y1 = ImGui::GetItemRectMax().y + pad;
        dl->ChannelsSetCurrent(0);
        dl->AddRectFilled(p0, ImVec2(p0.x + w, y1), ui::hex(bg), ui::px(10)); dl->AddRect(p0, ImVec2(p0.x + w, y1), ui::hex(border), ui::px(10));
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
    if (running > 0) ui::chipInfo(ui::fmt("EN CURSO  %d/%d", done, expected), ICON_FA_PERSON_RUNNING);
    else if (expected > 0 && done >= expected) ui::chipGood(ui::fmt("COMPLETA  %d/%d", done, expected));
    else if (stalled > 0 || done < expected) ui::chipWarn(ui::fmt("INCOMPLETA  %d/%d", done, expected));
    else ui::chip(ui::fmt("%d corridas", done));
}

// Etiqueta pequeña dibujada en una posición dada; devuelve su ancho
static float drawPill(ImDrawList* dl, ImVec2 p, const std::string& txt, unsigned fg = 0xa9cdf8, unsigned bg = ui::INFO_BG) {
    const ImVec2 ts = ui::textSize(ui::F.tiny, txt); const float w = ts.x + ui::px(14), h = ui::px(18);
    dl->AddRectFilled(ImVec2(p.x, p.y - h * 0.5f), ImVec2(p.x + w, p.y + h * 0.5f), ui::hex(bg), h * 0.5f);
    ui::drawText(dl, ui::F.tiny, ImVec2(p.x + ui::px(7), p.y - ts.y * 0.5f), ui::hex(fg), txt);
    return w;
}
static const char* CONSOLIDATED = ICON_FA_CHECK "  CONSOLIDADO";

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
    { const std::string nm = ui::ellipsize(ui::F.monoS, f.name, std::max(60.f, w - ui::px(770) - (f.consolidated ? ui::px(120) : 0.f)));
      ui::drawText(dl, ui::F.monoS, ImVec2(x0 + ui::px(150), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(f.consolidated ? ui::TEXT2 : ui::TEXT3), nm);
      if (f.consolidated) drawPill(dl, ImVec2(x0 + ui::px(160) + ui::textSize(ui::F.monoS, nm).x, cy), CONSOLIDATED); }
    // avance
    const float xb = x0 + w - ui::px(600);
    ui::drawTextRight(dl, ui::F.mono, ImVec2(xb - ui::px(10), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%d/%d", f.n_done, f.expected));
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
    ui::drawText(dl, ui::F.monoS, ImVec2(x0 + ui::px(150), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT3), o.name);
    const float xb = x0 + w - ui::px(600); const int running = o.count("RUNNING");
    ui::drawTextRight(dl, ui::F.mono, ImVec2(xb - ui::px(10), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%d/%d", o.done, o.target));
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

static void studyCard(App& a, const Catalog& c, const StudyInfo& s, const StudyTotals& t, float width) {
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
    card.end();
    ImGui::PopID();
}

// Tarjeta compacta de algo que está corriendo ahora
static void activeCard(App& a, const std::string& machine, const std::string& study_id, const std::string& title, const std::string& sub, float frac, const std::string& line, int stalled, float w) {
    ImGui::PushID((machine + title).c_str());
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ui::px(98); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton("card", ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(); if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    if (ImGui::IsItemClicked()) a.openStudy(machine, study_id);
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(hov ? ui::BG3 : ui::BG2), ui::px(10)); dl->AddRect(p, ImVec2(p.x + w, p.y + h), ui::hex(hov ? ui::LINE2 : ui::LINE), ui::px(10));
    const float x = p.x + ui::px(14);
    ui::drawText(dl, ui::F.bodyM, ImVec2(x, p.y + ui::px(11)), ui::hex(ui::TEXT), ui::ellipsize(ui::F.bodyM, title, w - ui::px(110)));
    ui::drawTextRight(dl, ui::F.mono, ImVec2(p.x + w - ui::px(14), p.y + ui::px(12)), ui::hex(ui::TEXT), ui::fmt("%d %%", static_cast<int>(frac * 100 + 0.5f)));
    ui::drawText(dl, ui::F.small, ImVec2(x, p.y + ui::px(32)), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.small, sub + " · " + machine, w - ui::px(28)));
    ui::drawProgress(dl, ImVec2(x, p.y + ui::px(56)), frac, w - ui::px(28), ui::px(6));
    ui::drawText(dl, ui::F.small, ImVec2(x, p.y + ui::px(70)), ui::hex(ui::TEXT2), ui::ellipsize(ui::F.small, line, w - ui::px(stalled ? 150 : 28)));
    if (stalled) ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + w - ui::px(14), p.y + ui::px(70)), ui::hex(ui::WARN), ui::fmt(ICON_FA_TRIANGLE_EXCLAMATION "  %d detenidas", stalled));
    ImGui::PopID();
}

static void viewHome(App& a, ImVec2 pos, ImVec2 size) {
    const float side = ui::px(244);
    // ---- columna de filtros
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(ImVec2(side, size.y));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG1));
    ImGui::Begin("##homeside", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    ui::text(ui::F.h2, ui::TEXT, "Biblioteca"); ui::vspace(2);
    ImGui::SetNextItemWidth(-1); ImGui::InputTextWithHint("##q", ICON_FA_MAGNIFYING_GLASS "  Buscar campaña", a.search, sizeof a.search);
    ui::vspace(8); ui::caption("MOSTRAR");
    static const char* states[] = {"Todo", "En curso", "En este equipo"};
    ui::segmented("st", states, 3, &a.f_state, side - 2 * ImGui::GetStyle().WindowPadding.x);
    ui::vspace(10); ui::caption("FASE");
    std::vector<std::pair<std::string, int>> phases; int total = 0;
    for (auto& kv : a.lib.catalogs) for (auto& s : kv.second.studies) {
        total++; bool found = false;
        for (auto& ph : phases) if (ph.first == s.phase) { ph.second++; found = true; }
        if (!found) phases.push_back({s.phase, 1});
    }
    auto phaseRow = [&](const std::string& label, const std::string& value, int count) {
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(32); ImDrawList* dl = ImGui::GetWindowDrawList();
        ImGui::InvisibleButton(label.c_str(), ImVec2(w, h));
        const bool sel = a.f_phase == value, hov = ImGui::IsItemHovered();
        if (ImGui::IsItemClicked()) a.f_phase = value;
        if (sel) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO), ui::px(6)); else if (hov) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(6));
        ui::drawText(dl, sel ? ui::F.bodyM : ui::F.body, ImVec2(p.x + ui::px(10), p.y + (h - ui::F.body->FontSize) * 0.5f), ui::hex(sel ? ui::TEXT : ui::TEXT2), ui::ellipsize(ui::F.body, label, w - ui::px(50)));
        ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + w - ui::px(10), p.y + (h - ui::F.monoS->FontSize) * 0.5f), ui::hex(ui::TEXT3), std::to_string(count));
    };
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, ui::px(2)));
    phaseRow("Todas las fases", "", total);
    for (auto& ph : phases) phaseRow(ph.first, ph.first, ph.second);
    ImGui::PopStyleVar();
    ui::vspace(10); ui::caption("ESTE EQUIPO");
    ui::text(ui::F.small, ui::TEXT2, "Descargas: " + humanBytes(a.lib.localBytes()));
    ImGui::End(); ImGui::PopStyleColor();

    // ---- contenido
    ImGui::SetNextWindowPos(ImVec2(pos.x + side, pos.y)); ImGui::SetNextWindowSize(ImVec2(size.x - side, size.y));
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(28), ui::px(22)));
    ImGui::Begin("##homemain", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    const float W = std::min(ImGui::GetContentRegionAvail().x - ui::px(4), ui::px(1320));
    bool any_catalog = false; for (auto& kv : a.lib.catalogs) if (kv.second.ok) any_catalog = true;
    if (!any_catalog) {
        ui::emptyState(ICON_FA_SATELLITE_DISH, "Todavía no hay campañas",
                       a.lib.busy() ? "Leyendo las máquinas…" : "Pulsa Actualizar (arriba a la derecha) para leer las campañas de tus máquinas. Si es la primera vez, revisa la conexión en Máquinas.", 120);
        ui::vspace(18);
        const float bw = ui::px(170); ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (ImGui::GetContentRegionAvail().x - 2 * bw - ui::px(10)) * 0.5f);
        if (ui::button("upd0", "Actualizar ahora", ui::BtnPrimary, ICON_FA_ARROWS_ROTATE, bw, !a.lib.busy(), ui::px(34))) a.lib.refreshAll();
        ImGui::SameLine(0, ui::px(10));
        if (ui::button("cfg0", "Configurar máquinas", ui::BtnSecondary, ICON_FA_SERVER, bw, true, ui::px(34))) a.view = View::Settings;
        for (auto& kv : a.lib.catalogs) if (!kv.second.ok && kv.second.error.find("sin catálogo") == std::string::npos) { ui::vspace(10); ui::banner(kv.first + ": " + kv.second.error, 1); }
        ui::vspace(14);
        for (auto& m : a.lib.machines) {       // por qué no hay datos: el último intento con cada máquina
            std::shared_ptr<Job> last; for (auto& j : a.lib.jobs) if (j->machine == m.name && j->finished() && j->kind == "refresh") last = j;
            if (last && last->state.load() == Job::Failed) { ui::banner(m.name + ": " + friendlyError(last->error()), 2); ui::vspace(2); }
        }
    } else {
        // lo que corre ahora
        struct Act { std::string machine, study, title, sub, line; float frac; int stalled; };
        std::vector<Act> acts;
        for (auto& kv : a.lib.catalogs) {
            const Catalog& c = kv.second;
            for (auto& f : c.folders) if (f.n_running > 0) {
                const StudyInfo* s = c.study(f.study);
                acts.push_back({c.machine, f.study, f.name, s ? s->title : f.study, ui::fmt("%d/%d corridas · %d corriendo", f.n_done, f.expected, f.n_running) + (f.eta_s > 0 ? " · fin en " + humanDuration(f.eta_s) : ""),
                                static_cast<float>(f.progress), f.n_stalled});
            }
            for (auto& o : c.optuna) if (o.count("RUNNING") > 0) {
                const StudyInfo* s = c.study(o.study);
                acts.push_back({c.machine, o.study, o.name, s ? s->title : o.study, ui::fmt("%d/%d pruebas · %d corriendo", o.done, o.target, o.count("RUNNING")) + (o.eta_s > 0 ? " · fin en " + humanDuration(o.eta_s) : ""),
                                o.target > 0 ? static_cast<float>(o.done) / o.target : 0.f, 0});
            }
        }
        if (!acts.empty() && a.f_state != 2 && !a.search[0] && a.f_phase.empty()) {
            ui::sectionTitle("Corriendo ahora", ui::fmt("%zu en curso", acts.size())); ui::vspace(2);
            const int cols = std::max(1, std::min(4, static_cast<int>(W / ui::px(300)))); const float gap = ui::px(12), cw = (W - gap * (cols - 1)) / cols;
            for (size_t i = 0; i < acts.size(); i++) {
                if (i % cols) ImGui::SameLine(0, gap);
                activeCard(a, acts[i].machine, acts[i].study, acts[i].title, acts[i].sub, acts[i].frac, acts[i].line, acts[i].stalled, cw);
            }
            ui::vspace(14);
        }
        // estudios por fase
        std::vector<std::string> phase_order;
        for (auto& kv : a.lib.catalogs) for (auto& s : kv.second.studies) if (std::find(phase_order.begin(), phase_order.end(), s.phase) == phase_order.end()) phase_order.push_back(s.phase);
        int shown = 0;
        for (auto& ph : phase_order) {
            bool header = false;
            for (auto& kv : a.lib.catalogs) {
                const Catalog& c = kv.second;
                for (auto& s : c.studies) {
                    if (s.phase != ph) continue;
                    const StudyTotals t = studyTotals(c, s);
                    if (!studyMatches(a, c, s, t)) continue;
                    if (!header) { ui::vspace(shown ? 10 : 0); ui::caption(ph); ui::vspace(2); header = true; }
                    studyCard(a, c, s, t, W); shown++;
                }
            }
        }
        if (!shown) ui::emptyState(ICON_FA_FILTER, "Nada coincide con el filtro", "Prueba con otra fase, otro estado u otra búsqueda.", 80);
        for (auto& kv : a.lib.catalogs) if (!kv.second.ok && kv.second.error.find("sin catálogo") == std::string::npos) ui::banner(kv.first + ": " + kv.second.error, 1);
    }
    ui::vspace(20);
    ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor();
}
