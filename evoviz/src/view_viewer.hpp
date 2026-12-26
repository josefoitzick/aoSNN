// evoviz: pantalla Visor. Escena MuJoCo con los robots de una generación simulados con su red real, selección a la
// izquierda, inspector a la derecha (curvas, operadores, robot, red, diagnóstico, exportar) y línea de tiempo abajo.
#pragma once
#include "view_status.hpp"

struct Layout {
    int W = 0, H = 0, ww = 0, wh = 0; float fsx = 1, fsy = 1;
    float top = 0, strip = 0, status = 0, left = 0, right = 0, timeline = 0;      // strip: la franja «Volver a la ficha», si se llegó desde una
    ImVec2 smin, smax;                         // escena en coordenadas de ImGui
    int vx = 0, vy = 0, vw = 16, vh = 16;      // escena en píxeles del framebuffer (y desde abajo)
    static float bar() { return ui::px(52); }  // barra de pestañas, común a todas las pantallas
    void set(int W_, int H_, int ww_, int wh_, const App& a) {
        W = W_; H = H_; ww = ww_; wh = wh_; fsx = ww > 0 ? static_cast<float>(W) / ww : 1.f; fsy = wh > 0 ? static_cast<float>(H) / wh : 1.f;
        strip = a.stripped() ? ui::px(36) : 0.f; top = bar() + strip; status = a.advanced && a.view != View::Tesis ? ui::px(28) : 0.f; left = ui::px(292); right = std::max(ui::px(470), std::min(ui::px(500), ww * 0.3665f)); timeline = ui::px(a.gens.size() > 1 ? 136 : 56);       // con una sola generación guardada no hay nada que elegir abajo
        if (a.view == View::Story) { top += ui::px(48); left = status = 0; right = std::max(ui::px(410), std::min(ui::px(480), ww * 0.275f)); timeline = ui::px(58); }     // Explicar: fila de robots y preguntas, sin panel izquierdo
        if (a.view == View::Cell) { status = 0; left = std::max(ui::px(206), std::min(ui::px(248), ww * 0.155f)); right = std::max(ui::px(430), std::min(ui::px(540), ww * 0.315f)); timeline = ui::px(58); }      // Estudio
        left = std::floor(left); right = std::floor(right);      // en píxeles enteros: ImGui redondea hacia abajo y dejaba una raya sin pintar junto a cada panel
        smin = ImVec2(left, top); smax = ImVec2(std::max(left + 32.f, ww - right), std::max(top + 32.f, wh - status - timeline));
        vx = static_cast<int>(smin.x * fsx); vy = static_cast<int>((wh - smax.y) * fsy);
        vw = std::max(16, static_cast<int>((smax.x - smin.x) * fsx)); vh = std::max(16, static_cast<int>((smax.y - smin.y) * fsy));
    }
};

static void storyStop(App& a, const std::string& msg, int level);      // detener la grabación (view_story.hpp)
// Mapas de color de ImPlot: el secuencial parte en el color del fondo (oscuro o claro) y se aleja de él; el de categorías sirve en los dos temas
inline int g_cmap_seq = -1, g_cmap_seqs[2] = {-1, -1}, g_cmap_cat = -1;
static void ensureColormaps() {
    if (g_cmap_cat < 0) {
        static const ImVec4 dark[] = {ui::hex4(0x181c23), ui::hex4(0x0d366b), ui::hex4(0x1c5cab), ui::hex4(0x3987e5), ui::hex4(0x86b6ef), ui::hex4(0xcde2fb)};
        static const ImVec4 light[] = {ui::hex4(0xf1f5fa), ui::hex4(0xcde2fb), ui::hex4(0x86b6ef), ui::hex4(0x3987e5), ui::hex4(0x1c5cab), ui::hex4(0x0d366b)};
        g_cmap_seqs[0] = ImPlot::AddColormap("evz_seq", dark, 6, false); g_cmap_seqs[1] = ImPlot::AddColormap("evz_seq_claro", light, 6, false);
        static const ImVec4 cat[] = {ui::hex4(0x3987e5), ui::hex4(0xd95926), ui::hex4(0x199e70), ui::hex4(0xc98500), ui::hex4(0xd55181), ui::hex4(0x008300), ui::hex4(0x9085e9), ui::hex4(0xe66767)};
        g_cmap_cat = ImPlot::AddColormap("evz_cat", cat, 8, true);
    }
    g_cmap_seq = g_cmap_seqs[ui::LIGHT ? 1 : 0]; ImPlot::GetStyle().Colormap = g_cmap_cat;
}

static int robotsInSelection(const App& a) { const int n = static_cast<int>(a.selected().size()); return a.race ? n * a.race_n : a.who == Who::Population ? n * a.top : n; }

// ---------------------------------------------------------------- panel izquierdo: qué se muestra

static bool toggleRow(const char* id, const std::string& label, bool on, ImU32 col, int shape, const std::string& right = "", const std::string& tipx = "") {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float w = ImGui::GetContentRegionAvail().x, h = ui::px(26);
    ImGui::InvisibleButton(id, ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(), clicked = ImGui::IsItemClicked(); if (!tipx.empty()) ui::tooltip(tipx.c_str());
    if (hov) { dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(5)); ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); }
    const ImVec2 c(p.x + ui::px(11), p.y + h * 0.5f);
    if (on) ui::drawMarker(dl, c, ui::px(5), col, shape); else dl->AddCircle(c, ui::px(5), ui::hex(ui::TEXT4), 16, 1.5f);
    ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(26), p.y + (h - ui::F.small->FontSize) * 0.5f), ui::hex(on ? ui::TEXT : ui::TEXT3), ui::ellipsize(ui::F.small, label, w - ui::px(right.empty() ? 34 : 60)));
    if (!right.empty()) ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + w - ui::px(6), p.y + (h - ui::F.monoS->FontSize) * 0.5f), ui::hex(ui::TEXT3), right);
    return clicked;
}

static void viewerLeft(App& a, ImVec2 pos, ImVec2 size) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::Begin("##vleft", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    const float w = ImGui::GetContentRegionAvail().x;
    ImGui::PushFont(ui::F.small);
    if (a.viewer_title.empty()) ui::caption("Corridas"); else ui::textWrapped(ui::F.bodyM, ui::TEXT, a.viewer_title);
    if (a.camps->size() > 1) {
        ImGui::SetNextItemWidth(-1);
        if (ImGui::BeginCombo("##camp", a.C().name.c_str())) {
            for (size_t i = 0; i < a.camps->size(); i++) if (ImGui::Selectable((*a.camps)[i].name.c_str(), i == static_cast<size_t>(a.camp))) { a.clearRobots(); a.camp = static_cast<int>(i); a.env = 0; a.nameArms(); a.resetSelection(); }
            ImGui::EndCombo();
        }
    } else ui::text(ui::F.monoS, ui::TEXT3, ui::ellipsize(ui::F.monoS, a.C().name, w));
    const Campaign& C = a.C();
    if (C.envs.size() > 1) {
        ImGui::SetNextItemWidth(-1);
        if (ImGui::BeginCombo("##env", taskName(a.envName()).c_str())) {
            for (size_t i = 0; i < C.envs.size(); i++) if (ImGui::Selectable((taskName(C.envs[i]) + "##e" + std::to_string(i)).c_str(), i == static_cast<size_t>(a.env))) { a.clearRobots(); a.env = static_cast<int>(i); a.nameArms(); a.resetSelection(); }
            ImGui::EndCombo();
        }
    }
    const auto all_seeds = C.seedsOf(a.envName());
    std::map<std::string, int> cnt; size_t nr = 0; for (auto& r : C.runs) if (r.env == a.envName()) { cnt[r.cond]++; nr++; }          // sólo lo de esta tarea
    std::vector<size_t> arms; for (size_t i = 0; i < C.conds.size(); i++) if (cnt.count(C.conds[i])) arms.push_back(i);
    ui::text(ui::F.small, ui::TEXT3, ui::fmt("%zu corridas · %zu %s · %zu semillas", nr, arms.size(), arms.size() == 1 ? "brazo" : "brazos", all_seeds.size()));

    ui::vspace(4);
    {   // brazos: lo que todos los nombres tienen en común va una sola vez, arriba
        if (a.arms_common.size() > 2) ui::textWrapped(ui::F.small, ui::TEXT2, a.arms_common.substr(0, a.arms_common.size() - 2));
        const ImVec2 p = ImGui::GetCursorScreenPos(); ui::caption("Brazos");
        if (arms.size() > 2) {
            ImGui::SetCursorScreenPos(ImVec2(p.x + w - ui::px(182), p.y - ui::px(3)));
            if (ui::button("all", "todos", ui::BtnGhost, nullptr, ui::px(50), true, ui::px(22))) { a.cond_on.assign(C.conds.size(), 1); a.refreshGens(); a.dirty = true; }
            ImGui::SameLine(0, 0); if (ui::button("refs", "fijas", ui::BtnGhost, nullptr, ui::px(46), true, ui::px(22))) { for (size_t i = 0; i < C.conds.size(); i++) a.cond_on[i] = armStyle(C.conds[i]).reference; a.refreshGens(); a.dirty = true; }
            ui::tooltip("Sólo los brazos de mezcla fija");
            ImGui::SameLine(0, 0); if (ui::button("none", "ninguno", ui::BtnGhost, nullptr, ui::px(60), true, ui::px(22))) { a.cond_on.assign(C.conds.size(), 0); a.refreshGens(); a.dirty = true; }
        }
        ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 0));
        const float lh = std::min(ui::px(26) * arms.size(), ui::px(214));
        ImGui::BeginChild("arms", ImVec2(w, lh), false);
        for (size_t i : arms) {
            const ArmStyle st = armStyle(C.conds[i]); const int n = cnt[C.conds[i]];
            if (toggleRow(("c" + std::to_string(i)).c_str(), a.armHere(C.conds[i]), a.cond_on[i], ui::rgbf(st.rgb), st.variant & 3, std::to_string(n), st.label + ui::fmt("\n%d %s", n, n == 1 ? "corrida" : "corridas"))) { a.cond_on[i] = !a.cond_on[i]; a.refreshGens(); a.dirty = true; }
        }
        ImGui::EndChild(); ImGui::PopStyleVar();
    }
    ui::vspace(4);
    {   // semillas
        ui::caption("Semillas");
        if (ui::checkbox(ui::fmt("todas (%zu)", all_seeds.size()).c_str(), &a.all_seeds)) { a.refreshGens(); a.dirty = true; }
        if (!a.all_seeds) {
            const int perrow = 6; const bool scr = (all_seeds.size() + perrow - 1) / perrow > 4; const float cw = (w - (scr ? ImGui::GetStyle().ScrollbarSize + ui::px(2) : 0.f) - ui::px(4) * (perrow - 1)) / perrow, ch = ui::px(24);
            ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(4), ui::px(4)));
            ImGui::BeginChild("seeds", ImVec2(w, std::min(ui::px(28) * ((all_seeds.size() + perrow - 1) / perrow), ui::px(116))), false);
            ImDrawList* dl = ImGui::GetWindowDrawList(); int k = 0;
            for (int s : all_seeds) {
                const bool on = a.seeds.count(s) > 0; const ImVec2 p = ImGui::GetCursorScreenPos();
                ImGui::PushID(s); ImGui::InvisibleButton("s", ImVec2(cw, ch)); ImGui::PopID();
                if (ImGui::IsItemClicked()) { if (on) a.seeds.erase(s); else a.seeds.insert(s); a.refreshGens(); a.dirty = true; }
                dl->AddRectFilled(p, ImVec2(p.x + cw, p.y + ch), ui::hex(on ? ui::ACCENT_LO : ImGui::IsItemHovered() ? ui::BG4 : ui::BG3), ui::px(5));
                if (on) dl->AddRect(p, ImVec2(p.x + cw, p.y + ch), ui::hex(ui::ACCENT, 0.7f), ui::px(5));
                ui::drawTextCentered(dl, ui::F.monoS, ImVec2(p.x + cw * 0.5f, p.y + ch * 0.5f), ui::hex(on ? ui::TEXT : ui::TEXT2), std::to_string(s));
                if (++k % perrow) ImGui::SameLine();
            }
            ImGui::EndChild(); ImGui::PopStyleVar();
        }
    }
    ui::vspace(4);
    if (!hasBody(a.envName())) {              // sin robot que mostrar: lo que sigue es para elegir y simular episodios
        ui::vspace(6); ui::textWrapped(ui::F.small, ui::TEXT3, "Esta tarea no guarda el movimiento en 3D: elige brazos y semillas para comparar sus curvas y operadores.");
        ImGui::PopFont(); ImGui::End(); return;
    }
    ImGui::PushStyleColor(ImGuiCol_Header, ui::hex(ui::BG3)); ImGui::PushStyleColor(ImGuiCol_HeaderHovered, ui::hex(ui::BG4)); ImGui::PushStyleColor(ImGuiCol_HeaderActive, ui::hex(ui::BG4));
    const bool more = ImGui::CollapsingHeader("Más opciones");
    ImGui::PopStyleColor(3);
    if (more) {
        const bool saved = a.gens.size() > 1;      // hay generaciones guardadas; las corridas de la tesis en este equipo guardan sólo la red final
        if (saved) {
            ui::caption("Robot de cada corrida");
            static const char* whos[] = {"El mejor", "Histórico", "Varios"}; int who = static_cast<int>(a.who);
            if (ui::segmented("who", whos, 3, &who, w)) { a.who = static_cast<Who>(who); a.dirty = true; }
            if (a.who == Who::Population) { ImGui::SetNextItemWidth(w); if (ImGui::SliderInt("##k", &a.top, 1, 5, "los %d mejores de la población")) {} if (ImGui::IsItemDeactivatedAfterEdit()) a.dirty = true; }
            ui::vspace(2);
        }
        ui::caption("Episodio que se muestra");
        static const char* eps[] = {"Mediano", "El mejor"}; int pb = a.pick_best ? 1 : 0;
        if (ui::segmented("ep", eps, 2, &pb, w)) { a.pick_best = pb == 1; a.dirty = true; }
        ImGui::SetNextItemWidth(w); ImGui::SliderInt("##cand", &a.candidates, 1, 25, "entre %d episodios nuevos"); if (ImGui::IsItemDeactivatedAfterEdit()) a.dirty = true;
        ui::vspace(2);
        if (saved && ui::checkbox("carrera de generaciones", &a.race)) a.dirty = true;
        if (saved && a.race) { ImGui::SetNextItemWidth(w); ImGui::SliderInt("##race", &a.race_n, 2, 8, "%d generaciones por corrida"); if (ImGui::IsItemDeactivatedAfterEdit()) a.dirty = true; }
        ui::checkbox("vista desde arriba (T)", &a.top_view);
        ui::checkbox("seguir de cerca al elegido (F)", &a.follow);
    }
    // pie: cuántos robots y simular
    ui::vspace(6);
    const int n = robotsInSelection(a);
    if (a.job) {
        const float fr = a.job->total > 0 ? static_cast<float>(a.job->progress) / a.job->total : 0.f;
        ui::text(ui::F.small, ui::TEXT2, ui::fmt("Simulando %d de %d robots…", a.job->progress.load(), a.job->total.load())); ui::progressBar(fr, w, ui::px(5));
    } else if (a.dirty) {
        if (ui::button("sim", ui::fmt("Simular %d robots", n), ui::BtnPrimary, ICON_FA_PLAY, w, n > 0, ui::px(32))) a.requestLoad();
        if (n > 48) ui::text(ui::F.small, ui::TEXT3, "Son muchos: no se simulan solos.");
    } else ui::text(ui::F.small, ui::TEXT3, a.status);
    if (!a.scene_err.empty()) ui::banner(a.scene_err, 2);
    ImGui::PopFont();
    ImGui::End();
}

