// evoviz: la pestaña «Tesis». A la izquierda el índice, siempre a la vista; arriba una fila fija con las migas de pan; y la página, que es una de tres: el
// Inicio (view_inicio.hpp), un capítulo (view_capitulo.hpp) o la ficha de un elemento (view_ficha.hpp). Todo sale de tesis.json: aquí no hay contenido.
#pragma once
#include "view_capitulo.hpp"
#include "view_inicio.hpp"

// ---------------------------------------------------------------- el índice

// Una línea del índice, con el nombre en las líneas que haga falta. p, e: sus esquinas
struct IndexRow { ImVec2 p, e; bool hover, click; };
static IndexRow indexRow(const char* id, ImFont* f, const std::string& name, float w, float in, float right, bool on, float pad, unsigned col) {
    const std::string t = ui::wrapLines(f, name, w - in - right); const float h = ui::linesHeight(f, t, 1.18f) + 2 * pad;
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::InvisibleButton(id, ImVec2(w, h));
    const IndexRow r{p, ImVec2(p.x + w, p.y + h), ImGui::IsItemHovered(), ImGui::IsItemClicked()};
    if (r.hover) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    if (on) {
        dl->AddRectFilled(p, r.e, ui::hex(ui::ACCENT_LO), ui::px(7));
        dl->AddRectFilled(p, ImVec2(p.x + ui::px(4), r.e.y), ui::hex(ui::ACCENT), ui::px(7), ImDrawFlags_RoundCornersLeft);
    } else if (r.hover) dl->AddRectFilled(p, r.e, ui::hex(ui::BG3), ui::px(7));
    ui::drawLines(dl, f, ImVec2(p.x + in, p.y + pad), ui::hex(on || r.hover ? ui::TEXT : col), t, 1.18f);
    return r;
}

// Un elemento bajo su capítulo: el estado, el nombre y la marca del autor
static void indexItem(App& a, const TsItem& it, float w, bool sel) {
    TesisState& s = a.ts; ImGui::PushID(it.id.c_str());
    const IndexRow r = indexRow("elemento", sel ? ui::F.smallM : ui::F.small, it.brief, w, ui::px(44), ui::px(24), sel, ui::px(4), ui::TEXT2);
    if (const TsChanges* c = newsOf(a, it)) ui::tooltip(newsLine(*c));
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float cy = r.p.y + ui::px(4) + ui::F.small->FontSize * 0.55f;
    stateDot(dl, ImVec2(r.p.x + ui::px(32), cy), it.state, 4.f);
    authorMark(a, it, dl, ImVec2(r.e.x - ui::px(6), cy));
    if (sel && s.reveal) ImGui::SetScrollHereY(0.45f);
    if (r.click) tesisGo(a, TsPlace::Item, it.id, Go::Fresh);
    ImGui::PopID();
}

// Un capítulo y, si está abierto, sus elementos. La flecha lo abre o lo cierra; el nombre lleva a su página. El capítulo donde se está se abre solo
static void indexChapter(App& a, const TsChapter& c, float w) {
    TesisState& s = a.ts; const std::vector<const TsItem*> items = s.T.of(c.id);
    const TsItem* cur = s.at.page == TsPlace::Item ? s.T.find(s.at.id) : nullptr;
    const bool here = cur ? cur->chapter == c.id : s.at.page == TsPlace::Chapter && s.at.id == c.id, on = here && !cur;
    const auto fold = s.folds.find(c.id); const bool open = !items.empty() && (fold != s.folds.end() ? fold->second : here);
    const float in = ui::px(26), pad = ui::px(6); const ImVec2 p = ImGui::GetCursorScreenPos(); bool turn = false;

    ImGui::PushID(c.id.c_str());
    if (!items.empty()) {
        ImGui::InvisibleButton("abrir", ImVec2(in, ui::px(30))); turn = ImGui::IsItemClicked();
        if (ImGui::IsItemHovered()) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        ImGui::SetCursorScreenPos(p);
    }
    const IndexRow r = indexRow("capitulo", ui::F.smallM, chapterTitle(c), w, in, pad, on, pad, here ? ui::TEXT : ui::TEXT2);
    if (!items.empty()) {
        const ImVec2 mid(p.x + ui::px(14), p.y + pad + ui::F.smallM->FontSize * 0.55f);
        ui::drawTextCentered(ImGui::GetWindowDrawList(), ui::F.tiny, mid, ui::hex(ui::TEXT3), open ? ICON_FA_CHEVRON_DOWN : ICON_FA_CHEVRON_RIGHT);
    }
    if (on && s.reveal) ImGui::SetScrollHereY(0.3f);
    if (turn) s.folds[c.id] = !open; else if (r.click) { s.folds.erase(c.id); tesisGo(a, TsPlace::Chapter, c.id, Go::Fresh); }
    if (open) for (auto* it : items) indexItem(a, *it, w, cur && cur->id == it->id);
    ImGui::PopID();
}

