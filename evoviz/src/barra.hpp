// evoviz: la barra de arriba (pestañas, selector de Corridas, buscador, tema, ajustes y pantalla completa) y las migas de pan, que son, junto con
// Esc, la única forma de volver. Cuando se llega a Explicar o a Corridas desde una ficha, bajo la barra va una franja con «Volver a la ficha».
#pragma once
#include "tesis_app.hpp"

static bool isRuns(View v) { return v == View::Table || v == View::Cell || v == View::Viewer; }
// Una pestaña está abierta también en las pantallas que cuelgan de ella
static bool tabOpen(View tab, View now) {
    if (tab == View::Tesis) return now == View::Tesis || now == View::Graphs;
    return tab == View::Table ? isRuns(now) : now == tab;
}

// Las franjas de arriba son ventanas de ImGui sin marco, que no se mueven ni tapan a las demás
static constexpr ImGuiWindowFlags STRIP_FLAGS = ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings |
                                                ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar;

// ---------------------------------------------------------------- migas de pan

struct Crumb { std::string text; std::function<void()> go; };       // sin `go`: donde se está

// Las dibuja en una fila de alto `h`; si no caben, primero se acorta la última y después las del medio
static void drawCrumbs(ImVec2 p, float h, float room, std::vector<Crumb> c) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = ui::F.small; const float sep = ui::px(22);
    auto total = [&]() {
        float w = sep * (c.empty() ? 0 : c.size() - 1);
        for (auto& q : c) w += ui::textSize(f, q.text).x;
        return w;
    };
    for (size_t k = c.size(); k-- > 1 && total() > room;) {
        const float now = ui::textSize(f, c[k].text).x;
        c[k].text = ui::ellipsize(f, c[k].text, std::max(ui::px(40), now - (total() - room)));
    }
    float x = p.x; const float cy = p.y + h * 0.5f, y = cy - f->FontSize * 0.5f;
    for (size_t k = 0; k < c.size(); k++) {
        if (k) { ui::drawTextCentered(dl, ui::F.tiny, ImVec2(x + sep * 0.5f, cy), ui::hex(ui::TEXT4), ICON_FA_CHEVRON_RIGHT); x += sep; }
        const float w = ui::textSize(f, c[k].text).x;
        if (c[k].go) {
            ImGui::PushID(static_cast<int>(k)); ImGui::SetCursorScreenPos(ImVec2(x, y));
            const bool hit = ui::link("miga", f, c[k].text, ui::TEXT2); ImGui::PopID();
            if (hit) { c[k].go(); return; }
        } else ui::drawText(dl, f, ImVec2(x, y), ui::hex(ui::TEXT), c[k].text);
        x += w;
    }
}

// El camino hasta un lugar de Tesis: Tesis › 6. AOS con estado › Las 10 peores mezclas. last: ¿se puede pulsar también el último?
static std::vector<Crumb> tesisCrumbs(App& a, const TsPlace& at, bool last) {
    const Tesis& T = a.ts.T; std::vector<Crumb> c;
    c.push_back({"Tesis", [&a]() { tesisClimb(a, TsPlace::Home, ""); }});
    const TsItem* it = at.page == TsPlace::Item ? T.find(at.id) : nullptr;
    const TsChapter* ch = T.chapter(it ? it->chapter : at.id);
    if (ch) c.push_back({chapterTitle(*ch), [&a, id = ch->id]() { tesisClimb(a, TsPlace::Chapter, id); }});
    if (it) c.push_back({it->brief, [&a, id = it->id]() { tesisClimb(a, TsPlace::Item, id); }});
    if (!last) c.back().go = nullptr;
    return c;
}

static std::string placeName(const App& a) {
    switch (a.view) {
        case View::Story: return "Explicar";
        case View::Graphs: return "Todos los gráficos";
        case View::Table: return a.tb.part ? "Campañas" : "Tabla";
        case View::Cell: return "Estudio";
        case View::Viewer: return "Visor";
        default: return "Catálogo";
    }
}

