// evoviz: pestaña «Tesis», el Inicio. A la izquierda la tesis en pocas frases y su figura principal; a la derecha lo que cambió después de que el autor lo
// usó, su avance por capítulo, qué falta y cuándo llega, y lo último que cambió.
#pragma once
#include "view_ficha.hpp"

// ---------------------------------------------------------------- lo que cambió después de que el autor lo usó

static void homeNews(App& a, float w) {
    TesisState& s = a.ts; std::vector<const TsItem*> v;
    for (auto& it : s.T.items) if (newsOf(a, it)) v.push_back(&it);
    if (v.empty() && s.renewed.empty()) return;
    if (v.empty()) {
        ui::para(ui::F.h3, ui::TEXT, std::to_string(s.renewed.size()) + " elementos quedaron al día", w, 1.2f);
        if (ui::link("deshacer", ui::F.small, "Deshacer")) useUndo(a);
        ui::vspace(14); return;
    }
    const size_t few = 5, n = s.all_news ? v.size() : std::min(few, v.size());
    const std::string count = std::to_string(v.size()); std::string go;
    ui::para(ui::F.h3, ui::TEXT, count + (v.size() == 1 ? " elemento cambió después de que lo usaste" : " elementos cambiaron después de que los usaste"), w, 1.2f);
    for (size_t i = 0; i < n; i++) {                     // con su capítulo al lado: hay nombres que se repiten, como «El hilo del capítulo»
        const ImVec2 p = ImGui::GetCursorScreenPos(); const TsChapter* c = s.T.chapter(v[i]->chapter);
        const std::string where = !c ? "" : c->number.empty() ? c->name : "capítulo " + c->number; const float ww = ui::textSize(ui::F.small, where).x;
        if (itemLink(*v[i], w - ww - ui::px(14))) go = v[i]->id;
        ui::tooltip(newsLine(*newsOf(a, *v[i])));
        ui::drawText(ImGui::GetWindowDrawList(), ui::F.small, ImVec2(p.x + w - ww, p.y), ui::hex(ui::TEXT3), where);
    }
    const bool long_list = v.size() > few, whole = n == v.size() && n > 1;      // whole: se ven todos, y entonces se pueden dar por puestos al día de una vez
    if (long_list && ui::link("cambiaron", ui::F.small, s.all_news ? "Ver menos" : "Ver los " + count)) { if (s.all_news) s.scroll_to = 0; s.all_news = !s.all_news; }
    if (whole) {
        if (long_list) ImGui::SameLine(0, ui::px(22));
        if (ui::link("al_dia", ui::F.small, "Ya los puse al día")) useRenewAll(a, v);
        ui::tooltip("Para todos los de la lista: los avisos se van, y vuelven sólo si algo cambia otra vez");
    }
    ui::vspace(14);
    if (!go.empty()) tesisGo(a, TsPlace::Item, go);
}

// ---------------------------------------------------------------- el avance del autor

// De lo previsto en un capítulo: escrito en verde, en borrador en ámbar
static void progressBar(ImDrawList* dl, float x0, float x1, float cy, const Tally& t) {
    const float r = ui::px(3), each = t.total ? (x1 - x0) / t.total : 0.f, written = x0 + each * t.written, draft = written + each * t.draft;
    dl->AddRectFilled(ImVec2(x0, cy - r), ImVec2(x1, cy + r), ui::hex(ui::BG4), r);
    if (t.draft) dl->AddRectFilled(ImVec2(x0, cy - r), ImVec2(draft, cy + r), ui::hex(ui::WARN), r);
    if (t.written) dl->AddRectFilled(ImVec2(x0, cy - r), ImVec2(written, cy + r), ui::hex(ui::GOOD), r);
}