// ---------------------------------------------------------------- inspector: pestañas

static void timeCursor(App& a) { double tx = std::min(a.t, a.totalDuration()); ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT, 0.75f), 1.f); ImPlot::PlotInfLines("##t", &tx, 1); }
static void genCursor(App& a) { if (a.gens.empty()) return; double gx = a.gens[a.gen_idx]; ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT, 0.6f), 1.f); ImPlot::PlotInfLines("##g", &gx, 1); }

// Elegir el robot que se inspecciona (compartido por Robot, Red y Diagnóstico)
static const Trajectory* robotPicker(App& a) {
    if (a.hasCamps() && !hasBody(a.envName())) { ui::vspace(30); ui::emptyState(ICON_FA_ROBOT, "Sin robot en 3D", "De esta tarea se ven las curvas y los operadores.", 20); return nullptr; }
    if (a.order.empty()) { ui::vspace(30); ui::emptyState(ICON_FA_ROBOT, "Sin robots", a.job ? "Simulando los episodios…" : "Elige brazos y semillas a la izquierda.", 20); return nullptr; }
    a.robot = std::max(0, std::min(a.robot, static_cast<int>(a.order.size()) - 1));
    const Trajectory* tr = a.order[a.robot]; const float w = ImGui::GetContentRegionAvail().x;
    if (ui::iconButton("prev", ICON_FA_BACKWARD_STEP, "Robot anterior ( [ )")) a.robot = (a.robot + static_cast<int>(a.order.size()) - 1) % static_cast<int>(a.order.size());
    ImGui::SameLine(0, ui::px(4)); ImGui::SetNextItemWidth(w - ui::px(72)); ImGui::PushFont(ui::F.bodyM);
    if (ImGui::BeginCombo("##robot", tr->label.c_str())) {
        ImGui::PushFont(ui::F.small);
        for (size_t i = 0; i < a.order.size(); i++) {
            const Trajectory* o = a.order[i]; ui::colorDot(ui::rgbf(o->has_tint ? o->tint : o->rgb), 4.f); ImGui::SameLine(0, ui::px(6));
            if (ImGui::Selectable((o->label + "##r" + std::to_string(i)).c_str(), i == static_cast<size_t>(a.robot))) a.robot = static_cast<int>(i);
        }
        ImGui::PopFont(); ImGui::EndCombo();
    }
    ImGui::PopFont();
    ImGui::SameLine(0, ui::px(4)); if (ui::iconButton("next", ICON_FA_FORWARD_STEP, "Robot siguiente ( ] )")) a.robot = (a.robot + 1) % static_cast<int>(a.order.size());
    tr = a.order[a.robot];
    a.ensureTelemetry();
    const Units u = unitsFor(a.envName());
    ui::text(ui::F.small, ui::TEXT2, ui::fmt("generación %d  ·  episodio %s  ·  %d pasos  ·  %.1f s", tr->gen, unitsText(tr->fitness, u).c_str(), tr->steps, tr->duration()));
    if (!a.tel_err.empty()) ui::banner("telemetría: " + a.tel_err, 2);
    return tr;
}

static void tabCurves(App& a) {
    const Campaign& C = a.C(); const Units u = unitsFor(a.envName()); const float w = ImGui::GetContentRegionAvail().x;
    static int want = 0; static const char* modes[] = {"Reservada", "Entrenamiento", "Población"};
    const auto sel = a.selected(); bool held = false; for (const Run* r : sel) held = held || !r->tests.empty();
    int mode = want == 0 && !held && !sel.empty() ? 1 : want;          // muchas corridas de octubre y noviembre no midieron la curva reservada
    if (ui::segmented("cmode", modes, 3, &mode, w)) want = mode;
    if (want == 0 && mode == 1) ui::textWrapped(ui::F.small, ui::TEXT3, "Estas corridas no midieron la curva reservada. Se ve la de entrenamiento: el mejor puntaje de cada generación en los episodios con que se eligió, que sale optimista.");
    else ui::text(ui::F.small, ui::TEXT3, mode == 0 ? "El mejor de cada generación, medido en 20 episodios que no vio." : mode == 1 ? "El mejor puntaje de cada generación en los 4 episodios con que se eligió: sale optimista." : "El puntaje de toda la población del robot elegido, por percentiles.");
    if (mode < 2) {
        if (ui::beginPlot("##fit", ImVec2(-1, ui::px(250)), ImPlotFlags_NoLegend)) {
            ImPlot::SetupAxes("generación", u.unit.empty() ? "puntaje" : u.unit.c_str(), ImPlotAxisFlags_AutoFit, ImPlotAxisFlags_AutoFit);
            for (size_t ci = 0; ci < C.conds.size(); ci++) {
                if (!a.cond_on[ci]) continue;
                const std::string& cond = C.conds[ci]; const ArmStyle st = armStyle(cond);
                std::map<int, std::vector<double>> by_gen;
                for (const Run* r : sel) {
                    if (r->cond != cond) continue;
                    if (mode == 0) for (auto& t : r->tests) by_gen[t.gen].push_back(t.probe_gen_best / u.div);
                    else for (auto& g : r->gens) if (g.gen % 10 == 0 || g.gen == r->lastGen()) by_gen[g.gen].push_back(g.best_fit / u.div);
                }
                if (by_gen.empty()) continue;
                std::vector<double> xs, mean, lo, hi;
                for (auto& [g, v] : by_gen) { xs.push_back(g); mean.push_back(stats::mean(v)); lo.push_back(*std::min_element(v.begin(), v.end())); hi.push_back(*std::max_element(v.begin(), v.end())); }
                ImPlot::SetNextFillStyle(ui::rgb4(st.rgb), 0.13f);
                ImPlot::PlotShaded(("##sh" + cond).c_str(), xs.data(), lo.data(), hi.data(), static_cast<int>(xs.size()));
                ImPlot::SetNextLineStyle(ui::rgb4(st.rgb), 2.f * ui::S);
                if (mode == 0) ImPlot::SetNextMarkerStyle(markerOf(st.variant), 3.5f * ui::S, ui::rgb4(st.rgb), 1.5f, ui::hex4(ui::BG1));
                ImPlot::PlotLine(st.label.c_str(), xs.data(), mean.data(), static_cast<int>(xs.size()));
            }
            genCursor(a);
            ui::endPlot();
        }
    } else {
        const Trajectory* tr = a.current(); const Run* r = tr ? tr->run : nullptr;
        if (!r || r->pop.empty()) { ui::vspace(8); ui::banner(r ? "Esta corrida no trae percentiles de la población (pop.csv): vienen en las campañas descargadas como paquete." : "Elige un robot para ver la población de su corrida.", 0); }
        else if (ui::beginPlot("##pop", ImVec2(-1, ui::px(250)))) {
            ImPlot::SetupAxes("generación", u.unit.empty() ? "puntaje" : u.unit.c_str(), ImPlotAxisFlags_AutoFit, ImPlotAxisFlags_AutoFit);
            ImPlot::SetupLegend(ImPlotLocation_NorthWest, ImPlotLegendFlags_NoButtons);
            std::vector<double> x, p10, p25, p50, p75, p90, mx;
            for (auto& q : r->pop) { x.push_back(q.gen); p10.push_back(q.p10 / u.div); p25.push_back(q.p25 / u.div); p50.push_back(q.p50 / u.div); p75.push_back(q.p75 / u.div); p90.push_back(q.p90 / u.div); mx.push_back(q.fmax / u.div); }
            const ImVec4 col = ui::rgb4(tr->rgb); const int n = static_cast<int>(x.size());
            ImPlot::SetNextFillStyle(col, 0.14f); ImPlot::PlotShaded("p10–p90", x.data(), p10.data(), p90.data(), n);
            ImPlot::SetNextFillStyle(col, 0.26f); ImPlot::PlotShaded("p25–p75", x.data(), p25.data(), p75.data(), n);
            ImPlot::SetNextLineStyle(col, 2.f * ui::S); ImPlot::PlotLine("mediana", x.data(), p50.data(), n);
            ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT2), 1.2f); ImPlot::PlotLine("mejor (4 episodios)", x.data(), mx.data(), n);
            std::vector<double> tx, ty; for (auto& t : r->tests) { tx.push_back(t.gen); ty.push_back(t.probe_gen_best / u.div); }
            if (!tx.empty()) { ImPlot::SetNextMarkerStyle(ImPlotMarker_Diamond, 4.5f * ui::S, ui::hex4(ui::TEXT), 1.5f, ui::hex4(ui::BG1)); ImPlot::PlotScatter("mejor, reservada", tx.data(), ty.data(), static_cast<int>(tx.size())); }
            genCursor(a);
            ui::endPlot();
        }
    }
    // resumen por brazo en la generación actual
    if (!a.gens.empty()) {
        const int g = a.gens[a.gen_idx];
        ImGui::PushFont(ui::F.small);
        if (ImGui::BeginTable("sum", 4, ImGuiTableFlags_SizingStretchProp | ImGuiTableFlags_BordersInnerH)) {
            ImGui::TableSetupColumn("Brazo", ImGuiTableColumnFlags_WidthStretch, 3.1f); ImGui::TableSetupColumn("n", ImGuiTableColumnFlags_WidthStretch, 0.45f);
            ImGui::TableSetupColumn(("Reservada g" + std::to_string(g)).c_str(), ImGuiTableColumnFlags_WidthStretch, 1.75f); ImGui::TableSetupColumn("Examen final", ImGuiTableColumnFlags_WidthStretch, 1.4f); ImGui::TableHeadersRow();
            for (size_t ci = 0; ci < C.conds.size(); ci++) {
                if (!a.cond_on[ci]) continue;
                std::vector<double> hv, ev; for (const Run* r : sel) if (r->cond == C.conds[ci]) { if (auto* t = r->testRow(g)) hv.push_back(t->probe_gen_best); if (r->has_exam) ev.push_back(r->exam); }
                const ArmStyle st = armStyle(C.conds[ci]);
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ui::colorDot(ui::rgbf(st.rgb), 4.f, st.variant & 3); ImGui::SameLine(0, ui::px(6)); ImGui::TextUnformatted(ui::ellipsize(ui::F.small, a.armHere(C.conds[ci]), ImGui::GetContentRegionAvail().x).c_str()); ui::tooltip(st.label.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%zu", std::max(hv.size(), ev.size()));
                ImGui::TableNextColumn(); ui::text(ui::F.small, ui::TEXT, hv.empty() ? "–" : unitsText(stats::mean(hv), u));
                ImGui::TableNextColumn(); ui::text(ui::F.small, ui::TEXT, ev.empty() ? "–" : unitsText(stats::mean(ev), u));
            }
            ImGui::EndTable();
        }
        ImGui::PopFont();
    }
    ui::vspace(4); ui::caption("Tamaño de la mejor red (neuronas, media entre semillas)");
    ImPlot::PushStyleVar(ImPlotStyleVar_FitPadding, ImVec2(0, 0.12f));
    if (ui::beginPlot("##size", ImVec2(-1, ui::px(150)), ImPlotFlags_NoLegend)) {
        ImPlot::SetupAxes("generación", nullptr, ImPlotAxisFlags_AutoFit, ImPlotAxisFlags_AutoFit);
        for (size_t ci = 0; ci < C.conds.size(); ci++) {
            if (!a.cond_on[ci]) continue;
            std::map<int, std::vector<double>> by; for (const Run* r : sel) if (r->cond == C.conds[ci]) for (auto& g : r->gens) if (g.gen % 10 == 0) by[g.gen].push_back(g.best_neurons);
            std::vector<double> xs, ys; for (auto& [g, v] : by) { xs.push_back(g); ys.push_back(stats::mean(v)); }
            const ArmStyle st = armStyle(C.conds[ci]);
            ImPlot::SetNextLineStyle(ui::rgb4(st.rgb), 2.f * ui::S); ImPlot::PlotLine(st.label.c_str(), xs.data(), ys.data(), static_cast<int>(xs.size()));
        }
        genCursor(a);
        ui::endPlot();
    }
    ImPlot::PopStyleVar();
}