// ¿Hay gráficos con selectores que ninguna ficha usa todavía? Mientras los haya, se llega a ellos desde el pie del índice
static bool looseGraphs(const App& a) {
    if (!a.gr.ok) return false;
    std::set<std::string> used;
    for (auto& it : a.ts.T.items) used.insert(it.chart);
    for (auto& g : a.gr.G.items) if (!used.count(g.id)) return true;
    return false;
}

// Al pie, fijo: «Todos los gráficos» y qué quiere decir cada punto. La marca de lo que cambió se explica sólo si hay alguna
static void indexFoot(App& a, ImVec2 p, float w, float line, bool loose) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); float y = p.y + ui::px(8);
    dl->AddLine(p, ImVec2(p.x + w, p.y), ui::hex(ui::LINE));
    if (loose) {
        ImGui::SetCursorScreenPos(ImVec2(p.x + ui::px(16), y + ui::px(4))); y += ui::px(32);
        if (ui::link("graficos", ui::F.small, "Todos los gráficos", ui::TEXT2)) { a.remember(); a.gr.all = true; a.view = View::Graphs; }
    }
    static const std::pair<TsState, const char*> all[] = {{TsState::Ready, "listo"}, {TsState::Running, "en curso"}, {TsState::Draft, "borrador"}, {TsState::Missing, "falta"}};
    for (int i = 0; i < 4; i++) {
        const float x = p.x + ui::px(20) + (i % 2) * (w * 0.42f), cy = y + (i / 2) * line + ui::px(9);
        stateDot(dl, ImVec2(x, cy), all[i].first, 4.f);
        ui::drawText(dl, ui::F.tiny, ImVec2(x + ui::px(12), cy - ui::F.tiny->FontSize * 0.55f), ui::hex(ui::TEXT3), all[i].second);
    }
    if (a.ts.news.empty()) return;
    const float x = p.x + ui::px(20), ty = y + 2 * line + ui::px(9) - ui::F.tiny->FontSize * 0.55f;
    ui::drawTextCentered(dl, ui::F.tiny, ImVec2(x, ty + ui::F.tiny->FontSize * 0.5f), ui::hex(ui::SERIOUS), NEWS_ICON);
    ui::drawText(dl, ui::F.tiny, ImVec2(x + ui::px(12), ty), ui::hex(ui::TEXT3), "cambió después de que lo usaste");
}