// La franja bajo la barra cuando se vino de una ficha: el botón va directo a ella; Esc retrocede de a un paso
static void backStrip(App& a, const Layout& L) {
    const Place* from = a.fromTesis();
    if (L.strip <= 0 || !from) return;
    const float y0 = Layout::bar(), h = L.strip, W = static_cast<float>(L.ww);
    ImGui::SetNextWindowPos(ImVec2(0, y0)); ImGui::SetNextWindowSize(ImVec2(W, h));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0)); ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG2));
    ImGui::Begin("##backstrip", nullptr, STRIP_FLAGS);
    ImGui::GetWindowDrawList()->AddLine(ImVec2(0, y0 + h - 1), ImVec2(W, y0 + h - 1), ui::hex(ui::LINE));

    const TsPlace::Page page = from->ts.page;
    const std::string label = page == TsPlace::Item ? "Volver a la ficha" : page == TsPlace::Chapter ? "Volver al capítulo" : "Volver a la tesis";
    std::vector<Crumb> c = tesisCrumbs(a, from->ts, true); c.push_back({placeName(a), nullptr});        // antes del botón: al pulsarlo `from` deja de existir
    ImGui::SetCursorScreenPos(ImVec2(ui::px(12), y0 + (h - ui::px(27)) * 0.5f));
    const bool back = ui::button("volver", label, ui::BtnSecondary, ICON_FA_ARROW_LEFT, 0, true, ui::px(27)); ui::tooltip("También con Esc");
    const float x = ui::px(12) + ui::buttonWidth(label, ICON_FA_ARROW_LEFT) + ui::px(18);
    if (back) a.backToTesis(); else drawCrumbs(ImVec2(x, y0), h, W - x - ui::px(16), std::move(c));
    ImGui::End(); ImGui::PopStyleColor(); ImGui::PopStyleVar();
}

// ---------------------------------------------------------------- ajustes

static void prefsPopup(App& a, bool& rebuild_fonts, const char* version) {
    static const char* const sizes[] = {"Chico", "Normal", "Grande", "Muy grande"};
    static const float scales[] = {0.88f, 1.f, 1.15f, 1.3f};
    static const char* const qualities[] = {"Rápida", "Media", "Mejor"};
    static const char* const keys[][2] = {{"/  o  Ctrl+K", "buscar"}, {"Esc", "volver"}, {"F11", "pantalla completa"},
                                          {"← →", "en una ficha, la anterior y la siguiente"}, {"P", "en una ficha, presentar la figura"}};
    ui::caption("Tamaño de la letra");
    int c = 1;
    for (int i = 0; i < 4; i++) if (std::fabs(a.lib.ui_scale - scales[i]) < std::fabs(a.lib.ui_scale - scales[c])) c = i;
    if (ui::segmented("size", sizes, 4, &c)) { a.lib.ui_scale = scales[c]; rebuild_fonts = true; a.lib.saveSettings(); }
    ui::vspace(4); ui::caption("Imagen de los robots");
    if (ui::segmented("quality", qualities, 3, &a.quality)) a.lib.saveSettings();
    ui::text(ui::F.tiny, ui::TEXT3, "Si los robots se ven a saltos, elige «Rápida».");
    ui::vspace(4); ui::caption("Teclas");
    for (auto& k : keys) {
        const float x = ImGui::GetCursorPosX(); ui::text(ui::F.smallM, ui::TEXT2, k[0]);
        ImGui::SameLine(x + ui::px(92)); ui::text(ui::F.small, ui::TEXT3, k[1]);
    }
    ui::vspace(4); ui::caption("Datos");
    ui::text(ui::F.small, ui::TEXT2, tesisDir()); ui::text(ui::F.small, ui::TEXT2, datosDir());
    if (a.tb.ok) ui::text(ui::F.tiny, ui::TEXT3, "Números de la tabla: " + a.tb.T.date + "  ·  evoviz " + version);
    ui::text(ui::F.tiny, ui::TEXT3, "Para traer corridas nuevas: python3 evoviz/tools/evoviz_datos.py");
}

// ---------------------------------------------------------------- las piezas de la barra

struct BarTab { View v; const char *label, *tip; bool advanced; };
static const BarTab BAR_TABS[] = {
    {View::Tesis, "Tesis", "Todo lo que va en el informe: figuras, tablas y textos, por capítulo", false},
    {View::Story, "Explicar", "La historia de la tesis en cinco preguntas, con los robots", false},
    {View::Table, "Corridas", "Todos los resultados, y cualquier corrida por dentro", false},
    {View::Home, "Catálogo", "Campañas de los clusters", true},                      // las cuatro que siguen, sólo con --avanzado
    {View::Study, "Campaña", "Resultados de una campaña del catálogo", true},
    {View::Status, "Estado", "Qué corre en cada cluster", true},
    {View::Settings, "Máquinas", "Conexión con los clusters", true}};
static const char* const RUNS_PARTS[] = {"Tabla", "Campañas", "Estudio", "Visor"};

// Una pestaña de arriba: olvida lo andado y vuelve a donde se estaba en ella; pulsar la que ya está abierta lleva a su comienzo
static void goTab(App& a, View v) {
    const bool here = tabOpen(v, a.view);
    if (v == View::Tesis && here) { tesisGo(a, TsPlace::Home, "", Go::Fresh); return; }
    a.back.clear();
    if (v == View::Tesis) a.ts.reveal = true;
    a.view = v == View::Table && !here ? a.runs_view : v;
}

struct BarButton { const char *id, *icon; std::string label, tip; };

