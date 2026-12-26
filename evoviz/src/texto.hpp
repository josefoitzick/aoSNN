// evoviz: texto para leer. Párrafos con interlineado cómodo, listas, tablas y botones que siguen en la línea de abajo cuando no caben.
// (ui::textWrapped usa el alto de letra de ImGui, sin interlineado: sirve para rótulos, no para una página.)
#pragma once
#include <functional>
#include "tesis.hpp"
#include "ui_theme.hpp"

namespace ui {

// ---------------------------------------------------------------- párrafos

inline float rowOf(ImFont* f, float lead = 1.32f) { return std::floor(f->FontSize * lead); }
inline int countLines(const std::string& lines) { return 1 + static_cast<int>(std::count(lines.begin(), lines.end(), '\n')); }
inline float linesHeight(ImFont* f, const std::string& lines, float lead = 1.32f) {
    return lines.empty() ? 0.f : (countLines(lines) - 1) * rowOf(f, lead) + std::ceil(f->FontSize * 1.1f);
}

// Parte las palabras que solas no caben en `w` (las rutas de archivos), de preferencia después de «/», «_», «.» o «-»
inline std::string breakLong(ImFont* f, const std::string& s, float w) {
    std::string out;
    for (size_t i = 0; i < s.size();) {
        const size_t e = std::min(s.find_first_of(" \n", i), s.size());
        std::string word = s.substr(i, e - i);
        while (textSize(f, word).x > w) {
            size_t cut = 0, nice = 0;
            for (size_t k = 1; k < word.size(); k++) {
                if ((static_cast<unsigned char>(word[k]) & 0xC0) == 0x80) continue;             // no cortar una letra con acento
                if (textSize(f, word.substr(0, k)).x > w) break;
                cut = k; if (std::string("/_.-").find(word[k - 1]) != std::string::npos) nice = k;
            }
            if (nice) cut = nice;
            if (!cut) break;                                                                    // ni una letra cabe
            out += word.substr(0, cut) + "\n"; word = word.substr(cut);
        }
        out += word; if (e < s.size()) out += s[e];
        i = e + 1;
    }
    return out;
}

// Un texto puesto a mitad de una frase: «Cerca del 3 de enero» → «cerca del 3 de enero». Los nombres propios y las siglas quedan igual
inline std::string midSentence(std::string s) {
    for (const char* name : {"Hopper", "Walker", "Ant", "Optuna", "Gymnasium"}) if (s.rfind(name, 0) == 0) return s;
    if (s.size() > 1 && std::isupper(static_cast<unsigned char>(s[0])) && std::islower(static_cast<unsigned char>(s[1])))
        s[0] = static_cast<char>(std::tolower(static_cast<unsigned char>(s[0])));
    return s;
}

// Dibuja líneas ya repartidas (con wrapLines) y devuelve el alto que ocupan. Las que quedan fuera de la vista no se dibujan
inline float drawLines(ImDrawList* dl, ImFont* f, ImVec2 p, ImU32 col, const std::string& lines, float lead = 1.32f) {
    if (lines.empty()) return 0;
    const float row = rowOf(f, lead), top = dl->GetClipRectMin().y - row, bottom = dl->GetClipRectMax().y; float y = p.y;
    for (size_t i = 0; i <= lines.size();) {
        const size_t e = std::min(lines.find('\n', i), lines.size());
        if (y > top && y < bottom && e > i) drawText(dl, f, ImVec2(p.x, y), col, lines.c_str() + i, lines.c_str() + e);
        y += row; i = e + 1;
    }
    return linesHeight(f, lines, lead);
}
// Un párrafo en el flujo de ImGui
inline void para(ImFont* f, unsigned col, const std::string& t, float w, float lead = 1.32f) {
    if (t.empty()) return;
    const float h = drawLines(ImGui::GetWindowDrawList(), f, ImGui::GetCursorScreenPos(), hex(col), wrapLines(f, t, w), lead);
    ImGui::Dummy(ImVec2(w, h));
}

// Un texto de la ficha: párrafos separados por una línea en blanco y listas con «- »
inline void article(ImFont* f, unsigned col, const std::string& t, float w) {
    std::vector<std::string> parts; bool open = false;                      // open: la línea que viene sigue el mismo párrafo
    for (size_t i = 0; i <= t.size();) {
        const size_t e = std::min(t.find('\n', i), t.size()); std::string line = t.substr(i, e - i); i = e + 1;
        while (!line.empty() && line.back() == ' ') line.pop_back();
        if (line.empty()) { open = false; continue; }
        const bool item = line.compare(0, 2, "- ") == 0;
        if (open && !item) parts.back() += " " + line; else parts.push_back(line);
        open = true;
    }
    const float gap = std::floor(f->FontSize * 0.55f), in = px(18); ImDrawList* dl = ImGui::GetWindowDrawList();
    for (size_t k = 0; k < parts.size(); k++) {
        const bool item = parts[k].compare(0, 2, "- ") == 0; const ImVec2 p = ImGui::GetCursorScreenPos();
        const std::string s = wrapLines(f, item ? parts[k].substr(2) : parts[k], item ? w - in : w);
        if (item) dl->AddCircleFilled(ImVec2(p.x + px(5), p.y + f->FontSize * 0.56f), px(2.4f), hex(TEXT3), 10);
        const float h = drawLines(dl, f, ImVec2(item ? p.x + in : p.x, p.y), hex(col), s);
        const bool last = k + 1 == parts.size();
        ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(w, h)); if (!last) { ImGui::SetCursorPosY(ImGui::GetCursorPosY() - ImGui::GetStyle().ItemSpacing.y + gap); }
    }
}

