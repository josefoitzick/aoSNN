// evoviz: pestaña «Tesis», la página de un capítulo. Sus elementos van como tarjetas en filas parejas (miniatura, pregunta y respuesta); el glosario y las
// referencias, que son capítulos de apoyo, como listas.
#pragma once
#include "view_ficha.hpp"

static bool isGlossary(const TsChapter& c) { return c.id == "glosario"; }
static bool isReferences(const TsChapter& c) { return c.id == "referencias"; }

static void chapterHead(const TsChapter& c, float w, float page_h) {
    ui::para(page_h < ui::px(690) ? ui::F.h2 : ui::F.h1, ui::TEXT, chapterTitle(c), w, 1.16f);
    if (!c.detail.empty()) ui::para(ui::F.h3, ui::SAY, c.detail, std::min(w, ui::px(980)), 1.28f);
    ui::vspace(6);
}

// ---------------------------------------------------------------- miniaturas

// Una vista chica de la tabla: las columnas y las filas que caben enteras
static void miniTable(ImDrawList* dl, const TsTable& t, ImVec2 p, ImVec2 z) {
    ImFont* f = ui::F.tiny; const float row = std::floor(f->FontSize * 1.5f), gap = ui::px(12);
    const int first = t.columns.empty() ? 0 : -1;        // la fila -1 es el encabezado
    const int rows = std::min(static_cast<int>(t.rows.size()), static_cast<int>(z.y / row) + first);
    auto cell = [&](int r, size_t c) { return r >= 0 ? t.cell(static_cast<size_t>(r), c) : c < t.columns.size() ? t.columns[c] : std::string(); };

    dl->PushClipRect(p, ImVec2(p.x + z.x, p.y + z.y), true);
    for (int r = first; r < rows; r++) {
        const float y = p.y + (r - first + 1) * row - ui::px(1);
        dl->AddLine(ImVec2(p.x, y), ImVec2(p.x + z.x, y), ui::hex(r < 0 ? ui::LINE2 : ui::LINE));
    }
    float x = p.x;
    for (size_t c = 0; c < t.width(); c++) {
        float cw = ui::px(16);
        for (int r = first; r < rows; r++) cw = std::max(cw, ui::textSize(f, cell(r, c)).x);
        cw = std::min(cw, c ? z.x * 0.4f : z.x * 0.55f);
        if (x + cw > p.x + z.x) break;
        for (int r = first; r < rows; r++) {
            const std::string s = ui::ellipsize(f, cell(r, c), cw); const float left = t.alignOf(c) == 'r' ? x + cw - ui::textSize(f, s).x : x;
            ui::drawText(dl, f, ImVec2(left, p.y + (r - first) * row), ui::hex(r < 0 ? ui::TEXT3 : ui::TEXT2), s);
        }
        x += cw + gap;
    }
    dl->PopClipRect();
}

// Cómo empieza un elemento que no tiene figura ni tabla
static std::string opening(const TsItem& it) {
    std::string t;
    for (auto& b : it.blocks) if (t.empty()) t = b.text;
    if (t.empty()) t = it.caption;
    if (t.empty() && it.state == TsState::Missing) t = "Todavía no está armado.";
    for (size_t i = 0, e = 0; e != std::string::npos; i = e + 1) {                    // «- » es como se escribe una lista en el archivo
        if (t.compare(i, 2, "- ") == 0) t.replace(i, 2, "• ");
        e = t.find('\n', i);
    }
    return t;
}
static void miniText(ImDrawList* dl, const std::string& t, ImVec2 p, ImVec2 z) {
    ImFont* f = ui::F.small; const float in = ui::px(12), row = ui::rowOf(f, 1.32f);
    const int fit = std::max(1, static_cast<int>((z.y - 2 * in + row - f->FontSize) / row));
    std::string s = ui::wrapLines(f, t.substr(0, 900), z.x - 2 * in);
    size_t b = 0, e = s.find('\n');                      // dónde empieza y dónde termina la última línea que cabe
    for (int k = 1; k < fit && e != std::string::npos; k++) { b = e + 1; e = s.find('\n', b); }
    if (e != std::string::npos) s = s.substr(0, b) + ui::ellipsize(f, ui::goesOn(s.substr(b, e - b)), z.x - 2 * in);      // hay más: termina en «…»
    dl->AddRectFilled(p, ImVec2(p.x + z.x, p.y + z.y), ui::hex(ui::BG2), ui::px(6));
    ui::drawLines(dl, f, ImVec2(p.x + in, p.y + in), ui::hex(ui::TEXT3), s, 1.32f);
}