static void tabOperators(App& a) {
    std::vector<const Run*> runs; for (const Run* r : a.selected()) if (!r->op_probs.empty()) runs.push_back(r);
    if (runs.empty()) { ui::vspace(20); ui::emptyState(ICON_FA_SLIDERS, "Sin registro de operadores", "Las corridas elegidas no tienen ops.csv.", 20); return; }
    // sigue al robot elegido: al cambiar de robot, se muestra su corrida
    { static const Trajectory* seen = nullptr; const Trajectory* tr = a.current();
      if (tr && tr != seen) { seen = tr; for (size_t i = 0; i < runs.size(); i++) if (runs[i] == tr->run) a.ops_run = static_cast<int>(i); } }
    a.ops_run = std::max(0, std::min(a.ops_run, static_cast<int>(runs.size()) - 1));
    const Run* r = runs[a.ops_run]; const ArmStyle st = armStyle(r->cond); const float w = ImGui::GetContentRegionAvail().x;
    ImGui::SetNextItemWidth(w); ImGui::PushFont(ui::F.small);
    if (ImGui::BeginCombo("##oprun", (st.label + "  ·  semilla " + std::to_string(r->seed)).c_str())) {
        for (size_t i = 0; i < runs.size(); i++) { const ArmStyle s2 = armStyle(runs[i]->cond); ui::colorDot(ui::rgbf(s2.rgb), 4.f, s2.variant & 3); ImGui::SameLine(0, ui::px(6)); if (ImGui::Selectable((s2.label + "  ·  semilla " + std::to_string(runs[i]->seed) + "##" + std::to_string(i)).c_str(), i == static_cast<size_t>(a.ops_run))) a.ops_run = static_cast<int>(i); }
        ImGui::EndCombo();
    }
    ImGui::PopFont();
    const std::vector<size_t> at = opOrder(r->op_names);                  // fila -> operador del archivo: el orden es el de la tesis
    const size_t nop = at.size(), ng = r->gens.size(); if (!nop || !ng) return;
    // mapa: probabilidad de cada operador en el tiempo (un solo tono, de oscuro a claro)
    const int bins = static_cast<int>(std::min<size_t>(60, ng)); std::vector<double> heat(nop * bins, 0.0); std::vector<int> cnt(bins, 0); double vmax = 0.2;
    for (size_t gi = 0; gi < ng; gi++) { const int b = static_cast<int>(gi * bins / ng); cnt[b]++; for (size_t op = 0; op < nop; op++) heat[op * bins + b] += r->op_probs[gi][at[op]]; }
    for (size_t op = 0; op < nop; op++) for (int b = 0; b < bins; b++) { double& v = heat[op * bins + b]; if (cnt[b]) v /= cnt[b]; vmax = std::max(vmax, v); }
    ui::caption("Probabilidad de cada operador por generación");
    std::vector<double> tick; std::vector<std::string> words; std::vector<const char*> lab; for (size_t i = 0; i < nop; i++) words.push_back(opWords(r->op_names[at[i]])); for (size_t i = 0; i < nop; i++) { tick.push_back(nop - i - 0.5); lab.push_back(words[i].c_str()); }
    ImPlot::PushColormap(g_cmap_seq);
    if (ui::beginPlot("##heat", ImVec2(w - ui::px(56), ui::px(22) * nop + ui::px(46)), ImPlotFlags_NoLegend)) {
        ImPlot::SetupAxes("generación", nullptr, ImPlotAxisFlags_NoGridLines, ImPlotAxisFlags_NoGridLines);
        ImPlot::SetupAxisTicks(ImAxis_Y1, tick.data(), static_cast<int>(nop), lab.data());
        ImPlot::SetupAxisLimits(ImAxis_X1, 0, r->lastGen(), ImPlotCond_Always); ImPlot::SetupAxisLimits(ImAxis_Y1, 0, static_cast<double>(nop), ImPlotCond_Always);
        ImPlot::PlotHeatmap("##h", heat.data(), static_cast<int>(nop), bins, 0.0, vmax, nullptr, ImPlotPoint(0, 0), ImPlotPoint(r->lastGen(), static_cast<double>(nop)));
        genCursor(a);
        ui::endPlot();
    }
    ImGui::SameLine(0, ui::px(4)); ImGui::PushFont(ui::F.monoS); ImPlot::ColormapScale("##sc", 0.0, vmax, ImVec2(ui::px(52), ui::px(22) * nop + ui::px(46)), "%.2f"); ImGui::PopFont();
    ImPlot::PopColormap();
    // ventana alrededor de la generación actual: uso y éxito de cada operador
    const int g = a.gens.empty() ? r->lastGen() : a.gens[a.gen_idx], g0 = std::max(0, g - 25), g1 = g + 25;
    std::vector<double> prob(nop, 0.0), app(nop, 0.0), imp(nop, 0.0); int k = 0;
    for (size_t gi = 0; gi < ng; gi++) if (r->gens[gi].gen >= g0 && r->gens[gi].gen <= g1) { k++; for (size_t op = 0; op < nop; op++) { prob[op] += r->op_probs[gi][at[op]]; app[op] += r->op_applied[gi][at[op]]; imp[op] += r->op_improved[gi][at[op]]; } }
    double pmax = 0.05, smax = 0.05, ent = 0, tot = 0;
    for (size_t op = 0; op < nop; op++) { if (k) prob[op] /= k; pmax = std::max(pmax, prob[op]); if (app[op] > 0) smax = std::max(smax, imp[op] / app[op]); tot += prob[op]; }
    for (size_t op = 0; op < nop; op++) if (prob[op] > 0 && tot > 0) ent -= prob[op] / tot * std::log(prob[op] / tot);
    ui::vspace(2); ui::caption(ui::fmt("Generaciones %d a %d: uso y éxito", g0, std::min(g1, r->lastGen())));
    ImDrawList* dl = ImGui::GetWindowDrawList(); float nw = 0; for (auto& q : words) nw = std::max(nw, ui::textSize(ui::F.small, q).x);
    nw += ui::px(10); const float rowh = ui::px(21), bw = std::max(ui::px(24), (w - nw - ui::px(150)) / 2);
    { const ImVec2 p = ImGui::GetCursorScreenPos(); ui::drawText(dl, ui::F.tiny, ImVec2(p.x + nw, p.y), ui::hex(ui::TEXT3), "Probabilidad"); ui::drawText(dl, ui::F.tiny, ImVec2(p.x + nw + bw + ui::px(62), p.y), ui::hex(ui::TEXT3), "Hijos que mejoran al padre"); ImGui::Dummy(ImVec2(w, ui::px(16))); }
    for (size_t op = 0; op < nop; op++) {
        const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::Dummy(ImVec2(w, rowh)); const float cy = p.y + rowh * 0.5f;
        ui::drawText(dl, ui::F.small, ImVec2(p.x, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT2), words[op]);
        dl->AddRectFilled(ImVec2(p.x + nw, cy - ui::px(4)), ImVec2(p.x + nw + std::max(1.f, bw * static_cast<float>(prob[op] / pmax)), cy + ui::px(4)), ui::rgbf(st.rgb), ui::px(3));
        ui::drawText(dl, ui::F.monoS, ImVec2(p.x + nw + bw + ui::px(6), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("%.3f", prob[op]));
        const float x2 = p.x + nw + bw + ui::px(62);
        if (app[op] > 0) {
            const double s = imp[op] / app[op];
            dl->AddRectFilled(ImVec2(x2, cy - ui::px(4)), ImVec2(x2 + std::max(1.f, bw * static_cast<float>(s / smax)), cy + ui::px(4)), ui::hex(ui::TEXT3), ui::px(3));
            ui::drawText(dl, ui::F.monoS, ImVec2(x2 + bw + ui::px(6), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("%2.0f %%  %.0f", 100 * s, app[op]));
        } else ui::drawText(dl, ui::F.monoS, ImVec2(x2, cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT4), "sin hijos");
    }
    ui::vspace(4);
    const double hn = nop > 1 ? ent / std::log(static_cast<double>(nop)) : 1.0; size_t top = 0; for (size_t op = 1; op < nop; op++) if (prob[op] > prob[top]) top = op;
    std::string read = ui::fmt("Entropía del uso %.2f (1 = todos por igual). ", hn);
    if (st.reference) read = ui::fmt("Brazo de tasas fijas (%s): no adapta por diseño; sirve para comparar el éxito de cada operador. Entropía del uso %.2f.", st.label.c_str(), hn);
    else if (hn > 0.97) read += "En esta ventana el selector reparte casi parejo: no está adaptando."; else if (hn < 0.4) read += ui::fmt("Apuesta casi todo a %s (%.0f %%).", ("«" + words[top] + "»").c_str(), 100 * prob[top]); else read += ui::fmt("Favorece a %s (%.0f %%).", ("«" + words[top] + "»").c_str(), 100 * prob[top]);
    ui::banner(read, 0);
}

// Barra centrada para un valor en [-1, 1]; roja si está saturado
static void signedBar(ImDrawList* dl, ImVec2 p, double v, bool sat, float w, float h) {
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), h * 0.5f);
    const float c = p.x + w * 0.5f, x = c + static_cast<float>(std::max(-1.0, std::min(1.0, v))) * w * 0.5f;
    if (std::fabs(x - c) > 0.5f) dl->AddRectFilled(ImVec2(std::min(c, x), p.y), ImVec2(std::max(c, x), p.y + h), ui::hex(sat ? ui::CRIT : ui::ACCENT), h * 0.5f);
    dl->AddLine(ImVec2(c, p.y - 1), ImVec2(c, p.y + h + 1), ui::hex(ui::TEXT3));
}