// Un párrafo hecho de trozos, con un espacio entre ellos, que se reparte en líneas como cualquier otro. Cada trozo lleva su color y, si se quiere resaltar, un
// fondo. Los textos vienen con un solo espacio entre palabras. Devuelve el alto
struct Span { std::string text; unsigned col, bg = 0; };
inline float drawSpans(ImDrawList* dl, ImFont* f, ImVec2 p, const std::vector<Span>& v, float w, float lead = 1.32f) {
    std::string all;
    for (auto& s : v) if (!s.text.empty()) all += (all.empty() ? "" : " ") + s.text;
    const std::string lines = breakLong(f, wrapLines(f, all, w), w); const float row = rowOf(f, lead), gap = textSize(f, " ").x;
    float x = p.x, y = p.y; size_t i = 0;                                    // i: por dónde va en `lines`
    auto down = [&]() { x = p.x; y += row; };
    for (auto& s : v) {
        if (s.text.empty()) continue;
        if (i > 0 && lines[i++] == '\n') down(); else if (i > 0) x += gap;
        for (size_t k = 0; k < s.text.size();) {
            const size_t n = std::min(s.text.size() - k, std::min(lines.find('\n', i), lines.size()) - i);
            const char* b = lines.c_str() + i; const float pw = textSize(f, b, b + n).x;
            if (s.bg) dl->AddRectFilled(ImVec2(x - px(1), y - px(1)), ImVec2(x + pw + px(1), y + f->FontSize + px(1)), hex(s.bg), px(3));
            drawText(dl, f, ImVec2(x, y), hex(s.col), b, b + n);
            x += pw; i += n; k += n;
            if (k < s.text.size()) { down(); i++; k += s.text[k] == ' '; }   // el salto ocupa el lugar del espacio, o corta una palabra muy larga
        }
    }
    return linesHeight(f, lines, lead);
}

// Una frase con un signo delante (lo que se puede escribir, lo que no, a qué tener ojo)
inline void signedLine(const char* icon, unsigned icon_col, ImFont* f, unsigned col, const std::string& t, float w) {
    const float in = px(26); const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    drawText(dl, F.small, ImVec2(p.x, p.y + (f->FontSize - F.small->FontSize) * 0.5f + px(0.5f)), hex(icon_col), icon);
    const float h = drawLines(dl, f, ImVec2(p.x + in, p.y), hex(col), wrapLines(f, t, w - in));
    ImGui::Dummy(ImVec2(w, h));
}

// ---------------------------------------------------------------- botones en fila

inline float buttonWidth(const std::string& label, const char* icon = nullptr) {
    return textSize(F.smallM, icon ? std::string(icon) + (label.empty() ? "" : "  " + label) : label).x + px(label.empty() ? 16 : 24);
}
// Botones uno al lado del otro: el que no cabe sigue en la línea de abajo
class Flow {
public:
    explicit Flow(float width) : w(width) {}
    bool button(const char* id, const std::string& label, int style = BtnSecondary, const char* icon = nullptr, bool enabled = true, float least = 0) {
        const float bw = std::min(w, std::max(least, buttonWidth(label, icon)));
        if (used > 0 && used + px(8) + bw <= w) { ImGui::SameLine(0, px(8)); used += px(8) + bw; } else used = bw;
        return ui::button(id, label, style, icon, least, enabled, px(32));
    }
private:
    float w, used = 0;
};

// Una palabra que se puede pulsar, dentro de una fila de texto
inline bool link(const char* id, ImFont* f, const std::string& t, unsigned col = ACCENT_HI, float w = 0) {
    const ImVec2 p = ImGui::GetCursorScreenPos(), z = textSize(f, t);
    ImGui::InvisibleButton(id, ImVec2(std::max(w, z.x), z.y));
    const bool hov = ImGui::IsItemHovered(); ImDrawList* dl = ImGui::GetWindowDrawList();
    if (hov) { ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); dl->AddLine(ImVec2(p.x, p.y + z.y), ImVec2(p.x + z.x, p.y + z.y), hex(col, 0.7f)); }
    drawText(dl, f, p, hex(hov ? TEXT : col), t);
    return ImGui::IsItemClicked();
}