// ---------------------------------------------------------------- tarjetas

// Los textos de una tarjeta ya repartidos en líneas. seen: lleva miniatura. Las preguntas no: varias se apoyan en la misma figura y lo que se busca es leerlas
struct Card { const TsItem* it; std::string title, answer; float title_h = 0, text_h = 0; bool seen = false; };

static Card layoutCard(const TsItem& it, float w) {
    Card c{&it, ui::wrapLines(ui::F.bodyM, it.title, w), ui::wrapLines(ui::F.small, it.answer, w)};
    c.seen = presentable(it) && it.kind != TsKind::Question;
    c.title_h = ui::linesHeight(ui::F.bodyM, c.title, 1.18f);
    c.text_h = c.title_h + (c.answer.empty() ? 0.f : ui::px(6) + ui::linesHeight(ui::F.small, c.answer, 1.26f));
    return c;
}

// La línea chica de una tarjeta: el estado, qué es y su número, si cambió o cuándo llega, y a la derecha el avance del autor
static void cardLine(const App& a, const TsItem& it, ImVec2 p, float w) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = ui::F.tiny; const float cy = p.y + f->FontSize * 0.55f;
    const std::string what = label(it);
    stateDot(dl, ImVec2(p.x + ui::px(5), cy), it.state, 4.f);
    ui::drawText(dl, f, ImVec2(p.x + ui::px(16), p.y), ui::hex(ui::TEXT3), what);
    const float used = ui::px(16) + ui::textSize(f, what).x + ui::px(12), room = w - used - ui::px(24);
    std::string more = it.state == TsState::Running && !it.due.empty() ? "llega: " + ui::midSentence(it.due) : a.ts.changed.count(it.id) ? "recién cambió" : "";
    if (ui::textSize(f, more).x > room) more = more.substr(0, more.find(" ("));                    // «28 de diciembre (Walker2d)»: si no cabe, sólo la fecha
    if (!more.empty() && room > ui::px(60)) ui::drawText(dl, f, ImVec2(p.x + used, p.y), ui::hex(ui::TEXT3), ui::ellipsize(f, more, room));
    authorMark(a, it, dl, ImVec2(p.x + w, cy));
}

// pic_h: el alto de la miniatura; 0 si ninguna tarjeta de la fila la lleva. Devuelve si se pulsó
static bool drawCard(const App& a, const Card& c, ImVec2 p, ImVec2 z, float pad, float pic_h) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const TsItem& it = *c.it; const ImVec2 e(p.x + z.x, p.y + z.y);
    ImGui::SetCursorScreenPos(p); ImGui::PushID(it.id.c_str()); ImGui::InvisibleButton("tarjeta", z); ImGui::PopID();
    const bool hov = ImGui::IsItemHovered(), hit = ImGui::IsItemClicked();
    if (!ImGui::IsRectVisible(p, e)) return hit;
    if (const TsChanges* c = newsOf(a, it)) ui::tooltip(newsLine(*c));
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);

    dl->AddRectFilled(p, e, ui::hex(ui::BG1), ui::px(10));
    const float x = p.x + pad, w = z.x - 2 * pad; float y = p.y + pad;
    if (pic_h > 0) {
        const ImVec2 q(x, y), pic(w, pic_h);
        if (it.has_fig) { const FigFile f = figFile(it, true, false); drawFigure(f, q, pic, f.sheet == FigFile::Bare ? 0.f : ui::px(8)); }
        else if (c.seen) miniTable(dl, it.table, q, pic);
        else miniText(dl, opening(it), q, pic);
        y += pic_h + ui::px(12);
    }
    cardLine(a, it, ImVec2(x, y), w); y += ui::F.tiny->FontSize + ui::px(6);
    ui::drawLines(dl, ui::F.bodyM, ImVec2(x, y), ui::hex(hov ? ui::ACCENT_HI : ui::TEXT), c.title, 1.18f);
    if (!c.answer.empty()) ui::drawLines(dl, ui::F.small, ImVec2(x, y + c.title_h + ui::px(6)), ui::hex(ui::TEXT2), c.answer, 1.26f);
    dl->AddRect(p, e, ui::hex(hov ? ui::ACCENT : ui::LINE), ui::px(10));
    return hit;
}

