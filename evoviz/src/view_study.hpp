// evoviz: pantalla Estudio. Resumen de un estudio a partir del catálogo (no necesita descargar nada):
// puntaje de cada brazo contra la referencia con IC por remuestreo, curva reservada, dispersión por semilla,
// hallazgos y tabla de corridas. Para un estudio de Optuna: avance, valor por prueba y tasas encontradas.
#pragma once
#include "view_home.hpp"

struct StudyCol { int folder = 0; std::string env, label; Units units; };
struct ArmRow {
    std::string cond; ArmStyle st; double score = NAN; stats::CI ci;
    std::vector<double> mean, ratio, a12, pval, cv; std::vector<int> n; int runs = 0;
};
struct Finding { int level; std::string text; };
struct StudyTable {
    std::string key; std::vector<StudyCol> cols; std::vector<ArmRow> rows; std::string ref; bool arms_mode = true;
    std::vector<Finding> findings; int best = -1, above = 0, below = 0;
};

static const std::vector<double>& cellValues(const Cell& c, int metric) { return metric == 1 ? c.heldout : metric == 2 ? c.train : c.exam; }
static const char* metricName(int m) { return m == 1 ? "curva reservada final" : m == 2 ? "entrenamiento" : "examen"; }

static const StudyTable& studyTable(App& a, const Catalog& c, const StudyInfo& s) {
    static StudyTable T;
    const std::string key = c.machine + "/" + s.id + "/" + a.st_ref + "/" + std::to_string(a.st_metric) + "/" + std::to_string(c.generated);
    auto initShown = [&]() {
        if (a.st_shown_init) return;
        a.st_shown.clear(); int extra = 0;
        for (auto& r : T.rows) { if (r.cond == T.ref || r.st.reference) a.st_shown.insert(r.cond); else if (extra < 3) { a.st_shown.insert(r.cond); extra++; } }
        a.st_shown_init = true;
    };
    if (T.key == key) { initShown(); return T; }
    T = StudyTable(); T.key = key;
    std::vector<std::string> conds;
    for (int i : s.folders) {
        const FolderInfo& f = c.folders[i];
        for (auto& env : f.envs) { StudyCol col; col.folder = i; col.env = env; col.units = unitsFor(env); col.label = col.units.name; T.cols.push_back(col); }
        for (auto& k : f.conds) if (std::find(conds.begin(), conds.end(), k) == conds.end()) conds.push_back(k);
    }
    // si dos columnas comparten robot (variantes de configuración), se rotulan con la carpeta
    for (size_t i = 0; i < T.cols.size(); i++) for (size_t j = 0; j < T.cols.size(); j++) if (i != j && T.cols[i].label == T.cols[j].label) { T.cols[i].label = c.folders[T.cols[i].folder].name; break; }
    T.arms_mode = conds.size() >= 2;
    std::sort(conds.begin(), conds.end(), [](const std::string& x, const std::string& y) { return armOrder(x) < armOrder(y); });
    T.ref = a.st_ref;
    if (T.ref.empty() || std::find(conds.begin(), conds.end(), T.ref) == conds.end()) {
        T.ref = std::find(conds.begin(), conds.end(), s.ref) != conds.end() ? s.ref : conds.empty() ? "" : conds[0];
    }
    auto vals = [&](const StudyCol& col, const std::string& cond) {
        const Cell* cell = c.folders[col.folder].cell(col.env, cond);
        return cell ? stats::finite(cellValues(*cell, a.st_metric)) : std::vector<double>();
    };
    std::vector<std::vector<double>> refv; for (auto& col : T.cols) refv.push_back(vals(col, T.ref));
    for (auto& cond : conds) {
        ArmRow r; r.cond = cond; r.st = armStyle(cond);
        std::vector<std::vector<double>> av, rv;
        for (size_t k = 0; k < T.cols.size(); k++) {
            std::vector<double> v = vals(T.cols[k], cond);
            const double m = stats::mean(v), rm = stats::mean(refv[k]);
            r.mean.push_back(m); r.n.push_back(static_cast<int>(v.size())); r.runs += static_cast<int>(v.size());
            r.ratio.push_back(std::isfinite(m) && std::isfinite(rm) && rm != 0 ? m / rm : NAN);
            r.a12.push_back(stats::a12(v, refv[k])); r.pval.push_back(stats::mannWhitneyP(v, refv[k]));
            r.cv.push_back(v.size() > 1 && m != 0 ? stats::sd(v) / std::fabs(m) : NAN);
            if (!v.empty() && !refv[k].empty()) { av.push_back(v); rv.push_back(refv[k]); }
        }
        r.score = stats::ratioScore(av, rv);
        if (cond != T.ref && !av.empty()) r.ci = stats::bootRatio(av, rv, 1500); else if (cond == T.ref) { r.ci.lo = r.ci.hi = 1.0; }
        T.rows.push_back(std::move(r));
    }
    std::stable_sort(T.rows.begin(), T.rows.end(), [](const ArmRow& x, const ArmRow& y) { return (std::isfinite(x.score) ? x.score : -1) > (std::isfinite(y.score) ? y.score : -1); });
    // hallazgos
    std::vector<std::string> up, down; int unfinished = 0, stalled = 0, noexam = 0, overfit = 0, finished = 0; std::vector<std::string> noisy;
    for (size_t i = 0; i < T.rows.size(); i++) {
        const ArmRow& r = T.rows[i]; if (r.cond == T.ref || !std::isfinite(r.score)) continue;
        if (T.best < 0) T.best = static_cast<int>(i);
        if (std::isfinite(r.ci.lo) && r.ci.lo > 1.0) { up.push_back(r.st.label); T.above++; }
        if (std::isfinite(r.ci.hi) && r.ci.hi < 1.0) { down.push_back(r.st.label); T.below++; }
    }
    for (int i : s.folders) {
        const FolderInfo& f = c.folders[i]; stalled += f.n_stalled; unfinished += std::max(0, f.expected - f.n_done);
        for (auto& ekv : f.cells) for (auto& ckv : ekv.second) {
            const Cell& cell = ckv.second; std::vector<double> ex = stats::finite(cell.exam);
            for (size_t k = 0; k < cell.state.size(); k++) if (cell.state[k] == 'd') {
                finished++;
                if (k < cell.exam.size() && !std::isfinite(cell.exam[k])) noexam++;
                else if (k < cell.train.size() && k < cell.exam.size() && cell.exam[k] > 0 && cell.train[k] > 1.5 * cell.exam[k]) overfit++;
            }
            if (ex.size() >= 5) { const double m = stats::mean(ex); if (m > 0 && stats::sd(ex) / m > 0.5) noisy.push_back(armStyle(ckv.first).label + " en " + unitsFor(ekv.first).name); }
        }
    }
    auto join = [](const std::vector<std::string>& v, size_t mx = 5) { std::string o; for (size_t i = 0; i < v.size() && i < mx; i++) o += (i ? ", " : "") + v[i]; if (v.size() > mx) o += ui::fmt(" y %zu más", v.size() - mx); return o; };
    { std::vector<std::string> fin; for (int i : s.folders) if (c.folders[i].consolidated) fin.push_back(c.folders[i].name);
      if (!fin.empty()) T.findings.push_back({3, "Configuración consolidada de este estudio (la que usan las fases siguientes): " + join(fin, 8) + "."}); }
    if (T.arms_mode) {
        if (!up.empty()) T.findings.push_back({3, ui::fmt("%zu brazo%s con el IC entero sobre la referencia: ", up.size(), up.size() == 1 ? "" : "s") + join(up) + "."});
        if (!down.empty()) T.findings.push_back({2, ui::fmt("%zu brazo%s con el IC entero bajo la referencia: ", down.size(), down.size() == 1 ? "" : "s") + join(down) + "."});
        if (up.empty() && T.rows.size() > 1) T.findings.push_back({0, std::string("Ningún brazo se distingue de la referencia hacia arriba en ") + metricName(a.st_metric) + ": todos los IC 95 % incluyen 1.0 o quedan debajo."});
    }
    if (stalled) T.findings.push_back({1, ui::fmt("%d corridas detenidas sin terminar (no escriben hace más de 45 min): se cortaron o esperan reanudación.", stalled)});
    else if (unfinished) T.findings.push_back({0, ui::fmt("Faltan %d corridas para completar el estudio.", unfinished)});
    if (noexam) T.findings.push_back({1, ui::fmt("%d corridas terminadas no tienen examen (generalization.txt).", noexam)});
    if (finished > 0 && overfit * 5 >= finished) T.findings.push_back({1, ui::fmt("En %d de %d corridas el mejor fitness de entrenamiento supera 1.5× al examen: el entrenamiento (4 episodios) sobrestima; decidir siempre con el examen.", overfit, finished)});
    if (!noisy.empty()) T.findings.push_back({0, "Mucha dispersión entre semillas (cv > 0.5): " + join(noisy, 4) + ". Con pocas semillas la media es inestable."});
    if (T.findings.empty()) T.findings.push_back({3, "Sin observaciones: estudio completo y sin señales de alerta."});
    initShown();
    return T;
}

