// evoviz: la ficha de un elemento de la tesis. A la izquierda lo que se lee: la pregunta, la respuesta, la figura, su pie, los textos, la tabla y los
// números. A la derecha lo que se hace con él: el avance, las notas, llevarlo al informe y de dónde sale.
#pragma once
#include "piezas.hpp"

// ---------------------------------------------------------------- lo que se lee

// Título de un bloque y, a la derecha, «Copiar»
static void blockTitle(App& a, const TsItem& it, const std::string& t, float w, const std::string& what = "", const std::string& copy = "") {
    ui::vspace(8); const ImVec2 p = ImGui::GetCursorScreenPos();
    ui::drawText(ImGui::GetWindowDrawList(), ui::F.bodyM, p, ui::hex(ui::TEXT), t);
    if (!copy.empty()) {
        const float cw = ui::textSize(ui::F.small, "Copiar").x; ImGui::SetCursorScreenPos(ImVec2(p.x + w - cw, p.y + ui::px(1)));
        ImGui::PushID(t.c_str());
        if (ui::link("copiar", ui::F.small, "Copiar", ui::TEXT3)) copyText(a, what, copy, &it);
        ImGui::PopID();
    }
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, ui::F.bodyM->FontSize));
}

static void signedList(App& a, const TsItem& it, const char* title, const std::vector<std::string>& v, const char* icon, unsigned col, float w) {
    if (v.empty()) return;
    blockTitle(a, it, title, w);
    for (auto& t : v) ui::signedLine(icon, col, ui::F.body, ui::TEXT, t, w);
}

// Los números de la ficha como tabla. El intervalo y las corridas llevan columna sólo si alguno los trae; el que falta dice cuándo llega
static TsTable numbersTable(const TsItem& it) {
    bool ci = false, runs = false;
    for (auto& q : it.numbers) { ci |= !q.ci.empty(); runs |= !q.n.empty(); }
    TsTable t; t.columns = {"Qué", "Valor"}; t.align = "lr";
    if (ci) { t.columns.push_back("Intervalo"); t.align += "r"; }
    if (runs) { t.columns.push_back("Corridas"); t.align += "r"; }
    for (auto& q : it.numbers) {
        std::vector<std::string> r = {q.name, q.value.empty() && !q.due.empty() ? "llega: " + ui::midSentence(q.due) : q.value};
        if (ci) r.push_back(q.ci);
        if (runs) r.push_back(q.n);
        t.rows.push_back(std::move(r));
    }
    return t;
}

// Lo que se puede hacer con la figura, encima de ella. Con los datos a la vista, sólo volver. Devuelve si dibujó algún botón
static bool fichaButtons(App& a, const TsItem& it, int chart, float w) {
    TesisState& s = a.ts; const bool show = presentable(it), robots = it.link.kind != TsLink::None;
    if (chart < 0 && !show && !robots) return false;
    ui::Flow row(w);
    if (s.explore) {
        const char* back = it.has_fig ? "Volver a la figura" : "Volver a la ficha";
        if (row.button("figura", back, ui::BtnSecondary, ICON_FA_ARROW_LEFT)) { s.explore = false; s.scroll_to = 0; }
        return true;
    }
    if (show) {
        if (row.button("presentar", "Presentar", ui::BtnSecondary, ICON_FA_DISPLAY)) presentStart(a);
        ui::tooltip("La figura sola, a pantalla completa, para mostrarla o proyectarla (P)");
    }
    if (chart >= 0) {
        if (row.button("explorar", "Explorar los datos", ui::BtnSecondary, ICON_FA_CHART_LINE)) { graphGo(a, chart); s.explore = true; s.scroll_to = 0; }
        ui::tooltip("El mismo resultado con el detalle de cada punto y otros robots o recursos para elegir");
    }
    if (robots) {
        const std::string label = it.link.text.empty() ? "Ver los robots" : it.link.text;
        if (row.button("robots", label, ui::BtnSecondary, ICON_FA_ROBOT)) tesisOpenLink(a, it.link);
    }
    if (!ui::LIGHT && it.has_fig && fileThere(tesisDir() + "/figuras/" + it.id + ".png")) {
        const char* label = s.paper ? "Ver en oscuro" : "Ver como en el informe";
        if (row.button("papel", label, ui::BtnSecondary, ICON_FA_FILE_LINES)) s.paper = !s.paper;
    }
    return true;
}