static void tabRobot(App& a) {
    const Trajectory* tr = robotPicker(a); if (!tr) return;
    const neat::Telemetry* tel = a.tel.get(); if (!tel) return;
    const size_t k = a.decisionAt(a.t); const double tnow = std::min(a.t, tr->duration()); const float w = ImGui::GetContentRegionAvail().x;
    ImDrawList* dl = ImGui::GetWindowDrawList();
    {   // estado del cuerpo, en cifras
        const auto& q = tr->at(tnow); const auto& qp = tr->at(std::max(0.0, tnow - 0.2));
        double x, y, xp, yp; rootXY(tr->model, q, x, y); rootXY(tr->model, qp, xp, yp);
        const double h = tr->model == "ant.xml" ? (q.size() > 2 ? q[2] : 0) : (q.size() > 1 ? q[1] : 0);
        ui::vspace(2);
        const bool pend = tr->model == "inverted_double_pendulum.xml";
        const char* labs[4] = {pend ? "Carro X" : "Avance", pend ? "Tiempo" : "Velocidad", pend ? "Ángulo 1" : "Altura", pend ? "Ángulo 2" : "Lateral"};
        const std::string vals[4] = {ui::fmt("%.2f m", x), pend ? ui::fmt("%.1f s", tnow) : ui::fmt("%.2f m/s", tnow > 0.2 ? (x - xp) / 0.2 : 0.0),
                                     pend ? ui::fmt("%+.2f rad", q.size() > 1 ? q[1] : 0.0) : ui::fmt("%.2f m", h), pend ? ui::fmt("%+.2f rad", q.size() > 2 ? q[2] : 0.0) : ui::fmt("%.2f m", y)};
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float cw = w / 4;
        for (int i = 0; i < 4; i++) { ui::drawText(dl, ui::F.tiny, ImVec2(p.x + cw * i, p.y), ui::hex(ui::TEXT3), labs[i]); ui::drawText(dl, ui::F.mono, ImVec2(p.x + cw * i, p.y + ui::px(15)), ui::hex(ui::TEXT), vals[i]); }
        ImGui::Dummy(ImVec2(w, ui::px(36)));
        if (tr->steps < 999) ui::text(ui::F.small, ui::WARN, ICON_FA_TRIANGLE_EXCLAMATION "  " + tr->diag.end_cause); else ui::text(ui::F.small, ui::TEXT3, tr->diag.end_cause);
    }
    const int ns = static_cast<int>(tel->z[k].size()), per_var = ns > 0 ? std::max(1, tel->n_inputs / ns) : 1;
    auto snames = sensorNames(tr->model, ns);
    ui::vspace(2); ui::caption("Sensores: lo que entra a la red");
    {
        const float rowh = ui::px(19), nw = ui::px(104), vw = ui::px(64), zw = ui::px(48), sw = ui::px(34), bw = w - nw - vw - zw - sw - ui::px(18);
        { const ImVec2 p = ImGui::GetCursorScreenPos(); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + nw + vw, p.y), ui::hex(ui::TEXT3), "Valor"); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + nw + vw + zw, p.y), ui::hex(ui::TEXT3), "Z");
          ui::drawText(dl, ui::F.tiny, ImVec2(p.x + nw + vw + zw + ui::px(10), p.y), ui::hex(ui::TEXT3), "Normalizado [−1, 1]"); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + w - ui::px(6), p.y), ui::hex(ui::TEXT3), "Disp."); ImGui::Dummy(ImVec2(w, ui::px(15))); }
        ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 0));
        ImGui::BeginChild("sens", ImVec2(w, std::min(rowh * ns, ui::px(250))), false);
        ImDrawList* d2 = ImGui::GetWindowDrawList();
        for (int i = 0; i < ns; i++) {
            const double z = tel->z[k][i]; const bool sat = std::fabs(z) >= 1.0;
            int sp = 0; for (int c = 0; c < per_var && per_var * i + c < tel->n_inputs; c++) sp += tel->counts[k][per_var * i + c];
            const ImVec2 p = ImGui::GetCursorScreenPos(); const float cy = p.y + rowh * 0.5f;
            ImGui::PushID(i); ImGui::InvisibleButton("s", ImVec2(w - ui::px(12), rowh)); ImGui::PopID();
            if (ImGui::IsItemClicked()) a.sensor_sel = i;
            if (a.sensor_sel == i) d2->AddRectFilled(p, ImVec2(p.x + w, p.y + rowh), ui::hex(ui::ACCENT_LO), ui::px(4)); else if (ImGui::IsItemHovered()) d2->AddRectFilled(p, ImVec2(p.x + w, p.y + rowh), ui::hex(ui::BG3), ui::px(4));
            ui::drawText(d2, ui::F.small, ImVec2(p.x + ui::px(4), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.small, snames[i], nw - ui::px(6)));
            ui::drawTextRight(d2, ui::F.monoS, ImVec2(p.x + nw + vw, cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%+.3f", tel->obs[k][i]));
            ui::drawTextRight(d2, ui::F.monoS, ImVec2(p.x + nw + vw + zw, cy - ui::F.monoS->FontSize * 0.5f), ui::hex(sat ? 0xf0908c : ui::TEXT), ui::fmt("%+.2f", z));
            signedBar(d2, ImVec2(p.x + nw + vw + zw + ui::px(10), cy - ui::px(3)), z, sat, bw, ui::px(6));
            ui::drawTextRight(d2, ui::F.monoS, ImVec2(p.x + w - ui::px(16), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(sp > 0 ? ui::TEXT : ui::TEXT4), sp > 0 ? std::to_string(sp) : "·");
        }
        ImGui::EndChild(); ImGui::PopStyleVar();
    }
    ui::text(ui::F.small, ui::TEXT3, "Rojo = saturado (|z| ≥ 1: la red ya no distingue). Clic en un sensor: su curva.");
    if (a.sensor_sel < static_cast<int>(a.tel_z.size()) && ui::beginPlot("##sz", ImVec2(-1, ui::px(118)), ImPlotFlags_NoLegend)) {
        ImPlot::SetupAxes(nullptr, snames[a.sensor_sel].c_str(), ImPlotAxisFlags_NoTickLabels, 0);
        ImPlot::SetupAxisLimits(ImAxis_X1, 0, std::max(0.1, tr->duration()), ImPlotCond_Always); ImPlot::SetupAxisLimits(ImAxis_Y1, -2.2, 2.2, ImPlotCond_Once);
        const double lim[2] = {-1.0, 1.0}; ImPlot::SetNextLineStyle(ui::hex4(ui::CRIT, 0.6f), 1.f); ImPlot::PlotInfLines("##lim", lim, 2, ImPlotInfLinesFlags_Horizontal);
        ImPlot::SetNextLineStyle(ui::hex4(ui::ACCENT), 1.6f * ui::S); ImPlot::PlotLine("z", a.tel_t.data(), a.tel_z[a.sensor_sel].data(), static_cast<int>(a.tel_t.size()));
        timeCursor(a);
        ui::endPlot();
    }
    const int nm = tel->n_outputs / 2; auto mnames = motorNames(tr->model, nm);
    ui::vspace(2); ui::caption("Motores: lo que sale de la red");
    {
        const float rowh = ui::px(19), nw = ui::px(104), vw = ui::px(52), ow = ui::px(92), bw = w - nw - vw - ow - ui::px(18);
        { const ImVec2 p = ImGui::GetCursorScreenPos(); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + nw + vw, p.y), ui::hex(ui::TEXT3), "Acción"); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + w, p.y), ui::hex(ui::TEXT3), "Salida +  /  −"); ImGui::Dummy(ImVec2(w, ui::px(15))); }
        for (int j = 0; j < nm; j++) {
            const double pp = tel->rates[k][2 * j], n = tel->rates[k][2 * j + 1], act = pp - n; const ImVec2 p = ImGui::GetCursorScreenPos(); const float cy = p.y + rowh * 0.5f;
            ImGui::Dummy(ImVec2(w, rowh));
            ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(4), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.small, mnames[j], nw - ui::px(6)));
            ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + nw + vw, cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("%+.2f", act));
            signedBar(dl, ImVec2(p.x + nw + vw + ui::px(10), cy - ui::px(3)), act, std::fabs(act) >= 0.98, bw, ui::px(6));
            ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + w, cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT2), ui::fmt("%.2f / %.2f", pp, n));
        }
    }
    if (ui::beginPlot("##acts", ImVec2(-1, ui::px(190)))) {
        ImPlot::SetupAxes("tiempo (s)", "acción");
        ImPlot::SetupLegend(ImPlotLocation_North, ImPlotLegendFlags_Outside | ImPlotLegendFlags_Horizontal | ImPlotLegendFlags_NoButtons);
        ImPlot::SetupAxisLimits(ImAxis_X1, 0, std::max(0.1, tr->duration()), ImPlotCond_Always); ImPlot::SetupAxisLimits(ImAxis_Y1, -1.05, 1.05, ImPlotCond_Always);
        for (int j = 0; j < nm && j < static_cast<int>(a.tel_act.size()); j++) { ImPlot::SetNextLineStyle(ImPlot::GetColormapColor(j % 8, g_cmap_cat), 1.4f * ui::S); ImPlot::PlotLine(mnames[j].c_str(), a.tel_t.data(), a.tel_act[j].data(), static_cast<int>(a.tel_t.size())); }
        timeCursor(a);
        ui::endPlot();
    }
}