// Fondo de celda divergente: azul si supera a la referencia, rojo si queda debajo, neutro en 1.0
static ImU32 ratioTint(double ratio) {
    if (!std::isfinite(ratio)) return 0;
    const float d = static_cast<float>(std::max(-0.3, std::min(0.3, ratio - 1.0))) / 0.3f;
    return d >= 0 ? ui::hex(0x3987e5, 0.06f + 0.30f * d) : ui::hex(0xe66767, 0.06f + 0.30f * -d);
}

static void scoreTable(App& a, const Catalog& c, const StudyTable& T, float w) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float rowh = ui::px(30), x0 = ImGui::GetCursorScreenPos().x;
    const float c_tog = ui::px(26), c_arm = ui::px(178), c_sc = ui::px(84); const float c_col = ui::px(112);
    const size_t ncol = T.cols.size(); const float c_for = std::max(ui::px(120), w - c_tog - c_arm - c_sc - c_col * ncol - ui::px(8));
    const float xf = x0 + c_tog + c_arm + c_sc, xc = xf + c_for + ui::px(8);
    // escala del gráfico de bosque
    double lo = 0.8, hi = 1.2;
    for (auto& r : T.rows) { if (std::isfinite(r.ci.lo)) lo = std::min(lo, r.ci.lo); if (std::isfinite(r.ci.hi)) hi = std::max(hi, r.ci.hi); if (std::isfinite(r.score)) { lo = std::min(lo, r.score); hi = std::max(hi, r.score); } }
    lo = std::max(0.0, lo - 0.04); hi += 0.04;
    auto fx = [&](double v) { return xf + ui::px(8) + static_cast<float>((v - lo) / (hi - lo)) * (c_for - ui::px(16)); };
    // cabecera
    ImVec2 p = ImGui::GetCursorScreenPos();
    ui::drawText(dl, ui::F.tiny, ImVec2(x0 + c_tog, p.y + ui::px(4)), ui::hex(ui::TEXT3), "Brazo");
    ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 + c_tog + c_arm + c_sc - ui::px(22), p.y + ui::px(4)), ui::hex(ui::TEXT3), "Puntaje");
    ui::drawText(dl, ui::F.tiny, ImVec2(xf + ui::px(8), p.y + ui::px(4)), ui::hex(ui::TEXT3), "× referencia, IC 95 %");
    for (size_t k = 0; k < ncol; k++) ui::drawTextRight(dl, ui::F.tiny, ImVec2(xc + c_col * (k + 1) - ui::px(8), p.y + ui::px(4)), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.tiny, T.cols[k].label, c_col - ui::px(12)));
    ImGui::Dummy(ImVec2(w, ui::px(22)));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 0));       // filas pegadas: el alto total se calcula
    const float ytop = ImGui::GetCursorScreenPos().y, ybot = ytop + rowh * T.rows.size();
    for (double v : {0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0}) if (v > lo && v < hi) {
        dl->AddLine(ImVec2(fx(v), ytop), ImVec2(fx(v), ybot), ui::hex(v == 1.0 ? ui::TEXT3 : ui::LINE), v == 1.0 ? 1.5f : 1.f);
        ui::drawTextCentered(dl, ui::F.monoS, ImVec2(fx(v), ybot + ui::px(9)), ui::hex(ui::TEXT3), ui::fmt("%.1f", v));
    }
    for (size_t i = 0; i < T.rows.size(); i++) {
        const ArmRow& r = T.rows[i]; p = ImGui::GetCursorScreenPos(); const float cy = p.y + rowh * 0.5f;
        const bool is_ref = r.cond == T.ref; const ImU32 col = ui::rgbf(r.st.rgb);
        ImGui::PushID(r.cond.c_str());
        ImGui::InvisibleButton("row", ImVec2(w, rowh));
        const bool hov = ImGui::IsItemHovered(); const bool shown = a.st_shown.count(r.cond) > 0;
        if (ImGui::IsItemClicked()) { if (shown) a.st_shown.erase(r.cond); else a.st_shown.insert(r.cond); }
        if (hov) { dl->AddRectFilled(ImVec2(x0 - ui::px(6), p.y), ImVec2(x0 + w + ui::px(6), p.y + rowh), ui::hex(ui::BG3, 0.7f), ui::px(5)); ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); }
        if (i) dl->AddLine(ImVec2(x0, p.y), ImVec2(x0 + c_tog + c_arm + c_sc, p.y), ui::hex(ui::LINE));
        // marca de identidad: llena = se dibuja en las curvas
        const ImVec2 mc(x0 + ui::px(9), cy);
        if (shown) ui::drawMarker(dl, mc, ui::px(5), col, r.st.variant & 3); else dl->AddCircle(mc, ui::px(5), ui::hex(ui::TEXT4), 16, 1.5f);
        ui::drawText(dl, is_ref ? ui::F.bodyM : ui::F.body, ImVec2(x0 + c_tog, cy - ui::F.body->FontSize * 0.5f), ui::hex(shown ? ui::TEXT : ui::TEXT2), ui::ellipsize(ui::F.body, r.st.label, c_arm - ui::px(is_ref ? 44 : 8)));
        if (is_ref) ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 + c_tog + c_arm - ui::px(4), cy - ui::F.tiny->FontSize * 0.5f), ui::hex(ui::TEXT3), "REF.");
        if (std::isfinite(r.score)) {
            ui::drawTextRight(dl, ui::F.mono, ImVec2(x0 + c_tog + c_arm + c_sc - ui::px(22), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT), ui::fmt("%.3f", r.score));
            if (!is_ref && std::isfinite(r.ci.lo)) {
                if (r.ci.lo > 1.0) ui::drawText(dl, ui::F.small, ImVec2(x0 + c_tog + c_arm + c_sc - ui::px(17), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::GOOD), ICON_FA_CIRCLE_CHECK);
                else if (r.ci.hi < 1.0) ui::drawText(dl, ui::F.small, ImVec2(x0 + c_tog + c_arm + c_sc - ui::px(17), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::CRIT), ICON_FA_CIRCLE_XMARK);
                dl->AddLine(ImVec2(fx(r.ci.lo), cy), ImVec2(fx(r.ci.hi), cy), ui::rgbf(r.st.rgb, 0.75f), 2.f * ui::S);
                dl->AddLine(ImVec2(fx(r.ci.lo), cy - ui::px(4)), ImVec2(fx(r.ci.lo), cy + ui::px(4)), ui::rgbf(r.st.rgb, 0.75f), 1.5f);
                dl->AddLine(ImVec2(fx(r.ci.hi), cy - ui::px(4)), ImVec2(fx(r.ci.hi), cy + ui::px(4)), ui::rgbf(r.st.rgb, 0.75f), 1.5f);
            }
            dl->AddCircleFilled(ImVec2(fx(r.score), cy), ui::px(5.5f), ui::hex(ui::BG2), 16); ui::drawMarker(dl, ImVec2(fx(r.score), cy), ui::px(4.5f), col, r.st.variant & 3);
        } else ui::drawTextRight(dl, ui::F.mono, ImVec2(x0 + c_tog + c_arm + c_sc - ui::px(22), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT4), "–");
        for (size_t k = 0; k < ncol; k++) {
            const float cx = xc + c_col * k;
            if (!is_ref) if (ImU32 tint = ratioTint(r.ratio[k])) dl->AddRectFilled(ImVec2(cx + ui::px(3), p.y + ui::px(3)), ImVec2(cx + c_col - ui::px(3), p.y + rowh - ui::px(3)), tint, ui::px(4));
            if (r.n[k] > 0) {
                ui::drawTextRight(dl, ui::F.mono, ImVec2(cx + c_col - ui::px(48), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT), unitsText(r.mean[k], T.cols[k].units));
                ui::drawTextRight(dl, ui::F.monoS, ImVec2(cx + c_col - ui::px(8), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT2), is_ref ? ui::fmt("n%d", r.n[k]) : ui::fmt("×%.2f", r.ratio[k]));
            } else ui::drawTextRight(dl, ui::F.mono, ImVec2(cx + c_col - ui::px(8), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT4), "–");
        }
        if (hov) {
            std::string tip = r.st.label + "  (familia " + r.st.family + ")\n";
            if (is_ref) tip += "Brazo de referencia: los demás se miden contra su media por robot.\n";
            else if (std::isfinite(r.score)) tip += ui::fmt("Puntaje %.3f  ·  IC 95 %% [%.3f, %.3f]\n", r.score, r.ci.lo, r.ci.hi);
            for (size_t k = 0; k < ncol; k++) if (r.n[k] > 0) tip += ui::fmt("%s: %s, n %d, cv %.2f", T.cols[k].label.c_str(), unitsText(r.mean[k], T.cols[k].units).c_str(), r.n[k], r.cv[k]) + (is_ref ? "" : ui::fmt(", A12 %.2f, p %.3f", r.a12[k], r.pval[k])) + "\n";
            tip += "Clic: mostrar u ocultar en las curvas.";
            ui::tooltip(tip);
        }
        ImGui::PopID();
    }
    ImGui::PopStyleVar();
    ImGui::Dummy(ImVec2(w, ui::px(20)));
    (void)c;
}

