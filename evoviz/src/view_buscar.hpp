// evoviz: el buscador (tecla / o Ctrl+K). Mientras se escribe encuentra elementos de la tesis, operadores, términos del glosario, referencias, gráficos y
// campañas. Sin acentos ni mayúsculas, y con las palabras en cualquier orden. Con el cuadro vacío muestra los capítulos.
#pragma once
#include "view_presentar.hpp"

// Un resultado. kind: qué es, a la derecha; state: el punto de estado, si es un elemento (-1: no lleva); go: lo que hace al elegirlo
struct Hit { int score = 0; std::string title, detail, kind; int state = -1; std::function<void(App&)> go; };

// ---------------------------------------------------------------- buscar

static Hit chapterHit(const TsChapter& c) {
    return {0, chapterTitle(c), c.detail, "Capítulo", -1, [id = c.id](App& a) { tesisGo(a, TsPlace::Chapter, id); }};
}
static Hit itemHit(const Tesis& T, const TsItem& it) {
    const TsChapter* c = T.chapter(it.chapter);
    return {0, it.title, c ? chapterTitle(*c) : "", label(it), static_cast<int>(it.state), [id = it.id](App& a) { tesisGo(a, TsPlace::Item, id); }};
}
// Una entrada del glosario o de las referencias: abre esa página con la entrada marcada
static Hit entryHit(const std::string& title, const std::string& detail, const char* kind, const std::string& chapter, const std::string& key) {
    return {0, title, detail, kind, -1, [chapter, key](App& a) { tesisGo(a, TsPlace::Chapter, chapter); a.ts.focus = key; a.ts.focus_new = true; }};
}
static Hit graphHit(const Grafico& g, int i) {
    return {0, g.question, g.brief, "Gráfico", -1, [i](App& a) { a.remember(); a.gr.all = true; a.view = View::Graphs; graphGo(a, i); }};
}
static Hit campaignHit(const RunCampaign& c, int section, int k) {
    return {0, c.name, c.detail, "Campaña", -1, [section, k](App& a) {
        a.remember(); a.view = View::Table; a.tb.part = 1;
        a.rn.section = section; a.rn.campaign = k; a.rn.robot = 0; a.rn.scroll_top = true;
    }};
}

// Todo lo que contiene las palabras buscadas, de lo más parecido a lo menos. Pesa más el nombre que el texto, y lo de la tesis más que las corridas
static std::vector<Hit> findAll(const App& a, const std::string& query) {
    const Tesis& T = a.ts.T; const std::vector<std::string> words = splitWords(fold(query)); std::vector<Hit> v;
    if (words.empty()) { for (auto& c : T.chapters) v.push_back(chapterHit(c)); return v; }
    auto add = [&](int bonus, const std::string& name, const std::string& body, Hit h) {
        const int s = matchScore(fold(name), fold(body), words);
        if (s) { h.score = s + bonus; v.push_back(std::move(h)); }
    };
    for (auto& it : T.items) {
        std::string body = it.id + " " + it.answer + " " + it.caption;
        for (auto& t : it.tags) body += " " + t;
        for (auto& b : it.blocks) body += " " + b.text;
        add(6, it.brief + " " + it.title + " " + label(it) + " " + kindName(it.kind), body, itemHit(T, it));                  // también «figura 6.4» o «diagrama»
    }
    for (auto& c : T.chapters) add(4, c.name, c.detail, chapterHit(c));
    if (T.chapter("glosario")) for (auto& t : T.terms) add(5, t.term, t.text, entryHit(t.term, t.text, "Glosario", "glosario", t.term));
    if (T.chapter("referencias"))
        for (auto& r : T.refs) add(3, r.brief + " " + r.key, r.text + " " + r.why, entryHit(r.brief.empty() ? r.key : r.brief, r.text, "Referencia", "referencias", r.key));
    if (a.gr.ok) for (size_t i = 0; i < a.gr.G.items.size(); i++) {
        const Grafico& g = a.gr.G.items[i]; add(0, g.brief + " " + g.question, g.answer, graphHit(g, static_cast<int>(i)));
    }
    if (a.rn.ok) for (size_t i = 0; i < a.rn.C.sections.size(); i++) for (size_t k = 0; k < a.rn.C.sections[i].campaigns.size(); k++) {
        const RunCampaign& c = a.rn.C.sections[i].campaigns[k]; add(0, c.name, c.detail + " " + c.result, campaignHit(c, static_cast<int>(i), static_cast<int>(k)));
    }
    std::stable_sort(v.begin(), v.end(), [](const Hit& x, const Hit& y) { return x.score > y.score; });
    if (v.size() > 60) v.resize(60);
    return v;
}