// Red del robot; con telemetría, cada neurona se enciende según sus disparos en la decisión actual
static void drawNetwork(const neat::Genome& g, const std::vector<uint8_t>* counts, float height) {
    ImVec2 p0 = ImGui::GetCursorScreenPos(), sz = ImGui::GetContentRegionAvail(); sz.y = height;
    ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p0, ImVec2(p0.x + sz.x, p0.y + sz.y), ui::hex(ui::BG0), ui::px(8));
    std::vector<const neat::NeuronGene*> in, hid, out;
    for (auto& n : g.neurons) (n.role == neat::Role::Input ? in : n.role == neat::Role::Output ? out : hid).push_back(&n);
    std::map<int, ImVec2> pos; std::map<int, int> fired;
    { std::vector<int> order = netOrder(g); if (counts) for (size_t i = 0; i < order.size() && i < counts->size(); i++) fired[order[i]] = (*counts)[i]; }
    auto column = [&](const std::vector<const neat::NeuronGene*>& v, float x) { for (size_t i = 0; i < v.size(); i++) pos[v[i]->id] = ImVec2(p0.x + x * sz.x, p0.y + (i + 1.f) / (v.size() + 1.f) * sz.y); };
    column(in, 0.06f); column(out, 0.94f);
    { int cols = std::max(1, static_cast<int>(std::ceil(std::sqrt(hid.size())))); int rows = std::max(1, static_cast<int>(std::ceil(hid.size() / static_cast<double>(cols))));
      for (size_t i = 0; i < hid.size(); i++) pos[hid[i]->id] = ImVec2(p0.x + (0.22f + 0.56f * ((i % cols) + 0.5f) / cols) * sz.x, p0.y + (0.08f + 0.84f * ((i / cols) + 0.5f) / rows) * sz.y); }
    for (int pass = 0; pass < 2; pass++)
        for (auto& c : g.connections) {
            if (!c.enabled || !pos.count(c.pre) || !pos.count(c.post)) continue;
            const bool on = counts && fired[c.pre] > 0;
            if (on != (pass == 1)) continue;
            const float wd = 0.5f + std::min(2.f, static_cast<float>(c.magnitude) * 0.4f);
            const float al = counts ? (on ? 0.85f : 0.10f) : 0.35f;
            dl->AddLine(pos[c.pre], pos[c.post], c.excitatory ? ui::hex(0x5598e7, al) : ui::hex(0xe66767, al), on ? wd + 0.6f : wd);
        }
    for (auto& [id, p] : pos) {
        const neat::NeuronGene* n = g.findNeuron(id);
        const unsigned base = n->role == neat::Role::Input ? 0x8a919d : n->role == neat::Role::Output ? 0xc98500 : 0x199e70;
        const int f = counts ? fired[id] : 0; const float r = ui::px(3.2f) + std::min(ui::px(4), f * 0.7f * ui::S);
        dl->AddCircleFilled(p, r, ui::hex(base, counts && f == 0 ? 0.45f : 1.f), 14);
        if (f > 0) dl->AddCircle(p, r + ui::px(1.8f), ui::hex(ui::TEXT, 0.9f), 16, 1.4f);
    }
    ImGui::Dummy(sz);
    const ImVec2 lp = ImGui::GetCursorScreenPos(); float x = lp.x, y = lp.y;
    auto leg = [&](unsigned col, const std::string& t, bool line) {      // si no cabe, sigue en la línea de abajo
        const float tw = ui::textSize(ui::F.small, t).x; if (x > lp.x && x + ui::px(20) + tw > lp.x + sz.x) { x = lp.x; y += ui::px(20); }
        if (line) dl->AddLine(ImVec2(x, y + ui::px(8)), ImVec2(x + ui::px(14), y + ui::px(8)), ui::hex(col), ui::px(2.4f)); else dl->AddCircleFilled(ImVec2(x + ui::px(6), y + ui::px(8)), ui::px(4), ui::hex(col));
        ui::drawText(dl, ui::F.small, ImVec2(x + ui::px(20), y), ui::hex(ui::TEXT3), t); x += ui::px(36) + tw; };
    leg(0x8a919d, ui::fmt("entradas %zu", in.size()), false); leg(0x199e70, ui::fmt("ocultas %zu", hid.size()), false); leg(0xc98500, ui::fmt("salidas %zu", out.size()), false);
    leg(0x5598e7, "excitatoria", true); leg(0xe66767, "inhibitoria", true);
    ImGui::Dummy(ImVec2(sz.x, y - lp.y + ui::px(20)));
}

static void tabNetwork(App& a) {
    const Trajectory* tr = robotPicker(a); if (!tr) return;
    const neat::Telemetry* tel = a.tel.get(); const size_t k = a.decisionAt(a.t);
    ui::vspace(2);
    drawNetwork(tr->genome, tel ? &tel->counts[k] : nullptr, ui::px(270));
    if (!tel) return;
    int s_in = 0, s_out = 0, s_hid = 0;
    for (int i = 0; i < tel->n_neurons; i++) { int c = tel->counts[k][i]; (i < tel->n_inputs ? s_in : i < tel->n_inputs + tel->n_outputs ? s_out : s_hid) += c; }
    ui::text(ui::F.small, ui::TEXT2, ui::fmt("%d conexiones activas de %zu", tr->genome.numEnabled(), tr->genome.connections.size()));
    ui::text(ui::F.small, ui::TEXT3, ui::fmt("Disparos en esta decisión: entradas %d, ocultas %d, salidas %d", s_in, s_hid, s_out));
    ui::vspace(2); ui::caption("Disparos en el tiempo (una fila por neurona)");
    ImGui::SetNextItemWidth(ImGui::GetContentRegionAvail().x); ImGui::PushFont(ui::F.small); ImGui::SliderFloat("##rwin", &a.raster_win, 0.f, 10.f, a.raster_win > 0 ? "ventana de %.1f s" : "todo el episodio"); ImGui::PopFont();
    const double tnow = std::min(a.t, tr->duration()), t0 = a.raster_win > 0 ? std::max(0.0, tnow - a.raster_win) : 0.0, t1 = a.raster_win > 0 ? std::max(tnow, static_cast<double>(a.raster_win)) : tr->duration();
    if (ui::beginPlot("##raster", ImVec2(-1, ui::px(270)))) {
        ImPlot::SetupAxes("tiempo (s)", nullptr, ImPlotAxisFlags_NoGridLines, ImPlotAxisFlags_Invert | ImPlotAxisFlags_NoGridLines);
        ImPlot::SetupLegend(ImPlotLocation_North, ImPlotLegendFlags_Outside | ImPlotLegendFlags_Horizontal | ImPlotLegendFlags_NoButtons);
        ImPlot::SetupAxisLimits(ImAxis_X1, t0, t1, ImPlotCond_Always); ImPlot::SetupAxisLimits(ImAxis_Y1, -1, tel->n_neurons, ImPlotCond_Always);
        static const char* nm[3] = {"entradas", "salidas", "ocultas"}; static const unsigned colr[3] = {0x8a919d, 0xc98500, 0x199e70};
        for (int kind = 0; kind < 3; kind++) {
            const auto& ts = a.ev_t[kind];
            const size_t i0 = std::lower_bound(ts.begin(), ts.end(), t0) - ts.begin(), i1 = std::upper_bound(ts.begin(), ts.end(), t1) - ts.begin();
            if (i1 <= i0) continue;
            const int cnt = static_cast<int>(i1 - i0), stride = std::max(1, cnt / 15000);
            ImPlot::SetNextMarkerStyle(ImPlotMarker_Square, 1.5f * ui::S, ui::hex4(colr[kind]), 0.f, ui::hex4(colr[kind]));
            ImPlot::PlotScatter(nm[kind], &ts[i0], &a.ev_row[kind][i0], cnt / stride, 0, 0, static_cast<int>(sizeof(double)) * stride);
        }
        timeCursor(a);
        ui::endPlot();
    }
    ui::text(ui::F.small, ui::TEXT3, "Arriba las entradas, luego salidas y ocultas. Una fila vacía es una neurona muda.");
}