static int markerOf(int variant) { static const int m[4] = {ImPlotMarker_Circle, ImPlotMarker_Square, ImPlotMarker_Diamond, ImPlotMarker_Up}; return m[variant & 3]; }

static void curvesPlot(App& a, const Catalog& c, const StudyTable& T, float h) {
    if (T.cols.empty()) return;
    a.st_col = std::max(0, std::min(a.st_col, static_cast<int>(T.cols.size()) - 1));
    const StudyCol& col = T.cols[a.st_col]; const FolderInfo& f = c.folders[col.folder];
    if (!T.arms_mode && !T.rows.empty()) {
        // una sola condición: se comparan las carpetas (variantes) del mismo robot; tono único, de claro a oscuro, la elegida más gruesa
        std::vector<size_t> ks; for (size_t k = 0; k < T.cols.size(); k++) if (T.cols[k].units.name == col.units.name) ks.push_back(k);
        std::string pre = c.folders[T.cols[ks[0]].folder].name;
        for (size_t k : ks) { const std::string& n = c.folders[T.cols[k].folder].name; size_t i = 0; while (i < pre.size() && i < n.size() && pre[i] == n[i]) i++; pre.resize(i); }
        static const unsigned ramp[5] = {0xcde2fb, 0x86b6ef, 0x3987e5, 0x256abf, 0x1c5cab};
        if (ui::beginPlot("##vcurves", ImVec2(-1, h))) {
            ImPlot::SetupAxes("generación", col.units.unit.empty() ? "fitness" : col.units.unit.c_str(), ImPlotAxisFlags_AutoFit, ImPlotAxisFlags_AutoFit);
            ImPlot::SetupLegend(ImPlotLocation_SouthEast, ImPlotLegendFlags_NoButtons);
            for (size_t j = 0; j < ks.size(); j++) {
                const StudyCol& cc = T.cols[ks[j]]; const FolderInfo& ff = c.folders[cc.folder]; const Cell* cell = ff.cell(cc.env, T.rows[0].cond); if (!cell || cell->curve_g.empty()) continue;
                std::vector<double> x, y; for (size_t i = 0; i < cell->curve_g.size(); i++) { x.push_back(cell->curve_g[i]); y.push_back(cell->curve_mean[i] / cc.units.div); }
                const unsigned colr = ramp[ks.size() > 1 ? j * 4 / (ks.size() - 1) : 2]; const bool sel = static_cast<int>(ks[j]) == a.st_col;
                std::string lab = ff.name.substr(pre.size()); if (lab.empty()) lab = ff.name;
                ImPlot::SetNextLineStyle(ui::hex4(colr), (sel ? 3.f : 1.8f) * ui::S); ImPlot::SetNextMarkerStyle(ImPlotMarker_Circle, (sel ? 4.5f : 3.f) * ui::S, ui::hex4(colr), 1.5f, ui::hex4(ui::BG2));
                ImPlot::PlotLine(lab.c_str(), x.data(), y.data(), static_cast<int>(x.size()));
            }
            ui::endPlot();
        }
        return;
    }
    struct Line { const ArmRow* r; std::vector<double> x, y; };
    std::vector<Line> lines;
    for (auto& r : T.rows) {
        if (T.arms_mode && !a.st_shown.count(r.cond)) continue;
        const Cell* cell = f.cell(col.env, r.cond); if (!cell || cell->curve_g.empty()) continue;
        Line l; l.r = &r; for (size_t i = 0; i < cell->curve_g.size(); i++) { l.x.push_back(cell->curve_g[i]); l.y.push_back(cell->curve_mean[i] / col.units.div); }
        lines.push_back(std::move(l));
    }
    if (lines.empty()) { ui::vspace(30); ui::text(ui::F.small, ui::TEXT3, "Sin curva reservada (test.csv) para esta selección."); return; }
    if (ui::beginPlot("##curves", ImVec2(-1, h))) {
        ImPlot::SetupAxes("generación", col.units.unit.empty() ? "fitness" : col.units.unit.c_str(), ImPlotAxisFlags_AutoFit, ImPlotAxisFlags_AutoFit);
        ImPlot::SetupLegend(ImPlotLocation_SouthEast, ImPlotLegendFlags_NoButtons);
        for (auto& l : lines) {
            const bool is_ref = l.r->cond == T.ref;
            ImPlot::SetNextLineStyle(ui::rgb4(l.r->st.rgb), (is_ref ? 2.8f : 2.f) * ui::S);
            ImPlot::SetNextMarkerStyle(markerOf(l.r->st.variant), 4.f * ui::S, ui::rgb4(l.r->st.rgb), 1.5f, ui::hex4(ui::BG2));
            ImPlot::PlotLine(l.r->st.label.c_str(), l.x.data(), l.y.data(), static_cast<int>(l.x.size()));
        }
        if (ImPlot::IsPlotHovered()) {                        // lectura al pasar el ratón: generación más cercana y valores de cada brazo
            const double mx = ImPlot::GetPlotMousePos().x; double gx = lines[0].x[0];
            for (auto& l : lines) for (double x : l.x) if (std::fabs(x - mx) < std::fabs(gx - mx)) gx = x;
            ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT3, 0.8f), 1.f); ImPlot::PlotInfLines("##cur", &gx, 1);
            std::vector<std::pair<double, const Line*>> at;
            for (auto& l : lines) for (size_t i = 0; i < l.x.size(); i++) if (l.x[i] == gx) at.push_back({l.y[i], &l});
            std::sort(at.begin(), at.end(), [](auto& x, auto& y) { return x.first > y.first; });
            ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(10), ui::px(8))); ImGui::BeginTooltip(); ImGui::PushFont(ui::F.small);
            ui::text(ui::F.smallM, ui::TEXT, ui::fmt("generación %.0f", gx));
            for (auto& kv : at) { ui::colorDot(ui::rgbf(kv.second->r->st.rgb), 4.f, kv.second->r->st.variant & 3); ImGui::SameLine(0, ui::px(6)); ImGui::TextUnformatted(kv.second->r->st.label.c_str()); ImGui::SameLine(ui::px(170)); ui::text(ui::F.mono, ui::TEXT, ui::fmt("%.2f %s", kv.first, col.units.unit.c_str())); }
            ImGui::PopFont(); ImGui::EndTooltip(); ImGui::PopStyleVar();
        }
        ui::endPlot();
    }
}

