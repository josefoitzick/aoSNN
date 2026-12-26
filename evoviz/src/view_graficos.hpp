// evoviz: los gráficos que se exploran (con selectores y detalle al pasar el cursor). Cada uno responde una pregunta: la respuesta en una línea, el
// gráfico grande y cómo se lee. graphBody() lo dibuja donde haga falta: dentro de la ficha que lo usa («Explorar los datos») o en la lista de todos los
// gráficos (viewGraphs). Los números salen de evoviz/numeros/graficos.json (tools/evoviz_graficos.py).
#pragma once
#include "nombres.hpp"
#include "view_tabla.hpp"

static void graphGo(App& a, int i) {
    GraphState& s = a.gr; const int n = static_cast<int>(s.G.items.size()); if (!n) return; s.cur = std::max(0, std::min(n - 1, i)); s.scroll_top = true; s.pick.assign(s.G.items[s.cur].picks.size(), 0);
    for (size_t k = 0; k < s.pick.size(); k++) { const GrPick& q = s.G.items[s.cur].picks[k]; auto it = s.last.find(q.name); if (it != s.last.end()) for (size_t o = 0; o < q.options.size(); o++) if (q.options[o] == it->second) s.pick[k] = static_cast<int>(o); }      // conserva el robot o los recursos que se venían mirando
}
// Los que se muestran en la lista (los esenciales o todos), en orden
static std::vector<int> graphList(const App& a) { std::vector<int> v; for (size_t i = 0; i < a.gr.G.items.size(); i++) if (a.gr.all || a.gr.G.items[i].key) v.push_back(static_cast<int>(i)); if (v.empty()) for (size_t i = 0; i < a.gr.G.items.size(); i++) v.push_back(static_cast<int>(i)); return v; }
static void graphStep(App& a, int d) {
    const std::vector<int> v = graphList(a); if (d > 0) { for (int i : v) if (i > a.gr.cur) { graphGo(a, i); return; } } else for (size_t k = v.size(); k-- > 0;) if (v[k] < a.gr.cur) { graphGo(a, v[k]); return; }
}
static void graphsInit(App& a) { a.gr.ok = a.gr.G.load(numerosDir() + "/graficos.json", a.gr.err); if (a.gr.ok) graphGo(a, graphList(a)[0]); }

static void openLink(App& a, const GrLink& l) {
    if (l.kind == 1) { int r = -1; for (size_t i = 0; i < a.tb.T.robots.size(); i++) if (a.tb.T.robots[i].id == l.robot) r = static_cast<int>(i); tablaGo(a, l.path, l.phase, l.kase, r, l.mix); }
    else if (l.kind == 2) openRunsInViewer(a, datosDir() + "/corridas/" + l.folder, l.env, l.arms, {}, runsTitle(a, l.folder, l.env, l.text));
}

static void graphText(ImFont* f, unsigned col, const std::string& t, float w) {
    const std::string q = ui::wrapLines(f, t, w); const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::GetWindowDrawList()->AddText(f, f->FontSize, ImVec2(std::floor(p.x), std::floor(p.y)), ui::hex(col), q.c_str()); ImGui::Dummy(ImVec2(w, ui::textSize(f, q).y));
}

// ¿Habla del modelo de árboles de noviembre y diciembre? Entonces se aclara que no es el AOS con estado de la tesis
static bool olderGraph(const Grafico& g, const GrView& v) {
    bool old = isOlder(g.question) || isOlder(v.answer.empty() ? g.answer : v.answer);
    for (auto& k : v.keys) old |= isOlder(k.name);
    for (auto& r : v.rows) old |= isOlder(r.name);
    for (auto& q : v.series) old |= isOlder(q.name);
    return old;
}

