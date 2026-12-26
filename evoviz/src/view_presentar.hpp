// evoviz: «Presentar». La figura (o la tabla) de una ficha sola, a pantalla completa, con su pregunta arriba y su respuesta abajo. Las flechas pasan a la
// siguiente, en el orden de la tesis. Los botones aparecen sólo al mover el ratón: lo proyectado queda limpio.
#pragma once
#include "view_tesis.hpp"

static void presentStep(App& a, int d) {
    const TsItem* q = tesisNext(a.ts.T, a.ts.at.id, d, presentable);
    if (q) { tesisGo(a, TsPlace::Item, q->id, Go::Side); a.ts.present = true; }
}

// La letra más grande con que la tabla cabe entera. Si no cabe entera con ninguna hay que desplazarse igual, así que se prefiere que se lea: la de los
// párrafos si cabe a lo ancho, y si no la chica
static ui::TableLayout presentLayout(const TsTable& t, float w, float h) {
    const std::pair<ImFont*, ImFont*> sizes[] = {{ui::F.h2, ui::F.h2}, {ui::F.h3, ui::F.h3}, {ui::F.body, ui::F.bodyM}, {ui::F.small, ui::F.smallM}};
    for (auto& f : sizes) {
        ui::TableLayout q = ui::layoutTable(t, w, f.first, f.second);
        if (q.w <= w + 1 && q.h <= h) return q;
    }
    ui::TableLayout q = ui::layoutTable(t, w, ui::F.body, ui::F.bodyM);
    return q.w <= w + 1 ? q : ui::layoutTable(t, w);
}

// Un título o una respuesta que ocupa muchas líneas baja un tamaño de letra: el espacio es de la figura
struct PresentText { ImFont* f; float lead; std::string lines; float h; };
static PresentText presentText(const std::string& t, float w, ImFont* big, ImFont* next, int most, float lead) {
    PresentText q{big, lead, ui::wrapLines(big, t, w), 0};
    if (ui::countLines(q.lines) > most) { q.f = next; q.lines = ui::wrapLines(next, t, w); }
    q.h = ui::linesHeight(q.f, q.lines, lead);
    return q;
}

static void presentFigure(const TsItem& it, bool paper, ImVec2 p, ImVec2 room) {
    const FigFile f = figFile(it, false, paper); const float pad = f.sheet == FigFile::Bare ? 0.f : ui::px(16);
    const ImVec2 z = f.path.empty() ? ImVec2(room.x * 0.6f, room.y * 0.5f) : figSize(it, f, room.x - 2 * pad, room.y - 2 * pad);
    const ImVec2 box(z.x + 2 * pad, z.y + 2 * pad);
    drawFigure(f, ImVec2(std::floor(p.x + (room.x - box.x) * 0.5f), std::floor(p.y + (room.y - box.y) * 0.5f)), box, pad);
}

// La tabla al medio de su lugar, un poco más arriba; si no cabe se desplaza con las flechas
static void presentTable(TesisState& s, const TsItem& it, ImVec2 p, ImVec2 room) {
    const float bar = ImGui::GetStyle().ScrollbarSize; ImGui::SetCursorScreenPos(p);
    const ui::TableLayout q = presentLayout(it.table, room.x - bar, room.y); const float wide = q.h > room.y ? room.x - bar : room.x;      // si se desplaza, sin la barra
    ImGui::BeginChild(("##tabla" + it.id).c_str(), room, false, q.w > room.x ? ImGuiWindowFlags_HorizontalScrollbar : 0);
    if (s.nudge) ImGui::SetScrollY(ImGui::GetScrollY() + s.nudge);
    const ImVec2 at = ImGui::GetCursorScreenPos(), spare(std::max(0.f, wide - q.w), std::max(0.f, room.y - q.h));
    ui::drawTable(it.table, q, ImVec2(at.x + std::floor(spare.x * 0.5f), at.y + std::floor(spare.y * 0.4f)));
    ImGui::Dummy(ImVec2(q.w, q.h)); ui::fadeWhereItGoesOn(); ImGui::EndChild();
}

