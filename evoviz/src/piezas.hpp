// evoviz: las piezas de Tesis que comparten el índice, los capítulos, la ficha, Presentar y el buscador: el punto de estado, la marca del autor y las
// figuras (qué archivo se ve, de qué tamaño y cómo se dibuja).
#pragma once
#include "barra.hpp"

// ---------------------------------------------------------------- el estado de un elemento

static unsigned stateColor(TsState s) {
    switch (s) {
        case TsState::Ready: return ui::GOOD;
        case TsState::Running: return ui::WARN;
        case TsState::Draft: return ui::ACCENT_HI;
        default: return ui::TEXT3;
    }
}

// Cada estado con una forma distinta, además del color: listo, círculo lleno; en curso, a medio llenar; borrador, rombo; falta, círculo vacío
static void stateDot(ImDrawList* dl, ImVec2 c, TsState s, float radius = 4.5f) {
    const float r = ui::px(radius), line = std::max(1.f, ui::px(1.4f)), quarter = 1.5707963f; const ImU32 col = ui::hex(stateColor(s));
    if (s == TsState::Ready) { dl->AddCircleFilled(c, r, col, 20); return; }
    if (s == TsState::Draft) {
        dl->AddQuad(ImVec2(c.x, c.y - r), ImVec2(c.x + r, c.y), ImVec2(c.x, c.y + r), ImVec2(c.x - r, c.y), col, line);
        return;
    }
    dl->AddCircle(c, r - line * 0.5f, col, 20, line);
    if (s == TsState::Running) { dl->PathArcTo(c, r - line * 0.5f, quarter, 3 * quarter, 14); dl->PathFillConvex(col); }
}

// Lo mismo para una línea del calendario: corriendo, en cola o sólo planeado
static TsState dueState(const TsDue& d) {
    return d.state == "corriendo" ? TsState::Running : d.state == "listo" ? TsState::Ready : TsState::Missing;
}
static const char* dueName(const TsDue& d) {
    return d.state == "corriendo" ? "corriendo" : d.state == "en_cola" ? "en cola" : d.state == "listo" ? "listo" : "";
}

// Qué cambió en un elemento desde que el autor se lo llevó; nullptr si nada
static const TsChanges* newsOf(const App& a, const TsItem& it) {
    const auto f = a.ts.news.find(it.id);
    return f == a.ts.news.end() ? nullptr : &f->second;
}
static std::string newsLine(const TsChanges& c) { return "Cambió después de que lo usaste el " + longDate(c.date.substr(0, 10)) + ": " + c.summary() + "."; }

// La marca de un elemento en el índice y en las tarjetas, con su borde derecho en `right`. Si cambió después de que el autor lo usó, eso es lo primero; si
// no, hasta dónde llegó con él: un visto bueno si ya lo escribió, un lápiz si va en borrador
static const char* const PROGRESS_NAMES[] = {"Sin usar", "En borrador", "Escrito"};
static const char* const NEWS_ICON = ICON_FA_CIRCLE_EXCLAMATION;
static void authorMark(const App& a, const TsItem& it, ImDrawList* dl, ImVec2 right) {
    const int p = a.ts.notes.at(it.id).progress; const bool news = newsOf(a, it) != nullptr;
    if (!news && p <= 0) return;
    ui::drawTextRight(dl, ui::F.tiny, ImVec2(right.x, right.y - ui::F.tiny->FontSize * 0.5f), ui::hex(news ? ui::SERIOUS : p == 2 ? ui::GOOD : ui::WARN),
                      news ? NEWS_ICON : p == 2 ? ICON_FA_CHECK : ICON_FA_PEN);
}

// ---------------------------------------------------------------- las figuras

// ¿Existe el archivo? Se mira cada segundo y medio: puede haber decenas de miniaturas a la vista
static bool fileThere(const std::string& path) {
    struct Seen { double t = -9; bool ok = false; };
    static std::map<std::string, Seen> all;
    Seen& s = all[path]; const double now = ImGui::GetTime();
    if (now - s.t > 1.5) { std::error_code ec; s = {now, std::filesystem::exists(path, ec)}; }
    return s.ok;
}

// Qué archivo se ve y sobre qué: la figura de papel lleva una hoja blanca si la app está en oscuro; la de pantalla, un fondo oscuro si está en claro
struct FigFile { std::string path; enum { Bare, White, Dark } sheet = Bare; };