// En filas: las de una misma fila tienen el alto de la que más texto lleva
static void tesisCards(App& a, const std::vector<const TsItem*>& items, float w) {
    const float gap = ui::px(16), pad = ui::px(14); const int cols = std::max(1, static_cast<int>((w + gap) / (ui::px(296) + gap)));
    const float cw = std::floor((w - gap * (cols - 1)) / cols), pic = std::floor((cw - 2 * pad) * 0.48f), line = ui::F.tiny->FontSize + ui::px(6);
    std::string go;
    for (size_t i = 0; i < items.size(); i += cols) {
        std::vector<Card> row; float text = 0; bool any = false;
        for (size_t k = i; k < std::min(items.size(), i + cols); k++) {
            row.push_back(layoutCard(*items[k], cw - 2 * pad));
            text = std::max(text, row.back().text_h); any |= row.back().seen;
        }
        const float h = text + 2 * pad + line + (any ? pic + ui::px(12) : 0.f);
        const ImVec2 p = ImGui::GetCursorScreenPos();
        for (size_t k = 0; k < row.size(); k++)
            if (drawCard(a, row[k], ImVec2(p.x + k * (cw + gap), p.y), ImVec2(cw, h), pad, any ? pic : 0.f)) go = row[k].it->id;
        ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, h + gap - ImGui::GetStyle().ItemSpacing.y));
    }
    if (!go.empty()) tesisGo(a, TsPlace::Item, go);
}

// ---------------------------------------------------------------- un capítulo

static const char* kindPlural(TsKind k) {
    static const char* const n[] = {"Figuras", "Tablas", "Diagramas", "Fórmulas", "Textos", "Operadores", "Preguntas"};
    return n[static_cast<int>(k)];
}

// El filtro: «Todo» y las clases que hay en este capítulo, con su cuenta. Con una sola clase no hace falta
static void kindFilter(TesisState& s, const std::vector<const TsItem*>& all, float w) {
    int count[7] = {};
    for (auto* it : all) count[static_cast<int>(it->kind)]++;
    if (s.filter && !count[s.filter - 1]) s.filter = 0;
    std::vector<int> kinds; std::vector<std::string> names = {ui::fmt("Todo (%d)", static_cast<int>(all.size()))};
    for (int k = 0; k < 7; k++) if (count[k]) { kinds.push_back(k); names.push_back(ui::fmt("%s (%d)", kindPlural(static_cast<TsKind>(k)), count[k])); }
    if (kinds.size() < 2) return;

    int cur = 0; float total = 0; std::vector<const char*> labels;
    for (size_t i = 0; i < kinds.size(); i++) if (s.filter == kinds[i] + 1) cur = static_cast<int>(i) + 1;
    for (auto& t : names) { labels.push_back(t.c_str()); total += ui::textSize(ui::F.smallM, t).x + ui::px(22); }
    if (ui::segmented("filtro", labels.data(), static_cast<int>(labels.size()), &cur, total > w ? w : 0.f)) s.filter = cur ? kinds[cur - 1] + 1 : 0;
    ui::vspace(4);
}

static void tesisChapter(App& a, const TsChapter& c, float w, float page_h) {
    TesisState& s = a.ts; const std::vector<const TsItem*> all = s.T.of(c.id);
    chapterHead(c, w, page_h); kindFilter(s, all, w);
    std::vector<const TsItem*> shown;
    for (auto* it : all) if (!s.filter || static_cast<int>(it->kind) == s.filter - 1) shown.push_back(it);
    const std::vector<std::string> left = pending(s.T, c); const bool none = all.empty(), filtered = s.filter;       // antes de las tarjetas: un clic cambia de página
    if (!shown.empty()) tesisCards(a, shown, w);
    if (!left.empty() && !filtered) {                    // cuántos faltan; cuáles son, al pasar el ratón: por ahora sólo se conoce su clave
        std::string names;
        for (auto& id : left) names += (names.empty() ? "" : ", ") + id;
        ui::para(ui::F.small, ui::TEXT3, left.size() == 1 ? "Falta 1 elemento por armar en este capítulo."
                                                          : "Faltan " + std::to_string(left.size()) + " elementos por armar en este capítulo.", w);
        ui::tooltip(names);
    } else if (none) ui::para(ui::F.body, ui::TEXT3, "Todavía no hay elementos en este capítulo.", w);
    ui::vspace(24);
}

// ---------------------------------------------------------------- glosario y referencias