// Un punto por semilla y brazo, con la media marcada: muestra la dispersión que la tabla esconde
static void stripChart(App& a, const Catalog& c, const StudyTable& T, float w) {
    if (T.cols.empty()) return;
    const StudyCol& col = T.cols[std::max(0, std::min(a.st_col, static_cast<int>(T.cols.size()) - 1))]; const FolderInfo& f = c.folders[col.folder];
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float rowh = ui::px(24), x0 = ImGui::GetCursorScreenPos().x, lab = ui::px(170), rgt = ui::px(250);
    double lo = 1e300, hi = -1e300;
    for (auto& r : T.rows) if (const Cell* cell = f.cell(col.env, r.cond)) for (double v : stats::finite(cellValues(*cell, a.st_metric))) { lo = std::min(lo, v); hi = std::max(hi, v); }
    if (lo > hi) { ui::text(ui::F.small, ui::TEXT3, "Sin datos de esta medida."); return; }
    { const double pad = std::max((hi - lo) * 0.08, std::fabs(hi) * 0.02); hi += pad; lo = std::max(0.0, lo - pad); }
    const float px0 = x0 + lab, pw = w - lab - rgt;
    auto fx = [&](double v) { return px0 + static_cast<float>((v - lo) / (hi - lo)) * pw; };
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 0));
    const float ytop = ImGui::GetCursorScreenPos().y, ybot = ytop + rowh * T.rows.size();
    // rejilla con números redondos
    const double span = (hi - lo) / col.units.div; double step = std::pow(10.0, std::floor(std::log10(std::max(1e-9, span / 5)))); if (span / step > 10) step *= 2; if (span / step > 10) step *= 2.5;
    for (double v = std::ceil(lo / col.units.div / step) * step; v <= hi / col.units.div; v += step) {
        const float x = fx(v * col.units.div); dl->AddLine(ImVec2(x, ytop), ImVec2(x, ybot), ui::hex(ui::LINE));
        ui::drawTextCentered(dl, ui::F.monoS, ImVec2(x, ybot + ui::px(9)), ui::hex(ui::TEXT3), ui::fmt(step < 1 ? "%.1f" : "%.0f", v));
    }
    const Cell* refc = f.cell(col.env, T.ref); const double refm = refc ? stats::mean(stats::finite(cellValues(*refc, a.st_metric))) : NAN;
    if (std::isfinite(refm)) for (float y = ytop; y < ybot; y += ui::px(7)) dl->AddLine(ImVec2(fx(refm), y), ImVec2(fx(refm), std::min(ybot, y + ui::px(4))), ui::hex(ui::TEXT2), 1.5f);
    for (size_t i = 0; i < T.rows.size(); i++) {
        const ArmRow& r = T.rows[i]; const ImVec2 p = ImGui::GetCursorScreenPos(); const float cy = p.y + rowh * 0.5f;
        ImGui::Dummy(ImVec2(w, rowh));
        if (i % 2) dl->AddRectFilled(ImVec2(x0, p.y), ImVec2(x0 + w, p.y + rowh), ui::hex(0xffffff, 0.015f));
        ui::drawMarker(dl, ImVec2(x0 + ui::px(8), cy), ui::px(4.5f), ui::rgbf(r.st.rgb), r.st.variant & 3);
        ui::drawText(dl, ui::F.small, ImVec2(x0 + ui::px(22), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.small, r.st.label, lab - ui::px(28)));
        const Cell* cell = f.cell(col.env, r.cond); if (!cell) continue;
        const std::vector<double>& raw = cellValues(*cell, a.st_metric); std::vector<double> v = stats::finite(raw);
        if (v.empty()) continue;
        for (size_t k = 0; k < raw.size(); k++) {
            if (!std::isfinite(raw[k])) continue;
            const ImVec2 pt(fx(raw[k]), cy);
            dl->AddCircleFilled(pt, ui::px(4.f), ui::rgbf(r.st.rgb, 0.80f), 12); dl->AddCircle(pt, ui::px(4.f), ui::hex(ui::BG2), 12, 1.f);
            if (ImGui::IsMouseHoveringRect(ImVec2(pt.x - ui::px(5), pt.y - ui::px(6)), ImVec2(pt.x + ui::px(5), pt.y + ui::px(6))) && ImGui::IsWindowHovered()) {
                dl->AddCircle(pt, ui::px(6.f), ui::hex(ui::TEXT), 16, 1.5f);
                ImGui::BeginTooltip(); ui::text(ui::F.small, ui::TEXT, ui::fmt("%s · semilla %d: %s", r.st.label.c_str(), k < cell->seeds.size() ? cell->seeds[k] : 0, unitsText(raw[k], col.units).c_str())); ImGui::EndTooltip();
            }
        }
        const double m = stats::mean(v);
        dl->AddLine(ImVec2(fx(m), cy - ui::px(9)), ImVec2(fx(m), cy + ui::px(9)), ui::hex(ui::TEXT), 2.f * ui::S);
        const size_t k = &col - &T.cols[0];
        std::string info = ui::fmt("%s  cv %.2f", unitsText(m, col.units).c_str(), v.size() > 1 && m != 0 ? stats::sd(v) / std::fabs(m) : 0.0);
        if (r.cond != T.ref && k < r.a12.size() && std::isfinite(r.a12[k])) info += ui::fmt("  A12 %.2f  p %.3f", r.a12[k], r.pval[k]);
        ui::drawText(dl, ui::F.monoS, ImVec2(px0 + pw + ui::px(12), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT2), info);
    }
    ImGui::PopStyleVar();
    ImGui::Dummy(ImVec2(w, ui::px(22)));
}