// La figura de la ficha, a todo el ancho. Un clic la presenta
static void fichaFigure(App& a, const TsItem& it, float w, float page_h) {
    const FigFile f = figFile(it, false, a.ts.paper); const float pad = f.sheet == FigFile::Bare ? 0.f : ui::px(14);
    ImVec2 z(w, ui::px(130));                                                                // si falta: una franja que lo dice
    if (!f.path.empty()) { z = figSize(it, f, w - 2 * pad, page_h * 1.5f); z.x += 2 * pad; z.y += 2 * pad; }
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImGui::InvisibleButton("fig", z);
    if (ImGui::IsItemHovered()) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    if (ImGui::IsItemClicked()) presentStart(a);
    drawFigure(f, p, z, pad);
}

// «Explorar los datos»: el gráfico de la app dentro de la ficha, en el alto que queda
static void fichaExplore(App& a, const TsItem& it, int chart, float w, float room, bool low) {
    const Grafico& g = a.gr.G.items[chart]; const float top = ImGui::GetCursorPosY();
    if (a.gr.cur != chart) graphGo(a, chart);
    if (g.question != it.title) ui::para(ui::F.h3, ui::TEXT, g.question, w, 1.2f);
    graphBody(a, w, room - (ImGui::GetCursorPosY() - top) - ui::px(12), low);
}

// La figura con su pie, y la tabla. Sin figura, el pie es de la tabla y va encima de ella
static void fichaShown(App& a, const TsItem& it, float w, float tw, float page_h) {
    const bool alone = !it.table.empty() && (!it.has_fig || it.kind == TsKind::Table);
    if (it.has_fig) fichaFigure(a, it, w, page_h);
    if (!it.caption.empty()) {
        blockTitle(a, it, alone ? "Pie de la tabla" : "Pie de la figura", tw, "el pie", it.caption);
        ui::article(ui::F.body, ui::TEXT2, it.caption, tw);
    }
    if (it.table.empty()) return;
    if (!alone || it.caption.empty()) blockTitle(a, it, "La tabla", tw, "la tabla, para Excel", it.table.tsv()); else ui::vspace(4);
    ui::table("tabla", it.table, w);
    if (!it.table.note.empty()) ui::para(ui::F.small, ui::TEXT3, it.table.note, tw);
}

// Los textos: qué muestra, cómo se hizo, qué se puede escribir y qué no
static void fichaTexts(App& a, const TsItem& it, float tw) {
    for (size_t i = 0; i < it.blocks.size(); i++) {
        const TsBlock& b = it.blocks[i]; ImGui::PushID(static_cast<int>(i));
        if (b.title.empty()) ui::vspace(6); else blockTitle(a, it, b.title, tw, "«" + b.title + "»", b.text);
        ui::article(ui::F.body, ui::TEXT, b.text, tw);
        ImGui::PopID();
    }
    signedList(a, it, "Se puede escribir", it.yes, ICON_FA_CHECK, ui::GOOD, tw);
    signedList(a, it, "No se puede escribir", it.no, ICON_FA_XMARK, ui::CRIT, tw);
    signedList(a, it, "Ojo", it.careful, ICON_FA_TRIANGLE_EXCLAMATION, ui::WARN, tw);
}

// ---------------------------------------------------------------- qué cambió desde que el autor se lo llevó

// Una frase, con las palabras que cambiaron sobre un fondo. La de antes va apagada: la que se lee es la de ahora
static std::vector<ui::Span> newsSpans(const TsPhrase& p, bool now) {
    std::vector<ui::Span> v;
    for (auto& q : p) {
        if (q.changed) v.push_back({q.text, now ? ui::WARN_TX : ui::TEXT2, now ? ui::WARN_BG : ui::BG4});
        else v.push_back({q.text.empty() ? "vacía" : q.text, now ? ui::TEXT : ui::TEXT3});
    }
    return v;
}