// ---------------------------------------------------------------- tablas

// Reparte el ancho. Cada columna tiene tres medidas: la mínima (su palabra más larga), la buena (sus celdas en una línea y su título en dos) y la
// holgada (el título también en una). Si caben las buenas, lo que sobra es para los títulos. Si no caben, el ancho va según la raíz de cuánto texto
// tiene cada columna, que es el reparto que deja la tabla más baja. Si no caben ni las mínimas, queda más ancha que `w` y se desplaza hacia el lado
inline std::vector<float> columnWidths(const evoviz::TsTable& t, float w, float gap, ImFont* f, ImFont* strong) {
    const size_t n = t.width(); const float most = f->FontSize * 34.f, longest = f->FontSize * 19.f;     // lo más ancho de una columna y de una palabra
    std::vector<float> lo(n, px(24)), mid(n), hi(n), load(n), out(n);
    auto line = [&](ImFont* q, const std::string& s) { return textSize(q, s).x + 1; };
    auto word = [&](ImFont* q, const std::string& s) {
        float m = 0;
        for (size_t i = 0, e; i < s.size(); i = e + 1) { e = std::min(s.find(' ', i), s.size()); m = std::max(m, std::min(longest, line(q, s.substr(i, e - i)))); }
        return m;
    };
    for (size_t j = 0; j < n; j++) {
        for (size_t i = 0; i < t.rows.size(); i++) {
            ImFont* q = t.bold.count(static_cast<int>(i)) ? strong : f; const std::string& s = t.cell(i, j); const float x = line(q, s);
            lo[j] = std::max(lo[j], word(q, s)); mid[j] = std::max(mid[j], std::min(most, x)); load[j] += x;
        }
        const std::string head = j < t.columns.size() ? t.columns[j] : ""; const float x = std::min(most, line(strong, head));
        lo[j] = std::max(lo[j], word(strong, head)); mid[j] = std::max({mid[j], lo[j], x * 0.55f}); hi[j] = std::max(mid[j], x);
    }
    auto sum = [](const std::vector<float>& v) { float s = 0; for (float x : v) s += x; return s; };
    const float room = w - gap * (n > 0 ? n - 1 : 0), a = sum(lo), b = sum(mid), c = sum(hi);
    if (a >= room || b <= room) {
        const float more = c <= room ? 1.f : std::max(0.f, room - b) / std::max(1.f, c - b);
        for (size_t j = 0; j < n; j++) out[j] = b <= room ? mid[j] + (hi[j] - mid[j]) * more : lo[j] + (mid[j] - lo[j]) * 0.35f;
        return out;
    }
    float low = 0, high = room;                                                                          // se busca cuánto dar por unidad para llenar el ancho justo
    for (int step = 0; step < 24; step++) {
        const float k = (low + high) * 0.5f;
        for (size_t j = 0; j < n; j++) out[j] = std::max(lo[j], std::min(mid[j], k * std::sqrt(load[j])));
        (sum(out) > room ? high : low) = k;
    }
    for (size_t j = 0; j < n; j++) out[j] = std::max(lo[j], std::min(mid[j], low * std::sqrt(load[j])));
    return out;
}

// Una tabla lista para dibujarse: sus celdas ya repartidas en líneas y el alto de cada fila
struct TableLayout {
    ImFont *f = nullptr, *strong = nullptr; float gap = 0, pad = 0, w = 0, h = 0; bool head = false;
    std::vector<float> cw, rh; std::vector<std::vector<std::string>> cells;       // la fila 0 es el encabezado, si hay
};
inline TableLayout layoutTable(const evoviz::TsTable& t, float w, ImFont* f = nullptr, ImFont* strong = nullptr) {
    TableLayout q; q.f = f ? f : F.small; q.strong = strong ? strong : F.smallM; q.head = !t.columns.empty();
    q.gap = std::floor(q.f->FontSize * 1.15f); q.pad = std::floor(q.f->FontSize * 0.33f);
    const size_t n = t.width(); if (!n) return q;
    q.cw = columnWidths(t, w, q.gap, q.f, q.strong); q.w = q.gap * (n - 1);
    for (float c : q.cw) q.w += c;
    static const std::string none;
    for (int i = q.head ? -1 : 0; i < static_cast<int>(t.rows.size()); i++) {
        ImFont* g = i < 0 || t.bold.count(i) ? q.strong : q.f; std::vector<std::string> row; int most = 1;
        for (size_t j = 0; j < n; j++) {
            const std::string& s = i >= 0 ? t.cell(static_cast<size_t>(i), j) : j < t.columns.size() ? t.columns[j] : none;
            row.push_back(breakLong(g, wrapLines(g, s, q.cw[j]), q.cw[j])); most = std::max(most, countLines(row.back()));
        }
        q.rh.push_back((most - 1) * rowOf(g, 1.22f) + std::ceil(g->FontSize * 1.1f) + 2 * q.pad); q.h += q.rh.back();
        q.cells.push_back(std::move(row));
    }
    return q;
}