static void runsTable(App& a, const Catalog& c, const StudyInfo& s, float h) {
    struct Row { const FolderInfo* f; std::string env, cond; int seed, gen; char state; double exam, held, train; int neurons, conns; };
    static std::vector<Row> rows; static std::string key;
    const std::string k = c.machine + "/" + s.id + "/" + std::to_string(c.generated);
    if (key != k) {
        key = k; rows.clear();
        for (int i : s.folders) { const FolderInfo& f = c.folders[i];
            for (auto& ekv : f.cells) for (auto& ckv : ekv.second) { const Cell& cell = ckv.second;
                for (size_t j = 0; j < cell.seeds.size(); j++) rows.push_back({&f, ekv.first, ckv.first, cell.seeds[j], j < cell.gen.size() ? cell.gen[j] : -1, j < cell.state.size() ? cell.state[j] : '?',
                    j < cell.exam.size() ? cell.exam[j] : NAN, j < cell.heldout.size() ? cell.heldout[j] : NAN, j < cell.train.size() ? cell.train[j] : NAN, j < cell.neurons.size() ? cell.neurons[j] : -1, j < cell.conns.size() ? cell.conns[j] : -1}); } }
    }
    ImGui::PushFont(ui::F.small);
    if (ImGui::BeginTable("runs", 10, ImGuiTableFlags_Sortable | ImGuiTableFlags_ScrollY | ImGuiTableFlags_RowBg | ImGuiTableFlags_SizingStretchProp | ImGuiTableFlags_BordersInnerH, ImVec2(0, h))) {
        ImGui::TableSetupScrollFreeze(0, 1);
        ImGui::TableSetupColumn("Brazo", ImGuiTableColumnFlags_WidthStretch, 2.2f); ImGui::TableSetupColumn("Robot", ImGuiTableColumnFlags_WidthStretch, 1.6f); ImGui::TableSetupColumn("Semilla", ImGuiTableColumnFlags_WidthStretch, 0.9f);
        ImGui::TableSetupColumn("Estado", ImGuiTableColumnFlags_WidthStretch, 1.2f); ImGui::TableSetupColumn("Gen.", ImGuiTableColumnFlags_WidthStretch, 0.8f);
        ImGui::TableSetupColumn("Examen", ImGuiTableColumnFlags_WidthStretch | ImGuiTableColumnFlags_PreferSortDescending, 1.1f); ImGui::TableSetupColumn("Reservada", ImGuiTableColumnFlags_WidthStretch | ImGuiTableColumnFlags_PreferSortDescending, 1.1f);
        ImGui::TableSetupColumn("Entren.", ImGuiTableColumnFlags_WidthStretch | ImGuiTableColumnFlags_PreferSortDescending, 1.1f); ImGui::TableSetupColumn("Neuronas", ImGuiTableColumnFlags_WidthStretch, 0.9f); ImGui::TableSetupColumn("Conex.", ImGuiTableColumnFlags_WidthStretch, 0.9f);
        ImGui::TableHeadersRow();
        if (ImGuiTableSortSpecs* sp = ImGui::TableGetSortSpecs()) if (sp->SpecsDirty && sp->SpecsCount > 0) {
            const int col = sp->Specs[0].ColumnIndex; const bool asc = sp->Specs[0].SortDirection == ImGuiSortDirection_Ascending;
            auto nz = [](double v) { return std::isfinite(v) ? v : -1e300; };
            std::stable_sort(rows.begin(), rows.end(), [&](const Row& x, const Row& y) {
                double u = 0, v = 0;
                switch (col) {
                    case 0: return asc ? x.cond < y.cond : x.cond > y.cond;
                    case 1: return asc ? x.env < y.env : x.env > y.env;
                    case 2: u = x.seed; v = y.seed; break; case 3: u = x.state; v = y.state; break; case 4: u = x.gen; v = y.gen; break;
                    case 5: u = nz(x.exam / unitsFor(x.env).div); v = nz(y.exam / unitsFor(y.env).div); break; case 6: u = nz(x.held); v = nz(y.held); break; case 7: u = nz(x.train); v = nz(y.train); break;
                    case 8: u = x.neurons; v = y.neurons; break; default: u = x.conns; v = y.conns; break;
                }
                return asc ? u < v : u > v; });
            sp->SpecsDirty = false;
        }
        ImGuiListClipper clip; clip.Begin(static_cast<int>(rows.size()));
        while (clip.Step()) for (int i = clip.DisplayStart; i < clip.DisplayEnd; i++) {
            const Row& r = rows[i]; const Units u = unitsFor(r.env); const ArmStyle st = armStyle(r.cond);
            ImGui::TableNextRow(); ImGui::TableNextColumn();
            ui::colorDot(ui::rgbf(st.rgb), 4.f, st.variant & 3); ImGui::SameLine(0, ui::px(6));
            if (ImGui::Selectable((st.label + "##" + std::to_string(i)).c_str(), false, ImGuiSelectableFlags_SpanAllColumns | ImGuiSelectableFlags_AllowDoubleClick) && ImGui::IsMouseDoubleClicked(0)) a.openFolders({{c.machine, r.f->name}}, r.f->name);
            ImGui::TableNextColumn(); ImGui::TextUnformatted(u.name.c_str());
            ImGui::TableNextColumn(); ImGui::Text("%d", r.seed);
            ImGui::TableNextColumn();
            if (r.state == 'd') ui::text(ui::F.small, ui::TEXT2, "terminada"); else if (r.state == 'r') ui::text(ui::F.small, 0x8fbdf3, ICON_FA_PERSON_RUNNING "  corriendo"); else ui::text(ui::F.small, ui::WARN, ICON_FA_TRIANGLE_EXCLAMATION "  detenida");
            ImGui::TableNextColumn(); ImGui::Text("%d", r.gen);
            ImGui::TableNextColumn(); ui::text(ui::F.monoS, ui::TEXT, unitsText(r.exam, u));
            ImGui::TableNextColumn(); ui::text(ui::F.monoS, ui::TEXT2, unitsText(r.held, u));
            ImGui::TableNextColumn(); const bool over = std::isfinite(r.exam) && r.exam > 0 && r.train > 1.5 * r.exam; ui::text(ui::F.monoS, over ? ui::WARN : ui::TEXT2, unitsText(r.train, u));
            ImGui::TableNextColumn(); if (r.neurons >= 0) ImGui::Text("%d", r.neurons);
            ImGui::TableNextColumn(); if (r.conns >= 0) ImGui::Text("%d", r.conns);
        }
        ImGui::EndTable();
    }
    ImGui::PopFont();
}

static Units robotUnits(const std::string& robot) { return unitsFor("mj" + robot + (robot == "hopper" || robot == "walker" || robot == "ant" ? "_h0" : "")); }