// Una línea por capítulo; al pulsarla se abre
static void homeProgress(App& a, float w) {
    TesisState& s = a.ts; Tally all;
    for (auto& c : s.T.chapters) {
        if (c.support) continue;
        const Tally t = tallyOf(a, c);
        all.total += t.total; all.draft += t.draft; all.written += t.written;
    }
    ui::text(ui::F.h3, ui::TEXT, "Tu avance");
    if (all.draft + all.written) ui::para(ui::F.small, ui::TEXT2, ui::fmt("%d de %d escritos, %d en borrador.", all.written, all.total, all.draft), w);
    else ui::para(ui::F.small, ui::TEXT2, "Marca en cada ficha lo que ya llevaste al informe y aquí se suma.", w);

    ImDrawList* dl = ImGui::GetWindowDrawList(); std::string go;
    const float h = ui::px(27), count_w = ui::textSize(ui::F.small, "00 de 00").x, bar_w = std::max(ui::px(70), w * 0.24f);
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(0, 0));
    for (auto& c : s.T.chapters) {
        const Tally t = tallyOf(a, c);
        if (c.support || !t.total) continue;
        const ImVec2 p = ImGui::GetCursorScreenPos();
        ImGui::PushID(c.id.c_str()); ImGui::InvisibleButton("cap", ImVec2(w, h)); ImGui::PopID();
        const bool hov = ImGui::IsItemHovered();
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked()) go = c.id;

        const float ty = p.y + (h - ui::F.small->FontSize) * 0.5f, x1 = p.x + w - count_w - ui::px(12), x0 = x1 - bar_w;
        ui::drawText(dl, ui::F.small, ImVec2(p.x, ty), ui::hex(hov ? ui::ACCENT_HI : ui::TEXT), ui::ellipsize(ui::F.small, chapterTitle(c), x0 - p.x - ui::px(10)));
        progressBar(dl, x0, x1, p.y + h * 0.5f, t);
        ui::drawTextRight(dl, ui::F.small, ImVec2(p.x + w, ty), ui::hex(ui::TEXT3), ui::fmt("%d de %d", t.written, t.total));
    }
    ImGui::PopStyleVar();
    if (!go.empty()) tesisGo(a, TsPlace::Chapter, go);
}

// ---------------------------------------------------------------- el calendario

// La fecha, si está corriendo o en cola, y qué es. Devuelve si se pulsó; sólo se puede si alguna ficha lo espera
static bool dueLine(const TsDue& d, float w, bool opens) {
    const float in = ui::px(20), first = ui::rowOf(ui::F.smallM, 1.24f);
    const std::string what = ui::wrapLines(ui::F.small, d.what, w - in), how = dueName(d);
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton("llega", ImVec2(w, first + ui::linesHeight(ui::F.small, what, 1.22f)));
    const bool hov = opens && ImGui::IsItemHovered(), hit = opens && ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    stateDot(dl, ImVec2(p.x + ui::px(6), p.y + ui::F.smallM->FontSize * 0.55f), dueState(d), 4.5f);
    ui::drawText(dl, ui::F.smallM, ImVec2(p.x + in, p.y), ui::hex(ui::TEXT), d.when);
    if (!how.empty()) ui::drawText(dl, ui::F.small, ImVec2(p.x + in + ui::textSize(ui::F.smallM, d.when).x + ui::px(10), p.y), ui::hex(ui::TEXT3), how);
    ui::drawLines(dl, ui::F.small, ImVec2(p.x + in, p.y + first), ui::hex(hov ? ui::ACCENT_HI : ui::TEXT2), what, 1.22f);
    return hit;
}

static void homeDues(App& a, float w) {
    TesisState& s = a.ts; const std::vector<TsDue>& dues = s.T.dues;
    if (dues.empty()) return;
    ui::vspace(14); ui::text(ui::F.h3, ui::TEXT, "Qué falta y cuándo llega");
    const size_t few = 4, n = s.all_dues || dues.size() <= few + 1 ? dues.size() : few;
    std::string go;
    for (size_t i = 0; i < n; i++) {
        const TsItem* to = nullptr;
        for (auto& id : dues[i].items) if (!to) to = s.T.find(id);
        ImGui::PushID(static_cast<int>(i));
        if (dueLine(dues[i], w, to != nullptr)) go = to->id;
        ImGui::PopID();
    }
    if (n < dues.size() || s.all_dues)
        if (ui::link("todas", ui::F.small, s.all_dues ? "Ver menos" : "Ver las " + std::to_string(dues.size()))) s.all_dues = !s.all_dues;
    if (!go.empty()) tesisGo(a, TsPlace::Item, go);
}

