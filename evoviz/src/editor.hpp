// evoviz: cuadro para escribir notas. Las líneas largas siguen abajo solas, que es lo que el InputTextMultiline de ImGui 1.89 no hace. Selección con
// el ratón o con mayúsculas, copiar, cortar, pegar, deshacer y rehacer. Trabaja sobre UTF-8: el cursor nunca queda en medio de una letra con acento.
#pragma once
#include <string>
#include <vector>
#include "ui_theme.hpp"

namespace ui {

class NoteEditor {
public:
    std::string text;
    bool active = false;                                           // está escribiendo: los atajos de la app no deben actuar

    void reset(const std::string& t) { text = t; cur = anchor = 0; undo.clear(); redo.clear(); active = false; last_kind = 0; }
    // El texto cambió por fuera: se sigue escribiendo donde se estaba. Lo que había para deshacer ya no calza
    void follow(const std::string& t) {
        cur = cur == text.size() ? t.size() : std::min(cur, t.size());
        while (cur < t.size() && inside(t[cur])) cur++;
        text = t; anchor = cur; undo.clear(); redo.clear(); last_kind = 0;
    }

    // Dibuja el cuadro y atiende el teclado y el ratón. Devuelve true si cambió el texto
    bool draw(const char* id, ImVec2 size, const std::string& hint) {
        const std::string before = text;
        const ImVec2 p0 = ImGui::GetCursorScreenPos(), p1(p0.x + size.x, p0.y + size.y);
        ImDrawList* frame = ImGui::GetWindowDrawList();
        frame->AddRectFilled(p0, p1, hex(BG2), px(8)); frame->AddRect(p0, p1, hex(active ? ACCENT : LINE2), px(8));

        ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(px(10), px(8)));
        ImGui::BeginChild(id, size, false, ImGuiWindowFlags_AlwaysUseWindowPadding | ImGuiWindowFlags_NoNav);
        ImGui::PopStyleVar();
        f = F.small; row = std::floor(f->FontSize * 1.32f); width = ImGui::GetContentRegionAvail().x - px(2);
        wrap();
        const ImVec2 org = ImGui::GetCursorScreenPos();
        const float h = std::max(row * lines.size(), ImGui::GetContentRegionAvail().y);
        ImGui::InvisibleButton("text", ImVec2(std::max(1.f, width), h));
        mouse(org, ImGui::IsMouseHoveringRect(p0, p1, false));
        if (active) keys();
        if (text != before) wrap();
        if (reveal) scrollToCursor();
        paint(org, hint);
        ImGui::EndChild();
        return text != before;
    }

private:
    struct Line { size_t b, e; };                                  // [b, e): lo que se dibuja en ese renglón
    struct Snapshot { std::string text; size_t cur; };
    size_t cur = 0, anchor = 0;                                    // cursor y el otro extremo de la selección
    std::vector<Line> lines; std::vector<Snapshot> undo, redo;
    ImFont* f = nullptr; float row = 0, width = 0, goal_x = -1;    // goal_x: columna que conservan las flechas de subir y bajar
    double last_edit = 0, blink = 0; int last_kind = 0; bool reveal = false;

    // --- moverse por el texto
    static bool inside(char c) { return (static_cast<unsigned char>(c) & 0xC0) == 0x80; }      // byte que sigue a otro dentro de un signo
    size_t next(size_t i) const { if (i < text.size()) i++; while (i < text.size() && inside(text[i])) i++; return i; }
    size_t prev(size_t i) const { if (i > 0) i--; while (i > 0 && inside(text[i])) i--; return i; }
    static bool wordChar(char c) { return static_cast<unsigned char>(c) >= 0x80 || std::isalnum(static_cast<unsigned char>(c)) || c == '_'; }
    size_t wordRight(size_t i) const { while (i < text.size() && !wordChar(text[i])) i = next(i); while (i < text.size() && wordChar(text[i])) i = next(i); return i; }
    size_t wordLeft(size_t i) const { while (i > 0 && !wordChar(text[prev(i)])) i = prev(i); while (i > 0 && wordChar(text[prev(i)])) i = prev(i); return i; }
    float advance(size_t i) const { unsigned c = 0; ImTextCharFromUtf8(&c, text.c_str() + i, text.c_str() + text.size()); return f->GetCharAdvance(static_cast<ImWchar>(c)); }