static void optunaCard(const OptunaInfo& o, float w) {
    const std::string robot = o.name.substr(o.name.rfind('_') == std::string::npos ? 0 : o.name.rfind('_') + 1); const Units u = robotUnits(robot);
    CardScope card(w);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float x0 = card.x0(), iw = card.inner();
    ui::text(ui::F.h3, ui::TEXT, robotName(robot)); ImGui::SameLine(0, ui::px(10)); ui::text(ui::F.monoS, ui::TEXT3, o.name);
    const int running = o.count("RUNNING");
    ImGui::SetCursorScreenPos(ImVec2(x0, ImGui::GetCursorScreenPos().y));
    if (running) ui::chipInfo(ui::fmt("En curso  %d/%d", o.done, o.target), ICON_FA_PERSON_RUNNING); else if (o.done >= o.target) ui::chipGood(ui::fmt("Terminado  %d/%d", o.done, o.target)); else ui::chipWarn(ui::fmt("Detenido  %d/%d", o.done, o.target));
    ImGui::SameLine(0, ui::px(6)); ui::chip(ui::fmt("%d completas", o.count("COMPLETE")));
    if (o.count("PRUNED")) { ImGui::SameLine(0, ui::px(6)); ui::chip(ui::fmt("%d podadas", o.count("PRUNED"))); }
    if (o.count("FAIL")) { ImGui::SameLine(0, ui::px(6)); ui::chipCrit(ui::fmt("%d fallidas", o.count("FAIL"))); }
    if (running && o.eta_s > 0) { ImGui::SameLine(0, ui::px(10)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(2)); ui::text(ui::F.small, ui::TEXT3, ui::fmt("%.1f pruebas por hora · fin estimado en %s", o.rate_h, humanDuration(o.eta_s).c_str())); }
    if (!o.error.empty()) ui::banner("No se pudo leer el estudio: " + o.error, 1);
    ui::vspace(4);
    const OptunaTrial *best = o.trial(o.best), *t0 = o.trial(0), *t1 = o.trial(1);
    const float left = iw * 0.56f, top = ImGui::GetCursorScreenPos().y;
    // valor por prueba
    std::vector<double> xs, ys, bx, by, px_, py_; double run = -1e300;
    for (auto& t : o.trials) {
        if (t.state == "COMPLETE" && t.has_value) { xs.push_back(t.n); ys.push_back(t.value / u.div); run = std::max(run, t.value / u.div); bx.push_back(t.n); by.push_back(run); }
        else if (t.state == "PRUNED" && !t.inter.empty()) { px_.push_back(t.n); py_.push_back(t.inter.back().second / u.div); }
    }
    ImGui::SetCursorScreenPos(ImVec2(x0, top));
    const float plot_h = ui::px(320);
    ImGui::BeginChild("plot", ImVec2(left, plot_h), false, ImGuiWindowFlags_NoScrollbar);
    if (ui::beginPlot("##opt", ImVec2(-1, -1))) {
        double ylo = 1e300, yhi = -1e300, xhi = 1;
        for (double v : ys) { ylo = std::min(ylo, v); yhi = std::max(yhi, v); }
        for (double v : py_) { ylo = std::min(ylo, v); yhi = std::max(yhi, v); }
        for (auto& t : o.trials) xhi = std::max(xhi, static_cast<double>(t.n));
        if (ylo > yhi) { ylo = 0; yhi = 1; }
        const double ypad = std::max(1e-6, (yhi - ylo) * 0.08);
        ImPlot::SetupAxes("prueba", u.unit.empty() ? "valor" : (std::string("curva reservada (") + u.unit + ")").c_str());
        ImPlot::SetupAxisLimits(ImAxis_X1, -1.0, xhi + 1.5, ImPlotCond_Always); ImPlot::SetupAxisLimits(ImAxis_Y1, ylo - ypad, yhi + ypad, ImPlotCond_Always);
        ImPlot::SetupLegend(ImPlotLocation_North, ImPlotLegendFlags_Outside | ImPlotLegendFlags_Horizontal | ImPlotLegendFlags_NoButtons);
        if (t0 && t0->has_value) { double v = t0->value / u.div; ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT2), 1.5f); ImPlot::PlotInfLines("tasas por defecto", &v, 1, ImPlotInfLinesFlags_Horizontal); }
        if (t1 && t1->has_value) { double v = t1->value / u.div; ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT4), 1.5f); ImPlot::PlotInfLines("1/11", &v, 1, ImPlotInfLinesFlags_Horizontal); }
        if (!bx.empty()) { bx.push_back(xhi + 1.0); by.push_back(by.back()); ImPlot::SetNextLineStyle(ui::hex4(ui::ACCENT_HI), 2.f * ui::S); ImPlot::PlotStairs("mejor hasta ahora", bx.data(), by.data(), static_cast<int>(bx.size())); }
        if (!px_.empty()) { ImPlot::SetNextLineStyle(ui::hex4(ui::TEXT3)); ImPlot::SetNextMarkerStyle(ImPlotMarker_Cross, 4.f * ui::S, ui::hex4(ui::TEXT3), 1.5f, ui::hex4(ui::TEXT3)); ImPlot::PlotScatter("podadas (último valor)", px_.data(), py_.data(), static_cast<int>(px_.size())); }
        if (!xs.empty()) { ImPlot::SetNextLineStyle(ui::hex4(ui::ACCENT)); ImPlot::SetNextMarkerStyle(ImPlotMarker_Circle, 4.f * ui::S, ui::hex4(ui::ACCENT), 1.5f, ui::hex4(ui::BG2)); ImPlot::PlotScatter("pruebas completas", xs.data(), ys.data(), static_cast<int>(xs.size())); }
        if (ImPlot::IsPlotHovered()) {          // prueba más cercana al ratón
            const ImPlotPoint mp = ImPlot::GetPlotMousePos(); const OptunaTrial* near = nullptr; double bd = 1e300;
            for (auto& t : o.trials) if (t.state == "COMPLETE" && t.has_value) { const ImVec2 q = ImPlot::PlotToPixels(t.n, t.value / u.div), m = ImPlot::PlotToPixels(mp.x, mp.y); const double d = std::hypot(q.x - m.x, q.y - m.y); if (d < bd) { bd = d; near = &t; } }
            if (near && bd < ui::px(14)) { ImGui::BeginTooltip(); ui::text(ui::F.smallM, ui::TEXT, ui::fmt("prueba %d: %s", near->n, unitsText(near->value, u).c_str()));
                for (size_t i = 0; i < o.ops.size() && i < near->rates.size(); i++) ui::text(ui::F.monoS, ui::TEXT2, ui::fmt("%-13s %.3f", o.ops[i].c_str(), near->rates[i]));
                ImGui::EndTooltip(); }
        }
        ui::endPlot();
    }
    ImGui::EndChild();
    // tasas: mejor prueba contra las tasas por defecto
    const float rx = x0 + left + ui::px(24), rw = iw - left - ui::px(24);
    ImGui::SetCursorScreenPos(ImVec2(rx, top));
    ImGui::BeginGroup();
    if (best) {
        std::string head = ui::fmt("Mejor: prueba %d  ·  %s", best->n, unitsText(best->value, u).c_str());
        if (t0 && t0->has_value && best->n != 0) head += ui::fmt("  (×%.2f sobre las tasas por defecto)", best->value / t0->value);
        ui::text(ui::F.smallM, ui::TEXT, head);
        if (best->n == 0) ui::text(ui::F.small, ui::TEXT3, "Hasta ahora nada supera a las tasas por defecto.");
        ui::vspace(2);
        double mx = 0.05; for (double v : best->rates) mx = std::max(mx, v); if (t0) for (double v : t0->rates) mx = std::max(mx, v);
        const float name_w = ui::px(96), bar_w = rw - name_w - ui::px(118), rowh = ui::px(21);
        for (size_t i = 0; i < o.ops.size(); i++) {
            const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::Dummy(ImVec2(rw, rowh));
            ui::drawText(dl, ui::F.monoS, ImVec2(p.x, p.y + ui::px(2)), ui::hex(ui::TEXT2), o.ops[i]);
            const double d = t0 && i < t0->rates.size() ? t0->rates[i] : 0.0, b = i < best->rates.size() ? best->rates[i] : 0.0;
            const float xb0 = p.x + name_w;
            dl->AddRectFilled(ImVec2(xb0, p.y + ui::px(3)), ImVec2(xb0 + bar_w * static_cast<float>(d / mx), p.y + ui::px(8)), ui::hex(ui::TEXT4), ui::px(2));
            dl->AddRectFilled(ImVec2(xb0, p.y + ui::px(10)), ImVec2(xb0 + bar_w * static_cast<float>(b / mx), p.y + ui::px(15)), ui::hex(ui::ACCENT), ui::px(2));
            ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + rw, p.y + ui::px(2)), ui::hex(ui::TEXT), ui::fmt("%.3f", b));
            if (b <= 0.0051) ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + rw - ui::px(50), p.y + ui::px(4)), ui::hex(ui::WARN), ICON_FA_TRIANGLE_EXCLAMATION " Piso");
        }
        ui::vspace(2);
        const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::Dummy(ImVec2(rw, ui::px(16)));
        dl->AddRectFilled(ImVec2(p.x, p.y + ui::px(5)), ImVec2(p.x + ui::px(14), p.y + ui::px(10)), ui::hex(ui::ACCENT), ui::px(2)); ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(20), p.y), ui::hex(ui::TEXT3), "mejor prueba");
        dl->AddRectFilled(ImVec2(p.x + ui::px(120), p.y + ui::px(5)), ImVec2(p.x + ui::px(134), p.y + ui::px(10)), ui::hex(ui::TEXT4), ui::px(2)); ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(140), p.y), ui::hex(ui::TEXT3), "tasas por defecto");
    } else ui::text(ui::F.small, ui::TEXT3, "Aún no hay pruebas completas.");
    ImGui::EndGroup();
    ImGui::SetCursorScreenPos(ImVec2(x0, std::max(ImGui::GetItemRectMax().y, top + plot_h)));
    ImGui::Dummy(ImVec2(iw, 0));
    card.end();
}

