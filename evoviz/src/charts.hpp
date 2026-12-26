// evoviz: gráficos dibujados a mano con el estilo de la app y con el detalle al pasar el cursor. Filas (puntos con su intervalo, barras,
// uniones), líneas con banda, nube de puntos y áreas apiladas. Los usan el Estudio y la pestaña Gráficos; los datos son los de graficos.hpp.
#pragma once
#include "app_state.hpp"
#include "nombres.hpp"
#include "texto.hpp"

// Las tres fases de la tabla y la mezcla afinada. La tercera es la versión anterior del AOS con estado: va en verde apagado, porque el vivo es del Q-learning
const unsigned ARM_COL[3] = {0xA9B4C2, 0xFF8A3D, 0x6FA38D}, TUNED_COL = 0x4F9BFF;

namespace chart {

struct Hit { int row = -1, dot = -1; bool clicked = false; float height = 0; };

inline void tip(const std::string& s) {
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(11), ui::px(9))); ImGui::BeginTooltip(); ImGui::PushFont(ui::F.small);
    ImGui::PushTextWrapPos(ui::px(400)); ImGui::TextUnformatted(s.c_str()); ImGui::PopTextWrapPos(); ImGui::PopFont(); ImGui::EndTooltip(); ImGui::PopStyleVar();
}

inline double unitPos(const GrAxis& a, double v) { return a.log ? (std::log(std::max(1e-9, v)) - std::log(a.lo)) / (std::log(a.hi) - std::log(a.lo)) : (v - a.lo) / (a.hi - a.lo); }
inline float at(const GrAxis& a, double v, float x0, float x1) { return x0 + (x1 - x0) * static_cast<float>(std::max(0.0, std::min(1.0, unitPos(a, v)))); }

inline void dashV(ImDrawList* dl, float x, float y0, float y1, ImU32 col, float w = 2.f) { for (float y = y0; y < y1; y += ui::px(9)) dl->AddLine(ImVec2(x, y), ImVec2(x, std::min(y1, y + ui::px(5.5f))), col, w); }
inline void dashH(ImDrawList* dl, float y, float x0, float x1, ImU32 col, float w = 2.f) { for (float x = x0; x < x1; x += ui::px(9)) dl->AddLine(ImVec2(x, y), ImVec2(std::min(x1, x + ui::px(5.5f)), y), col, w); }

inline void mark(ImDrawList* dl, ImVec2 c, float r, unsigned col, int shape, unsigned bg, float alpha = 1.f) {
    if (shape == 4) { dl->AddCircleFilled(c, r + ui::px(1), ui::hex(bg), 24); dl->AddCircle(c, r - ui::px(0.6f), ui::hex(col, alpha), 24, ui::px(2)); return; }
    ui::drawMarker(dl, c, r + ui::px(2), ui::hex(bg, alpha), shape); ui::drawMarker(dl, c, r, ui::hex(col, alpha), shape);
}

// Leyenda en una o más líneas; devuelve su altura
inline float legend(ImDrawList* dl, ImVec2 p, float w, const std::vector<GrKey>& keys, ImFont* f = nullptr) {
    if (keys.empty()) return 0; if (!f) f = ui::F.small; const float lh = ui::px(22); float x = p.x, y = p.y;
    for (auto& k : keys) {
        const float tw = ui::textSize(f, k.name).x, iw = k.shape == 8 ? ui::px(14) : k.shape >= 5 ? ui::px(24) : ui::px(17); if (x > p.x && x + iw + tw > p.x + w) { x = p.x; y += lh; }
        const float cy = y + lh * 0.5f;
        if (k.shape == 5) dl->AddLine(ImVec2(x, cy), ImVec2(x + ui::px(17), cy), ui::hex(k.color), ui::px(2.6f));
        else if (k.shape == 6) dashH(dl, cy, x, x + ui::px(18), ui::hex(k.color), ui::px(2.2f));
        else if (k.shape == 8) dl->AddLine(ImVec2(x + ui::px(6), cy - ui::px(7.5f)), ImVec2(x + ui::px(6), cy + ui::px(7.5f)), ui::hex(k.color), ui::px(2.8f));
        else if (k.shape == 7) dl->AddRectFilled(ImVec2(x, cy - ui::px(5)), ImVec2(x + ui::px(17), cy + ui::px(5)), ui::hex(k.color), ui::px(3));
        else mark(dl, ImVec2(x + ui::px(6), cy), ui::px(5.4f), k.color, k.shape, ui::BG1);
        ui::drawText(dl, f, ImVec2(x + iw, cy - f->FontSize * 0.5f), ui::hex(ui::TEXT), k.name); x += iw + tw + ui::px(18);
    }
    return y + lh - p.y;
}

inline std::string tickText(const GrAxis& a, double v, bool last) { return ui::fmt("%g", v) + (last && !a.unit.empty() ? (a.unit == "%" ? " %" : " " + a.unit) : ""); }

inline float rowsHeight(const std::vector<GrRow>& rows, float rowh, float headh, bool axis_name) { float h = 0; for (auto& r : rows) h += r.head ? headh : rowh; return h + ui::px(axis_name ? 40 : 22); }