static void tabDiag(App& a) {
    const Trajectory* tr = robotPicker(a); if (!tr) return;
    const Diagnosis& d = tr->diag; const Units u = unitsFor(a.envName()); const float w = ImGui::GetContentRegionAvail().x;
    if (tr->run) {
        auto cfgv = [&](const char* k, const char* def) { auto it = tr->run->config.find(k); return it == tr->run->config.end() ? std::string(def) : it->second; };
        auto words = [](const std::string& s) -> std::string { static const std::map<std::string, std::string> M = {{"current", "corriente"}, {"poisson", "Poisson"}, {"population", "poblacional"}, {"count", "conteo"}, {"trace", "traza"}, {"membrane", "membrana"}, {"latency", "latencia"}}; auto k = M.find(s); return k == M.end() ? s : k->second; };
        ui::text(ui::F.small, ui::TEXT3, ui::fmt("ganancia %s · ventana %s ms · codificador %s · lector %s%s", cfgv("i_max", "?").c_str(), cfgv("window_ms", "?").c_str(), words(cfgv("encoder", "current")).c_str(), words(cfgv("decode", "count")).c_str(),
                                                 cfgv("decode_tau", "0") != "0" ? (" τ " + cfgv("decode_tau", "0")).c_str() : ""));
        if (tr->run->has_exam) ui::text(ui::F.small, ui::TEXT3, "examen final de la corrida (100 episodios): " + unitsText(tr->run->exam, u));
    }
    ui::vspace(2);
    {   // cifras de la red
        ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 p = ImGui::GetCursorScreenPos(); const float cw = w / 4;
        const char* labs[4] = {"Ocultas", "Mudas", "Sin camino útil", "Tasa media"};
        const std::string vals[4] = {std::to_string(d.n_hidden), std::to_string(d.hidden_silent), std::to_string(d.hidden_useless), ui::fmt("%.1f Hz", d.mean_rate_hz)};
        for (int i = 0; i < 4; i++) { ui::drawText(dl, ui::F.tiny, ImVec2(p.x + cw * i, p.y), ui::hex(ui::TEXT3), labs[i]); ui::drawText(dl, ui::F.mono, ImVec2(p.x + cw * i, p.y + ui::px(15)), ui::hex(ui::TEXT), vals[i]); }
        ImGui::Dummy(ImVec2(w, ui::px(38)));
    }
    ui::caption("Alertas de este robot");
    if (d.alerts.empty()) ui::banner("Sin alertas: sensores, motores y red se comportan como se espera.", 3);
    for (auto& al : d.alerts) { ui::banner(al.text, al.level >= 2 ? 2 : al.level == 1 ? 1 : 0); ui::vspace(1); }
    ImGui::PushFont(ui::F.small);
    ImGui::PushStyleColor(ImGuiCol_Header, ui::hex(ui::BG3)); ImGui::PushStyleColor(ImGuiCol_HeaderHovered, ui::hex(ui::BG4)); ImGui::PushStyleColor(ImGuiCol_HeaderActive, ui::hex(ui::BG4));
    if (ImGui::CollapsingHeader("Resumen por sensor (todo el episodio)")) {
        if (ImGui::BeginTable("dsens", 6, ImGuiTableFlags_SizingStretchProp | ImGuiTableFlags_BordersInnerH)) {
            ImGui::TableSetupColumn("Sensor", ImGuiTableColumnFlags_WidthStretch, 2.f); ImGui::TableSetupColumn("z media"); ImGui::TableSetupColumn("z sd"); ImGui::TableSetupColumn("Saturado"); ImGui::TableSetupColumn("Dispara"); ImGui::TableSetupColumn("Conectado"); ImGui::TableHeadersRow();
            for (auto& s : d.sensors) {
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextUnformatted(s.name.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%+.2f", s.mean_z); ImGui::TableNextColumn(); ImGui::Text("%.2f", s.sd_z);
                ImGui::TableNextColumn(); ui::text(ui::F.small, s.frac_sat >= 0.3 ? ui::WARN : ui::TEXT, ui::fmt("%.0f %%", 100 * s.frac_sat));
                ImGui::TableNextColumn(); if (s.fires) ImGui::Text("%.0f Hz", s.rate_hz); else ui::text(ui::F.small, ui::WARN, "no");
                ImGui::TableNextColumn(); ui::text(ui::F.small, s.connected ? ui::TEXT : ui::TEXT3, s.connected ? "sí" : "no");
            }
            ImGui::EndTable();
        }
    }
    if (ImGui::CollapsingHeader("Resumen por motor (todo el episodio)")) {
        if (ImGui::BeginTable("dmot", 5, ImGuiTableFlags_SizingStretchProp | ImGuiTableFlags_BordersInnerH)) {
            ImGui::TableSetupColumn("Motor", ImGuiTableColumnFlags_WidthStretch, 2.f); ImGui::TableSetupColumn("Acción media"); ImGui::TableSetupColumn("sd"); ImGui::TableSetupColumn("En extremo"); ImGui::TableSetupColumn("Camino + / −"); ImGui::TableHeadersRow();
            for (auto& m : d.motors) {
                ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::TextUnformatted(m.name.c_str());
                ImGui::TableNextColumn(); ImGui::Text("%+.2f", m.mean); ImGui::TableNextColumn(); ui::text(ui::F.small, m.sd < 0.02 ? ui::WARN : ui::TEXT, ui::fmt("%.2f", m.sd));
                ImGui::TableNextColumn(); ImGui::Text("%.0f %%", 100 * m.frac_sat);
                ImGui::TableNextColumn(); ui::text(ui::F.small, m.reach_pos && m.reach_neg ? ui::TEXT : ui::WARN, std::string(m.reach_pos ? "sí" : "no") + " / " + (m.reach_neg ? "sí" : "no"));
            }
            ImGui::EndTable();
        }
    }
    ImGui::PopStyleColor(3);
    ui::vspace(4); ui::caption("Todos los robots en escena");
    if (ImGui::BeginTable("dall", 4, ImGuiTableFlags_ScrollY | ImGuiTableFlags_BordersInnerH | ImGuiTableFlags_SizingStretchProp, ImVec2(0, std::max(ui::px(120), ImGui::GetContentRegionAvail().y - ui::px(4))))) {
        ImGui::TableSetupScrollFreeze(0, 1);
        ImGui::TableSetupColumn("Robot", ImGuiTableColumnFlags_WidthStretch, 4.4f); ImGui::TableSetupColumn(u.unit.empty() ? "Puntaje" : u.unit.c_str(), ImGuiTableColumnFlags_WidthStretch, 0.8f);
        ImGui::TableSetupColumn("Alertas", ImGuiTableColumnFlags_WidthStretch, 0.9f); ImGui::TableSetupColumn("La más grave", ImGuiTableColumnFlags_WidthStretch, 2.4f); ImGui::TableHeadersRow();
        for (size_t i = 0; i < a.order.size(); i++) {
            const Trajectory* o = a.order[i]; const Diagnosis& od = o->diag;
            ImGui::TableNextRow(); ImGui::TableNextColumn();
            ui::colorDot(ui::rgbf(o->has_tint ? o->tint : o->rgb), 4.f); ImGui::SameLine(0, ui::px(6));
            if (ImGui::Selectable((ui::ellipsize(ui::F.small, o->label, ImGui::GetContentRegionAvail().x) + "##d" + std::to_string(i)).c_str(), static_cast<int>(i) == a.robot, ImGuiSelectableFlags_SpanAllColumns)) a.robot = static_cast<int>(i);
            ImGui::TableNextColumn(); ui::text(ui::F.small, ui::TEXT, ui::fmt("%.2f", o->fitness / u.div));
            ImGui::TableNextColumn(); ui::text(ui::F.small, od.worst() >= 2 ? 0xf0908c : od.worst() == 1 ? ui::WARN : ui::TEXT3, od.worst() >= 2 ? ui::fmt(ICON_FA_CIRCLE_XMARK "  %d", od.count(2) + od.count(1)) : od.worst() == 1 ? ui::fmt(ICON_FA_TRIANGLE_EXCLAMATION "  %d", od.count(1)) : std::string(ICON_FA_CHECK));
            if (ImGui::IsItemHovered()) ui::tooltip(od.alerts.empty() ? "Sin alertas" : ui::fmt("%d %s, %d %s", od.count(2), od.count(2) == 1 ? "grave" : "graves", od.count(1), od.count(1) == 1 ? "aviso" : "avisos"));
            ImGui::TableNextColumn(); if (!od.alerts.empty()) { ui::text(ui::F.small, ui::TEXT2, ui::ellipsize(ui::F.small, od.alerts.front().text, ImGui::GetContentRegionAvail().x)); if (ImGui::IsItemHovered()) ui::tooltip(od.alerts.front().text); }
        }
        ImGui::EndTable();
    }
    ImGui::PopFont();
}

static void tabExport(App& a, const Layout& L) {
    const float w = ImGui::GetContentRegionAvail().x;
    ui::vspace(4); ui::sectionTitle("Video de la escena");
    ui::textWrapped(ui::F.small, ui::TEXT2, "Graba lo que se ve en la escena (con etiquetas y leyenda, sin los paneles) desde el inicio del episodio hasta que termina el más largo. Necesita ffmpeg instalado.");
    ui::vspace(2); ui::caption("Archivo"); ImGui::SetNextItemWidth(w); ImGui::InputText("##out", a.viewer_path, sizeof a.viewer_path); ui::tooltip("Si ya existe un archivo con ese nombre, no se pisa: el nuevo lleva un número");
    ui::caption("Cuadros por segundo"); ImGui::SetNextItemWidth(w); ImGui::SliderInt("##fps", &a.fps, 24, 60);
    ui::vspace(4);
    if (!a.recording) {
        if (ui::button("rec", "Grabar mp4", ui::BtnPrimary, ICON_FA_VIDEO, ui::px(150), !a.order.empty(), ui::px(34))) {
            std::string err; std::snprintf(a.out_path, sizeof a.out_path, "%s", freePath(a.viewer_path).c_str());
            if (a.vw.open(a.out_path, L.vw, L.vh, a.fps, err)) { a.rec_w = L.vw; a.rec_h = L.vh; a.recording = a.rec_new = true; a.rec_view = View::Viewer; a.playing = true; a.t = 0; } else a.toast(err, 2);
        }
    } else if (ui::button("stop", "Detener", ui::BtnDanger, ICON_FA_STOP, ui::px(150), true, ui::px(34))) storyStop(a, "Grabación detenida; quedó lo grabado hasta aquí", 1);
    ImGui::SameLine(0, ui::px(8));
    if (ui::button("png", "Captura png", ui::BtnSecondary, ICON_FA_CAMERA, ui::px(150), !a.order.empty(), ui::px(34))) a.want_png = true;
    if (a.recording) { ui::vspace(6); ui::banner(ui::fmt("Grabando: %d cuadros", a.vw.frames), 0); }
}

static void viewerInspector(App& a, ImVec2 pos, ImVec2 size, const Layout& L) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::Begin("##vinsp", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    static const char* tabs[] = {"Curvas", "Operadores", "Robot", "Red", "Diagnóstico", "Exportar"};
    if (a.force_tab >= 0) { a.insp_tab = a.force_tab; a.force_tab = -1; }
    ui::segmented("tabs", tabs, 6, &a.insp_tab, ImGui::GetContentRegionAvail().x);
    ui::vspace(2);
    ImGui::BeginChild("tabbody", ImVec2(0, 0), false);
    switch (a.insp_tab) {
        case 0: tabCurves(a); break; case 1: tabOperators(a); break; case 2: tabRobot(a); break; case 3: tabNetwork(a); break; case 4: tabDiag(a); break; default: tabExport(a, L); break;
    }
    ImGui::EndChild();
    ImGui::End();
}

// ---------------------------------------------------------------- línea de tiempo

static void viewerTimeline(App& a, ImVec2 pos, ImVec2 size) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(16), ui::px(10)));
    ImGui::Begin("##vtime", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x; const ImVec2 p0 = ImGui::GetCursorScreenPos();
    const double total = a.totalDuration();
    // fila 1: transporte del episodio
    if (ui::iconButton("restart", ICON_FA_ROTATE_LEFT, "Reiniciar el episodio (R)")) a.t = 0;
    ImGui::SameLine(0, ui::px(2));
    if (ui::iconButton("play", a.playing ? ICON_FA_PAUSE : ICON_FA_PLAY, a.playing ? "Pausa (espacio)" : "Reproducir (espacio)", false, ui::px(34))) a.playing = !a.playing;
    ImGui::SameLine(0, ui::px(10));
    static const char* speeds[] = {"¼×", "½×", "1×", "2×", "4×"}; static const float sv[] = {0.25f, 0.5f, 1.f, 2.f, 4.f};
    int si = 2; for (int i = 0; i < 5; i++) if (std::fabs(a.speed - sv[i]) < std::fabs(a.speed - sv[si])) si = i;
    if (w >= ui::px(480)) {      // en una escena angosta se guardan las velocidades: que quepan la barra y el tiempo
        ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(3)); if (ui::segmented("speed", speeds, 5, &si)) a.speed = sv[si];
        ImGui::SameLine(0, ui::px(14));
    }
    {   // barra del episodio
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float avail = w - (p.x - p0.x), h = ui::px(28); const bool clock = avail >= ui::px(190); const float sw = std::max(ui::px(24), avail - (clock ? ui::px(128) : ui::px(8)));
        ImGui::InvisibleButton("scrub", ImVec2(sw, h));
        if (ImGui::IsItemActive() && total > 0) a.t = std::max(0.0, std::min(total, static_cast<double>((ImGui::GetIO().MousePos.x - p.x) / sw) * total));
        if (ImGui::IsItemHovered()) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        const float cy = p.y + h * 0.5f, fr = total > 0 ? static_cast<float>(std::min(a.t, total) / total) : 0.f;
        dl->AddRectFilled(ImVec2(p.x, cy - ui::px(2.5f)), ImVec2(p.x + sw, cy + ui::px(2.5f)), ui::hex(ui::BG4), ui::px(3));
        dl->AddRectFilled(ImVec2(p.x, cy - ui::px(2.5f)), ImVec2(p.x + sw * fr, cy + ui::px(2.5f)), ui::hex(ui::ACCENT), ui::px(3));
        // marca de cuándo termina cada robot (cae)
        for (auto* tr : a.order) if (total > 0 && tr->duration() < total - 1e-6) { const float x = p.x + sw * static_cast<float>(tr->duration() / total); dl->AddLine(ImVec2(x, cy - ui::px(6)), ImVec2(x, cy + ui::px(6)), ui::rgbf(tr->has_tint ? tr->tint : tr->rgb, 0.8f), 1.5f); }
        dl->AddCircleFilled(ImVec2(p.x + sw * fr, cy), ui::px(6.5f), ui::hex(ui::TEXT), 20);
        if (clock) { ImGui::SameLine(0, ui::px(12)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(7)); ui::text(ui::F.mono, ui::TEXT, ui::fmt("%5.1f / %.1f s", std::min(a.t, total), total)); }
    }
    if (a.gens.size() < 2) { ImGui::End(); ImGui::PopStyleVar(); return; }
    // fila 2: generaciones
    ImGui::SetCursorScreenPos(ImVec2(p0.x, p0.y + ui::px(42)));
    const int n = static_cast<int>(a.gens.size());
    if (ui::iconButton("gprev", ICON_FA_BACKWARD_STEP, "Generación anterior (←)", false, 0, n > 1)) a.stepGen(-1);
    ImGui::SameLine(0, ui::px(2));
    if (ui::iconButton("gnext", ICON_FA_FORWARD_STEP, "Generación siguiente (→)", false, 0, n > 1)) a.stepGen(+1);
    ImGui::SameLine(0, ui::px(2));
    if (ui::iconButton("car", ICON_FA_REPEAT, "Carrusel: al terminar el episodio pasa solo a la generación siguiente (C)", a.carousel, 0, n > 1)) a.carousel = !a.carousel;
    ImGui::SameLine(0, ui::px(12));
    const ImVec2 tp = ImGui::GetCursorScreenPos(); const float tw = std::max(ui::px(60), w - (tp.x - p0.x)), th = ui::px(70);
    ImGui::InvisibleButton("gtrack", ImVec2(tw, th));
    const bool hov = ImGui::IsItemHovered(); const int gmin = a.gens.front(), gmax = std::max(a.gens.back(), gmin + 1);
    const float x0 = tp.x + ui::px(14), x1 = tp.x + tw - ui::px(14), base = tp.y + th - ui::px(20), ctop = tp.y + ui::px(18);
    auto gx = [&](double g) { return x0 + static_cast<float>((g - gmin) / static_cast<double>(gmax - gmin)) * (x1 - x0); };
    // curva reservada media de cada brazo activo, como contexto (escala de su mínimo a su máximo)
    const Campaign& C = a.C(); const auto sel = a.selected(); double vmax = -1e300, vmin = 1e300;
    std::vector<std::pair<ArmStyle, std::map<int, std::vector<double>>>> curves;
    for (size_t ci = 0; ci < C.conds.size(); ci++) if (a.cond_on[ci]) { std::map<int, std::vector<double>> by; for (const Run* r : sel) if (r->cond == C.conds[ci]) for (auto& t : r->tests) by[t.gen].push_back(t.probe_gen_best); if (!by.empty()) curves.push_back({armStyle(C.conds[ci]), by}); }
    for (auto& cv : curves) for (auto& kv : cv.second) { const double m = stats::mean(kv.second); vmax = std::max(vmax, m); vmin = std::min(vmin, m); }
    if (vmax <= vmin) vmax = vmin + 1.0;
    for (auto& cv : curves) { std::vector<ImVec2> pts; for (auto& kv : cv.second) if (kv.first >= gmin && kv.first <= gmax) pts.push_back(ImVec2(gx(kv.first), base - ui::px(7) - static_cast<float>((stats::mean(kv.second) - vmin) / (vmax - vmin)) * (base - ui::px(7) - ctop))); if (pts.size() > 1) dl->AddPolyline(pts.data(), static_cast<int>(pts.size()), ui::rgbf(cv.first.rgb, 0.9f), 0, 1.6f * ui::S); for (auto& q : pts) dl->AddCircleFilled(q, ui::px(2.2f), ui::rgbf(cv.first.rgb)); }
    dl->AddLine(ImVec2(x0, base), ImVec2(x1, base), ui::hex(ui::LINE2), 1.5f);
    int hover_i = -1;
    if (hov) { float best = 1e9f; for (int i = 0; i < n; i++) { const float d = std::fabs(gx(a.gens[i]) - ImGui::GetIO().MousePos.x); if (d < best) { best = d; hover_i = i; } } ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); }
    const int label_every = std::max(1, n / 12);
    for (int i = 0; i < n; i++) {
        const float x = gx(a.gens[i]); const bool cur = i == a.gen_idx;
        dl->AddLine(ImVec2(x, base - ui::px(cur ? 9 : 4)), ImVec2(x, base + ui::px(4)), ui::hex(cur ? ui::ACCENT_HI : i == hover_i ? ui::TEXT : ui::TEXT3), cur ? 2.f : 1.f);
        if (cur || i == hover_i || i % label_every == 0) ui::drawTextCentered(dl, cur ? ui::F.mono : ui::F.monoS, ImVec2(x, base + ui::px(12)), ui::hex(cur ? ui::TEXT : i == hover_i ? ui::TEXT2 : ui::TEXT3), std::to_string(a.gens[i]));
    }
    const float cx = gx(a.gens[a.gen_idx]);
    dl->AddLine(ImVec2(cx, ctop - ui::px(2)), ImVec2(cx, base), ui::hex(ui::ACCENT_HI, 0.55f), 1.f);
    dl->AddCircleFilled(ImVec2(cx, base), ui::px(6), ui::hex(ui::ACCENT_HI), 20); dl->AddCircle(ImVec2(cx, base), ui::px(6), ui::hex(ui::BG1), 20, 2.f);
    ui::drawText(dl, ui::F.tiny, ImVec2(x0, tp.y - ui::px(1)), ui::hex(ui::TEXT3), ui::fmt("Generación %d  ·  %d de %d guardadas", a.gens[a.gen_idx], a.gen_idx + 1, n));
    if (!curves.empty()) ui::drawTextRight(dl, ui::F.tiny, ImVec2(x1, tp.y - ui::px(1)), ui::hex(ui::TEXT3), "Curva reservada media de cada brazo");
    if (ImGui::IsItemClicked() && hover_i >= 0 && hover_i != a.gen_idx) { a.gen_idx = hover_i; a.requestLoad(); }
    ImGui::End(); ImGui::PopStyleVar();
}