// Una casilla o una frase que cambió. Una casilla corta, en una línea: «Optuna, Walker2d (m): pendiente → 12.3». Lo demás, el antes y el ahora uno debajo del
// otro; la frase nueva y la que ya no está, solas
static void newsDiff(const TsDiff& d, float w) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = ui::F.body; size_t size = 0;
    for (auto* p : {&d.before, &d.now}) for (auto& q : *p) size += q.text.size();
    if (!d.name.empty() && size < 70) {
        std::vector<ui::Span> v = {{d.name + ":", ui::TEXT2}};
        for (auto& q : d.before) v.push_back({q.text.empty() ? "vacía" : q.text, ui::TEXT3});
        v.push_back({"→", ui::TEXT3});
        for (auto& q : d.now) v.push_back({q.text.empty() ? "vacía" : q.text, ui::TEXT});
        ImGui::Dummy(ImVec2(w, ui::drawSpans(dl, f, ImGui::GetCursorScreenPos(), v, w)));
        return;
    }
    auto closer = []() { ImGui::SetCursorPosY(ImGui::GetCursorPosY() - ui::px(5)); };              // lo de una misma cosa va más junto que dos distintas
    if (!d.name.empty()) { ui::para(f, ui::TEXT2, d.name, w); closer(); }
    const float in = ui::textSize(ui::F.small, "Ya no está").x + ui::px(14);
    auto line = [&](const char* when, const TsPhrase& p, bool now) {
        if (p.empty()) return;
        const ImVec2 q = ImGui::GetCursorScreenPos();
        ui::drawText(dl, ui::F.small, ImVec2(q.x, q.y + (f->FontSize - ui::F.small->FontSize) * 0.6f), ui::hex(ui::TEXT3), when);
        ImGui::Dummy(ImVec2(w, ui::drawSpans(dl, f, ImVec2(q.x + in, q.y), newsSpans(p, now), w - in)));
    };
    line(d.now.empty() ? "Ya no está" : "Antes", d.before, false); if (!d.before.empty() && !d.now.empty()) closer();
    line(d.before.empty() ? "Nueva" : "Ahora", d.now, true);
}

// El aviso, arriba de la figura, y al abrirlo el antes y el ahora de cada cosa. No se va solo: queda hasta que el autor diga que lo puso al día
static void fichaNews(App& a, const TsItem& it, float w) {
    TesisState& s = a.ts; const TsChanges* c = newsOf(a, it);
    if (!c) return;
    ui::vspace(4);
    const bool open = s.news_open == it.id; const float pad = ui::px(16), in = w - 2 * pad, tw = std::min(in, ui::px(860));
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->ChannelsSplit(2); dl->ChannelsSetCurrent(1);                            // el recuadro va debajo, y su alto se sabe al final
    ImGui::SetCursorScreenPos(ImVec2(p.x + pad, p.y + pad)); ImGui::BeginGroup();
    ui::signedLine(NEWS_ICON, ui::SERIOUS, ui::F.body, ui::TEXT, newsLine(*c), tw);
    ui::Flow row(in); const char* const see = "Ver qué cambió";                 // no se achica al abrir: el otro botón quedaría bajo el ratón en un doble clic
    if (row.button("cambios", open ? "Ocultar" : see, ui::BtnSecondary, nullptr, true, ui::buttonWidth(see))) s.news_open = open ? "" : it.id;
    const bool done = row.button("al_dia", "Ya lo puse al día");
    ui::tooltip("Cuando ya corregiste el informe: el aviso se va, y vuelve sólo si cambia otra vez");
    if (open) for (auto& part : c->parts) {
        ui::vspace(6); ui::text(ui::F.bodyM, ui::TEXT, part.name);
        if (!part.note.empty()) ui::para(ui::F.body, ui::TEXT2, part.note, tw);
        for (auto& d : part.diffs) newsDiff(d, tw);
    }
    ImGui::EndGroup();
    const ImVec2 e(p.x + w, ImGui::GetItemRectMax().y + pad);
    dl->ChannelsSetCurrent(0); dl->AddRectFilled(p, e, ui::hex(ui::BG2), ui::px(10)); dl->AddRect(p, e, ui::hex(ui::LINE2), ui::px(10));
    dl->ChannelsMerge();
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, e.y - p.y));
    if (done) useRenew(a, it);
}

// ---------------------------------------------------------------- la columna principal

static void fichaMain(App& a, const TsItem& it, float w, float page_h) {
    TesisState& s = a.ts; const float top = ImGui::GetCursorPosY(), tw = std::min(w, ui::px(860));     // tw: el ancho cómodo para leer
    const bool low = page_h < ui::px(690), question = it.kind == TsKind::Question; const int chart = graphIndex(a, it.chart);
    if (chart < 0) s.explore = false;

    ui::text(ui::F.small, ui::TEXT3, label(it));
    const bool long_title = ui::countLines(ui::wrapLines(ui::F.h1, it.title, w)) > 2;
    ui::para(low || long_title ? ui::F.h2 : ui::F.h1, ui::TEXT, it.title, w, 1.16f);
    if (!s.explore) { ui::para(ui::F.h3, ui::SAY, it.answer, std::min(w, ui::px(980)), 1.28f); fichaNews(a, it, w); }
    if (question && !s.explore) { fichaTexts(a, it, tw); ui::vspace(12); }                    // en una pregunta, primero lo que se contesta; la figura apoya
    const float air = low ? 0.f : 4.f; ui::vspace(air);
    if (fichaButtons(a, it, chart, w)) ui::vspace(air);
    if (s.explore) { fichaExplore(a, it, chart, w, page_h - (ImGui::GetCursorPosY() - top), low); return; }

    fichaShown(a, it, w, tw, page_h);
    if (!question) fichaTexts(a, it, tw);
    if (!it.numbers.empty()) {
        const TsTable t = numbersTable(it);
        blockTitle(a, it, "Los números", tw, "los números, para Excel", t.tsv()); ui::table("numeros", t, tw);
    }
    ui::vspace(30);
}