// La letra de una fila según su alto, y si la nota le cabe debajo del nombre
struct RowLook { ImFont *plain, *strong; bool big, stack; };
inline RowLook rowLook(float rowh) {
    const bool big = rowh >= ui::px(44);
    return {big ? ui::F.body : ui::F.small, big ? ui::F.bodyM : ui::F.smallM, big, rowh >= ui::px(38)};
}
// El nombre de una fila en `w`: entero si cabe; si no, con «(anterior)» en vez de «(versión anterior)»; si la fila es alta (`h`), en dos líneas; y si no, cortado
constexpr float NAME_LEAD = 1.14f;
inline std::string rowName(ImFont* f, const std::string& name, float w, float h) {
    if (ui::textSize(f, name).x <= w) return name;
    const std::string brief = evoviz::shortOlder(name); const size_t cut = ui::wrapLines(f, brief, w).find('\n');
    if (cut == std::string::npos || h < 2 * ui::rowOf(f, NAME_LEAD)) return ui::ellipsize(f, brief, w);
    return brief.substr(0, cut) + "\n" + ui::ellipsize(f, brief.substr(cut + 1), w);
}
// Lo que ocupa el nombre más largo, con su nota. brief: con «(anterior)» en vez de «(versión anterior)»
inline float namesWidth(const std::vector<GrRow>& R, float rowh, bool brief = false) {
    const RowLook k = rowLook(rowh); float w = 0;
    for (auto& r : R) if (!r.head) {
        const float name = ui::textSize(r.on ? k.strong : k.plain, brief ? evoviz::shortOlder(r.name) : r.name).x, note = r.note.empty() ? 0.f : ui::textSize(ui::F.tiny, r.note).x;
        w = std::max(w, k.stack ? std::max(name, note) : note > 0 ? name + note + ui::px(8) : name);
    }
    return w;
}
// El alto de las filas: el que se pide o, si algún nombre no cabe en `lw`, uno donde quepan dos líneas
inline float rowFor(const std::vector<GrRow>& R, float rowh, float lw) {
    if (namesWidth(R, rowh, true) <= lw - ui::px(10)) return rowh;
    return std::max(rowh, ui::px(rowLook(rowh).big ? 60 : 37));
}