static void tesisIndex(App& a, ImVec2 p, ImVec2 z) {
    TesisState& s = a.ts; const bool loose = looseGraphs(a);
    const float pad = ui::px(10), w = z.x - 2 * pad, rw = w - ui::px(2), line = ui::px(20);
    const float foot = (s.news.empty() ? 2 : 3) * line + ui::px(18) + (loose ? ui::px(32) : 0.f);
    ImGui::SetCursorScreenPos(ImVec2(p.x + pad, p.y)); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(4), ui::px(1)));
    ImGui::BeginChild("##tsindex", ImVec2(w + pad, z.y - foot), false);
    ui::vspace(10);
    if (indexRow("inicio", ui::F.smallM, "Inicio", rw, ui::px(26), 0, s.at.page == TsPlace::Home, ui::px(6), ui::TEXT2).click) tesisGo(a, TsPlace::Home, "", Go::Fresh);
    bool apart = false;                                  // una línea separa los capítulos del informe de los de apoyo
    for (auto& c : s.T.chapters) {
        if (c.support && !apart) {
            const ImVec2 q = ImGui::GetCursorScreenPos(); const float in = ui::px(8);
            ImGui::GetWindowDrawList()->AddLine(ImVec2(q.x + in, q.y + in), ImVec2(q.x + rw - in, q.y + in), ui::hex(ui::LINE));
            apart = true; ui::vspace(16);
        }
        indexChapter(a, c, rw);
    }
    ui::vspace(10); s.reveal = false;
    ImGui::EndChild(); ImGui::PopStyleVar();
    indexFoot(a, ImVec2(p.x, p.y + z.y - foot), z.x, line, loose);
}

// ---------------------------------------------------------------- la fila fija de arriba

static std::string plural(int n, const char* one, const char* many) { return std::to_string(n) + " " + (n == 1 ? one : many); }

// «15 elementos: 11 listos, y faltan 5 por armar»
static std::string homeSummary(const App& a) {
    const Tesis& T = a.ts.T; int ready = 0, total = 0; const int have = static_cast<int>(T.items.size());
    for (auto& c : T.chapters) total += tallyOf(a, c).total;
    for (auto& it : T.items) ready += it.state == TsState::Ready;
    std::string say = plural(have, "elemento", "elementos") + ": " + plural(ready, "listo", "listos");
    if (total > have) say += total - have == 1 ? ", y falta 1 por armar" : ", y faltan " + std::to_string(total - have) + " por armar";
    return say;
}

// Un documento que junta muchas fichas. Los escribe construye.py y tesis.json dice cuáles hay; el que todavía no existe queda en gris. Devuelve si se pulsó
struct TopDoc { const char *id, *label, *icon; std::string rel, tip; float width() const { return ui::buttonWidth(label, icon); } };
static bool topDoc(const TopDoc& d, float x, float by, float bh) {
    const bool there = fileThere(informeDir() + "/" + d.rel);
    ImGui::SetCursorScreenPos(ImVec2(x, by)); const bool hit = ui::button(d.id, d.label, ui::BtnSecondary, d.icon, 0, there, bh);
    ui::tooltip(there ? d.tip : "Todavía no está. Lo escribe el botón «Actualizar» del Inicio");
    return hit;
}
// Los de la tesis entera
static std::vector<TopDoc> homeDocs(const Tesis& T) {
    std::vector<TopDoc> v;
    if (!T.page.empty()) v.push_back({"todo", "Ver todo en una página", ICON_FA_FILE_LINES, T.page,
                                      "Las figuras, las tablas y los textos de todas las fichas, en el navegador: para leer de corrido o copiar una tabla a Word"});
    if (!T.word.empty()) v.push_back({"word", "Word", ICON_FA_FILE_WORD, T.word,
                                      "La tesis completa en un documento de Word. También se abre en Google Docs"});
    if (!T.overleaf.empty()) v.push_back({"overleaf", "Overleaf", ICON_FA_FILE_ZIPPER, T.overleaf,
                                          "La tesis completa en LaTeX, en un zip listo para subir a Overleaf"});
    return v;
}
static void takeHomeDoc(App& a, const TopDoc& d) {
    if (d.rel == a.ts.T.page) { openFile(a, informeDir() + "/" + d.rel); return; }                      // la página es para mirar: no cuenta como llevárselo
    std::vector<const TsItem*> items;
    for (auto& it : a.ts.T.items) if (it.kind != TsKind::Question) items.push_back(&it);                 // las preguntas de defensa no van en el informe
    takeDocument(a, d.rel, items);
}