static void viewStudy(App& a, ImVec2 pos, ImVec2 size) {
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size);
    ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(28), ui::px(20)));
    ImGui::Begin("##study", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus);
    const Catalog* c = a.stCatalog(); const StudyInfo* s = a.stStudy();
    if (!c || !s) {
        ui::emptyState(ICON_FA_CHART_LINE, "Elige un estudio", "En la Biblioteca, pulsa Resumen en cualquier estudio para ver sus resultados aquí.", 120);
        ui::vspace(16); ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (ImGui::GetContentRegionAvail().x - ui::px(170)) * 0.5f);
        if (ui::button("gohome", "Ir a la Biblioteca", ui::BtnPrimary, ICON_FA_LAYER_GROUP, ui::px(170), true, ui::px(34))) a.view = View::Home;
        ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor(); return;
    }
    const float W = std::min(ImGui::GetContentRegionAvail().x - ui::px(4), ui::px(1400));
    const StudyTotals t = studyTotals(*c, *s);
    // ---- cabecera
    if (ui::button("back", "Biblioteca", ui::BtnGhost, ICON_FA_ARROW_LEFT)) a.view = View::Home;
    const ImVec2 hp = ImGui::GetCursorScreenPos();
    ui::text(ui::F.h1, ui::TEXT, s->title);
    {   // acciones a la derecha del título
        std::vector<std::pair<std::string, std::string>> items; for (int i : s->folders) items.push_back({c->machine, c->folders[i].name});
        if (!items.empty()) {
            const bool all_local = t.local == static_cast<int>(s->folders.size());
            const float wb = all_local ? ui::px(120) : ui::px(210);
            ImGui::SetCursorScreenPos(ImVec2(hp.x + W - wb, hp.y + ui::px(2)));
            if (ui::button("open", all_local ? "Ver robots" : "Descargar y ver · " + humanBytes(t.bytes), ui::BtnPrimary, all_local ? ICON_FA_PLAY : ICON_FA_DOWNLOAD, wb, true, ui::px(32))) a.openFolders(items, s->title);
        }
    }
    ImGui::SetCursorScreenPos(ImVec2(hp.x, hp.y + ui::px(36)));
    ui::chip(s->phase, ui::TEXT2, ui::BG3, ICON_FA_FLASK); ImGui::SameLine(0, ui::px(6)); ui::chip(c->machine, ui::TEXT2, ui::BG3, ICON_FA_SERVER); ImGui::SameLine(0, ui::px(6));
    stateChip(t.done, t.expected, t.running, t.stalled);
    ImGui::SameLine(0, ui::px(10)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + ui::px(2)); ui::text(ui::F.small, ui::TEXT3, "catálogo de " + humanAgo(nowUnix() - c->generated));
    if (!s->desc.empty()) { ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + std::min(W, ui::px(980))); ui::textWrapped(ui::F.body, ui::TEXT2, s->desc); ImGui::PopTextWrapPos(); }
    ui::vspace(6);

    if (s->kind == "optuna" || s->folders.empty()) {
        if (s->optuna.empty()) ui::emptyState(ICON_FA_FLASK, "Sin datos", "Este estudio no tiene corridas en el catálogo.", 60);
        for (int i : s->optuna) { ImGui::PushID(i); optunaCard(c->optuna[i], W); ImGui::PopID(); }
        ui::vspace(20); ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor(); return;
    }

    const StudyTable& T = studyTable(a, *c, *s);
    if (T.cols.empty() || T.rows.empty()) { ui::emptyState(ICON_FA_FLASK, "Sin corridas", "Este estudio todavía no tiene corridas con datos.", 60); ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor(); return; }
    // ---- cifras
    {
        const float gap = ui::px(12), tw = (W - gap * 4) / 5, th = ui::px(118);
        auto tile = [&](const char* id, const std::string& label, const std::string& value, const std::string& sub, unsigned col = ui::TEXT, float bar = -1.f) {
            ui::beginCard(id, ImVec2(tw, th), ui::BG2, 14, ImGuiWindowFlags_NoScrollbar);
            ui::kpi(label, value, sub, col);
            if (bar >= 0) { ImGui::SetCursorPosY(th - ui::px(13)); ui::progressBar(bar, tw - ui::px(28), ui::px(4), t.running ? ui::ACCENT : ui::GOOD); }
            ui::endCard();
        };
        tile("k1", "Corridas", ui::fmt("%d / %d", t.done, t.expected), t.running ? ui::fmt("%d corriendo", t.running) : t.stalled ? ui::fmt("%d detenidas", t.stalled) : "todas terminadas", ui::TEXT, t.expected ? static_cast<float>(t.done) / t.expected : 0.f);
        ImGui::SameLine(0, gap);
        int seeds = 0, gens = 0; for (int i : s->folders) { seeds = std::max<int>(seeds, static_cast<int>(c->folders[i].seeds.size())); gens = std::max(gens, c->folders[i].gens); }
        tile("k2", "Diseño", ui::fmt("%zu × %d", t.conds.size(), seeds), ui::fmt("brazos × semillas · %d generaciones", gens)); ImGui::SameLine(0, gap);
        if (T.arms_mode && T.best >= 0) {
            const ArmRow& b = T.rows[T.best];
            tile("k3", "Mejor brazo", ui::fmt("×%.2f", b.score), ui::ellipsize(ui::F.small, b.st.label + ui::fmt("  ·  IC [%.2f, %.2f]", b.ci.lo, b.ci.hi), tw - ui::px(30))); ImGui::SameLine(0, gap);
            tile("k4", "Sobre la referencia", ui::fmt("%d de %zu", T.above, T.rows.size() - 1), "brazos con el IC entero sobre 1.0", T.above ? 0x7fd97f : ui::TEXT); ImGui::SameLine(0, gap);
            tile("k5", "Bajo la referencia", ui::fmt("%d de %zu", T.below, T.rows.size() - 1), "brazos con el IC entero bajo 1.0", T.below ? 0xf0908c : ui::TEXT);
        } else {
            double best = -1e300; std::string who;
            for (auto& r : T.rows) for (size_t k = 0; k < r.mean.size(); k++) if (std::isfinite(r.mean[k]) && r.mean[k] / T.cols[k].units.div > best) { best = r.mean[k] / T.cols[k].units.div; who = T.cols[k].label; }
            tile("k3", "Robots", ui::fmt("%zu", t.robots.size()), ui::ellipsize(ui::F.small, joinRobots(std::vector<std::string>(t.robots.begin(), t.robots.end())), tw - ui::px(30))); ImGui::SameLine(0, gap);
            tile("k4", "Carpetas", ui::fmt("%zu", s->folders.size()), "variantes de configuración"); ImGui::SameLine(0, gap);
            tile("k5", "En este equipo", ui::fmt("%d de %zu", t.local, s->folders.size()), t.local ? humanBytes(t.local_bytes) + " descargados" : "nada descargado");
        }
    }
    ui::vspace(6);
    static const char* metrics[] = {"Examen", "Reservada", "Entrenamiento"};
    std::vector<const char*> col_names; for (auto& col : T.cols) col_names.push_back(col.label.c_str());

    if (T.arms_mode) {
        // ---- puntaje (izquierda) y curvas (derecha)
        const float gap = ui::px(14), lw = std::floor(W * 0.60f), rw = W - lw - gap;
        const float body_h = std::max(ui::px(340), ui::px(30) * T.rows.size() + ui::px(150));
        ui::beginCard("score", ImVec2(lw, body_h), ui::BG2, 16, ImGuiWindowFlags_NoScrollbar);
        ui::sectionTitle("Puntaje por brazo");
        ImGui::SameLine(lw - ui::px(16) - ui::px(500));
        ui::segmented("metric", metrics, 3, &a.st_metric); ImGui::SameLine(0, ui::px(12));
        ImGui::SetNextItemWidth(ui::px(190)); ImGui::PushFont(ui::F.small);
        if (ImGui::BeginCombo("##ref", ("referencia: " + armStyle(T.ref).label).c_str())) {
            for (auto& r : T.rows) if (ImGui::Selectable(r.st.label.c_str(), r.cond == T.ref)) { a.st_ref = r.cond; }
            ImGui::EndCombo();
        }
        ImGui::PopFont();
        ui::text(ui::F.small, ui::TEXT3, std::string("media entre robots de (") + metricName(a.st_metric) + " del brazo / " + metricName(a.st_metric) + " de la referencia); IC por remuestreo de semillas");
        ui::vspace(2);
        scoreTable(a, *c, T, lw - ui::px(32));
        ui::endCard();
        ImGui::SameLine(0, gap);
        ui::beginCard("curves", ImVec2(rw, body_h), ui::BG2, 16, ImGuiWindowFlags_NoScrollbar);
        ui::sectionTitle("Curva reservada", "episodios no vistos");
        if (col_names.size() > 1) ui::segmented("col", col_names.data(), static_cast<int>(col_names.size()), &a.st_col, std::min(rw - ui::px(32), ui::px(118) * col_names.size()));
        curvesPlot(a, *c, T, body_h - ui::px(col_names.size() > 1 ? 112 : 76));
        ui::endCard();
        // ---- hallazgos y dispersión
        ui::vspace(2);
        const float sh = std::max(ui::px(250), ui::px(24) * T.rows.size() + ui::px(96));
        ui::beginCard("strip", ImVec2(lw, sh), ui::BG2, 16, ImGuiWindowFlags_NoScrollbar);
        ui::sectionTitle("Dispersión por semilla", (std::string(metricName(a.st_metric)) + " · " + T.cols[std::max(0, std::min(a.st_col, static_cast<int>(T.cols.size()) - 1))].label + " · línea blanca = media, punteada = media de la referencia").c_str());
        ui::vspace(4);
        stripChart(a, *c, T, lw - ui::px(32));
        ui::endCard();
        ImGui::SameLine(0, gap);
        ui::beginCard("find", ImVec2(rw, sh), ui::BG2, 16);
        ui::sectionTitle("Lectura"); ui::vspace(2);
        for (auto& f : T.findings) { ui::banner(f.text, f.level); ui::vspace(2); }
        ui::endCard();
    } else {
        // ---- una sola condición: comparar carpetas (variantes de configuración) por robot
        const float gap = ui::px(14), lw = std::floor(W * 0.60f), rw = W - lw - gap, body_h = ui::px(420);
        ui::beginCard("variants", ImVec2(lw, body_h), ui::BG2, 16);
        ui::sectionTitle("Variantes por robot", std::string(metricName(a.st_metric)) + " · media e intervalo de las semillas");
        ImGui::SameLine(lw - ui::px(16) - ui::px(290)); ui::segmented("metric", metrics, 3, &a.st_metric);
        ui::vspace(4);
        ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x, rowh = ui::px(28);
        std::map<std::string, double> best_of; const ArmRow* r = T.rows.empty() ? nullptr : &T.rows[0];
        if (r) for (size_t k = 0; k < T.cols.size(); k++) if (std::isfinite(r->mean[k])) { double& b = best_of[T.cols[k].units.name]; b = std::max(b, r->mean[k]); }
        std::string last_robot;
        if (r) for (size_t k = 0; k < T.cols.size(); k++) {
            const StudyCol& col = T.cols[k]; const FolderInfo& f = c->folders[col.folder];
            if (col.units.name != last_robot) { ui::vspace(4); ui::caption(col.units.name); last_robot = col.units.name; }
            const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::PushID(static_cast<int>(k)); ImGui::InvisibleButton("v", ImVec2(w, rowh)); ImGui::PopID();
            const bool hov = ImGui::IsItemHovered(), sel = static_cast<int>(k) == a.st_col; if (ImGui::IsItemClicked()) a.st_col = static_cast<int>(k);
            if (sel) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + rowh), ui::hex(ui::ACCENT_LO), ui::px(5)); else if (hov) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + rowh), ui::hex(ui::BG3), ui::px(5));
            const float cy = p.y + rowh * 0.5f, nw = w * 0.42f, bw = w - nw - ui::px(190);
            { const std::string nm = ui::ellipsize(ui::F.monoS, f.name, nw - ui::px(16) - (f.consolidated ? ui::px(118) : 0.f));
              ui::drawText(dl, ui::F.monoS, ImVec2(p.x + ui::px(8), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT), nm);
              if (f.consolidated) drawPill(dl, ImVec2(p.x + ui::px(18) + ui::textSize(ui::F.monoS, nm).x, cy), CONSOLIDATED); }
            const Cell* cell = f.cell(col.env, r->cond); std::vector<double> v = cell ? stats::finite(cellValues(*cell, a.st_metric)) : std::vector<double>();
            const double m = stats::mean(v), bst = best_of[col.units.name];
            if (std::isfinite(m) && bst > 0) {
                const bool is_best = m >= bst * 0.9999;
                dl->AddRectFilled(ImVec2(p.x + nw, cy - ui::px(4)), ImVec2(p.x + nw + bw * static_cast<float>(std::max(0.0, m / bst)), cy + ui::px(4)), ui::hex(is_best ? ui::ACCENT : 0x5598e7, is_best ? 1.f : 0.45f), ui::px(4));
                ui::drawTextRight(dl, ui::F.mono, ImVec2(p.x + w - ui::px(98), cy - ui::F.mono->FontSize * 0.5f), ui::hex(ui::TEXT), unitsText(m, col.units));
                ui::drawTextRight(dl, ui::F.monoS, ImVec2(p.x + w - ui::px(8), cy - ui::F.monoS->FontSize * 0.5f), ui::hex(ui::TEXT3), ui::fmt("n%zu cv %.2f", v.size(), v.size() > 1 && m != 0 ? stats::sd(v) / std::fabs(m) : 0.0));
            }
        }
        ui::endCard();
        ImGui::SameLine(0, gap);
        ui::beginCard("curves", ImVec2(rw, body_h), ui::BG2, 16, ImGuiWindowFlags_NoScrollbar);
        ui::sectionTitle("Curva reservada", T.cols.empty() ? "" : T.cols[std::max(0, std::min(a.st_col, static_cast<int>(T.cols.size()) - 1))].units.name + " · variantes del mismo robot; clic en una fila para resaltarla");
        curvesPlot(a, *c, T, body_h - ui::px(76));
        ui::endCard();
        ui::vspace(2);
        ui::beginCard("find", ImVec2(W, ui::px(54) * T.findings.size() + ui::px(52)), ui::BG2, 16);
        ui::sectionTitle("Lectura"); ui::vspace(2);
        for (auto& f : T.findings) { ui::banner(f.text, f.level); ui::vspace(2); }
        ui::endCard();
    }
    ui::vspace(2);
    ui::beginCard("runs", ImVec2(W, ui::px(380)), ui::BG2, 16, ImGuiWindowFlags_NoScrollbar);
    ui::sectionTitle("Corridas", "doble clic en una fila abre esa campaña en el visor; entrenamiento en ámbar = supera 1.5× al examen");
    ui::vspace(2);
    runsTable(a, *c, *s, ui::px(300));
    ui::endCard();
    ui::vspace(20);
    ImGui::End(); ImGui::PopStyleVar(); ImGui::PopStyleColor();
}