// Filas con un eje común. rowh = alto de cada fila; lw = ancho de los rótulos (0 = el que haga falta)
inline Hit rows(const char* id, ImVec2 p, float w, const std::vector<GrRow>& R, const GrAxis& ax, float rowh, float lw = 0, unsigned bg = ui::BG1, float headh = 0) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); Hit hit; if (headh <= 0) headh = ui::px(30); const RowLook look = rowLook(rowh); const bool big = look.big, stack = look.stack; ImFont *fn = look.plain, *fm = look.strong;
    float vw = 0; for (auto& r : R) if (!r.value.empty()) vw = std::max(vw, ui::textSize(fm, r.value).x + ui::px(12));
    if (lw <= 0) lw = std::min(namesWidth(R, rowh) + ui::px(20), w * 0.5f);
    const float top = std::isfinite(ax.ref) && !ax.ref_name.empty() && !R.empty() && !R[0].head ? ui::px(20) : 0.f;          // lugar para el nombre de la línea de referencia
    const float x0 = p.x + lw, x1 = p.x + w - std::max(vw, ui::px(14)), H = rowsHeight(R, rowh, headh, !ax.name.empty()) + top, y1 = p.y + H - ui::px(ax.name.empty() ? 22 : 40); hit.height = H;
    ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(id, ImVec2(w, H)); const bool in = ImGui::IsItemHovered(), click = ImGui::IsItemClicked(); const ImVec2 m = ImGui::GetIO().MousePos;
    float y = p.y + top; if (in) for (size_t i = 0; i < R.size(); i++) { const float h = R[i].head ? headh : rowh; if (m.y >= y && m.y < y + h && !R[i].head) hit.row = static_cast<int>(i); y += h; }
    y = p.y + top;
    for (size_t i = 0; i < R.size(); i++) {          // fondos
        const float h = R[i].head ? headh : rowh; const bool hv = hit.row == static_cast<int>(i) && (R[i].click || R[i].tag >= 0);
        if (R[i].on || hv) dl->AddRectFilled(ImVec2(p.x - ui::px(8), y + ui::px(1)), ImVec2(p.x + w + ui::px(4), y + h - ui::px(1)), ui::hex(ui::BG3, hv && !R[i].on ? 0.7f : 1.f), ui::px(7)); y += h;
    }
    const float g0 = p.y + top + (!R.empty() && R[0].head ? headh : 0);
    for (size_t k = 0; k < ax.ticks.size(); k++) { const float x = at(ax, ax.ticks[k], x0, x1); dl->AddLine(ImVec2(x, g0), ImVec2(x, y1), ui::hex(ui::INK, 0.08f)); ui::drawTextCentered(dl, ui::F.tiny, ImVec2(x, y1 + ui::px(11)), ui::hex(ui::TEXT3), tickText(ax, ax.ticks[k], k + 1 == ax.ticks.size())); }
    if (!ax.name.empty()) ui::drawTextCentered(dl, ui::F.tiny, ImVec2((x0 + x1) * 0.5f, y1 + ui::px(28)), ui::hex(ui::TEXT3), ax.name);
    if (std::isfinite(ax.ref)) dashV(dl, at(ax, ax.ref, x0, x1), g0, y1, ui::hex(ax.ref_color), ui::px(2));
    y = p.y + top; float best = ui::px(13);
    for (size_t i = 0; i < R.size(); i++) {
        const GrRow& r = R[i]; const float h = r.head ? headh : rowh, cy = y + h * 0.5f;
        if (r.head) { if (i) dl->AddRectFilled(ImVec2(p.x, y + ui::px(1)), ImVec2(p.x + w, y + h), ui::hex(bg)); ui::drawText(dl, ui::F.bodyM, ImVec2(p.x, y + h - ui::px(6) - ui::F.bodyM->FontSize), ui::hex(ui::TEXT), r.name); if (!r.note.empty()) ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::textSize(ui::F.bodyM, r.name).x + ui::px(10), y + h - ui::px(6.5f) - ui::F.small->FontSize), ui::hex(ui::TEXT3), r.note); y += h; continue; }
        const bool below = stack && !r.note.empty(); ImFont* f = r.on ? fm : fn; const float note_w = ui::textSize(ui::F.tiny, r.note).x;          // below: la nota va debajo del nombre; si no, al lado
        const std::string nm = rowName(f, r.name, std::max(ui::px(60), lw - ui::px(10) - (below || r.note.empty() ? 0.f : note_w + ui::px(8))), below ? h - ui::F.tiny->FontSize - ui::px(6) : h);
        const float up = (ui::countLines(nm) - 1) * ui::rowOf(f, NAME_LEAD) * 0.5f;          // con dos líneas, lo que sube la primera
        ui::drawLines(dl, f, ImVec2(p.x, (below ? cy - f->FontSize - ui::px(0.5f) : cy - f->FontSize * 0.5f) - up), ui::hex(r.on ? ui::TEXT : ui::TEXT2), nm, NAME_LEAD);
        if (below) ui::drawText(dl, ui::F.tiny, ImVec2(p.x, cy + ui::px(2) + up), ui::hex(ui::TEXT3), ui::ellipsize(ui::F.tiny, r.note, lw - ui::px(10)));
        else if (!r.note.empty()) ui::drawText(dl, ui::F.tiny, ImVec2(p.x + ui::textSize(f, nm).x + ui::px(8), cy - ui::F.tiny->FontSize * 0.5f + ui::px(0.5f)), ui::hex(ui::TEXT3), r.note);
        if (std::isfinite(r.bar)) {
            const float bh = std::min(ui::px(big ? 24 : 20), h * 0.56f), xb = std::max(x0 + ui::px(3), at(ax, r.bar, x0, x1)); dl->AddRectFilled(ImVec2(x0, cy - bh * 0.5f), ImVec2(xb, cy + bh * 0.5f), ui::hex(r.bar_color, 0.92f), ui::px(4), ImDrawFlags_RoundCornersRight);
            if (!r.value.empty()) ui::drawText(dl, fm, ImVec2(xb + ui::px(8), cy - fm->FontSize * 0.5f), ui::hex(ui::TEXT), r.value);
        } else if (!r.value.empty()) ui::drawTextRight(dl, fm, ImVec2(p.x + w, cy - fm->FontSize * 0.5f), ui::hex(ui::TEXT), r.value);
        if (!r.parts.empty()) {          // barra repartida: los tramos suman el total, separados por 2 px, con su rótulo adentro si cabe
            const float bh = std::min(ui::px(30), h * 0.62f); double acc = 0;
            for (auto& q : r.parts) { if (q.v <= 0) continue; const float a = at(ax, acc, x0, x1), b = at(ax, acc + q.v, x0, x1) - ui::px(2); acc += q.v; dl->AddRectFilled(ImVec2(a, cy - bh * 0.5f), ImVec2(std::max(a + ui::px(2), b), cy + bh * 0.5f), ui::hex(q.color), ui::px(4));
                const ImVec2 z = ui::textSize(fm, q.text); if (z.x + ui::px(12) < b - a) ui::drawText(dl, fm, ImVec2((a + b - z.x) * 0.5f, cy - z.y * 0.5f), ui::hex(ui::BG0), q.text); }
        }
        const size_t n = r.dots.size(); size_t nci = 0; bool small = false; for (auto& d : r.dots) { nci += std::isfinite(d.lo); small |= d.size < 0.8f; } const bool ci = nci > 1;          // varios con intervalo: cada uno en su carril. Uno solo: va al centro y los demás se acomodan alrededor
        const float gap = ci && n > 1 ? std::min(ui::px(9), (h - ui::px(8)) / n) : 0.f;
        std::vector<float> dodge(n, 0.f); if (!ci && !small && !r.join && n > 1) {          // puntos encimados: cada uno al lugar libre más cercano al centro de la fila
            std::vector<size_t> o; for (size_t k = 0; k < n; k++) if (std::isfinite(r.dots[k].v)) o.push_back(k); std::sort(o.begin(), o.end(), [&](size_t a, size_t b) { const bool ia = std::isfinite(r.dots[a].lo), ib = std::isfinite(r.dots[b].lo); return ia != ib ? ia : r.dots[a].v < r.dots[b].v; });
            const float need = ui::px(big ? 11.5f : 10.f), lim = std::max(0.f, h * 0.5f - ui::px(big ? 8 : 6)), st = std::min(need, std::max(ui::px(3), lim)); std::vector<ImVec2> put;
            for (size_t k : o) { const float x = at(ax, r.dots[k].v, x0, x1); float best_y = 0, far = -1; for (int q = 0; q < 15; q++) { const float dy = static_cast<float>((q + 1) / 2) * st * (q % 2 ? -1.f : 1.f); if (std::fabs(dy) > lim + 0.5f) break; float d = 1e9f; for (auto& z : put) d = std::min(d, std::hypot(x - z.x, dy - z.y)); if (d > far + 0.5f) { far = d; best_y = dy; } if (d >= need) break; } dodge[k] = best_y; put.push_back(ImVec2(x, best_y)); }
        }
        auto yo = [&](size_t k) { return ci && n > 1 ? cy + (k - (n - 1) * 0.5f) * gap : small && r.dots[k].size < 0.8f ? cy + (static_cast<int>(k * 7 % 5) - 2) * std::min(ui::px(3), h * 0.09f) : cy + dodge[k]; };
        if (r.join && n > 1) { const float a = at(ax, r.dots.front().v, x0, x1), b = at(ax, r.dots.back().v, x0, x1); if (std::fabs(b - a) > ui::px(12)) { const float s = b > a ? 1.f : -1.f, e = b - s * ui::px(7); dl->AddLine(ImVec2(a, cy), ImVec2(e - s * ui::px(4), cy), ui::hex(ui::TEXT3), ui::px(2)); dl->AddTriangleFilled(ImVec2(e, cy), ImVec2(e - s * ui::px(7), cy - ui::px(4.5f)), ImVec2(e - s * ui::px(7), cy + ui::px(4.5f)), ui::hex(ui::TEXT3)); } }
        for (size_t k = 0; k < n; k++) if (std::isfinite(r.dots[k].lo)) { const float yy = yo(k), a = at(ax, r.dots[k].lo, x0, x1), b = at(ax, r.dots[k].hi, x0, x1); dl->AddLine(ImVec2(a, yy), ImVec2(b, yy), ui::hex(r.dots[k].color, 0.85f), ui::px(2.4f)); }
        for (size_t k = 0; k < n; k++) { const GrDot& d = r.dots[k]; if (!std::isfinite(d.v)) continue; const ImVec2 c(at(ax, d.v, x0, x1), yo(k)); const float rr = ui::px(gap > 0 && gap < ui::px(8) ? 4.2f : big ? 6.2f : 5.4f) * d.size;
            if (d.size < 0.8f) { dl->AddCircleFilled(c, rr + ui::px(1), ui::hex(r.on ? ui::BG3 : bg, 0.8f), 14); dl->AddCircleFilled(c, rr, ui::hex(d.color, d.alpha), 14); } else mark(dl, c, rr, d.color, d.shape, r.on ? ui::BG3 : bg, d.alpha);
            if (in && hit.row == static_cast<int>(i)) { const float q = std::hypot(m.x - c.x, (m.y - c.y) * 0.8f); if (q < best) { best = q; hit.dot = static_cast<int>(k); } } }
        if (std::isfinite(r.tick)) { const float x = at(ax, r.tick, x0, x1); dl->AddLine(ImVec2(x, cy - h * 0.38f), ImVec2(x, cy + h * 0.38f), ui::hex(r.on ? ui::BG3 : bg), ui::px(5)); dl->AddLine(ImVec2(x, cy - h * 0.38f), ImVec2(x, cy + h * 0.38f), ui::hex(TUNED_COL), ui::px(2.6f)); }      // encima de los puntos: si no, la tapan
        y += h;
    }
    if (std::isfinite(ax.ref) && !ax.ref_name.empty() && !R.empty()) { const float x = at(ax, ax.ref, x0, x1), tw = ui::textSize(ui::F.tiny, ax.ref_name).x; ui::drawText(dl, ui::F.tiny, ImVec2(std::min(x - tw * 0.5f, p.x + w - tw), p.y + top + (R[0].head ? headh : 0) - ui::px(19)), ui::hex(ax.ref_color == TUNED_COL ? 0x9cc6ff : ui::TEXT2), ax.ref_name); }
    if (hit.row >= 0) {
        const GrRow& r = R[hit.row]; if (hit.dot >= 0 && !r.dots[hit.dot].tip.empty()) tip(r.dots[hit.dot].tip); else if (!r.tip.empty()) tip(r.tip);
        if (r.click || r.tag >= 0 || (hit.dot >= 0 && r.dots[hit.dot].tag >= 0)) { ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); hit.clicked = click; }
    }
    return hit;
}