// ---------------------------------------------------------------- escena

// Rótulos encimados: el del robot que está más atrás sube (los que tienen `left` van en una columna aparte y no se mueven)
template <class Tag> static void spreadTags(std::vector<Tag>& q) {
    const float g = ui::px(3);
    for (int it = 0; it < 24; it++) {
        bool moved = false;
        for (size_t i = 0; i < q.size(); i++) for (size_t j = 0; j < i; j++) {
            const bool first = q[i].head.y < q[j].head.y; Tag &u = first ? q[i] : q[j], &v = first ? q[j] : q[i];
            if (u.left || v.left || u.b0.x >= v.b1.x + g || u.b1.x + g <= v.b0.x || u.b0.y >= v.b1.y + g || u.b1.y + g <= v.b0.y) continue;
            const float d = u.b1.y + g - v.b0.y; u.b0.y -= d; u.b1.y -= d; moved = true;
        }
        if (!moved) break;
    }
}

// Dibuja la escena MuJoCo en su rectángulo. Devuelve si se dibujó.
static bool drawScene(App& a, const Layout& L) {
    if (a.order.empty() || !a.scene.hasContext()) return false;
    const double total = a.totalDuration();
    a.scene.setQuality(a.quality);
    SceneView view; view.top = a.top_view; view.follow = a.follow; view.selected = a.robot; view.aspect = static_cast<double>(L.vw) / L.vh;
    a.scene.frame(a.order, std::min(a.t, total), view);
    a.scene.render(L.vx, L.vy, L.vw, L.vh);
    return true;
}

// Rótulos sobre la escena (se dibujan con la tipografía de la app, por debajo de los paneles; salen en el video)
using Boxes = std::vector<std::pair<ImVec2, ImVec2>>;      // rectángulos: esquina de arriba a la izquierda y de abajo a la derecha
static bool touchesAny(const Boxes& all, ImVec2 a, ImVec2 b) { for (auto& o : all) if (a.x < o.second.x && b.x > o.first.x && a.y < o.second.y && b.y > o.first.y) return true; return false; }

// Números de la regla del piso: cada tantos metros, para que nunca queden encimados, y siempre sobre su línea (si el borde la corta, más adentro).
// `tags` son los rótulos de los robots, que van encima: el número que quedaría debajo de uno no se dibuja
static void floorNumbers(const Scene& sc, const Layout& L, ImDrawList* dl, const Boxes& tags) {
    const size_t n = sc.mark_x.size(); if (n < 2) return;
    const float low = L.smax.y - ui::px(20);
    auto at = [&](double x, ImVec2& o, bool* side = nullptr) {            // desde el borde cercano, el primer punto de la línea donde el número cabe entero
        const float half = ui::textSize(ui::F.bodyM, ui::fmt("%g m", x)).x * 0.5f + ui::px(10); if (side) *side = false;
        for (int k = 0; k < 90; k++) {
            const double p[3] = {x, sc.mark_y + 0.15 * k * (sc.mark_x[1] - sc.mark_x[0] > 2 ? 2.0 : 1.0), 0.0}; if (k > 0 && p[1] > sc.mark_end) return false;
            float sx, sy; if (!sc.project(p, L.vw, L.vh, sx, sy)) continue;
            o = ImVec2(L.smin.x + sx / L.fsx, L.smin.y + sy / L.fsy + ui::px(10)); const bool in = o.x - half >= L.smin.x && o.x + half <= L.smax.x; if (o.y <= low && in) return true;
            if (side && o.y <= low) *side = true;                           // lo corta el borde de un lado, no el de abajo
        }
        return false;
    };
    const double step = sc.mark_x[1] - sc.mark_x[0]; double every = step; ImVec2 u, v;
    const double cx = sc.cam.lookat[0];
    if (at(cx, u) && at(cx + step, v)) { const float gap = std::max(1.f, std::fabs(v.x - u.x)); for (double k : {1.0, 2.0, 5.0, 10.0, 20.0}) { every = k * step; if (gap * k >= ui::px(84)) break; } }
    for (double x : sc.mark_x) {
        bool side; if (std::fabs(std::remainder(x, every)) > 1e-6 || !at(x, u, &side) || u.y < L.smin.y) continue;
        if (side && at(x + every, v) && std::hypot(v.x - u.x, v.y - u.y) < ui::px(64)) continue;      // en el borde se amontonarían
        const std::string t = ui::fmt("%g m", x); const ImVec2 ts = ui::textSize(ui::F.bodyM, t);
        const ImVec2 b0(u.x - ts.x * 0.5f - ui::px(8), u.y - ts.y * 0.5f - ui::px(2)), b1(u.x + ts.x * 0.5f + ui::px(8), u.y + ts.y * 0.5f + ui::px(3)); if (touchesAny(tags, b0, b1)) continue;
        dl->AddRectFilled(b0, b1, ui::hex(ui::BG0, 0.72f), ui::px(6));
        ui::drawTextCentered(dl, ui::F.bodyM, u, ui::hex(ui::INK), t);
    }
}