    // Reparte el texto en renglones: corta en los espacios y, si una palabra sola no cabe, donde haga falta
    void wrap() {
        lines.clear();
        size_t b = 0;
        for (;;) {
            size_t i = b, cut = b; float x = 0;
            while (i < text.size() && text[i] != '\n') {
                const float w = advance(i);
                if (text[i] == ' ') { x += w; i++; cut = i; continue; }           // los espacios del final no obligan a cortar
                if (x + w > width && i > b) break;
                x += w; i = next(i);
            }
            if (i >= text.size()) { lines.push_back({b, i}); return; }
            if (text[i] == '\n') { lines.push_back({b, i}); b = i + 1; continue; }
            const size_t e = cut > b ? cut : i;
            lines.push_back({b, e}); b = e;
        }
    }
    int lineOf(size_t i) const { int k = 0; while (k + 1 < static_cast<int>(lines.size()) && lines[k + 1].b <= i) k++; return k; }
    float xOf(size_t i) const { float x = 0; for (size_t k = lines[lineOf(i)].b; k < i; k = next(k)) x += advance(k); return x; }
    size_t at(int line, float x) const {                            // la posición más cercana a esa coordenada en ese renglón
        line = std::max(0, std::min(static_cast<int>(lines.size()) - 1, line));
        size_t i = lines[line].b; const size_t e = lastIn(line); float acc = 0;
        while (i < e) { const float w = advance(i); if (acc + w * 0.5f > x) break; acc += w; i = next(i); }
        return i;
    }
    size_t lastIn(int line) const {                                 // el final de un renglón cortado es ya el comienzo del siguiente: quedarse antes
        const Line& l = lines[line];
        const bool soft = line + 1 < static_cast<int>(lines.size()) && lines[line + 1].b == l.e;
        return soft && l.e > l.b ? prev(l.e) : l.e;
    }

    // --- cambiar el texto
    bool selected() const { return cur != anchor; }
    size_t lo() const { return std::min(cur, anchor); }
    size_t hi() const { return std::max(cur, anchor); }
    void remember(int kind) {                                       // un punto donde volver con deshacer; lo que se escribe seguido cuenta como uno
        const double t = ImGui::GetTime();
        if (kind != last_kind || t - last_edit > 1.0 || undo.empty()) { undo.push_back({text, cur}); if (undo.size() > 200) undo.erase(undo.begin()); }
        redo.clear(); last_kind = kind; last_edit = t;
    }
    void replace(const std::string& s, int kind) {
        remember(kind);
        const size_t b = lo();
        text.replace(b, hi() - b, s); cur = anchor = b + s.size(); goal_x = -1; reveal = true;
    }
    void erase(size_t to, int kind) { if (!selected()) anchor = to; if (selected()) replace("", kind); }
    void travel(std::vector<Snapshot>& from, std::vector<Snapshot>& to) {
        if (from.empty()) return;
        to.push_back({text, cur}); text = from.back().text; cur = anchor = std::min(from.back().cur, text.size()); from.pop_back(); last_kind = 0; reveal = true;
    }
    void go(size_t i, bool keep_goal = false) {
        cur = i; if (!ImGui::GetIO().KeyShift) anchor = cur;
        if (!keep_goal) goal_x = -1;
        last_kind = 0; blink = ImGui::GetTime(); reveal = true;
    }