inline void polyline(ImDrawList* dl, const std::vector<ImVec2>& q, ImU32 col, float w, bool dashed) {
    if (q.size() < 2) return; if (!dashed) { dl->AddPolyline(q.data(), static_cast<int>(q.size()), col, 0, w); return; }
    const float on = ui::px(6.5f), off = ui::px(4.5f); float acc = 0; bool pen = true;
    for (size_t i = 0; i + 1 < q.size(); i++) {
        float L = std::hypot(q[i + 1].x - q[i].x, q[i + 1].y - q[i].y), t = 0; if (L < 1e-4f) continue; const float ux = (q[i + 1].x - q[i].x) / L, uy = (q[i + 1].y - q[i].y) / L;
        while (t < L) { const float left = (pen ? on : off) - acc, s = std::min(left, L - t); if (pen) dl->AddLine(ImVec2(q[i].x + ux * t, q[i].y + uy * t), ImVec2(q[i].x + ux * (t + s), q[i].y + uy * (t + s)), col, w); t += s; acc += s; if (acc >= (pen ? on : off) - 1e-4f) { acc = 0; pen = !pen; } }
    }
}

// Valor de una serie en x (el de la muestra más cercana)
inline double valueAt(const GrSeries& s, double x) { if (s.x.empty()) return NAN; size_t b = 0; for (size_t i = 0; i < s.x.size(); i++) if (std::fabs(s.x[i] - x) < std::fabs(s.x[b] - x)) b = i; return b < s.y.size() ? s.y[b] : NAN; }

