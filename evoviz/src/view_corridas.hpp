// evoviz: Corridas, «Campañas»: cada campaña de la tesis (también las que no entraron en la tabla) con el resultado de todos sus brazos.
// A la izquierda las campañas por sección; a la derecha, los brazos ordenados del mejor al peor. Un clic en un brazo abre sus robots en el Visor.
#pragma once
#include "view_tabla.hpp"

static void corridasInit(App& a) { a.rn.ok = a.rn.C.load(numerosDir() + "/corridas.json", a.rn.err); }

static std::string thousands(int n) { std::string s = std::to_string(n), t; for (size_t i = 0; i < s.size(); i++) { if (i && (s.size() - i) % 3 == 0) t += " "; t += s[i]; } return s.size() > 4 ? t : s; }

static void tableRuns(App& a, float w) {
    RunsState& s = a.rn; if (!s.ok) { ui::emptyState(ICON_FA_LIST, "Falta la lista de corridas", s.err + "\nSe arma con: python3 evoviz/tools/evoviz_datos.py --sin-red"); return; }
    const float h = ImGui::GetContentRegionAvail().y, lw = std::min(ui::px(350), w * 0.3f); const ImVec2 p0 = ImGui::GetCursorScreenPos(); auto& S = s.C.sections; s.section = std::min(s.section, static_cast<int>(S.size()) - 1);
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(4), ui::px(2))); ImGui::BeginChild("##runlist", ImVec2(lw, h), false);
    {
        ImDrawList* dl = ImGui::GetWindowDrawList(); const float cw = ImGui::GetContentRegionAvail().x - ui::px(8);
        for (size_t i = 0; i < S.size(); i++) {
            ui::vspace(i ? 8 : 0); const ImVec2 q = ImGui::GetCursorScreenPos(); ui::drawText(dl, ui::F.smallM, q, ui::hex(ui::TEXT), ui::ellipsize(ui::F.smallM, S[i].name, cw - ui::px(60))); ui::drawTextRight(dl, ui::F.tiny, ImVec2(q.x + cw - ui::px(8), q.y + ui::px(2)), ui::hex(ui::TEXT3), thousands(S[i].runs)); ImGui::Dummy(ImVec2(cw, ui::px(21)));
            for (size_t k = 0; k < S[i].campaigns.size(); k++) {
                const RunCampaign& c = S[i].campaigns[k]; const bool on = s.section == static_cast<int>(i) && s.campaign == static_cast<int>(k); const float rh = ui::px(28); const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::PushID(static_cast<int>(i * 100 + k)); ImGui::InvisibleButton("c", ImVec2(cw, rh)); ImGui::PopID(); const bool hv = ImGui::IsItemHovered(); if (hv) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
                if (ImGui::IsItemClicked()) { s.section = static_cast<int>(i); s.campaign = static_cast<int>(k); s.scroll_top = true; }
                if (on) { dl->AddRectFilled(p, ImVec2(p.x + cw, p.y + rh), ui::hex(ui::ACCENT_LO), ui::px(7)); dl->AddRectFilled(p, ImVec2(p.x + ui::px(4), p.y + rh), ui::hex(ui::ACCENT), ui::px(7), ImDrawFlags_RoundCornersLeft); } else if (hv) dl->AddRectFilled(p, ImVec2(p.x + cw, p.y + rh), ui::hex(ui::BG3), ui::px(7));
                const std::string n = thousands(c.runs); ui::drawTextRight(dl, ui::F.tiny, ImVec2(p.x + cw - ui::px(8), p.y + ui::px(7)), ui::hex(ui::TEXT3), n); ui::drawText(dl, on ? ui::F.smallM : ui::F.small, ImVec2(p.x + ui::px(13), p.y + (rh - ui::F.small->FontSize) * 0.5f), ui::hex(on || hv ? ui::TEXT : ui::TEXT2), ui::ellipsize(ui::F.small, c.name, cw - ui::textSize(ui::F.tiny, n).x - ui::px(32)));
            }
        }
        ui::vspace(8);
    }
    ImGui::EndChild(); ImGui::PopStyleVar();
    ImGui::SetCursorScreenPos(ImVec2(p0.x + lw + ui::px(22), p0.y)); ImGui::BeginChild("##runbody", ImVec2(w - lw - ui::px(22), h), false); if (s.scroll_top) { ImGui::SetScrollY(0); s.scroll_top = false; }
    if (S[s.section].campaigns.empty()) { ImGui::EndChild(); return; }
    s.campaign = std::min(s.campaign, static_cast<int>(S[s.section].campaigns.size()) - 1); const RunCampaign& c = S[s.section].campaigns[s.campaign]; s.robot = std::min(s.robot, static_cast<int>(c.robots.size()) - 1); const float cw = std::min(ImGui::GetContentRegionAvail().x - ui::px(14), ui::px(1260));
    ui::text(ui::F.h2, ui::TEXT, c.name); ImGui::BeginChild("##rd", ImVec2(cw, ui::textSize(ui::F.body, ui::wrapLines(ui::F.body, c.detail, cw - ui::px(6))).y + ui::px(6)), false, ImGuiWindowFlags_NoScrollbar); ui::textWrapped(ui::F.body, ui::TEXT2, c.detail); ImGui::EndChild();
    if (!c.result.empty()) { readingBox(c.result, cw, true); ui::vspace(5); }          // qué mostró (evoviz/tools/evoviz_resultados.py)
    if (c.robots.size() > 1) { std::vector<const char*> n; for (auto& r : c.robots) n.push_back(r.name.c_str()); if (c.robots.size() <= 6) { if (ui::segmented("rrobot", n.data(), static_cast<int>(n.size()), &s.robot)) s.scroll_top = true; } else { ImGui::SetNextItemWidth(ui::px(300)); ImGui::Combo("##rrobot", &s.robot, n.data(), static_cast<int>(n.size()), 16); } }
    const RunRobot& r = c.robots[s.robot]; ui::vspace(3); bool ci = false; for (auto& z : r.arms) ci |= std::isfinite(z.lo); { const std::string m = ui::wrapLines(ui::F.small, ui::fmt("%zu %s. ", r.arms.size(), r.arms.size() == 1 ? "brazo" : "brazos, del mejor al peor") + r.measure + (ci ? ". La raya es el intervalo de 95 %." : ". Menos de 5 corridas por brazo: sin intervalo.") + " Un clic en un brazo abre sus robots.", cw - ui::px(6)); ImGui::BeginChild("##rm", ImVec2(cw, ui::textSize(ui::F.small, m).y + ui::px(4)), false, ImGuiWindowFlags_NoScrollbar); ui::text(ui::F.small, ui::TEXT3, m); ImGui::EndChild(); } ui::vspace(2);
    { static const char* const NM[] = {"mezcla fija", "mezcla afinada", "AOS sin estado", "AOS con estado (versión anterior)", "AOS con estado (Q-learning tabular)"};      // papeles 9 a 13 de armRole()
      bool in[5] = {}; for (auto& z : r.arms) { const int f = armRole(z.name); if (f) in[f - 9] = true; } std::vector<GrKey> K;
      for (int i = 0; i < 5; i++) if (in[i]) { float q[3]; armRoleColor(9 + i, q); K.push_back({NM[i], (static_cast<unsigned>(q[0] * 255 + 0.5f) << 16) | (static_cast<unsigned>(q[1] * 255 + 0.5f) << 8) | static_cast<unsigned>(q[2] * 255 + 0.5f), 0}); }
      if (K.size() > 1) { const ImVec2 q = ImGui::GetCursorScreenPos(); const float lh = chart::legend(ImGui::GetWindowDrawList(), q, cw, K); ImGui::Dummy(ImVec2(cw, lh)); } }
    double top = -1e300, low = 0; std::vector<GrRow> R; for (auto& z : r.arms) { top = std::max(top, std::isfinite(z.hi) ? z.hi : z.mean); low = std::min(low, std::isfinite(z.lo) ? z.lo : z.mean); }
    const double big = std::max(std::fabs(top), std::fabs(low)); const int dec = big >= 100 ? 0 : big >= 1.5 ? 1 : 2; const std::string un = r.unit.empty() ? "" : " " + r.unit;
    for (auto& z : r.arms) {
        GrRow q; q.name = z.name; q.note = ui::fmt("%d %s", z.n, z.n == 1 ? "corrida" : "corridas"); q.value = ui::fmt("%.*f", dec, z.mean) + un; q.click = true; GrDot d; d.v = z.mean; d.lo = z.lo; d.hi = z.hi; float c3[3]; armRoleColor(armRole(z.name), c3); d.color = (static_cast<unsigned>(c3[0] * 255 + 0.5f) << 16) | (static_cast<unsigned>(c3[1] * 255 + 0.5f) << 8) | static_cast<unsigned>(c3[2] * 255 + 0.5f);
        q.tip = z.name + (z.name == z.arm ? "" : " (" + z.arm + ")") + "\n" + q.value + ", " + q.note + "\n" + z.folder + "\nClic: ver sus robots en el Visor." + (z.here < z.n ? ui::fmt("\nEl Visor abre las de un cluster: %d de %d.", z.here, z.n) : ""); d.tip = q.tip; q.dots.push_back(d); R.push_back(q);
    }
    const bool few = R.size() <= 8; const float names = std::min(cw * 0.5f, ui::px(few ? 520 : 470)), row = chart::rowFor(R, ui::px(few ? 44 : R.size() <= 16 ? 34 : 26), names);
    const ImVec2 p = ImGui::GetCursorScreenPos(); const chart::Hit hit = chart::rows("arms", p, cw, R, chart::axisSpan(low, top, 5, r.unit, r.max), row, names, ui::BG1); ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(cw, hit.height + ui::px(8)));
    if (hit.clicked && hit.row >= 0) { const RunArm& z = r.arms[hit.row]; openRunsInViewer(a, datosDir() + "/corridas/" + z.folder, z.env, {z.arm}, z.seeds, c.name + " · " + r.name + " · " + z.name); }
    ImGui::EndChild();
}