// ---------------------------------------------------------------- lo último que cambió

// Primero lo que cambió con la app abierta y después por fecha
static void homeRecent(App& a, float w) {
    TesisState& s = a.ts; std::vector<const TsItem*> v;
    for (auto& it : s.T.items) if (!it.updated.empty()) v.push_back(&it);
    if (v.empty()) return;
    std::stable_sort(v.begin(), v.end(), [&](const TsItem* x, const TsItem* y) {
        const bool nx = s.changed.count(x->id) > 0, ny = s.changed.count(y->id) > 0;
        return nx != ny ? nx : x->updated > y->updated;
    });
    if (v.size() > 6) v.resize(6);

    ui::vspace(14); ui::text(ui::F.h3, ui::TEXT, "Lo último que cambió");
    std::string go;
    for (auto* it : v) {
        const ImVec2 p = ImGui::GetCursorScreenPos();
        const std::string when = s.changed.count(it->id) ? "recién" : longDate(it->updated); const float ww = ui::textSize(ui::F.small, when).x;
        if (itemLink(*it, w - ww - ui::px(14))) go = it->id;
        ui::drawText(ImGui::GetWindowDrawList(), ui::F.small, ImVec2(p.x + w - ww, p.y), ui::hex(ui::TEXT3), when);
    }
    if (!go.empty()) tesisGo(a, TsPlace::Item, go);
}

// ---------------------------------------------------------------- la página

// La figura principal con su pregunta: se abre como cualquier otra ficha
static void homeMain(App& a, const TsItem& it, float w, float page_h) {
    const FigFile f = figFile(it, false, false); const float pad = f.sheet == FigFile::Bare ? 0.f : ui::px(12);
    ImVec2 z(0, 0);
    if (it.has_fig && !f.path.empty()) { z = figSize(it, f, w - 2 * pad, page_h); z.x += 2 * pad; z.y += 2 * pad; }
    const std::string title = ui::wrapLines(ui::F.h3, it.title, w); const float th = ui::linesHeight(ui::F.h3, title, 1.2f) + ui::px(8);

    const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::InvisibleButton("principal", ImVec2(w, th + z.y));
    const bool hov = ImGui::IsItemHovered(), hit = ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    ui::drawLines(ImGui::GetWindowDrawList(), ui::F.h3, p, ui::hex(hov ? ui::ACCENT_HI : ui::TEXT), title, 1.2f);
    if (z.x > 0) drawFigure(f, ImVec2(p.x, p.y + th), z, pad);
    if (hit) tesisGo(a, TsPlace::Item, it.id);
}

static void tesisHome(App& a, float w, float page_h) {
    TesisState& s = a.ts; const bool low = page_h < ui::px(690);
    ui::para(low ? ui::F.h2 : ui::F.h1, ui::TEXT, s.T.title.empty() ? "La tesis" : s.T.title, w, 1.16f); ui::vspace(low ? 2 : 8);

    // dos columnas si caben; si no, una debajo de la otra
    const bool two = w > ui::px(820); const float gap = ui::px(44), left_w = two ? std::floor((w - gap) * 0.6f) : w, right_w = two ? w - gap - left_w : w;
    const TsItem* main = s.T.find(s.T.main);             // antes de dibujar: un clic puede cambiar de página
    if (!two) homeNews(a, w);                            // en una sola columna quedaría debajo de la figura, donde no se ve
    const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::BeginGroup();
    for (auto& t : s.T.phrases) { ui::para(ui::F.body, ui::TEXT, t, left_w); ui::vspace(1); }
    if (main) { ui::vspace(8); homeMain(a, *main, left_w, page_h); }
    ImGui::EndGroup();
    const float left_h = ImGui::GetItemRectSize().y;

    if (two) ImGui::SetCursorScreenPos(ImVec2(p.x + left_w + gap, p.y)); else ui::vspace(16);
    ImGui::BeginGroup();
    if (two) homeNews(a, right_w);
    homeProgress(a, right_w); homeDues(a, right_w); homeRecent(a, right_w);
    ImGui::EndGroup();
    const float right_h = ImGui::GetItemRectSize().y;
    if (two) { ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, std::max(left_h, right_h))); }
    ui::vspace(24);
}