// En claro la de papel y en oscuro la de pantalla, o la de papel si se pide «como en el informe». Si esa no está, la otra
static FigFile figFile(const TsItem& it, bool mini, bool paper) {
    const std::string dir = tesisDir() + "/figuras/", name[2] = {it.id + "_osc.png", it.id + ".png"};
    const bool want = paper || ui::LIGHT;
    for (const bool on_paper : {want, !want}) for (const bool small : {mini, !mini}) {
        const std::string p = dir + (small ? "mini/" : "") + name[on_paper];
        if (fileThere(p)) return {p, on_paper && !ui::LIGHT ? FigFile::White : !on_paper && ui::LIGHT ? FigFile::Dark : FigFile::Bare};
    }
    return {};
}

// El tamaño con que se ve en una caja de w × h: entera y nunca más grande que su archivo
static ImVec2 figSize(const TsItem& it, const FigFile& f, float w, float h) {
    float iw = static_cast<float>(it.fig_w), ih = static_cast<float>(it.fig_h);
    const bool known = (iw > 0 && ih > 0) || Textures::get().fileSize(f.path, iw, ih);
    if (!known) { iw = 2000; ih = 1000; }                                                    // todavía no se sabe: una caja de dos por uno
    const float per_point = ImGui::GetIO().DisplayFramebufferScale.x, k = std::min({w / iw, h / ih, 1.f / std::max(1.f, per_point)});
    return ImVec2(std::floor(iw * k), std::floor(ih * k));
}

// La dibuja centrada en su caja. Mientras se lee queda el lugar en blanco; si no se puede ver, lo dice
static void drawFigure(const FigFile& f, ImVec2 p, ImVec2 z, float pad = 0) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 fs = ImGui::GetIO().DisplayFramebufferScale;
    const ImVec2 e(p.x + z.x, p.y + z.y), mid((p.x + e.x) * 0.5f, (p.y + e.y) * 0.5f);
    if (!ImGui::IsRectVisible(p, e)) return;
    auto missing = [&](const std::string& why) {
        dl->AddRectFilled(p, e, ui::hex(ui::BG2), ui::px(8));
        const float w = z.x - ui::px(24); const std::string lines = ui::breakLong(ui::F.small, ui::wrapLines(ui::F.small, why, w), w);
        const float up = (ui::countLines(lines) - 1) * ui::F.small->FontSize * 0.6f;                                      // el bloque, centrado también a lo alto
        ui::drawTextBlock(dl, ui::F.small, ImVec2(mid.x, mid.y - up), ui::hex(ui::TEXT3), lines, w);
    };
    if (f.path.empty()) { missing("Falta dibujar esta figura"); return; }
    const float w = z.x - 2 * pad, h = z.y - 2 * pad;
    if (w < 8 || h < 8) return;
    const Texture& t = Textures::get().find(f.path, static_cast<int>(w * fs.x + 0.5f), static_cast<int>(h * fs.y + 0.5f));
    if (f.sheet != FigFile::Bare) dl->AddRectFilled(p, e, f.sheet == FigFile::White ? IM_COL32_WHITE : IM_COL32(11, 15, 22, 255), ui::px(8));
    if (t.state == Texture::Missing) { missing(t.err); return; }
    if (t.state != Texture::Ready) return;

    const float tw = t.w / fs.x, th = t.h / fs.y; float k = std::min(w / tw, h / th);
    if (k > 0.985f && k < 1.015f) k = 1.f;                                                   // a su tamaño exacto, sin remuestrear: el texto queda nítido
    const ImVec2 q(std::floor(mid.x - tw * k * 0.5f), std::floor(mid.y - th * k * 0.5f));
    dl->AddImage(t.tex(), q, ImVec2(q.x + tw * k, q.y + th * k));
}

// El gráfico de la app que muestra lo mismo que esta ficha, o -1
static int graphIndex(const App& a, const std::string& id) {
    if (!a.gr.ok || id.empty()) return -1;
    for (size_t i = 0; i < a.gr.G.items.size(); i++) if (a.gr.G.items[i].id == id) return static_cast<int>(i);
    return -1;
}

// ---------------------------------------------------------------- empezar y terminar de presentar

static bool presentable(const TsItem& it) { return it.has_fig || !it.table.empty(); }
static void presentStart(App& a) {
    a.ts.present = true; a.ts.present_from = ImGui::GetTime();
    if (!a.fullscreen) { a.toggle_full = true; a.ts.present_full = true; }
}
static void presentStop(App& a) {
    a.ts.present = false;
    if (a.ts.present_full && a.fullscreen) a.toggle_full = true;
    a.ts.present_full = false; a.ts.scroll_to = 0; a.ts.reveal = true;
}