// El gráfico elegido (a.gr.cur) sin su pregunta: la respuesta, los selectores, la leyenda, el dibujo y cómo se lee. `avail`: el alto que hay; el dibujo
// crece hasta ocuparlo, y si no alcanza la página se desplaza. low: ventana baja, todo más junto
static void graphBody(App& a, float w, float avail, bool low) {
    GraphState& s = a.gr; const Grafico& g = s.G.items[s.cur]; ImDrawList* dl = ImGui::GetWindowDrawList(); const float ytop = ImGui::GetCursorPosY();
    const GrView* v = g.find(s.pick); if (!v) { s.pick = g.views[0].key; v = &g.views[0]; }
    const std::string ans = v->answer.empty() ? g.answer : v->answer; graphText(ui::F.h3, ui::SAY, ans, w); if (olderGraph(g, *v)) graphText(ui::F.small, ui::TEXT3, OLDER_NOTE, w); ui::vspace(low ? 0 : 3);
    float used_w = 0;
    for (size_t k = 0; k < g.picks.size(); k++) {          // selectores; el que no cabe sigue en la línea de abajo
        const GrPick& q = g.picks[k]; std::vector<const char*> it; float need = ui::textSize(ui::F.small, q.name).x + ui::px(8); for (auto& o : q.options) { it.push_back(o.c_str()); need += ui::textSize(ui::F.smallM, o).x + ui::px(22); }
        if (k && used_w + ui::px(22) + need <= w) { ImGui::SameLine(0, ui::px(22)); used_w += ui::px(22) + need; } else used_w = need;
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float tw = ui::textSize(ui::F.small, q.name).x; ui::drawText(dl, ui::F.small, ImVec2(p.x, p.y + ui::px(8)), ui::hex(ui::TEXT3), q.name); ImGui::Dummy(ImVec2(tw + ui::px(4), ui::px(32))); ImGui::SameLine(0, ui::px(4));
        ImGui::PushID(static_cast<int>(k)); int cur = s.pick[k]; if (ui::segmented("pick", it.data(), static_cast<int>(it.size()), &cur)) { s.pick[k] = cur; s.last[q.name] = q.options[cur]; } ImGui::PopID();
    }
    v = g.find(s.pick); if (!v) { s.pick = g.views[0].key; v = &g.views[0]; }
    { const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = chart::legend(dl, p, w, v->keys); if (h > 0) ImGui::Dummy(ImVec2(w, h)); }
    const std::string& own = v->how.empty() ? g.how : v->how; const std::string how = own.empty() ? "" : "Cómo se lee: " + own, src = "Datos: " + g.source; const float foot = (how.empty() ? 0.f : ui::textSize(ui::F.small, ui::wrapLines(ui::F.small, how, w)).y + ui::px(8)) + ui::textSize(ui::F.tiny, ui::wrapLines(ui::F.tiny, src, w)).y + ui::px(14) + (v->link.kind ? ui::px(42) : 0.f);
    const float room = std::max(ui::px(230), avail - (ImGui::GetCursorPosY() - ytop) - foot - ui::px(10)); const ImVec2 p = ImGui::GetCursorScreenPos(); float used = room;
    if (v->type == "filas") {
        float weight = 0; int heads = 0; for (auto& r : v->rows) { if (r.head) heads++; else weight += 1; } const float headh = ui::px(low ? 27 : 32), axh = ui::px(v->x.name.empty() ? 22 : 40), topref = std::isfinite(v->x.ref) && !v->x.ref_name.empty() && !v->rows.empty() && !v->rows[0].head ? ui::px(20) : 0.f, rowh = std::max(ui::px(weight > 17 ? 20.f : 22.f), std::min(ui::px(60), (room - axh - topref - heads * headh) / std::max(1.f, weight)));
        const chart::Hit h = chart::rows("grows", p, w, v->rows, v->x, chart::rowFor(v->rows, rowh, w * 0.5f), 0, ui::BG1, headh); used = h.height; if (h.clicked && h.row >= 0 && v->rows[h.row].link.kind) openLink(a, v->rows[h.row].link);
    } else if (v->type == "lineas") { used = std::min(room, ui::px(620)); chart::lines("glines", p, ImVec2(w, used), v->series, v->x, v->y, ui::BG1, true); }
    else { used = std::min(room, ui::px(680)); chart::cloud("gcloud", p, ImVec2(std::min(w, used * 1.75f), used), v->points, v->x, v->y, ui::BG1); }
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, used)); ui::vspace(2);
    if (!how.empty()) graphText(ui::F.small, ui::TEXT2, how, w); graphText(ui::F.tiny, ui::TEXT3, src, w);
    if (v->link.kind) { if (ui::button("glink", v->link.text.empty() ? "Ver los robots" : v->link.text, ui::BtnSecondary, ICON_FA_ROBOT, 0, true, ui::px(32))) openLink(a, v->link); }
}