// Al llegar desde el buscador, la entrada elegida queda a la vista y marcada
static void focusMark(const App& a, const std::string& key, ImVec2 p, float w, float h) {
    if (a.ts.focus != key) return;
    const ImVec2 q(p.x - ui::px(12), p.y - ui::px(8)), e(p.x + w + ui::px(4), p.y + h + ui::px(6));
    ImGui::GetWindowDrawList()->AddRectFilled(q, e, ui::hex(ui::ACCENT_LO, 0.6f), ui::px(8));
}
static void focusTitle(App& a, const std::string& key, const std::string& title) {
    ui::text(ui::F.h3, ui::TEXT, title);
    if (a.ts.focus == key && a.ts.focus_new) { ImGui::SetScrollHereY(0.25f); a.ts.focus_new = false; }
}
static float paraHeight(ImFont* f, const std::string& t, float w) { return ui::linesHeight(f, ui::wrapLines(f, t, w)); }

static void tesisGlossary(App& a, const TsChapter& c, float w, float page_h) {
    TesisState& s = a.ts; const float tw = std::min(w, ui::px(860)), gap = ImGui::GetStyle().ItemSpacing.y;
    chapterHead(c, w, page_h);
    std::string go;
    for (size_t i = 0; i < s.T.terms.size(); i++) {
        const TsTerm& t = s.T.terms[i];
        focusMark(a, t.term, ImGui::GetCursorScreenPos(), tw, ui::linesHeight(ui::F.h3, "x") + gap + paraHeight(ui::F.body, t.text, tw));
        focusTitle(a, t.term, t.term); ui::article(ui::F.body, ui::TEXT2, t.text, tw);
        ImGui::PushID(static_cast<int>(i)); float used = 0;
        for (auto& id : t.items) if (const TsItem* it = s.T.find(id)) {      // las fichas donde aparece; la que no cabe sigue en la línea de abajo
            const float lw = ui::textSize(ui::F.small, it->brief).x;
            if (used > 0 && used + ui::px(18) + lw <= tw) { ImGui::SameLine(0, ui::px(18)); used += ui::px(18) + lw; } else used = lw;
            if (ui::link(it->id.c_str(), ui::F.small, it->brief)) go = it->id;
        }
        ImGui::PopID(); ui::vspace(10);
    }
    if (s.T.terms.empty()) ui::para(ui::F.body, ui::TEXT3, "El glosario todavía está vacío.", w);
    ui::vspace(20);
    if (!go.empty()) tesisGo(a, TsPlace::Item, go);
}

static void tesisReferences(App& a, const TsChapter& c, float w, float page_h) {
    TesisState& s = a.ts; const float tw = std::min(w, ui::px(860)), gap = ImGui::GetStyle().ItemSpacing.y;
    chapterHead(c, w, page_h);
    std::string all;
    for (auto& r : s.T.refs) if (!r.bib.empty()) all += r.bib + (r.bib.back() == '\n' ? "\n" : "\n\n");
    if (!all.empty()) {
        if (ui::button("bib", "Copiar todo el BibTeX", ui::BtnSecondary, ICON_FA_COPY, 0, true, ui::px(32)))
            copyText(a, "las " + std::to_string(s.T.refs.size()) + " referencias, en BibTeX", all);
        ui::vspace(8);
    }
    for (size_t i = 0; i < s.T.refs.size(); i++) {
        const TsRef& r = s.T.refs[i]; const std::string name = r.brief.empty() ? r.key : r.brief;
        const float why = r.why.empty() ? 0.f : gap + paraHeight(ui::F.small, r.why, tw);
        focusMark(a, r.key, ImGui::GetCursorScreenPos(), tw, ui::linesHeight(ui::F.h3, "x") + gap + paraHeight(ui::F.body, r.text, tw) + why + gap + ui::px(32));
        ImGui::PushID(static_cast<int>(i));
        focusTitle(a, r.key, name); ui::para(ui::F.body, ui::TEXT2, r.text, tw); ui::para(ui::F.small, ui::TEXT3, r.why, tw);
        ui::Flow row(tw);
        if (!r.url.empty() && row.button("abrir", "Abrir en el navegador")) {
            std::string err;
            if (openExternal(r.url, err)) a.toast("Abriendo " + name, 0); else a.toast(err, 2);
        }
        if (!r.text.empty() && row.button("cita", "Copiar la cita")) copyText(a, "la cita de " + name, r.text);
        if (!r.bib.empty() && row.button("bibtex", "Copiar el BibTeX")) copyText(a, "el BibTeX de " + name, r.bib);
        ImGui::PopID(); ui::vspace(12);
    }
    if (s.T.refs.empty()) ui::para(ui::F.body, ui::TEXT3, "Todavía no hay referencias.", w);
    ui::vspace(20);
}