    // --- ratón y teclado
    void mouse(ImVec2 org, bool in_frame) {
        const ImGuiIO& io = ImGui::GetIO();
        if (ImGui::IsItemHovered()) ImGui::SetMouseCursor(ImGuiMouseCursor_TextInput);
        const size_t here = at(static_cast<int>((io.MousePos.y - org.y) / row), io.MousePos.x - org.x);
        if (ImGui::IsItemClicked()) {
            active = true; cur = here; if (!io.KeyShift) anchor = cur;
            goal_x = -1; last_kind = 0; blink = ImGui::GetTime();
            if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { anchor = wordLeft(next(cur)); cur = wordRight(anchor); }
        } else if (ImGui::IsItemActive() && ImGui::IsMouseDragging(ImGuiMouseButton_Left, 2.f)) { cur = here; reveal = true; }
        else if (ImGui::IsMouseClicked(ImGuiMouseButton_Left) && !in_frame) active = false;
    }
    void keys() {
        ImGuiIO& io = ImGui::GetIO();
        ImGui::GetCurrentContext()->WantTextInputNextFrame = 1; ImGui::SetNextFrameWantCaptureKeyboard(true);
        auto hit = [](ImGuiKey k) { return ImGui::IsKeyPressed(k, true); };
        const bool ctrl = io.KeyCtrl && !io.KeyAlt;
        const int line = lineOf(cur);
        if (hit(ImGuiKey_LeftArrow)) go(selected() && !io.KeyShift ? lo() : ctrl ? wordLeft(cur) : prev(cur));
        if (hit(ImGuiKey_RightArrow)) go(selected() && !io.KeyShift ? hi() : ctrl ? wordRight(cur) : next(cur));
        if (hit(ImGuiKey_UpArrow) || hit(ImGuiKey_DownArrow)) {
            const int to = line + (ImGui::IsKeyDown(ImGuiKey_DownArrow) ? 1 : -1);
            if (goal_x < 0) goal_x = xOf(cur);
            if (to < 0) go(0, true); else if (to >= static_cast<int>(lines.size())) go(text.size(), true); else go(at(to, goal_x), true);
        }
        if (hit(ImGuiKey_Home)) go(ctrl ? 0 : lines[line].b);
        if (hit(ImGuiKey_End)) go(ctrl ? text.size() : lastIn(line));
        if (hit(ImGuiKey_Backspace)) erase(ctrl ? wordLeft(cur) : prev(cur), 2);
        if (hit(ImGuiKey_Delete)) erase(ctrl ? wordRight(cur) : next(cur), 3);
        if (hit(ImGuiKey_Enter) || hit(ImGuiKey_KeypadEnter)) replace("\n", 4);
        if (ctrl && hit(ImGuiKey_A)) { anchor = 0; cur = text.size(); }
        if (ctrl && (hit(ImGuiKey_C) || hit(ImGuiKey_X)) && selected()) { ImGui::SetClipboardText(text.substr(lo(), hi() - lo()).c_str()); if (hit(ImGuiKey_X)) replace("", 5); }
        if (ctrl && hit(ImGuiKey_V)) if (const char* s = ImGui::GetClipboardText()) replace(clean(s), 6);
        if (ctrl && hit(ImGuiKey_Z)) { if (io.KeyShift) travel(redo, undo); else travel(undo, redo); }
        if (ctrl && hit(ImGuiKey_Y)) travel(redo, undo);
        if (!io.KeyCtrl || io.KeyAlt) for (ImWchar c : io.InputQueueCharacters) if (c >= 32 && c != 127) { char b[5]; ImTextCharToUtf8(b, c); replace(b, c == ' ' ? 7 : 1); }
        io.InputQueueCharacters.resize(0);
    }
    static std::string clean(const std::string& s) {
        std::string out;
        for (char c : s) if (c == '\t') out += "    "; else if (c == '\n' || static_cast<unsigned char>(c) >= 32) out += c;
        return out;
    }
    void scrollToCursor() {
        reveal = false;
        const float y = lineOf(cur) * row, top = ImGui::GetScrollY(), view = ImGui::GetWindowHeight() - px(16);
        if (y < top) ImGui::SetScrollY(y); else if (y + row > top + view) ImGui::SetScrollY(y + row - view);
    }

    void paint(ImVec2 org, const std::string& hint) {
        ImDrawList* dl = ImGui::GetWindowDrawList();
        if (text.empty() && !active) { drawText(dl, f, org, hex(TEXT3), wrapLines(f, hint, width)); return; }
        for (size_t k = 0; k < lines.size(); k++) {
            const ImVec2 p(org.x, org.y + row * k);
            if (!ImGui::IsRectVisible(p, ImVec2(p.x + width, p.y + row))) continue;
            const size_t b = std::max(lines[k].b, lo()), e = std::min(lines[k].e, hi());
            const bool through = hi() > lines[k].e && lo() <= lines[k].e && lines[k].b == lines[k].e;                // renglón vacío dentro de la selección
            if (active && selected() && (b < e || through)) {
                float x0 = 0, x1 = 0;
                for (size_t i = lines[k].b; i < e; i = next(i)) { const float w = advance(i); if (i < b) x0 += w; x1 += w; }
                dl->AddRectFilled(ImVec2(p.x + x0, p.y), ImVec2(p.x + std::max(x1, x0 + px(4)), p.y + row), hex(ACCENT, 0.35f));
            }
            dl->AddText(f, f->FontSize, ImVec2(std::floor(p.x), std::floor(p.y + (row - f->FontSize) * 0.5f)), hex(TEXT), text.c_str() + lines[k].b, text.c_str() + lines[k].e);
        }
        if (active && std::fmod(ImGui::GetTime() - blink, 1.06) < 0.6) {
            const float x = org.x + xOf(cur), y = org.y + lineOf(cur) * row;
            dl->AddLine(ImVec2(std::floor(x) + 0.5f, y + 1), ImVec2(std::floor(x) + 0.5f, y + row - 1), hex(TEXT), std::max(1.f, px(1.5f)));
        }
    }
};

} // namespace ui