static void viewGraphs(App& a, ImVec2 pos, ImVec2 size) {
    GraphState& s = a.gr; ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##graphs", nullptr, ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    if (!s.ok) { ImGui::SetCursorPos(ImVec2(ui::px(24), ui::px(20))); ui::emptyState(ICON_FA_CHART_LINE, "Faltan los gráficos", s.err + "\nSe calculan con: python3 evoviz/tools/evoviz_graficos.py"); ImGui::End(); ImGui::PopStyleVar(); return; }
    ImGui::PopStyleVar(); const bool low = size.y < ui::px(760); float lw = std::max(ui::px(232), std::min(ui::px(290), size.x * 0.19f));
    for (auto& g : s.G.items) lw = std::max(lw, std::min(size.x * 0.3f, ui::textSize(ui::F.smallM, g.brief).x + ui::px(74)));          // que los nombres quepan enteros, también con la letra más grande
    const std::vector<int> list = graphList(a); const int first = list.front(), last = list.back();
    ImGui::SetCursorScreenPos(ImVec2(pos.x + ui::px(12), pos.y + ui::px(low ? 6 : 12))); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(4), ui::px(low ? 1 : 2.5f))); ImGui::BeginChild("##glist", ImVec2(lw - ui::px(16), size.y - ui::px(low ? 12 : 24)), false);
    {   // la lista: secciones y gráficos
        ImDrawList* dl = ImGui::GetWindowDrawList(); const float w = ImGui::GetContentRegionAvail().x; int num = 0; const std::string* sec = nullptr;
        { int cur = s.all, nk = 0; for (auto& g : s.G.items) nk += g.key; const std::string e1 = ui::fmt("Esenciales (%d)", nk), e2 = ui::fmt("Todos (%d)", static_cast<int>(s.G.items.size())); const char* it[2] = {e1.c_str(), e2.c_str()}; ImGui::SetCursorPosX(ImGui::GetCursorPosX() + ui::px(2)); if (ui::segmented("gall", it, 2, &cur, w - ui::px(4))) { s.all = cur; if (!s.all && !s.G.items[s.cur].key) { int b = 0; for (size_t i = 0; i < s.G.items.size(); i++) if (s.G.items[i].key && (static_cast<int>(i) <= s.cur || !s.G.items[b].key)) b = static_cast<int>(i); graphGo(a, b); } } }
        for (int i : list) {
            const Grafico& g = s.G.items[i]; if (!sec || *sec != g.section) { sec = &g.section; ui::vspace(low ? 4 : 9); for (auto& e : s.G.sections) if (e.id == g.section) { ui::text(ui::F.smallM, ui::TEXT, e.name); if (!low && !e.detail.empty()) { ImGui::SetCursorPosY(ImGui::GetCursorPosY() - ui::px(3)); ui::text(ui::F.tiny, ui::TEXT3, ui::ellipsize(ui::F.tiny, e.detail, w)); } } }
            const float h = ui::px(low ? 27.f : s.all && size.y < ui::px(830) ? 26.5f : 31.f); const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::PushID(i); ImGui::InvisibleButton("g", ImVec2(w, h)); ImGui::PopID(); const bool hv = ImGui::IsItemHovered(), on = i == s.cur; if (hv) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); if (ImGui::IsItemClicked()) graphGo(a, i);
            if (on) { dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::ACCENT_LO), ui::px(7)); dl->AddRectFilled(p, ImVec2(p.x + ui::px(4), p.y + h), ui::hex(ui::ACCENT), ui::px(7), ImDrawFlags_RoundCornersLeft); } else if (hv) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(7));
            ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + ui::px(28), p.y + (h - ui::F.small->FontSize) * 0.5f), ui::hex(on ? ui::ACCENT_HI : ui::TEXT3), std::to_string(++num)); const std::string t = ui::ellipsize(on ? ui::F.smallM : ui::F.small, g.brief, w - ui::px(42)); ui::drawText(dl, on ? ui::F.smallM : ui::F.small, ImVec2(p.x + ui::px(37), p.y + (h - ui::F.small->FontSize) * 0.5f), ui::hex(on || hv ? ui::TEXT : ui::TEXT2), t); if (t != g.brief) ui::tooltip(g.brief);
        }
    }
    ImGui::EndChild(); ImGui::PopStyleVar(); ImGui::GetWindowDrawList()->AddLine(ImVec2(pos.x + lw, pos.y), ImVec2(pos.x + lw, pos.y + size.y), ui::hex(ui::LINE));

    const Grafico& g = s.G.items[s.cur]; const float padx = ui::px(low ? 24 : 36), bodyw = size.x - lw - 2 * padx, w = std::min(bodyw, ui::px(1240)); ImGui::SetCursorScreenPos(ImVec2(pos.x + lw + padx, pos.y + ui::px(low ? 10 : 20))); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(8), ui::px(low ? 4 : 7)));
    const float bodyh = size.y - ui::px(low ? 14 : 28); ImGui::BeginChild("##gbody", ImVec2(bodyw + ui::px(14), bodyh), false); if (s.scroll_top) { ImGui::SetScrollY(0); s.scroll_top = false; } const float ytop = ImGui::GetCursorPosY();
    {   // pregunta y, a la derecha, anterior y siguiente
        const ImVec2 p = ImGui::GetCursorScreenPos(); const float bx = p.x + w - ui::px(84); ImGui::SetCursorScreenPos(ImVec2(bx, p.y)); if (ui::iconButton("gprev", ICON_FA_CHEVRON_LEFT, "Gráfico anterior (flecha arriba)", false, ui::px(38), s.cur > first)) graphStep(a, -1); ImGui::SetCursorScreenPos(ImVec2(bx + ui::px(44), p.y)); if (ui::iconButton("gnext", ICON_FA_CHEVRON_RIGHT, "Gráfico siguiente (flecha abajo)", false, ui::px(38), s.cur < last)) graphStep(a, 1);
        if (&g != &s.G.items[s.cur]) { ImGui::EndChild(); ImGui::PopStyleVar(); ImGui::End(); return; }          // se cambió de gráfico: el siguiente cuadro lo dibuja
        ImGui::SetCursorScreenPos(p); graphText(low ? ui::F.h2 : ui::F.h1, ui::TEXT, g.question, w - ui::px(100)); if (low) ui::vspace(1);
    }
    graphBody(a, w, bodyh - (ImGui::GetCursorPosY() - ytop), low);
    ImGui::EndChild(); ImGui::PopStyleVar(); ImGui::End();
}

static void graphKeys(App& a) {
    GraphState& s = a.gr; if (!s.ok || ImGui::GetIO().WantTextInput) return; auto hit = [](int k) { return ImGui::IsKeyPressed(static_cast<ImGuiKey>(k), false); };
    if (hit(ImGuiKey_DownArrow) || hit(ImGuiKey_PageDown)) graphStep(a, 1); if (hit(ImGuiKey_UpArrow) || hit(ImGuiKey_PageUp)) graphStep(a, -1);
    const Grafico& g = s.G.items[s.cur]; if (g.picks.empty()) return; const int no = static_cast<int>(g.picks[0].options.size()); const int d = hit(ImGuiKey_RightArrow) ? 1 : hit(ImGuiKey_LeftArrow) ? -1 : 0; if (d) { s.pick[0] = std::max(0, std::min(no - 1, s.pick[0] + d)); s.last[g.picks[0].name] = g.picks[0].options[s.pick[0]]; }
}