// Líneas con banda opcional; al pasar el cursor, una guía vertical y el valor de cada serie
inline void lines(const char* id, ImVec2 p, ImVec2 z, const std::vector<GrSeries>& S, const GrAxis& ax, const GrAxis& ay, unsigned bg = ui::BG1, bool end_names = false) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); float ml = 0, mr = ui::px(12); for (size_t k = 0; k < ay.ticks.size(); k++) ml = std::max(ml, ui::textSize(ui::F.tiny, tickText(ay, ay.ticks[k], k + 1 == ay.ticks.size())).x);
    if (end_names) for (auto& s : S) mr = std::max(mr, ui::textSize(ui::F.small, s.name).x + ui::px(16));
    const float x0 = p.x + ml + ui::px(9), x1 = p.x + z.x - mr, y0 = p.y + ui::px(ay.name.empty() ? 8 : 32), y1 = p.y + z.y - ui::px(ax.name.empty() ? 24 : 40); if (!ay.name.empty()) ui::drawText(dl, ui::F.small, p, ui::hex(ui::TEXT2), "↑ " + ay.name);
    ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(id, z); const bool in = ImGui::IsItemHovered(); const ImVec2 m = ImGui::GetIO().MousePos;
    for (size_t k = 0; k < ay.ticks.size(); k++) { const float y = at(ay, ay.ticks[k], y1, y0); dl->AddLine(ImVec2(x0, y), ImVec2(x1, y), ui::hex(ui::INK, k == 0 ? 0.2f : 0.08f)); ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 - ui::px(7), y - ui::F.tiny->FontSize * 0.5f), ui::hex(ui::TEXT3), tickText(ay, ay.ticks[k], k + 1 == ay.ticks.size())); }
    for (size_t k = 0; k < ax.ticks.size(); k++) ui::drawTextCentered(dl, ui::F.tiny, ImVec2(at(ax, ax.ticks[k], x0, x1), y1 + ui::px(12)), ui::hex(ui::TEXT3), tickText(ax, ax.ticks[k], k + 1 == ax.ticks.size()));
    if (!ax.name.empty()) ui::drawTextCentered(dl, ui::F.tiny, ImVec2((x0 + x1) * 0.5f, y1 + ui::px(29)), ui::hex(ui::TEXT3), ax.name);
    if (std::isfinite(ay.ref)) { const float y = at(ay, ay.ref, y1, y0); dashH(dl, y, x0, x1, ui::hex(ay.ref_color), ui::px(1.8f)); if (!ay.ref_name.empty()) ui::drawText(dl, ui::F.tiny, ImVec2(x0 + ui::px(6), y - ui::F.tiny->FontSize - ui::px(3)), ui::hex(0x9cc6ff), ay.ref_name); }
    dl->PushClipRect(ImVec2(x0, y0 - ui::px(6)), ImVec2(x1 + ui::px(6), y1 + ui::px(2)), true);
    for (auto& s : S) if (s.lo.size() == s.x.size() && s.hi.size() == s.x.size()) for (size_t i = 0; i + 1 < s.x.size(); i++)
        dl->AddQuadFilled(ImVec2(at(ax, s.x[i], x0, x1), at(ay, s.lo[i], y1, y0)), ImVec2(at(ax, s.x[i], x0, x1), at(ay, s.hi[i], y1, y0)), ImVec2(at(ax, s.x[i + 1], x0, x1), at(ay, s.hi[i + 1], y1, y0)), ImVec2(at(ax, s.x[i + 1], x0, x1), at(ay, s.lo[i + 1], y1, y0)), ui::hex(s.color, 0.16f));
    std::vector<ImVec2> ends(S.size());
    for (size_t k = 0; k < S.size(); k++) { const GrSeries& s = S[k]; std::vector<ImVec2> q; for (size_t i = 0; i < s.x.size() && i < s.y.size(); i++) if (std::isfinite(s.y[i])) q.push_back(ImVec2(at(ax, s.x[i], x0, x1), at(ay, s.y[i], y1, y0))); polyline(dl, q, ui::hex(s.color), ui::px(2.4f * s.width), s.dashed); if (!q.empty()) ends[k] = q.back(); if (q.size() <= 6) for (auto& c : q) mark(dl, c, ui::px(4.6f), s.color, 0, bg); }
    dl->PopClipRect();
    if (end_names) {          // nombres al final de cada línea, separados si quedan encimados
        std::vector<size_t> o(S.size()); for (size_t i = 0; i < o.size(); i++) o[i] = i; std::sort(o.begin(), o.end(), [&](size_t a, size_t b) { return ends[a].y < ends[b].y; }); std::vector<float> yy(S.size()); const float lh = ui::px(18);
        for (size_t i = 0; i < o.size(); i++) yy[o[i]] = i ? std::max(ends[o[i]].y, yy[o[i - 1]] + lh) : ends[o[i]].y;
        const float over = o.empty() ? 0.f : yy[o.back()] - (y1 - ui::px(4)); if (over > 0) for (size_t i = o.size(); i-- > 0;) { const float lim = i + 1 < o.size() ? yy[o[i + 1]] - lh : y1 - ui::px(4); yy[o[i]] = std::min(yy[o[i]], lim); }
        for (size_t k = 0; k < S.size(); k++) { if (std::fabs(yy[k] - ends[k].y) > ui::px(3)) dl->AddLine(ImVec2(ends[k].x + ui::px(3), ends[k].y), ImVec2(ends[k].x + ui::px(9), yy[k]), ui::hex(S[k].color, 0.7f), 1.f); ui::drawText(dl, ui::F.small, ImVec2(ends[k].x + ui::px(11), yy[k] - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT), S[k].name); }
    }
    if (in && m.x >= x0 - 4 && m.x <= x1 + 4 && !S.empty()) {
        double u = std::max(0.f, std::min(1.f, (m.x - x0) / (x1 - x0))); double xv = ax.log ? std::exp(std::log(ax.lo) + u * (std::log(ax.hi) - std::log(ax.lo))) : ax.lo + u * (ax.hi - ax.lo);
        const GrSeries* big = &S[0]; for (auto& s : S) if (s.x.size() > big->x.size()) big = &s; double xs = xv; if (!big->x.empty()) { size_t b = 0; for (size_t i = 0; i < big->x.size(); i++) if (std::fabs(big->x[i] - xv) < std::fabs(big->x[b] - xv)) b = i; xs = big->x[b]; }
        const float x = at(ax, xs, x0, x1); dl->AddLine(ImVec2(x, y0), ImVec2(x, y1), ui::hex(ui::TEXT3, 0.8f), 1.f); std::string t = (ax.name.empty() ? "" : ax.name + " ") + ui::fmt("%g", xs);
        for (auto& s : S) { const double v = valueAt(s, xs); if (!std::isfinite(v)) continue; t += "\n" + s.name + ui::fmt(": %.*f", std::fabs(v) >= 100 ? 0 : std::fabs(v) >= 1.5 ? 1 : 2, v) + (ay.unit.empty() ? "" : " " + ay.unit); mark(dl, ImVec2(x, at(ay, v, y1, y0)), ui::px(4.4f), s.color, 0, bg); }
        tip(t);
    }
}