// «Actualizando · dibujé «Los tres robots»»: la última línea de construye.py, sin las columnas que agrega para la terminal y con el nombre en vez del id
static std::string buildSays(const App& a) {
    std::string t = a.ts.build->last(); t.erase(0, t.find_first_not_of(' '));
    if (const size_t gap = t.find("  "); gap != std::string::npos) t.resize(gap);
    if (const size_t sp = t.rfind(' '); sp != std::string::npos) {
        std::string id = t.substr(sp + 1); if (id.rfind("_formula_", 0) == 0) id.erase(0, 9);
        if (const TsItem* it = a.ts.T.find(id)) t = t.substr(0, sp + 1) + "«" + it->brief + "»";
    }
    return t.empty() ? "Actualizando" : "Actualizando  ·  " + t;
}

// En el Inicio: la cuenta, la tesis entera para llevársela y el botón que vuelve a armarlo todo. Mientras trabaja muestra su última línea y se puede cancelar.
// Si no cabe todo, mandan los botones: se quitan la hora, la cuenta y la fecha, en ese orden
static void topHome(App& a, ImVec2 p, ImVec2 z, float by, float bh) {
    TesisState& s = a.ts; ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = ui::F.small; const float gap = ui::px(8);
    const float ty = p.y + (z.y - f->FontSize) * 0.5f; float x = p.x + ui::px(28), right = p.x + z.x - ui::px(16);
    const std::vector<TopDoc> docs = homeDocs(s.T); std::string say = homeSummary(a), when; float need = 0;
    for (auto& d : docs) need += d.width() + gap;
    auto wide = [&](const std::string& t) { return t.empty() ? 0.f : ui::textSize(f, t).x + ui::px(t == say ? 16 : 32); };
    if (building(a)) {
        right -= ui::buttonWidth("Cancelar"); ImGui::SetCursorScreenPos(ImVec2(right, by));
        if (ui::button("parar", "Cancelar", ui::BtnSecondary, nullptr, 0, true, bh)) s.build->cancel = true;
        const std::string t = ui::ellipsize(f, buildSays(a), (right - p.x) * 0.6f); const float w = ui::textSize(f, t).x;
        right -= ui::px(12); ui::drawTextRight(dl, f, ImVec2(right, ty), ui::hex(ui::TEXT2), t);
        ui::drawSpinner(dl, ImVec2(right - w - ui::px(14), p.y + z.y * 0.5f), ui::px(6)); right -= w + ui::px(34);
    } else {
        right -= ui::buttonWidth("Actualizar", ICON_FA_ARROWS_ROTATE); ImGui::SetCursorScreenPos(ImVec2(right, by));
        if (ui::button("actualizar", "Actualizar", ui::BtnSecondary, ICON_FA_ARROWS_ROTATE, 0, true, bh)) tesisBuild(a);
        ui::tooltip("Vuelve a armar los números, las figuras, las tablas y los textos con los resultados que hay en este equipo");
        const float room = right - x - need;
        if (!s.T.date.empty()) when = "Actualizada el " + longDate(s.T.date);
        if (wide(say) + wide(when) > room) when = when.substr(0, when.rfind(", "));
        if (wide(say) + wide(when) > room) say.clear();
        if (wide(when) > room) when.clear();
        if (!when.empty()) ui::drawTextRight(dl, f, ImVec2(right - ui::px(12), ty), ui::hex(ui::TEXT3), when);
        right -= wide(when);
    }
    if (wide(say) + need > right - x) say.clear();
    if (!say.empty()) ui::drawText(dl, f, ImVec2(x, ty), ui::hex(ui::TEXT3), say);
    x += wide(say);
    for (auto& d : docs) {
        if (x + d.width() > right) break;
        if (topDoc(d, x, by, bh)) takeHomeDoc(a, d);
        x += d.width() + gap;
    }
}