// ---------------------------------------------------------------- el cuadro

static void findClose(App& a) { a.ts.find = false; }

// Un resultado de la lista: el estado, el título, de dónde es y, a la derecha, qué es. Al mover el ratón encima queda elegido. Devuelve si se pulsó
static bool findRow(const Hit& e, float w, float in, bool on, bool& point) {
    const float h = ui::px(e.detail.empty() ? 34 : 50), kind_w = ui::textSize(ui::F.small, e.kind).x + ui::px(26);
    const ImVec2 p = ImGui::GetCursorScreenPos(), z(p.x + w, p.y + h); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton("hit", ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(), hit = ImGui::IsItemClicked(); const ImVec2 moved = ImGui::GetIO().MouseDelta;
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    point = hov && (moved.x != 0 || moved.y != 0);
    if (on || point) dl->AddRectFilled(p, z, ui::hex(ui::ACCENT_LO), ui::px(8));
    if (!ImGui::IsRectVisible(p, z)) return hit;
    if (e.state >= 0) stateDot(dl, ImVec2(p.x + ui::px(13), p.y + ui::px(8) + ui::F.bodyM->FontSize * 0.55f), static_cast<TsState>(e.state), 4.f);
    ui::drawText(dl, ui::F.bodyM, ImVec2(p.x + in, p.y + ui::px(7)), ui::hex(ui::TEXT), ui::ellipsize(ui::F.bodyM, e.title, w - in - kind_w));
    if (!e.detail.empty()) ui::drawText(dl, ui::F.small, ImVec2(p.x + in, p.y + ui::px(28)), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.small, e.detail, w - in - ui::px(12)));
    ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + w - ui::px(12), p.y + ui::px(8)), ui::hex(ui::TEXT3), e.kind);
    return hit;
}

// Donde se escribe. Al abrir, el cursor ya está ahí
static void findInput(TesisState& s, float w) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float in = ui::px(30);
    ui::drawTextCentered(ImGui::GetWindowDrawList(), ui::F.body, ImVec2(p.x + ui::px(12), p.y + ui::px(17)), ui::hex(ui::TEXT3), ICON_FA_MAGNIFYING_GLASS);
    ImGui::SetCursorScreenPos(ImVec2(p.x + in, p.y)); ImGui::SetNextItemWidth(w - in);
    ImGui::PushFont(ui::F.h3); ImGui::PushStyleColor(ImGuiCol_FrameBg, IM_COL32(0, 0, 0, 0));
    if (s.find_new) ImGui::SetKeyboardFocusHere();
    ImGui::InputTextWithHint("##q", "Buscar una figura, un operador, un término, una referencia o una campaña", s.query, sizeof s.query);
    ImGui::PopStyleColor(); ImGui::PopFont();
}