static float barButtonWidth(const BarButton& b, bool text) { return text ? ui::px(30) + ui::textSize(ui::F.smallM, b.label).x + ui::px(10) : ui::px(36); }
static bool barButton(const BarButton& b, ImVec2 p, bool text, bool on = false) {
    const float w = barButtonWidth(b, text), h = ui::px(34); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(b.id, ImVec2(w, h));
    const bool hov = ImGui::IsItemHovered(), hit = ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    if (hov || on) dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3), ui::px(8));
    const ImU32 col = ui::hex(hov || on ? ui::TEXT : ui::TEXT2);
    ui::drawTextCentered(dl, ui::F.small, ImVec2(p.x + (text ? ui::px(17) : w * 0.5f), p.y + h * 0.5f), col, b.icon);
    if (text) ui::drawText(dl, ui::F.smallM, ImVec2(p.x + ui::px(30), p.y + (h - ui::F.smallM->FontSize) * 0.5f), col, b.label);
    ui::tooltip(text ? b.tip : b.label + ". " + b.tip);
    return hit;
}

// Los cuatro botones de la derecha, del borde hacia adentro
static std::vector<BarButton> barButtons(const App& a) {
    const bool full = a.fullscreen, light = ui::LIGHT;
    return {{"full", full ? ICON_FA_COMPRESS : ICON_FA_EXPAND, full ? "Salir de pantalla completa" : "Pantalla completa", "También con F11"},
            {"prefs", ICON_FA_GEAR, "Ajustes", "Tamaño de la letra, imagen de los robots y teclas"},
            {"tema", light ? ICON_FA_MOON : ICON_FA_SUN, light ? "Oscuro" : "Claro",
             light ? "Cambiar a fondo oscuro" : "Cambiar a fondo claro: las figuras se ven como en el informe"},
            {"buscar", ICON_FA_MAGNIFYING_GLASS, "Buscar", "Con la tecla / o con Ctrl+K"}};
}

// ---------------------------------------------------------------- la barra

// Qué se achica si la ventana es angosta o la letra grande. Los botones de la derecha pasan de a poco a sólo icono: en el nivel 1 pantalla completa, en
// el 2 ajustes y tema, en el 3 buscar; en el 4 las pestañas van en letra chica, y en el 5 se quita el nombre de la app
struct BarFit {
    int level = 0;
    bool name() const { return level < 5; }
    bool worded(int button) const { return level < (button == 0 ? 1 : button == 3 ? 3 : 2); }
    ImFont* font() const { return level >= 4 ? ui::F.smallM : ui::F.h3; }
    float tabWidth(const BarTab& t) const { return ui::textSize(font(), t.label).x + ui::px(level >= 4 ? 18 : 26); }
};

static float barLogoWidth() { return ui::LOGO.ok ? ui::LOGO.size : ui::px(30); }

// Lo que ocupa la barra entera en ese nivel. Cuenta siempre el selector de Corridas: así las pestañas no saltan al entrar ahí
static float barNeeds(const App& a, const BarFit& q, const std::vector<BarButton>& buttons) {
    float w = ui::px(10) + barLogoWidth() + ui::px(16) + ui::px(34) + (a.advanced ? ui::px(136) : 0.f) + ui::px(12);
    if (q.name()) w += ui::textSize(ui::F.h2, "evoviz").x + ui::px(10);
    for (auto* t : RUNS_PARTS) w += ui::textSize(ui::F.smallM, t).x + ui::px(22);
    for (auto& t : BAR_TABS) if (!t.advanced || a.advanced) w += q.tabWidth(t) + ui::px(2);
    for (int i = 0; i < 4; i++) w += barButtonWidth(buttons[i], q.worded(i)) + ui::px(3);
    return w;
}

// El logo y el nombre. Devuelve dónde sigue la fila
static float barBrand(const BarFit& q, float cy) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float mark = barLogoWidth(); float x = ui::LOGO.ok ? ui::px(10) : ui::px(16);
    const ImVec2 p(x, cy - mark * 0.5f);
    if (!ui::drawLogo(dl, p)) ui::gradRect(dl, p, ImVec2(x + mark, cy + mark * 0.5f), ui::px(9), ui::ACCENT, ui::MINT, 1.f, true);
    x += mark + ui::px(6);
    if (!q.name()) return x + ui::px(6);
    ui::drawText(dl, ui::F.h2, ImVec2(x, cy - ui::F.h2->FontSize * 0.5f - ui::px(1)), ui::hex(ui::TEXT), "evoviz");
    return x + ui::textSize(ui::F.h2, "evoviz").x + ui::px(16);
}