// Los botones para pasar a la ficha anterior y a la siguiente, en el orden de la tesis. Devuelve dónde empiezan
static float topNeighbors(App& a, const TsItem& it, float right, float by, float bh) {
    const TsItem *prev = tesisNext(a.ts.T, it.id, -1), *next = tesisNext(a.ts.T, it.id, 1), *go = nullptr;
    auto put = [&](const char* id, const char* label, const TsItem* to) {
        right -= ui::buttonWidth(label); ImGui::SetCursorScreenPos(ImVec2(right, by));
        if (ui::button(id, label, ui::BtnGhost, nullptr, 0, to != nullptr, bh)) go = to;
        if (to) ui::tooltip(to->brief);
    };
    put("siguiente", "Siguiente  →", next); right -= ui::px(2); put("anterior", "←  Anterior", prev);
    if (go) tesisGo(a, TsPlace::Item, go->id, Go::Side);
    return right - ui::px(12);
}

// En un capítulo: llevárselo entero. Devuelve dónde empieza el botón
static float topChapter(App& a, const TsChapter& c, float right, float by, float bh) {
    const std::string label = c.support ? "Llevar «" + c.name + "» a Word" : "Llevar el capítulo a Word";
    const TopDoc d{"word", label.c_str(), ICON_FA_FILE_WORD, c.word, "Sus figuras, tablas y textos en un documento de Word. También se abre en Google Docs"};
    if (c.word.empty()) return right;
    right -= d.width();
    if (topDoc(d, right, by, bh)) takeDocument(a, c.word, a.ts.T.of(c.id));
    return right - ui::px(12);
}

static void tesisTop(App& a, ImVec2 p, ImVec2 z, const TsItem* it) {
    const float bh = ui::px(30), by = p.y + (z.y - bh) * 0.5f, bx = p.x + ui::px(16);
    ImGui::GetWindowDrawList()->AddLine(ImVec2(p.x, p.y + z.y - 1), ImVec2(p.x + z.x, p.y + z.y - 1), ui::hex(ui::LINE));
    if (a.ts.at.page == TsPlace::Home) { topHome(a, p, z, by, bh); return; }
    float right = p.x + z.x - ui::px(16);
    const TsChapter* c = a.ts.at.page == TsPlace::Chapter ? a.ts.T.chapter(a.ts.at.id) : nullptr;
    if (it) right = topNeighbors(a, *it, right, by, bh); else if (c) right = topChapter(a, *c, right, by, bh);
    std::vector<Crumb> path = tesisCrumbs(a, a.ts.at, false);
    ImGui::SetCursorScreenPos(ImVec2(bx, by)); const bool back = ui::button("volver", "Volver", ui::BtnSecondary, ICON_FA_ARROW_LEFT, 0, true, bh);
    ui::tooltip("También con Esc");
    const float x = bx + ui::buttonWidth("Volver", ICON_FA_ARROW_LEFT) + ui::px(16);
    if (back) stepBack(a); else drawCrumbs(ImVec2(x, p.y), z.y, right - x, std::move(path));
}

// ---------------------------------------------------------------- la pestaña

// La página con su propio desplazamiento. La altura pedida (al volver, la que se dejó) se aplica hasta que el contenido la permita
static void beginPage(App& a, ImVec2 p, ImVec2 z) {
    TesisState& s = a.ts; static int tries = 0;
    ImGui::SetCursorScreenPos(p);
    if (s.scroll_to >= 0) ImGui::SetNextWindowScroll(ImVec2(0, s.scroll_to));
    ImGui::BeginChild("##tspage", z, false);
    if (s.scroll_to >= 0 && (std::fabs(ImGui::GetScrollY() - s.scroll_to) < 1 || ++tries > 2)) { s.scroll_to = -1; tries = 0; }
    if (s.nudge && !s.present) { ImGui::SetScrollY(ImGui::GetScrollY() + s.nudge); s.nudge = 0; }              // al presentar, las flechas son de la tabla que está encima
    if (s.scroll_to < 0) s.at.scroll = ImGui::GetScrollY();
}