static void viewFind(App& a, const Layout& L) {
    TesisState& s = a.ts; static std::vector<Hit> hits; static std::string for_query; static long long for_stamp = 0;
    if (s.find_new) s.query[0] = 0;
    if (s.find_new || s.query != for_query || s.stamp != for_stamp) { hits = findAll(a, s.query); for_query = s.query; for_stamp = s.stamp; s.find_sel = 0; }

    const int n = static_cast<int>(hits.size()); int go = -1; bool moved = s.find_new;       // moved: hay que llevar la lista hasta el elegido
    if (n && ImGui::IsKeyPressed(ImGuiKey_DownArrow)) { s.find_sel = (s.find_sel + 1) % n; moved = true; }
    if (n && ImGui::IsKeyPressed(ImGuiKey_UpArrow)) { s.find_sel = (s.find_sel + n - 1) % n; moved = true; }

    // un velo sobre toda la ventana, que recibe el clic afuera; encima, el cuadro
    const float W = static_cast<float>(L.ww), H = static_cast<float>(L.wh), pad = ui::px(14);
    const ImVec2 z(std::min(W - ui::px(40), ui::px(760)), std::min(H - ui::px(110), ui::px(560)));
    const ImVec2 p(std::floor((W - z.x) * 0.5f), std::floor(std::max(ui::px(60), H * 0.1f)));
    ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(W, H));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0)); ImGui::PushStyleColor(ImGuiCol_WindowBg, IM_COL32(3, 5, 9, ui::LIGHT ? 90 : 165));
    ImGui::Begin("##buscar", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoScrollWithMouse);
    ImGui::PopStyleColor(); ImGui::PopStyleVar(); ImGui::BringWindowToDisplayFront(ImGui::GetCurrentWindow());

    ImGui::SetCursorScreenPos(p); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(pad, pad));
    ImGui::PushStyleColor(ImGuiCol_ChildBg, ui::hex(ui::BG1)); ImGui::PushStyleColor(ImGuiCol_Border, ui::hex(ui::LINE2));
    ImGui::BeginChild("##cuadro", z, true, ImGuiWindowFlags_NoScrollbar | ImGuiWindowFlags_NoScrollWithMouse);
    ImGui::PopStyleColor(2); ImGui::PopStyleVar();
    findInput(s, z.x - 2 * pad);
    const float y = ImGui::GetCursorScreenPos().y;
    ImGui::GetWindowDrawList()->AddLine(ImVec2(p.x, y), ImVec2(p.x + z.x, y), ui::hex(ui::LINE)); ui::vspace(2);

    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, ui::px(2)));
    ImGui::BeginChild("##lista", ImVec2(z.x - 2 * pad, ImGui::GetContentRegionAvail().y), false);
    const float w = ImGui::GetContentRegionAvail().x - ui::px(4), in = ui::px(26);
    if (!n) { ImGui::SetCursorPos(ImVec2(in, ui::px(8))); ui::para(ui::F.body, ui::TEXT3, "Nada con esas palabras.", w - in); }
    for (int i = 0; i < n; i++) {
        bool point = false; ImGui::PushID(i);
        if (findRow(hits[i], w, in, i == s.find_sel, point)) go = i;
        if (point) s.find_sel = i;
        if (moved && i == s.find_sel) ImGui::SetScrollHereY(i == 0 ? 0.f : i == n - 1 ? 1.f : 0.5f);
        ImGui::PopID();
    }
    ImGui::EndChild(); ImGui::PopStyleVar();
    ImGui::EndChild(); ImGui::End();

    const ImVec2 m = ImGui::GetIO().MousePos; const bool outside = m.x < p.x || m.x > p.x + z.x || m.y < p.y || m.y > p.y + z.y;
    const bool enter = ImGui::IsKeyPressed(ImGuiKey_Enter, false) || ImGui::IsKeyPressed(ImGuiKey_KeypadEnter, false);
    if (n && enter && !s.find_new) go = s.find_sel;
    if (go >= 0) { const auto act = hits[go].go; findClose(a); act(a); }
    else if (outside && ImGui::IsMouseClicked(ImGuiMouseButton_Left) && !s.find_new) findClose(a);
    s.find_new = false;
}