// Las pestañas: la abierta va en el color del acento y subrayada. Devuelve la pulsada, o nullptr
static const BarTab* barTabs(const App& a, const BarFit& q, float& x, float h) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const BarTab* hit = nullptr;
    for (auto& t : BAR_TABS) {
        if (t.advanced && !a.advanced) continue;
        const ImVec2 ts = ui::textSize(q.font(), t.label); const float w = q.tabWidth(t), tx = x + (w - ts.x) * 0.5f;
        ImGui::SetCursorScreenPos(ImVec2(x, 0)); ImGui::InvisibleButton(t.label, ImVec2(w, h));
        const bool hov = ImGui::IsItemHovered(), sel = tabOpen(t.v, a.view);
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked()) hit = &t;
        ui::tooltip(t.tip);
        ui::drawText(dl, q.font(), ImVec2(tx, (h - ts.y) * 0.5f), ui::hex(sel || hov ? ui::ACCENT_HI : ui::TEXT), t.label);
        if (sel) dl->AddRectFilled(ImVec2(tx, h - ui::px(3)), ImVec2(tx + ts.x, h), ui::hex(ui::ACCENT_HI), ui::px(2));
        x += w + ui::px(2);
    }
    return hit;
}

// Dentro de Corridas: sus cuatro pantallas
static void barRuns(App& a, float x, float cy) {
    x += ui::px(10); ImGui::GetWindowDrawList()->AddLine(ImVec2(x, cy - ui::px(11)), ImVec2(x, cy + ui::px(11)), ui::hex(ui::LINE2)); x += ui::px(14);
    int cur = a.view == View::Cell ? 2 : a.view == View::Viewer ? 3 : a.tb.part ? 1 : 0;
    ImGui::SetCursorScreenPos(ImVec2(x, cy - ui::px(16)));
    if (!ui::segmented("sub", RUNS_PARTS, 4, &cur)) return;
    a.hop(cur == 2 ? View::Cell : cur == 3 ? View::Viewer : View::Table);
    if (cur < 2) a.tb.part = cur;
}

// Con --avanzado, a la izquierda de los botones: leer de nuevo los clusters
static void barSync(App& a, float right, float cy) {
    const bool busy = a.lib.busy(); const float w = ui::px(128), x = right - w - ui::px(5);
    ImGui::SetCursorScreenPos(ImVec2(x, cy - ui::px(16)));
    const char *label = busy ? "Trabajando" : "Actualizar", *icon = busy ? nullptr : ICON_FA_ARROWS_ROTATE;
    if (ui::button("refresh", label, busy ? ui::BtnSecondary : ui::BtnPrimary, icon, w, !busy, ui::px(32))) a.lib.refreshAll();
    if (busy) ui::drawSpinner(ImGui::GetWindowDrawList(), ImVec2(x + ui::px(16), cy), ui::px(6));
    ui::tooltip("Lee de nuevo las campañas de todas las máquinas (F5)");
}

// La barra: siempre la misma en todas las pestañas
static void topBar(App& a, const Layout& L, bool& rebuild_fonts, const char* version) {
    const float h = Layout::bar(), cy = h * 0.5f, W = static_cast<float>(L.ww);
    ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(W, h)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##top", nullptr, STRIP_FLAGS);
    ImGui::GetWindowDrawList()->AddLine(ImVec2(0, h - 1), ImVec2(W, h - 1), ui::hex(ui::LINE));

    const std::vector<BarButton> buttons = barButtons(a); BarFit fit;
    while (fit.level < 5 && barNeeds(a, fit, buttons) > W) fit.level++;
    float x = barBrand(fit, cy); const BarTab* tab = barTabs(a, fit, x, h);
    if (isRuns(a.view)) barRuns(a, x, cy);

    float right = W - ui::px(12); int hit = -1;
    for (int i = 0; i < 4; i++) {
        right -= barButtonWidth(buttons[i], fit.worded(i));
        if (barButton(buttons[i], ImVec2(right, cy - ui::px(17)), fit.worded(i), i == 1 && ImGui::IsPopupOpen("##prefs"))) hit = i;
        right -= ui::px(3);
    }
    if (hit == 0) a.toggle_full = true;
    if (hit == 1) ImGui::OpenPopup("##prefs");
    if (hit == 2) a.setLight(!ui::LIGHT);
    if (hit == 3) a.ts.find = a.ts.find_new = true;

    ImGui::SetNextWindowPos(ImVec2(W - ui::px(12), h + ui::px(6)), ImGuiCond_Always, ImVec2(1, 0));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(18), ui::px(14)));
    if (ImGui::BeginPopup("##prefs")) { prefsPopup(a, rebuild_fonts, version); ImGui::EndPopup(); }
    ImGui::PopStyleVar();
    if (a.advanced) barSync(a, right, cy);
    ImGui::End(); ImGui::PopStyleVar();
    if (tab) goTab(a, tab->v);
}