// Todavía no hay tesis.json, o no se pudo leer nunca
static void tesisMissing(App& a, float w) {
    TesisState& s = a.ts;
    ImGui::SetCursorPos(ImVec2(0, ui::px(20)));
    ui::emptyState(ICON_FA_BOOK_OPEN, "Falta armar la tesis", s.err + "\nMientras tanto, Explicar y Corridas funcionan igual."); ui::vspace(10);
    if (building(a)) {
        const std::string t = ui::ellipsize(ui::F.small, s.build->last(), w * 0.7f);
        ImGui::SetCursorPosX((w - ui::textSize(ui::F.small, t).x) * 0.5f); ui::text(ui::F.small, ui::TEXT2, t);
    } else {
        ImGui::SetCursorPosX((w - ui::buttonWidth("Armarla ahora", ICON_FA_ARROWS_ROTATE)) * 0.5f);
        if (ui::button("armar", "Armarla ahora", ui::BtnPrimary, ICON_FA_ARROWS_ROTATE)) tesisBuild(a);
    }
}

static void tesisPage(App& a, ImVec2 p, ImVec2 z) {
    TesisState& s = a.ts;                                // recién aquí se ve dónde se está: un clic en el índice o en la fila de arriba puede haberlo cambiado
    const TsItem* it = s.at.page == TsPlace::Item ? s.T.find(s.at.id) : nullptr;
    const TsChapter* ch = s.at.page == TsPlace::Chapter ? s.T.chapter(s.at.id) : nullptr;
    const float pad = ui::px(28), up = ui::px(z.y < ui::px(690) ? 12 : 22), bar = ImGui::GetStyle().ScrollbarSize;
    const float side = it ? std::max(ui::px(262), std::min(ui::px(340), ImGui::GetWindowWidth() * 0.22f)) : 0.f;       // la columna derecha de la ficha
    const float room = z.x - side - 2 * pad, w = std::min(room - std::max(0.f, bar - pad), ui::px(1280)), h = z.y - up;

    beginPage(a, ImVec2(p.x + pad, p.y), ImVec2(room + pad, z.y));
    ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(8), ui::px(8))); ImGui::Dummy(ImVec2(0, up - ui::px(8)));
    if (it) fichaMain(a, *it, w, h);
    else if (!ch) tesisHome(a, w, h);
    else if (isGlossary(*ch)) tesisGlossary(a, *ch, w, h);
    else if (isReferences(*ch)) tesisReferences(a, *ch, w, h);
    else tesisChapter(a, *ch, w, h);
    ImGui::PopStyleVar(); ImGui::EndChild();
    if (!it) return;

    const float x = p.x + z.x - side, in = ui::px(18);
    ImGui::GetWindowDrawList()->AddLine(ImVec2(x, p.y), ImVec2(x, p.y + z.y), ui::hex(ui::LINE));
    ImGui::SetCursorScreenPos(ImVec2(x + in, p.y)); ImGui::PushStyleVar(ImGuiStyleVar_ItemSpacing, ImVec2(ui::px(8), ui::px(6)));
    ImGui::BeginChild("##tsside", ImVec2(side - in, z.y), false); ImGui::Dummy(ImVec2(0, up - ui::px(6)));
    fichaSide(a, *it, side - in - bar - ui::px(5));
    ImGui::EndChild(); ImGui::PopStyleVar();
}

static void viewTesis(App& a, ImVec2 pos, ImVec2 size) {
    TesisState& s = a.ts;
    ImGui::SetNextWindowPos(pos); ImGui::SetNextWindowSize(size); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##tesis", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings |
                                     ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollWithMouse);
    ImGui::PopStyleVar();
    if (s.ok) {
        const float iw = std::max(ui::px(210), std::min(ui::px(290), size.x * 0.185f)), x = pos.x + iw, w = size.x - iw, top = ui::px(46);
        tesisIndex(a, pos, ImVec2(iw, size.y));
        ImGui::GetWindowDrawList()->AddLine(ImVec2(x, pos.y), ImVec2(x, pos.y + size.y), ui::hex(ui::LINE));
        tesisTop(a, ImVec2(x, pos.y), ImVec2(w, top), s.at.page == TsPlace::Item ? s.T.find(s.at.id) : nullptr);
        tesisPage(a, ImVec2(x, pos.y + top), ImVec2(w, size.y - top));
    } else tesisMissing(a, size.x);
    ImGui::End();
}