// Los nombres de los puntos resaltados, cada uno alrededor del suyo. Se prueban juntos todos los lugares y queda la combinación que menos tapa: `cost` es
// lo que cuesta un lugar por sí solo, y dos nombres encimados suman 40
struct NamePlaces {
    std::vector<std::vector<ImVec4>> box; std::vector<std::vector<float>> cost; std::vector<size_t> best;
    void solve() { pick.assign(box.size(), 0); best = pick; least = 1e9f; go(0, 0); }
private:
    std::vector<size_t> pick; float least = 0;
    void go(size_t i, float sum) {
        if (sum >= least) return;
        if (i == box.size()) { least = sum; best = pick; return; }
        for (size_t k = 0; k < box[i].size(); k++) {
            float c = sum + cost[i][k]; const ImVec4& b = box[i][k];
            for (size_t j = 0; j < i; j++) { const ImVec4& u = box[j][pick[j]]; if (b.x < u.z && b.z > u.x && b.y < u.w && b.w > u.y) c += 40; }
            pick[i] = k; go(i + 1, c);
        }
    }
};

// Nube de puntos: los resaltados llevan su nombre
inline void cloud(const char* id, ImVec2 p, ImVec2 z, const std::vector<GrPoint>& P, const GrAxis& ax, const GrAxis& ay, unsigned bg = ui::BG1) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float x0 = p.x + ui::px(50), x1 = p.x + z.x - ui::px(16), y0 = p.y + ui::px(26), y1 = p.y + z.y - ui::px(42);
    ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(id, z); const bool in = ImGui::IsItemHovered(); const ImVec2 m = ImGui::GetIO().MousePos;
    for (size_t k = 0; k < ay.ticks.size(); k++) { const float y = at(ay, ay.ticks[k], y1, y0); dl->AddLine(ImVec2(x0, y), ImVec2(x1, y), ui::hex(ui::INK, 0.08f)); ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 - ui::px(8), y - ui::F.tiny->FontSize * 0.5f), ui::hex(ui::TEXT3), tickText(ay, ay.ticks[k], false)); }
    for (size_t k = 0; k < ax.ticks.size(); k++) { const float x = at(ax, ax.ticks[k], x0, x1); dl->AddLine(ImVec2(x, y0), ImVec2(x, y1), ui::hex(ui::INK, 0.08f)); ui::drawTextCentered(dl, ui::F.tiny, ImVec2(x, y1 + ui::px(12)), ui::hex(ui::TEXT3), tickText(ax, ax.ticks[k], false)); }
    if (!ax.name.empty()) ui::drawTextCentered(dl, ui::F.small, ImVec2((x0 + x1) * 0.5f, y1 + ui::px(31)), ui::hex(ui::TEXT2), ax.name + " →");
    if (!ay.name.empty()) ui::drawText(dl, ui::F.small, ImVec2(p.x, p.y), ui::hex(ui::TEXT2), "↑ " + ay.name);
    if (std::isfinite(ax.ref)) dashV(dl, at(ax, ax.ref, x0, x1), y0, y1, ui::hex(ax.ref_color), ui::px(1.8f)); if (std::isfinite(ay.ref)) dashH(dl, at(ay, ay.ref, y1, y0), x0, x1, ui::hex(ay.ref_color), ui::px(1.8f));
    int hot = -1; float best = ui::px(16);
    for (int pass = 0; pass < 2; pass++) for (size_t i = 0; i < P.size(); i++) { if (P[i].on != (pass == 1)) continue; const ImVec2 c(at(ax, P[i].x, x0, x1), at(ay, P[i].y, y1, y0)); mark(dl, c, ui::px(P[i].on ? 7.5f : 5.f), P[i].color, P[i].shape, bg, P[i].on ? 1.f : 0.8f);
        if (in) { const float d = std::hypot(m.x - c.x, m.y - c.y); if (d < best) { best = d; hot = static_cast<int>(i); } } }
    // los nombres de los resaltados: a los lados, arriba o abajo de su punto y, si ahí tapan algo, un poco más lejos
    NamePlaces names; std::vector<const GrPoint*> who; const float px4 = ui::px(4), px1 = ui::px(1);
    for (auto& q : P) if (q.on) {
        const ImVec2 c(at(ax, q.x, x0, x1), at(ay, q.y, y1, y0)), ts = ui::textSize(ui::F.smallM, q.name); const float mid = c.x - ts.x * 0.5f, side = c.y - ts.y * 0.5f, g = ui::px(13), v = ui::px(11);
        const ImVec2 spots[] = {{c.x + g, side}, {c.x - ts.x - g, side}, {mid, c.y - ts.y - v}, {mid, c.y + v}, {c.x + ui::px(10), c.y - ts.y - ui::px(9)},
                                {c.x - ts.x - ui::px(10), c.y - ts.y - ui::px(9)}, {c.x - ts.x - ui::px(10), c.y + ui::px(9)}, {c.x + ui::px(10), c.y + ui::px(9)}, {mid, c.y - ts.y - 2 * v}, {mid, c.y + 2 * v}};
        std::vector<ImVec4> box; std::vector<float> cost;
        for (auto& k : spots) {
            const ImVec4 b(k.x - px4, k.y - px1, k.x + ts.x + px4, k.y + ts.y + px1); float z = box.size() < 5 ? 0.f : 3.f;
            if (k.x < x0 || k.x + ts.x > x1 + ui::px(12) || k.y < y0 - ui::px(6)) z += 50;
            for (auto& o : P) { const ImVec2 e(at(ax, o.x, x0, x1), at(ay, o.y, y1, y0)); if (&o != &q && e.x > b.x && e.x < b.z && e.y > k.y - px4 && e.y < k.y + ts.y + px4) z += 6; }
            if (std::isfinite(ax.ref)) { const float xr = at(ax, ax.ref, x0, x1); if (xr > b.x && xr < b.z) z += 8; }
            box.push_back(b); cost.push_back(z);
        }
        names.box.push_back(std::move(box)); names.cost.push_back(std::move(cost)); who.push_back(&q);
    }
    names.solve();
    for (size_t i = 0; i < who.size(); i++) {
        const ImVec4& b = names.box[i][names.best[i]];
        dl->AddRectFilled(ImVec2(b.x, b.y), ImVec2(b.z, b.w), ui::hex(bg, 0.75f), px4); ui::drawText(dl, ui::F.smallM, ImVec2(b.x + px4, b.y + px1), ui::hex(ui::TEXT), who[i]->name);
    }
    if (hot >= 0) tip(P[hot].tip.empty() ? P[hot].name : P[hot].tip);
}