// ---------------------------------------------------------------- lo que se hace con el elemento

static void sideTitle(const char* t) { ui::vspace(9); ui::text(ui::F.smallM, ui::TEXT, t); }

static void sideState(const TsItem& it, float w) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    stateDot(dl, ImVec2(p.x + ui::px(6), p.y + ui::F.bodyM->FontSize * 0.55f), it.state, 5.5f);
    ui::drawText(dl, ui::F.bodyM, ImVec2(p.x + ui::px(20), p.y), ui::hex(ui::TEXT), stateName(it.state));
    ImGui::Dummy(ImVec2(w, ui::F.bodyM->FontSize));
    static const char* const what[] = {"", "Le faltan corridas: sus números van a cambiar.", "Un punto de partida: hay que pasarlo a tus palabras.",
                                       "Todavía no está armado."};
    const std::string say = what[static_cast<int>(it.state)];
    if (!say.empty()) ui::para(ui::F.small, ui::TEXT2, say, w, 1.24f);
    if (!it.due.empty()) ui::para(ui::F.small, ui::TEXT2, "Llega: " + ui::midSentence(it.due), w, 1.24f);
    if (!it.updated.empty()) ui::para(ui::F.small, ui::TEXT3, "Cambió el " + longDate(it.updated), w, 1.24f);
}

// Al lado de «Mi avance», cuándo se lo llevó. En la misma línea: si ocupara otra, los botones de más abajo se correrían justo al pulsar uno
static void sideTaken(const App& a, const TsItem& it, float w) {
    const TsTaken* was = a.ts.uses.at(it.id); ImFont* f = ui::F.tiny;
    if (!was) return;
    const std::string day = longDate(was->date.substr(0, 10)); std::string t = "Te lo llevaste el " + day;
    const ImVec2 b = ImGui::GetItemRectMin(), e = ImGui::GetItemRectMax(), next = ImGui::GetCursorScreenPos();           // el título, recién dibujado
    if (ui::textSize(f, t).x > b.x + w - e.x - ui::px(8)) t = "Usado el " + day;
    const ImVec2 z = ui::textSize(f, t);
    ImGui::SetCursorScreenPos(ImVec2(b.x + w - z.x, b.y + (e.y - b.y - z.y) * 0.7f)); ui::text(f, ui::TEXT3, t);
    ui::tooltip("Desde ese día la app compara: si algo de esta ficha cambia, te avisa. Con «Sin usar» se borra la fecha");
    ImGui::SetCursorScreenPos(next);
}

static void sideNotes(App& a, const TsItem& it, float w) {
    TesisState& s = a.ts; int p = s.notes.at(it.id).progress;
    const ui::SegTone tones[] = {{ui::BG4, ui::TEXT}, {ui::WARN_BG, ui::WARN_TX}, {ui::GOOD_BG, ui::GOOD_TX}};      // los colores de sus marcas en el índice
    sideTitle("Mi avance"); sideTaken(a, it, w);
    bool hit = false;
    if (ui::segmented("avance", PROGRESS_NAMES, 3, &p, w, tones, &hit)) { s.notes.setProgress(it.id, p); s.typed = 0; }
    if (hit && p) s.uses.take(it); else if (hit) useForget(a, it);
    notesEdit(a, it.id); sideTitle("Mis notas");
    if (s.editor.draw("notas", ImVec2(w, ui::px(112)), "Escribe aquí. Se guarda solo.")) { s.notes.setText(it.id, s.editor.text); s.typed = a.now; }
}