// Abajo a la derecha, mientras se mueve el ratón: anterior, siguiente, salir y por cuál va
static void presentButtons(App& a, const TsItem& it, float W, float H) {
    const Tesis& T = a.ts.T; int n = 0, at = 0;
    for (auto& c : T.chapters) for (auto* q : T.of(c.id)) if (presentable(*q)) { n++; if (q == &it) at = n; }
    float x = W - ui::px(6); const float y = H - ui::px(42);
    auto put = [&](const char* id, const std::string& label, bool ok) {
        x -= ui::buttonWidth(label) + ui::px(8); ImGui::SetCursorScreenPos(ImVec2(x, y));
        return ui::button(id, label, ui::BtnSecondary, nullptr, 0, ok, ui::px(30));
    };
    const bool out = put("salir", "Salir  (Esc)", true);
    const bool next = put("siguiente", "Siguiente  →", tesisNext(T, it.id, 1, presentable));
    const bool prev = put("anterior", "←  Anterior", tesisNext(T, it.id, -1, presentable));
    const std::string count = std::to_string(at) + " de " + std::to_string(n);
    ui::drawTextRight(ImGui::GetWindowDrawList(), ui::F.small, ImVec2(x - ui::px(14), y + ui::px(7)), ui::hex(ui::TEXT3), count);
    if (out) presentStop(a); else if (next) presentStep(a, 1); else if (prev) presentStep(a, -1);
}

static void viewPresent(App& a, const Layout& L) {
    TesisState& s = a.ts; const TsItem* it = s.at.page == TsPlace::Item ? s.T.find(s.at.id) : nullptr;
    if (!it || !presentable(*it)) { presentStop(a); return; }
    const ImGuiIO& io = ImGui::GetIO(); const float W = static_cast<float>(L.ww), H = static_cast<float>(L.wh);
    if (io.MouseDelta.x != 0 || io.MouseDelta.y != 0) s.present_from = ImGui::GetTime();
    ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(W, H));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0)); ImGui::PushStyleColor(ImGuiCol_WindowBg, ui::hex(ui::BG1));
    ImGui::Begin("##presentar", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings);
    ImGui::PopStyleColor(); ImGui::PopStyleVar(); ImGui::BringWindowToDisplayFront(ImGui::GetCurrentWindow());

    // la pregunta arriba y la respuesta abajo se llevan lo que necesitan; el resto es para la figura
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float padx = std::floor(W * 0.05f), w = W - 2 * padx;
    const PresentText title = presentText(it->title, w, ui::F.h1, ui::F.h2, 2, 1.16f);
    const PresentText say = presentText(it->answer, std::min(w, ui::px(1240)), ui::F.h2, ui::F.h3, 2, 1.28f);
    const float top = std::floor(H * 0.045f), foot = std::floor(std::max(H * 0.055f, ui::px(46)));
    ui::drawLines(dl, title.f, ImVec2(padx, top), ui::hex(ui::TEXT), title.lines, title.lead);
    ui::drawLines(dl, say.f, ImVec2(padx, H - foot - say.h), ui::hex(ui::SAY), say.lines, say.lead);
    const ImVec2 p(padx, top + title.h + ui::px(20)), room(w, H - foot - say.h - ui::px(22) - p.y);
    if (it->has_fig) presentFigure(*it, s.paper, p, room); else presentTable(s, *it, p, room);
    s.nudge = 0;                                         // sobre una figura las flechas de arriba y abajo no hacen nada

    if (ImGui::GetTime() - s.present_from < 2.5) presentButtons(a, *it, W, H);
    else if (!io.WantTextInput) ImGui::SetMouseCursor(ImGuiMouseCursor_None);
    ImGui::End();
}

static void presentKeys(App& a) {
    auto hit = [](ImGuiKey k) { return ImGui::IsKeyPressed(k, false); };
    if (hit(ImGuiKey_RightArrow) || hit(ImGuiKey_PageDown) || hit(ImGuiKey_Space) || hit(ImGuiKey_Enter)) presentStep(a, 1);
    if (hit(ImGuiKey_LeftArrow) || hit(ImGuiKey_PageUp) || hit(ImGuiKey_Backspace)) presentStep(a, -1);
    const float page = ImGui::GetIO().DisplaySize.y * 0.125f;                    // arriba y abajo: desplazan una tabla larga
    if (ImGui::IsKeyPressed(ImGuiKey_DownArrow)) a.ts.nudge = page;
    if (ImGui::IsKeyPressed(ImGuiKey_UpArrow)) a.ts.nudge = -page;
}