// Una fila, con su borde de arriba en p.y
inline void drawTableRow(const evoviz::TsTable& t, const TableLayout& q, size_t r, ImVec2 p) {
    const bool title = q.head && r == 0, on = !title && t.bold.count(static_cast<int>(r) - (q.head ? 1 : 0));            // on: una fila destacada
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImFont* f = title || on ? q.strong : q.f; const float e = p.y + q.rh[r]; float x = p.x;
    if (on) dl->AddRectFilled(ImVec2(p.x - px(6), p.y), ImVec2(p.x + q.w + px(6), e), hex(ACCENT_LO, 0.55f), px(6));
    for (size_t j = 0; j < q.cw.size(); j++) {
        const char al = t.alignOf(j); const std::string& s = q.cells[r][j];
        float yy = title ? e - q.pad - linesHeight(f, s, 1.22f) : p.y + q.pad;                                            // los títulos, apoyados abajo
        for (size_t i = 0; i <= s.size();) {
            const size_t z = std::min(s.find('\n', i), s.size()); const std::string line = s.substr(i, z - i); const float lw = textSize(f, line).x;
            drawText(dl, f, ImVec2(al == 'r' ? x + q.cw[j] - lw : al == 'c' ? x + (q.cw[j] - lw) * 0.5f : x, yy), hex(title ? TEXT2 : TEXT), line);
            yy += rowOf(f, 1.22f); i = z + 1;
        }
        x += q.cw[j] + q.gap;
    }
    dl->AddLine(ImVec2(p.x, e - 0.5f), ImVec2(p.x + q.w, e - 0.5f), hex(title ? LINE2 : LINE));
}
// En una tabla larga los títulos de las columnas se quedan arriba mientras se baja
inline void drawTable(const evoviz::TsTable& t, const TableLayout& q, ImVec2 p) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float top = dl->GetClipRectMin().y, bottom = dl->GetClipRectMax().y; float y = p.y;
    for (size_t r = 0; r < q.cells.size(); y += q.rh[r++]) if (y + q.rh[r] > top && y < bottom) drawTableRow(t, q, r, ImVec2(p.x, y));
    if (!q.head || p.y >= top || y - q.rh.back() < top + q.rh[0]) return;
    const float x0 = p.x - px(6), x1 = p.x + q.w + px(6), under = top + q.rh[0]; const ImU32 on = hex(BG1), off = hex(BG1, 0.f);
    dl->AddRectFilled(ImVec2(x0, top), ImVec2(x1, under), on); dl->AddRectFilledMultiColor(ImVec2(x0, under), ImVec2(x1, under + px(12)), on, on, off, off);
    drawTableRow(t, q, 0, ImVec2(p.x, top));
}
// Donde la tabla sigue más allá del borde, se desvanece: avisa que hay que desplazarla. Va al final, dentro de su ventana
inline void fadeWhereItGoesOn() {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const ImVec2 a = dl->GetClipRectMin(), b = dl->GetClipRectMax(); const float s = px(44);
    const ImU32 on = hex(BG1), off = hex(BG1, 0.f); const float x = ImGui::GetScrollX();
    if (x > 1) dl->AddRectFilledMultiColor(a, ImVec2(a.x + s, b.y), on, off, off, on);
    if (x < ImGui::GetScrollMaxX() - 1) dl->AddRectFilledMultiColor(ImVec2(b.x - s, a.y), b, off, on, on, off);
    if (ImGui::GetScrollY() < ImGui::GetScrollMaxY() - 1) dl->AddRectFilledMultiColor(ImVec2(a.x, b.y - s), b, off, off, on, on);
}
// En el flujo de la página: si es más ancha que `w`, con desplazamiento hacia el lado
inline void table(const char* id, const evoviz::TsTable& t, float w) {
    const TableLayout q = layoutTable(t, w - px(6)); if (q.cells.empty()) return;
    const bool wide = q.w > w; if (wide) ImGui::BeginChild(id, ImVec2(w, q.h + px(18)), false, ImGuiWindowFlags_HorizontalScrollbar);
    const ImVec2 p = ImGui::GetCursorScreenPos(); drawTable(t, q, p); ImGui::Dummy(ImVec2(q.w, q.h));
    if (wide) { fadeWhereItGoesOn(); ImGui::EndChild(); }
}

} // namespace ui