static void sceneOverlay(App& a, const Layout& L, bool drawn) {
    ImDrawList* dl = ImGui::GetBackgroundDrawList(); const ImVec2 mn = L.smin, mx = L.smax;
    dl->PushClipRect(mn, mx, true);
    if (!drawn) {
        dl->AddRectFilled(mn, mx, ui::hex(ui::BG0));
        const ImVec2 c((mn.x + mx.x) * 0.5f, (mn.y + mx.y) * 0.5f);
        if (a.camp_load) {
            ui::drawSpinner(dl, ImVec2(c.x, c.y - ui::px(26)), ui::px(13));
            const float y = ui::drawTextBlock(dl, ui::F.h3, c, ui::hex(ui::TEXT), a.camp_load->title, mx.x - mn.x - ui::px(60));
            ui::drawTextCentered(dl, ui::F.small, ImVec2(c.x, c.y + y + ui::px(2)), ui::hex(ui::TEXT3), "Leyendo: " + (a.camp_load->total > 0 ? ui::fmt("%d de %d corridas", a.camp_load->progress.load(), a.camp_load->total) : ui::fmt("%d corridas", a.camp_load->progress.load())));
        } else if (a.job) {
            ui::drawSpinner(dl, ImVec2(c.x, c.y - ui::px(26)), ui::px(13));
            ui::drawTextCentered(dl, ui::F.h3, c, ui::hex(ui::TEXT), "Simulando los robots con su red real");
            ui::drawTextCentered(dl, ui::F.small, ImVec2(c.x, c.y + ui::px(22)), ui::hex(ui::TEXT3), ui::fmt("%d de %d robots", a.job->progress.load(), a.job->total.load()));
        } else if (!a.hasCamps()) {
            ui::drawTextCentered(dl, ui::F.iconL, ImVec2(c.x, c.y - ui::px(40)), ui::hex(ui::TEXT4), ICON_FA_ROBOT);
            ui::drawTextCentered(dl, ui::F.h2, c, ui::hex(ui::TEXT), "No hay corridas abiertas");
            ui::drawTextBlock(dl, ui::F.body, ImVec2(c.x, c.y + ui::px(28)), ui::hex(ui::TEXT2), "Elige un robot a la izquierda, o llega desde el Estudio con «Abrir en el Visor» o desde Campañas con un clic en un brazo.", mx.x - mn.x - ui::px(60));
        } else {
            ui::drawTextCentered(dl, ui::F.iconL, ImVec2(c.x, c.y - ui::px(40)), ui::hex(ui::TEXT4), ICON_FA_ROBOT);
            if (!hasBody(a.envName())) {
                ui::drawTextCentered(dl, ui::F.h3, c, ui::hex(ui::TEXT), "Esta tarea no tiene robot en 3D");
                ui::drawTextBlock(dl, ui::F.body, ImVec2(c.x, c.y + ui::px(26)), ui::hex(ui::TEXT2), "A la derecha están sus curvas y sus operadores.", mx.x - mn.x - ui::px(60));
            } else ui::drawTextCentered(dl, ui::F.h3, c, ui::hex(ui::TEXT), a.dirty ? "Elige qué simular y pulsa Simular" : "Sin robots en esta selección");
        }
        dl->PopClipRect(); return;
    }
    const double total = a.totalDuration(), tnow = std::min(a.t, total); const Units u = unitsFor(a.envName());
    auto toScreen = [&](const double p[3], ImVec2& out) { float sx, sy; if (!a.scene.project(p, L.vw, L.vh, sx, sy)) return false; out = ImVec2(mn.x + sx / L.fsx, mn.y + sy / L.fsy); return out.x > mn.x - 60 && out.x < mx.x + 60 && out.y > mn.y - 30 && out.y < mx.y + 30; };
    const bool narrow = mx.x - mn.x < ui::px(480); ImFont* tf = narrow ? ui::F.tiny : ui::F.smallM;                                                  // letra grande en una pantalla chica: rótulos más chicos y sin leyenda (los brazos están a la izquierda)
    struct Tag { ImVec2 head, b0, b1; std::string txt; ImU32 col; bool sel, ended, left; }; std::vector<Tag> tags;
    for (size_t i = 0; i < a.order.size(); i++) {
        double p[3]; a.scene.robotAnchor(i, p); ImVec2 s; if (!toScreen(p, s)) continue;
        const Trajectory* tr = a.order[i]; double rx, ry; rootXY(tr->model, tr->at(tnow), rx, ry);
        const bool ended = tr->ended(a.t); std::string txt = a.race ? ui::fmt("g%d", tr->gen) : ui::fmt("s%d", tr->seed);
        if (a.who == Who::Population && !a.race && tr->label.rfind("n.º ", 0) == 0) txt += " " + tr->label.substr(0, tr->label.find(" · "));
        if (walks(a.envName())) txt += ui::fmt("  %.1f m", std::fabs(rx) < 0.05 ? 0.0 : rx); else if (ended) txt += ui::fmt("  %.1f s", tr->duration());
        const float pw = ui::textSize(tf, txt).x + ui::px(28), ph = ui::px(narrow ? 18 : 23);
        const float x0 = std::max(mn.x + ui::px(4), std::min(mx.x - pw - ui::px(4), s.x - pw * 0.5f)); const ImVec2 b0(x0, s.y - ph - ui::px(4));
        tags.push_back({s, b0, ImVec2(b0.x + pw, b0.y + ph), txt, ui::rgbf(tr->has_tint ? tr->tint : tr->rgb), static_cast<int>(i) == a.robot && a.order.size() > 1, ended, false});
    }
    if (tags.size() <= 14) spreadTags(tags);             // con más robots la pila taparía la escena: quedan encimados
    { Boxes over; for (auto& g : tags) over.push_back({g.b0, g.b1}); floorNumbers(a.scene, L, dl, over); }
    for (auto& g : tags) if (g.b1.y < g.head.y - ui::px(12)) dl->AddLine(ImVec2(std::max(g.b0.x + ui::px(6), std::min(g.b1.x - ui::px(6), g.head.x)), g.b1.y), g.head, ui::hex(g.sel ? ui::ACCENT_HI : ui::TEXT2, 0.6f), 1.4f);      // primero todas las guías: que ninguna cruce un texto
    for (int pass = 0; pass < 2; pass++) for (auto& g : tags) if (g.sel == (pass == 1)) {
        const float ph = g.b1.y - g.b0.y;
        dl->AddRectFilled(g.b0, g.b1, ui::hex(ui::BG0, 0.90f), ph * 0.5f);
        if (g.sel) dl->AddRect(g.b0, g.b1, ui::hex(ui::ACCENT_HI), ph * 0.5f, 0, 1.5f);
        dl->AddCircleFilled(ImVec2(g.b0.x + ui::px(10), g.b0.y + ph * 0.5f), ui::px(3.5f), g.col, 12);
        ui::drawText(dl, tf, ImVec2(g.b0.x + ui::px(19), g.b0.y + (ph - tf->FontSize) * 0.5f), ui::hex(g.ended ? ui::TEXT2 : ui::TEXT), g.txt);
    }
    // título y leyenda
    const std::string title = taskName(a.envName()) + (a.race ? "  ·  carrera de generaciones" : ui::fmt("  ·  generación %d", a.order[0]->gen));
    const ImVec2 t1 = ui::textSize(ui::F.h3, title); const std::string sub = ui::fmt("segundo %.1f", tnow); const ImVec2 t2 = ui::textSize(ui::F.small, sub);
    const ImVec2 hb0(mn.x + ui::px(14), mn.y + ui::px(14)), hb1(hb0.x + std::max(t1.x, t2.x) + ui::px(28), hb0.y + ui::px(54));
    dl->AddRectFilled(hb0, hb1, ui::hex(ui::BG0, 0.78f), ui::px(9));
    ui::drawText(dl, ui::F.h3, ImVec2(hb0.x + ui::px(14), hb0.y + ui::px(8)), ui::hex(ui::TEXT), title);
    ui::drawText(dl, ui::F.small, ImVec2(hb0.x + ui::px(14), hb0.y + ui::px(31)), ui::hex(ui::TEXT2), sub);
    if (!a.race && (!narrow || a.recording)) {
        std::vector<std::pair<std::string, int>> arms; for (auto* tr : a.order) { bool f = false; for (auto& x : arms) if (x.first == tr->cond) { x.second++; f = true; } if (!f) arms.push_back({tr->cond, 1}); }
        float lw = 0; for (auto& x : arms) lw = std::max(lw, ui::textSize(ui::F.small, armStyle(x.first).label).x);
        const float most = mx.x - mn.x - ui::px(28); const bool count = lw + ui::px(70) <= most;                                             // escena angosta: sin la cuenta de corridas
        const float bw = std::min(most, lw + ui::px(count ? 70 : 44)), bh = ui::px(22) * arms.size() + ui::px(14);
        ImVec2 l0(mx.x - bw - ui::px(14), mn.y + ui::px(14)); if (l0.x < hb1.x + ui::px(8)) l0 = ImVec2(hb0.x, hb1.y + ui::px(8));       // y debajo del título
        dl->AddRectFilled(l0, ImVec2(l0.x + bw, l0.y + bh), ui::hex(ui::BG0, 0.78f), ui::px(9));
        for (size_t i = 0; i < arms.size(); i++) {
            const ArmStyle st = armStyle(arms[i].first); const float y = l0.y + ui::px(7) + ui::px(22) * i;
            ui::drawMarker(dl, ImVec2(l0.x + ui::px(16), y + ui::px(11)), ui::px(5), ui::rgbf(st.rgb), st.variant & 3);
            ui::drawText(dl, ui::F.small, ImVec2(l0.x + ui::px(30), y + ui::px(3)), ui::hex(ui::TEXT), ui::ellipsize(ui::F.small, st.label, bw - ui::px(count ? 60 : 38)));
            if (count) ui::drawTextRight(dl, ui::F.monoS, ImVec2(l0.x + bw - ui::px(12), y + ui::px(4)), ui::hex(ui::TEXT3), std::to_string(arms[i].second));
        }
    } else if (a.race) {
        // escala de la carrera: de la generación más antigua (violeta) a la última (amarillo)
        int g0 = 1 << 30, g1 = 0; for (auto* tr : a.order) { g0 = std::min(g0, tr->gen); g1 = std::max(g1, tr->gen); }
        const float bw = ui::px(210), bh = ui::px(44); ImVec2 l0(mx.x - bw - ui::px(14), mn.y + ui::px(14)); if (l0.x < hb1.x + ui::px(8)) l0 = ImVec2(hb0.x, hb1.y + ui::px(8));
        dl->AddRectFilled(l0, ImVec2(l0.x + bw, l0.y + bh), ui::hex(ui::BG0, 0.78f), ui::px(9));
        for (int i = 0; i < 40; i++) { float c[3]; genColor(i / 39.f, c); dl->AddRectFilled(ImVec2(l0.x + ui::px(14) + (bw - ui::px(28)) * i / 40.f, l0.y + ui::px(10)), ImVec2(l0.x + ui::px(14) + (bw - ui::px(28)) * (i + 1) / 40.f + 1, l0.y + ui::px(18)), ui::rgbf(c)); }
        ui::drawText(dl, ui::F.monoS, ImVec2(l0.x + ui::px(14), l0.y + ui::px(23)), ui::hex(ui::TEXT2), ui::fmt("g%d", g0)); ui::drawTextRight(dl, ui::F.monoS, ImVec2(l0.x + bw - ui::px(14), l0.y + ui::px(23)), ui::hex(ui::TEXT2), ui::fmt("g%d", g1));
    }
    if (a.job) { const ImVec2 c((mn.x + mx.x) * 0.5f, mx.y - ui::px(30)); const std::string s = ui::fmt("simulando %d de %d", a.job->progress.load(), a.job->total.load()); const ImVec2 ts = ui::textSize(ui::F.small, s);
        dl->AddRectFilled(ImVec2(c.x - ts.x * 0.5f - ui::px(30), c.y - ui::px(14)), ImVec2(c.x + ts.x * 0.5f + ui::px(16), c.y + ui::px(14)), ui::hex(ui::BG0, 0.85f), ui::px(14));
        ui::drawSpinner(dl, ImVec2(c.x - ts.x * 0.5f - ui::px(14), c.y), ui::px(6)); ui::drawTextCentered(dl, ui::F.small, c, ui::hex(ui::TEXT), s); }
    if (a.recording) { dl->AddCircleFilled(ImVec2(mn.x + ui::px(24), mx.y - ui::px(24)), ui::px(6), ui::hex(ui::CRIT)); }
    dl->PopClipRect();
}

static void viewerExample(App& a, int robot);          // en view_tabla.hpp: necesita la tabla
static void viewViewer(App& a, const Layout& L, bool scene_drawn) {
    sceneOverlay(a, L, scene_drawn);
    const float y0 = L.top, h = L.wh - L.top - L.status;
    if (!a.hasCamps()) {
        // sin campaña: paneles vacíos a los lados para mantener el marco
        ImGui::SetNextWindowPos(ImVec2(0, y0)); ImGui::SetNextWindowSize(ImVec2(L.left, h));
        ImGui::Begin("##vleft", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings);
        ui::caption("Corridas"); ui::text(ui::F.small, ui::TEXT3, a.camp_load ? "leyendo…" : "ninguna abierta");
        if (!a.camp_load) {          // por dónde empezar: un robot, o la lista de campañas
            const float bw = ImGui::GetContentRegionAvail().x; ui::vspace(12); ui::caption("Empieza por un robot"); ui::vspace(2);
            for (size_t i = 0; i < a.tb.T.robots.size(); i++) if (ui::button(("ex" + std::to_string(i)).c_str(), a.tb.T.robots[i].name, ui::BtnSecondary, ICON_FA_ROBOT, bw, true, ui::px(36))) { viewerExample(a, static_cast<int>(i)); break; }
            ui::vspace(2); ui::textWrapped(ui::F.small, ui::TEXT3, "Abre cinco corridas con la mezcla uniforme fija y cinco con el AOS sin estado, con recursos amplios.");
            ui::vspace(14); ui::caption("O elige otras corridas"); ui::vspace(2); if (ui::button("lib", "Ir a las campañas", ui::BtnGhost, ICON_FA_LAYER_GROUP, bw, true, ui::px(34))) { a.hop(View::Table); a.tb.part = 1; }
        }
        ImGui::End();
        ImGui::SetNextWindowPos(ImVec2(L.ww - L.right, y0)); ImGui::SetNextWindowSize(ImVec2(L.right, h));
        ImGui::Begin("##vinsp", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings); ImGui::End();
        ImGui::SetNextWindowPos(ImVec2(L.left, L.wh - L.status - L.timeline)); ImGui::SetNextWindowSize(ImVec2(L.ww - L.left - L.right, L.timeline));
        ImGui::Begin("##vtime", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings); ImGui::End();
        return;
    }
    viewerLeft(a, ImVec2(0, y0), ImVec2(L.left, h));
    viewerInspector(a, ImVec2(L.ww - L.right, y0), ImVec2(L.right, h), L);
    viewerTimeline(a, ImVec2(L.left, L.wh - L.status - L.timeline), ImVec2(L.ww - L.left - L.right, L.timeline));
}