// Áreas apiladas que suman 1 (qué parte de los hijos usa cada grupo de operadores)
inline void areas(const char* id, ImVec2 p, ImVec2 z, const std::vector<double>& x, const std::vector<std::vector<double>>& v, const std::vector<std::string>& names, const unsigned* cols, const std::string& xname) {
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float x0 = p.x + ui::px(36), x1 = p.x + z.x - ui::px(8), y0 = p.y + ui::px(6), y1 = p.y + z.y - ui::px(38); if (x.size() < 2) return; const double xm = x.back();
    ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(id, z); const bool in = ImGui::IsItemHovered(); const ImVec2 m = ImGui::GetIO().MousePos; auto X = [&](double q) { return x0 + (x1 - x0) * static_cast<float>(q / xm); };
    for (double t : {0.0, 0.5, 1.0}) ui::drawTextRight(dl, ui::F.tiny, ImVec2(x0 - ui::px(6), y1 - (y1 - y0) * static_cast<float>(t) - ui::F.tiny->FontSize * 0.5f), ui::hex(ui::TEXT3), ui::fmt("%.0f %%", 100 * t));
    for (size_t i = 0; i + 1 < x.size(); i++) { double a = 0, b = 0; for (size_t k = 0; k < names.size(); k++) { const double a1 = a + v[i][k], b1 = b + v[i + 1][k]; auto Y = [&](double q) { return y1 - (y1 - y0) * static_cast<float>(std::min(1.0, q)); };
        dl->AddQuadFilled(ImVec2(X(x[i]), Y(a)), ImVec2(X(x[i]), Y(a1)), ImVec2(X(x[i + 1]) + 0.5f, Y(b1)), ImVec2(X(x[i + 1]) + 0.5f, Y(b)), ui::hex(cols[k], 0.9f)); a = a1; b = b1; } }
    for (size_t k = 0; k + 1 < names.size(); k++) { std::vector<ImVec2> q; for (size_t i = 0; i < x.size(); i++) { double a = 0; for (size_t j = 0; j <= k; j++) a += v[i][j]; q.push_back(ImVec2(X(x[i]), y1 - (y1 - y0) * static_cast<float>(std::min(1.0, a)))); } dl->AddPolyline(q.data(), static_cast<int>(q.size()), ui::hex(ui::BG1), 0, ui::px(2)); }
    for (double f : {0.0, 0.5, 1.0}) ui::drawTextCentered(dl, ui::F.tiny, ImVec2(std::max(x0 + ui::px(4), std::min(x1 - ui::px(14), X(f * xm))), y1 + ui::px(11)), ui::hex(ui::TEXT3), ui::fmt("%g", std::round(f * xm)));
    ui::drawTextCentered(dl, ui::F.tiny, ImVec2((x0 + x1) * 0.5f, y1 + ui::px(27)), ui::hex(ui::TEXT3), xname);
    if (in && m.x >= x0 && m.x <= x1) { size_t b = 0; const double q = (m.x - x0) / (x1 - x0) * xm; for (size_t i = 0; i < x.size(); i++) if (std::fabs(x[i] - q) < std::fabs(x[b] - q)) b = i; dl->AddLine(ImVec2(X(x[b]), y0), ImVec2(X(x[b]), y1), ui::hex(ui::INK, 0.8f), 1.f); std::string t = xname + ui::fmt(" %g", x[b]); for (size_t k = names.size(); k-- > 0;) t += "\n" + names[k] + ui::fmt(": %.0f %%", 100 * v[b][k]); tip(t); }
}