// Los archivos del informe. El que todavía no existe queda en gris: los escribe construye.py
static void sideFiles(App& a, const TsItem& it, float w) {
    const TsFiles& f = it.files;
    if ((f.pdf + f.png + f.svg + f.html).empty()) return;
    ui::text(ui::F.tiny, ui::TEXT3, "Abrir");
    ui::Flow row(w); const std::string dir = informeDir() + "/";
    auto open = [&](const char* id, const std::string& label, const std::string& rel, const char* tip, const TsItem* from) {
        if (rel.empty()) return;
        const bool there = fileThere(dir + rel);
        if (row.button(id, label, ui::BtnSecondary, nullptr, there)) openFile(a, dir + rel, from);
        ui::tooltip(there ? tip : "Todavía no está. Lo escribe el botón «Actualizar» del Inicio");
    };
    open("pdf", "PDF", f.pdf, "La figura para LaTeX", &it);
    open("png", "PNG", f.png, "La figura para Word, a 300 puntos por pulgada", &it);
    open("svg", "SVG", f.svg, "La figura para retocarla en Inkscape", &it);
    open("html", "Tabla", f.html, "La tabla en el navegador: desde ahí se copia a Word con su formato", &it);
    const std::string any = !f.pdf.empty() ? f.pdf : !f.png.empty() ? f.png : !f.html.empty() ? f.html : f.svg;
    open("dir", "Carpeta", std::filesystem::path(any).parent_path().string(), "La carpeta donde están los archivos", nullptr);      // mirarla no es llevarse nada
}

static void sideTake(App& a, const TsItem& it, float w) {
    sideTitle("Llevar al informe"); sideFiles(a, it, w);
    if (!it.table.empty()) {
        ui::text(ui::F.tiny, ui::TEXT3, "Copiar la tabla para"); ui::Flow row(w);
        if (row.button("tsv", "Excel")) copyText(a, "la tabla, para Excel", it.table.tsv(), &it);
        if (row.button("tex", "LaTeX")) copyText(a, "la tabla, en LaTeX", it.table.asLatex(), &it);
        if (row.button("md", "Markdown")) copyText(a, "la tabla, en Markdown", it.table.asMarkdown(), &it);
    }
    ui::text(ui::F.tiny, ui::TEXT3, "Copiar"); ui::Flow row(w);
    if (!it.caption.empty() && row.button("pie", "El pie")) copyText(a, "el pie", it.caption, &it);
    if (row.button("texto", "El texto")) copyText(a, "el texto de la ficha", it.plain(), &it);
    if (!it.latex.empty() && row.button("formulas", "Las fórmulas")) copyText(a, "las fórmulas, en LaTeX", it.latex, &it);
}

static void sideSource(const TsItem& it, float w) {
    if (it.runs.empty() && it.section.empty() && it.data.empty()) return;
    sideTitle("De dónde sale");
    if (!it.runs.empty()) ui::para(ui::F.small, ui::TEXT2, "Corridas: " + it.runs, w, 1.24f);
    if (!it.section.empty()) ui::para(ui::F.small, ui::TEXT2, "Metodología: " + it.section, w, 1.24f);
    for (auto& d : it.data) ui::para(ui::F.tiny, ui::TEXT3, ui::breakLong(ui::F.tiny, d, w), w, 1.2f);
}

// Una línea que abre otra ficha: el punto de estado y el nombre, en las líneas que haga falta
static bool itemLink(const TsItem& it, float w, unsigned col = ui::TEXT2) {
    const float in = ui::px(18); const std::string t = ui::wrapLines(ui::F.small, it.brief, w - in);
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    ImGui::PushID(it.id.c_str()); ImGui::InvisibleButton("ir", ImVec2(w, ui::linesHeight(ui::F.small, t, 1.2f))); ImGui::PopID();
    const bool hov = ImGui::IsItemHovered();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    stateDot(dl, ImVec2(p.x + ui::px(5), p.y + ui::F.small->FontSize * 0.55f), it.state, 4.f);
    ui::drawLines(dl, ui::F.small, ImVec2(p.x + in, p.y), ui::hex(hov ? ui::ACCENT_HI : col), t, 1.2f);
    return ImGui::IsItemClicked();
}

static void fichaSide(App& a, const TsItem& it, float w) {
    std::string open;                                    // se abre al final: abrirla antes cambiaría de elemento a mitad del dibujo
    sideState(it, w); sideNotes(a, it, w); sideTake(a, it, w); sideSource(it, w);
    std::vector<const TsItem*> near;
    for (auto& id : it.related) if (const TsItem* q = a.ts.T.find(id)) near.push_back(q);
    if (!near.empty()) sideTitle("Relacionados");
    for (auto* q : near) if (itemLink(*q, w)) open = q->id;
    ui::vspace(20);
    if (!open.empty()) tesisGo(a, TsPlace::Item, open);
}