// Eje redondo de 0 a algo más que `top`
inline GrAxis axisFrom0(double top, int want, const std::string& unit = "", const std::string& name = "", double cap = 0) {
    GrAxis a; a.unit = unit; a.name = name; const double raw = std::max(1e-9, top) / std::max(1, want), mg = std::pow(10.0, std::floor(std::log10(raw))), f = raw / mg, st = mg * (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10);
    a.lo = 0; a.hi = cap > 0 && top > 0.5 * cap ? cap : std::ceil(top * 1.001 / st) * st; for (double v = 0; v <= a.hi + 1e-9; v += st) a.ticks.push_back(v); return a;
}

// Lo mismo cuando hay valores negativos (gasta en los motores más de lo que avanza, o puntaje de distancia): empieza en el paso redondo bajo `low` y marca el 0
inline GrAxis axisSpan(double low, double top, int want, const std::string& unit = "", double cap = 0) {
    if (low >= 0) return axisFrom0(top, want, unit, "", cap);
    GrAxis a = axisFrom0(std::max(0.0, top) - low, want, unit); const double st = a.ticks.size() > 1 ? a.ticks[1] : 1; a.lo = std::floor(low * 1.001 / st) * st; a.hi = std::max(st * 0.5, std::ceil(std::max(0.0, top) * 1.001 / st) * st); if (cap > 0) a.hi = std::min(a.hi, std::max(cap, top));
    a.ticks.clear(); for (double v = a.lo; v <= a.hi + 1e-9; v += st) a.ticks.push_back(std::fabs(v) < 1e-9 ? 0 : v); a.ref = 0; a.ref_color = 0x7f8da0; return a;
}

// Eje de razones (logarítmico) que contiene a lo..hi y siempre al 1
inline GrAxis axisRatio(double lo, double hi, const std::string& name = "") {
    GrAxis a; a.log = true; a.name = name; a.ref = 1; lo = std::min(lo, 0.8); hi = std::max(hi, 1.25); a.lo = std::max(0.05, lo * 0.94); a.hi = hi * 1.06;
    static const std::vector<double> fine = {0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4, 1.6}, mid = {0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0}, wide = {0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0}; const double q = a.hi / a.lo;
    for (double v : q < 2.6 ? fine : q < 6 ? mid : wide) if (v >= a.lo && v <= a.hi) a.ticks.push_back(v);
    return a;
}

} // namespace chart
