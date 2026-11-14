// evoviz: tema y componentes de la interfaz (colores, tipografía, botones, chips, tarjetas, barras).
// Se incluye sólo desde app.cpp. Todo se dibuja con ImDrawList para controlar el aspecto al píxel.
#pragma once
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <algorithm>
#include <string>
#include <vector>
#include <imgui.h>
#include <implot.h>
#include "IconsFontAwesome6.h"

namespace ui {

// ---------------------------------------------------------------- colores
inline ImU32 hex(unsigned v, float a = 1.f) { return IM_COL32((v >> 16) & 255, (v >> 8) & 255, v & 255, static_cast<int>(a * 255.f + 0.5f)); }
inline ImVec4 hex4(unsigned v, float a = 1.f) { return ImVec4(((v >> 16) & 255) / 255.f, ((v >> 8) & 255) / 255.f, (v & 255) / 255.f, a); }
inline ImU32 rgbf(const float* c, float a = 1.f) { return IM_COL32(static_cast<int>(c[0] * 255), static_cast<int>(c[1] * 255), static_cast<int>(c[2] * 255), static_cast<int>(a * 255)); }
inline ImVec4 rgb4(const float* c, float a = 1.f) { return ImVec4(c[0], c[1], c[2], a); }

// Neutros fríos (leve sesgo hacia el azul del acento); superficies de menor a mayor elevación
const unsigned BG0 = 0x0c0e12, BG1 = 0x12151a, BG2 = 0x181c23, BG3 = 0x20252e, BG4 = 0x2a303b;
const unsigned LINE = 0x242932, LINE2 = 0x343b47;
const unsigned TEXT = 0xe7e9ee, TEXT2 = 0xa6adb9, TEXT3 = 0x6f7786, TEXT4 = 0x4a515d;
const unsigned ACCENT = 0x3987e5, ACCENT_HI = 0x5b9cec, ACCENT_LO = 0x1a3050;
// Estado (fijos; siempre con icono y texto, nunca sólo color)
const unsigned GOOD = 0x0ca30c, WARN = 0xfab219, SERIOUS = 0xec835a, CRIT = 0xd03b3b;
const unsigned GOOD_BG = 0x10281a, WARN_BG = 0x33290f, CRIT_BG = 0x351819, INFO_BG = 0x152641;

// ---------------------------------------------------------------- tipografía
struct Fonts {
    ImFont *body = nullptr, *bodyM = nullptr, *small = nullptr, *smallM = nullptr, *tiny = nullptr, *h3 = nullptr, *h2 = nullptr, *h1 = nullptr,
           *kpi = nullptr, *mono = nullptr, *monoS = nullptr, *iconL = nullptr;
};
inline Fonts F;
inline float S = 1.f;                                   // escala de la interfaz
inline float px(float v) { return std::floor(v * S + 0.5f); }

inline const ImWchar* textRanges() {
    static ImVector<ImWchar> r;
    if (r.empty()) {
        ImFontGlyphRangesBuilder b; b.AddRanges(ImGui::GetIO().Fonts->GetGlyphRangesDefault());
        b.AddText(u8"·–—…→←↑↓≥≤×±−σμτΔ•°²≈∞✓");
        b.BuildRanges(&r);
    }
    return r.Data;
}
inline const ImWchar* iconRanges() {
    static ImVector<ImWchar> r;
    if (r.empty()) {
        ImFontGlyphRangesBuilder b;
        b.AddText(ICON_FA_HOUSE ICON_FA_PLAY ICON_FA_PAUSE ICON_FA_GEAR ICON_FA_DOWNLOAD ICON_FA_ROTATE ICON_FA_CHART_LINE ICON_FA_ROBOT ICON_FA_SERVER
                  ICON_FA_CIRCLE_CHECK ICON_FA_TRIANGLE_EXCLAMATION ICON_FA_CIRCLE_XMARK ICON_FA_MAGNIFYING_GLASS ICON_FA_FOLDER_OPEN ICON_FA_CUBE
                  ICON_FA_DIAGRAM_PROJECT ICON_FA_STETHOSCOPE ICON_FA_VIDEO ICON_FA_CAMERA ICON_FA_BACKWARD_STEP ICON_FA_FORWARD_STEP ICON_FA_ROTATE_LEFT
                  ICON_FA_ARROW_LEFT ICON_FA_CHEVRON_RIGHT ICON_FA_CHEVRON_DOWN ICON_FA_XMARK ICON_FA_CHECK ICON_FA_CLOCK ICON_FA_DATABASE ICON_FA_BOLT
                  ICON_FA_LAYER_GROUP ICON_FA_EYE ICON_FA_TRASH ICON_FA_PLUG ICON_FA_CIRCLE ICON_FA_SLIDERS ICON_FA_TABLE_CELLS ICON_FA_WAVE_SQUARE
                  ICON_FA_MICROCHIP ICON_FA_FLAG_CHECKERED ICON_FA_LOCATION_CROSSHAIRS ICON_FA_ARROWS_ROTATE ICON_FA_CIRCLE_INFO ICON_FA_TERMINAL
                  ICON_FA_COPY ICON_FA_HARD_DRIVE ICON_FA_LIST ICON_FA_BARS_PROGRESS ICON_FA_FLASK ICON_FA_SITEMAP ICON_FA_CLOUD_ARROW_DOWN ICON_FA_STOP
                  ICON_FA_FILM ICON_FA_CROSSHAIRS ICON_FA_BINOCULARS ICON_FA_GAUGE_HIGH ICON_FA_TIMELINE ICON_FA_REPEAT ICON_FA_LINK ICON_FA_KEY ICON_FA_PEN
                  ICON_FA_BUG ICON_FA_CODE_BRANCH ICON_FA_NETWORK_WIRED ICON_FA_HEART_PULSE ICON_FA_PERSON_RUNNING ICON_FA_EXPAND ICON_FA_HOURGLASS_HALF
                  ICON_FA_BAN ICON_FA_CIRCLE_PAUSE ICON_FA_CIRCLE_PLAY ICON_FA_ANGLES_RIGHT ICON_FA_RANKING_STAR ICON_FA_TROPHY ICON_FA_SCALE_BALANCED
                  ICON_FA_DNA ICON_FA_BRAIN ICON_FA_FILTER ICON_FA_SATELLITE_DISH ICON_FA_TOWER_BROADCAST ICON_FA_SIGNAL ICON_FA_WIFI ICON_FA_SHUFFLE);
        b.BuildRanges(&r);
    }
    return r.Data;
}

// Carga Inter (texto), JetBrains Mono (cifras) y Font Awesome (iconos, fusionados en las fuentes de texto).
// Si faltan los archivos queda la fuente por defecto de ImGui: la app funciona igual, sólo se ve peor.
inline void loadFonts(const std::string& dir, float scale) {
    S = scale; ImGuiIO& io = ImGui::GetIO(); io.Fonts->Clear();
    const std::string reg = dir + "/Inter-Regular.ttf", med = dir + "/Inter-Medium.ttf", semi = dir + "/Inter-SemiBold.ttf",
                      mono = dir + "/JetBrainsMono-Regular.ttf", fa = dir + "/fa-solid-900.ttf";
    FILE* t = std::fopen(reg.c_str(), "rb");
    if (!t) { ImFont* d = io.Fonts->AddFontDefault(); F = Fonts{d, d, d, d, d, d, d, d, d, d, d, d}; return; }
    std::fclose(t);
    auto add = [&](const std::string& file, float size, bool icons, float icon_size = 0.f) {
        ImFontConfig cfg; cfg.OversampleH = 2; cfg.OversampleV = 2; cfg.PixelSnapH = false;
        ImFont* f = io.Fonts->AddFontFromFileTTF(file.c_str(), px(size), &cfg, textRanges());
        if (icons) {
            ImFontConfig ic; ic.MergeMode = true; ic.PixelSnapH = true; ic.GlyphMinAdvanceX = px(icon_size > 0 ? icon_size : size) + 2; ic.GlyphOffset = ImVec2(0, px(0.5f));
            io.Fonts->AddFontFromFileTTF(fa.c_str(), px((icon_size > 0 ? icon_size : size) * 0.92f), &ic, iconRanges());
        }
        return f ? f : io.Fonts->AddFontDefault();
    };
    F.body = add(reg, 15, true); F.bodyM = add(med, 15, true); F.small = add(reg, 13, true); F.smallM = add(med, 13, true);
    F.tiny = add(med, 11.5f, true); F.h3 = add(semi, 16, true); F.h2 = add(semi, 19, true); F.h1 = add(semi, 25, false); F.kpi = add(semi, 29, false);
    F.mono = add(mono, 13.5f, false); F.monoS = add(mono, 12, false); F.iconL = add(reg, 34, true, 34);
    io.FontDefault = F.body;
}

inline void applyStyle() {
    ImGuiStyle& st = ImGui::GetStyle(); st = ImGuiStyle();
    st.WindowRounding = 0; st.ChildRounding = px(8); st.FrameRounding = px(6); st.PopupRounding = px(8); st.GrabRounding = px(5); st.TabRounding = px(6); st.ScrollbarRounding = px(6);
    st.WindowPadding = ImVec2(px(16), px(14)); st.FramePadding = ImVec2(px(10), px(6)); st.ItemSpacing = ImVec2(px(8), px(8)); st.ItemInnerSpacing = ImVec2(px(6), px(4));
    st.CellPadding = ImVec2(px(8), px(5)); st.ScrollbarSize = px(11); st.GrabMinSize = px(10); st.WindowBorderSize = 0; st.ChildBorderSize = 1; st.FrameBorderSize = 0;
    st.PopupBorderSize = 1; st.TabBorderSize = 0; st.IndentSpacing = px(16); st.SeparatorTextBorderSize = 1; st.SeparatorTextPadding = ImVec2(0, px(4));
    st.AntiAliasedLines = true; st.AntiAliasedFill = true; st.WindowMenuButtonPosition = ImGuiDir_None;
    ImVec4* c = st.Colors;
    c[ImGuiCol_Text] = hex4(TEXT); c[ImGuiCol_TextDisabled] = hex4(TEXT3); c[ImGuiCol_WindowBg] = hex4(BG1); c[ImGuiCol_ChildBg] = hex4(0, 0); c[ImGuiCol_PopupBg] = hex4(BG2);
    c[ImGuiCol_Border] = hex4(LINE); c[ImGuiCol_BorderShadow] = hex4(0, 0); c[ImGuiCol_FrameBg] = hex4(BG3); c[ImGuiCol_FrameBgHovered] = hex4(BG4); c[ImGuiCol_FrameBgActive] = hex4(BG4);
    c[ImGuiCol_TitleBg] = hex4(BG1); c[ImGuiCol_TitleBgActive] = hex4(BG1); c[ImGuiCol_TitleBgCollapsed] = hex4(BG1); c[ImGuiCol_MenuBarBg] = hex4(BG1);
    c[ImGuiCol_ScrollbarBg] = hex4(0, 0); c[ImGuiCol_ScrollbarGrab] = hex4(BG4); c[ImGuiCol_ScrollbarGrabHovered] = hex4(LINE2); c[ImGuiCol_ScrollbarGrabActive] = hex4(TEXT3);
    c[ImGuiCol_CheckMark] = hex4(ACCENT_HI); c[ImGuiCol_SliderGrab] = hex4(ACCENT); c[ImGuiCol_SliderGrabActive] = hex4(ACCENT_HI);
    c[ImGuiCol_Button] = hex4(BG3); c[ImGuiCol_ButtonHovered] = hex4(BG4); c[ImGuiCol_ButtonActive] = hex4(LINE2);
    c[ImGuiCol_Header] = hex4(ACCENT_LO); c[ImGuiCol_HeaderHovered] = hex4(BG3); c[ImGuiCol_HeaderActive] = hex4(BG4);
    c[ImGuiCol_Separator] = hex4(LINE); c[ImGuiCol_SeparatorHovered] = hex4(LINE2); c[ImGuiCol_SeparatorActive] = hex4(ACCENT);
    c[ImGuiCol_ResizeGrip] = hex4(0, 0); c[ImGuiCol_ResizeGripHovered] = hex4(LINE2); c[ImGuiCol_ResizeGripActive] = hex4(ACCENT);
    c[ImGuiCol_Tab] = hex4(0, 0); c[ImGuiCol_TabHovered] = hex4(BG3); c[ImGuiCol_TabActive] = hex4(BG3); c[ImGuiCol_TabUnfocused] = hex4(0, 0); c[ImGuiCol_TabUnfocusedActive] = hex4(BG3);
    c[ImGuiCol_PlotLines] = hex4(ACCENT); c[ImGuiCol_PlotHistogram] = hex4(ACCENT); c[ImGuiCol_TableHeaderBg] = hex4(BG1); c[ImGuiCol_TableBorderStrong] = hex4(LINE);
    c[ImGuiCol_TableBorderLight] = hex4(LINE); c[ImGuiCol_TableRowBg] = hex4(0, 0); c[ImGuiCol_TableRowBgAlt] = hex4(0xffffff, 0.018f);
    c[ImGuiCol_TextSelectedBg] = hex4(ACCENT, 0.35f); c[ImGuiCol_NavHighlight] = hex4(ACCENT); c[ImGuiCol_ModalWindowDimBg] = hex4(0, 0.6f);
    ImPlotStyle& ps = ImPlot::GetStyle(); ps = ImPlotStyle();
    ps.LineWeight = 2.f * S; ps.MarkerSize = 4.f * S; ps.MarkerWeight = 1.5f; ps.FillAlpha = 1.f; ps.PlotBorderSize = 0; ps.MinorAlpha = 0.f;
    ps.PlotPadding = ImVec2(px(8), px(8)); ps.LabelPadding = ImVec2(px(5), px(4)); ps.LegendPadding = ImVec2(px(8), px(6)); ps.LegendInnerPadding = ImVec2(px(6), px(4));
    ps.LegendSpacing = ImVec2(px(8), px(2)); ps.MajorTickLen = ImVec2(0, 0); ps.MinorTickLen = ImVec2(0, 0); ps.MajorGridSize = ImVec2(1, 1); ps.PlotMinSize = ImVec2(px(80), px(60));
    ImVec4* pc = ps.Colors;
    pc[ImPlotCol_FrameBg] = hex4(0, 0); pc[ImPlotCol_PlotBg] = hex4(0, 0); pc[ImPlotCol_PlotBorder] = hex4(0, 0); pc[ImPlotCol_LegendBg] = hex4(BG2, 0.92f);
    pc[ImPlotCol_LegendBorder] = hex4(LINE); pc[ImPlotCol_LegendText] = hex4(TEXT2); pc[ImPlotCol_TitleText] = hex4(TEXT); pc[ImPlotCol_InlayText] = hex4(TEXT2);
    pc[ImPlotCol_AxisText] = hex4(TEXT3); pc[ImPlotCol_AxisGrid] = hex4(0xffffff, 0.07f); pc[ImPlotCol_AxisTick] = hex4(0, 0); pc[ImPlotCol_AxisBg] = hex4(0, 0);
    pc[ImPlotCol_AxisBgHovered] = hex4(0, 0); pc[ImPlotCol_AxisBgActive] = hex4(0, 0); pc[ImPlotCol_Selection] = hex4(ACCENT); pc[ImPlotCol_Crosshairs] = hex4(TEXT3);
}

// ---------------------------------------------------------------- texto
inline std::string fmt(const char* f, ...) { char b[1024]; va_list ap; va_start(ap, f); std::vsnprintf(b, sizeof b, f, ap); va_end(ap); return b; }
inline ImVec2 textSize(ImFont* f, const char* s, const char* end = nullptr) { return f->CalcTextSizeA(f->FontSize, FLT_MAX, 0.f, s, end); }
inline ImVec2 textSize(ImFont* f, const std::string& s) { return textSize(f, s.c_str()); }
inline void drawText(ImDrawList* dl, ImFont* f, ImVec2 p, ImU32 col, const char* s, const char* end = nullptr) { dl->AddText(f, f->FontSize, ImVec2(std::floor(p.x), std::floor(p.y)), col, s, end); }
inline void drawText(ImDrawList* dl, ImFont* f, ImVec2 p, ImU32 col, const std::string& s) { drawText(dl, f, p, col, s.c_str()); }
inline void drawTextRight(ImDrawList* dl, ImFont* f, ImVec2 p_right, ImU32 col, const std::string& s) { drawText(dl, f, ImVec2(p_right.x - textSize(f, s).x, p_right.y), col, s); }
inline void drawTextCentered(ImDrawList* dl, ImFont* f, ImVec2 c, ImU32 col, const std::string& s) { ImVec2 z = textSize(f, s); drawText(dl, f, ImVec2(c.x - z.x * 0.5f, c.y - z.y * 0.5f), col, s); }
// Texto recortado con "…" si no cabe en `w`
inline std::string ellipsize(ImFont* f, const std::string& s, float w) {
    if (textSize(f, s).x <= w) return s;
    std::string out = s;
    while (!out.empty()) {
        do out.pop_back(); while (!out.empty() && (static_cast<unsigned char>(out.back()) & 0xC0) == 0x80);     // no cortar un carácter UTF-8
        if (textSize(f, out + "…").x <= w) return out + "…";
    }
    return "…";
}
// Línea de texto en el flujo de ImGui con fuente y color dados
inline void text(ImFont* f, unsigned col, const std::string& s) { ImGui::PushFont(f); ImGui::PushStyleColor(ImGuiCol_Text, hex(col)); ImGui::TextUnformatted(s.c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
inline void textWrapped(ImFont* f, unsigned col, const std::string& s) { ImGui::PushFont(f); ImGui::PushStyleColor(ImGuiCol_Text, hex(col)); ImGui::TextWrapped("%s", s.c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
// Rótulo pequeño en mayúsculas (encabezado de grupo)
inline void caption(const std::string& s) { std::string u = s; ImGui::PushFont(F.tiny); ImGui::PushStyleColor(ImGuiCol_Text, hex(TEXT3)); ImGui::TextUnformatted(u.c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
inline void vspace(float h) { ImGui::Dummy(ImVec2(0, px(h))); }

inline void tooltip(const std::string& s) {
    if (!ImGui::IsItemHovered(ImGuiHoveredFlags_DelayShort)) return;
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(px(10), px(8)));
    ImGui::BeginTooltip(); ImGui::PushFont(F.small); ImGui::PushTextWrapPos(px(360)); ImGui::TextUnformatted(s.c_str()); ImGui::PopTextWrapPos(); ImGui::PopFont(); ImGui::EndTooltip();
    ImGui::PopStyleVar();
}

// ---------------------------------------------------------------- componentes
enum BtnStyle { BtnSecondary = 0, BtnPrimary = 1, BtnGhost = 2, BtnDanger = 3 };

// Botón con icono opcional. Devuelve true al hacer clic.
inline bool button(const char* id, const std::string& label, int style = BtnSecondary, const char* icon = nullptr, float width = 0.f, bool enabled = true, float height = 0.f) {
    ImFont* f = F.smallM; const float h = height > 0 ? height : px(30);
    const std::string txt = icon ? std::string(icon) + (label.empty() ? "" : "  " + label) : label;
    const ImVec2 ts = textSize(f, txt); const float w = width > 0 ? width : ts.x + px(label.empty() ? 16 : 24);
    const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::InvisibleButton(id, ImVec2(w, h));
    const bool hov = enabled && ImGui::IsItemHovered(), act = enabled && ImGui::IsItemActive(), clicked = enabled && ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    unsigned bg = BG3, fg = TEXT, border = LINE2; float bga = 1.f;
    if (style == BtnPrimary) { bg = act ? 0x2f72c4 : hov ? ACCENT_HI : ACCENT; fg = 0xffffff; border = bg; }
    else if (style == BtnGhost) { bg = hov ? BG3 : BG0; bga = hov ? 1.f : 0.f; border = 0; fg = hov ? TEXT : TEXT2; }
    else if (style == BtnDanger) { bg = hov ? 0x4a1f20 : BG3; fg = hov ? 0xffb3b0 : TEXT2; border = hov ? CRIT : LINE2; }
    else { bg = act ? LINE2 : hov ? BG4 : BG3; }
    if (!enabled) { fg = TEXT4; if (style == BtnPrimary) { bg = BG3; border = LINE; } }
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg, bga), px(6));
    if (style != BtnPrimary && style != BtnGhost) dl->AddRect(p, ImVec2(p.x + w, p.y + h), hex(border), px(6));
    drawText(dl, f, ImVec2(p.x + (w - ts.x) * 0.5f, p.y + (h - ts.y) * 0.5f), hex(fg), txt);
    return clicked;
}

// Botón cuadrado de sólo icono (barra de herramientas)
inline bool iconButton(const char* id, const char* icon, const std::string& tip = "", bool active = false, float size = 0.f, bool enabled = true) {
    const float s = size > 0 ? size : px(30); const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::InvisibleButton(id, ImVec2(s, s));
    const bool hov = enabled && ImGui::IsItemHovered(), clicked = enabled && ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    if (active) dl->AddRectFilled(p, ImVec2(p.x + s, p.y + s), hex(ACCENT_LO), px(6));
    else if (hov) dl->AddRectFilled(p, ImVec2(p.x + s, p.y + s), hex(BG4), px(6));
    drawTextCentered(dl, F.body, ImVec2(p.x + s * 0.5f, p.y + s * 0.5f), hex(!enabled ? TEXT4 : active ? ACCENT_HI : hov ? TEXT : TEXT2), icon);
    if (!tip.empty()) tooltip(tip);
    return clicked;
}

// Etiqueta redondeada (estado, categoría). Avanza el cursor como un item normal: usar ImGui::SameLine() entre chips.
inline void chip(const std::string& txt, unsigned fg = TEXT2, unsigned bg = BG3, const char* icon = nullptr, unsigned icon_col = 0) {
    ImFont* f = F.tiny; const std::string ic = icon ? std::string(icon) : "";
    const ImVec2 ts = textSize(f, txt); const float iw = icon ? textSize(F.small, ic).x + px(5) : 0.f;
    const float h = px(20), w = ts.x + iw + px(16);
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    if (icon) drawText(dl, F.small, ImVec2(p.x + px(8), p.y + (h - textSize(F.small, ic).y) * 0.5f), hex(icon_col ? icon_col : fg), ic);
    drawText(dl, f, ImVec2(p.x + px(8) + iw, p.y + (h - ts.y) * 0.5f), hex(fg), txt);
    ImGui::Dummy(ImVec2(w, h));
}
inline void chipGood(const std::string& t) { chip(t, 0x9fe39f, GOOD_BG, ICON_FA_CIRCLE_CHECK, GOOD); }
inline void chipWarn(const std::string& t) { chip(t, 0xf6d98f, WARN_BG, ICON_FA_TRIANGLE_EXCLAMATION, WARN); }
inline void chipCrit(const std::string& t) { chip(t, 0xf2a9a6, CRIT_BG, ICON_FA_CIRCLE_XMARK, CRIT); }
inline void chipInfo(const std::string& t, const char* icon = nullptr) { chip(t, 0xa9cdf8, INFO_BG, icon, ACCENT_HI); }

inline void progressBar(float frac, float w, float h, unsigned col = ACCENT, unsigned bg = BG4) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    frac = std::max(0.f, std::min(1.f, frac));
    if (frac > 0) dl->AddRectFilled(p, ImVec2(p.x + std::max(h, w * frac), p.y + h), hex(col), h * 0.5f);
    ImGui::Dummy(ImVec2(w, h));
}
inline void drawProgress(ImDrawList* dl, ImVec2 p, float frac, float w, float h, unsigned col = ACCENT, unsigned bg = BG4) {
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    frac = std::max(0.f, std::min(1.f, frac));
    if (frac > 0) dl->AddRectFilled(p, ImVec2(p.x + std::max(h, w * frac), p.y + h), hex(col), h * 0.5f);
}

// Indicador de actividad (arco que gira)
inline void drawSpinner(ImDrawList* dl, ImVec2 c, float r, unsigned col = ACCENT_HI, float thick = 2.f) {
    const float t = static_cast<float>(ImGui::GetTime()) * 5.5f;
    dl->PathArcTo(c, r, t, t + 4.2f, 24); dl->PathStroke(hex(col), 0, thick * S);
}

// Control segmentado (opciones excluyentes en una fila)
inline bool segmented(const char* id, const char* const* items, int n, int* cur, float width = 0.f) {
    ImFont* f = F.smallM; const float h = px(28); float total = 0; std::vector<float> ws(n);
    for (int i = 0; i < n; i++) { ws[i] = textSize(f, items[i]).x + px(22); total += ws[i]; }
    if (width > 0) { for (int i = 0; i < n; i++) ws[i] *= width / total; total = width; }
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + total, p.y + h), hex(BG3), px(7));
    bool changed = false; float x = p.x;
    ImGui::PushID(id);
    for (int i = 0; i < n; i++) {
        ImGui::SetCursorScreenPos(ImVec2(x, p.y));
        ImGui::InvisibleButton(items[i], ImVec2(ws[i], h));
        const bool hov = ImGui::IsItemHovered();
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked() && *cur != i) { *cur = i; changed = true; }
        if (*cur == i) dl->AddRectFilled(ImVec2(x + px(2), p.y + px(2)), ImVec2(x + ws[i] - px(2), p.y + h - px(2)), hex(BG1), px(5));
        const ImVec2 ts = textSize(f, items[i]);
        drawText(dl, f, ImVec2(x + (ws[i] - ts.x) * 0.5f, p.y + (h - ts.y) * 0.5f), hex(*cur == i ? TEXT : hov ? TEXT : TEXT2), items[i]);
        x += ws[i];
    }
    ImGui::PopID();
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(total, h));
    return changed;
}

// Tarjeta: superficie elevada con borde. Entre beginCard y endCard va contenido normal de ImGui.
inline bool beginCard(const char* id, ImVec2 size, unsigned bg = BG2, float pad = 16.f, ImGuiWindowFlags flags = 0) {
    ImGui::PushStyleColor(ImGuiCol_ChildBg, hex(bg)); ImGui::PushStyleColor(ImGuiCol_Border, hex(LINE));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(px(pad), px(pad - 2)));
    const bool open = ImGui::BeginChild(id, size, true, ImGuiWindowFlags_AlwaysUseWindowPadding | flags);
    return open;
}
inline void endCard() { ImGui::EndChild(); ImGui::PopStyleVar(); ImGui::PopStyleColor(2); }

// Cifra destacada con rótulo arriba y nota abajo (dentro de una tarjeta o suelta)
inline void kpi(const std::string& label, const std::string& value, const std::string& sub = "", unsigned value_col = TEXT) {
    caption(label);
    text(F.kpi, value_col, value);
    if (!sub.empty()) text(F.small, TEXT3, sub);
}

inline void sectionTitle(const std::string& s, const std::string& note = "") {
    ImGui::PushFont(F.h3); ImGui::TextUnformatted(s.c_str()); ImGui::PopFont();
    if (!note.empty()) { ImGui::SameLine(0, px(10)); ImGui::SetCursorPosY(ImGui::GetCursorPosY() + px(3)); text(F.small, TEXT3, note); }
}

// Punto de color (identidad de una serie) alineado con una línea de texto del cuerpo
inline void colorDot(ImU32 col, float r = 4.5f, int shape = 0) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); const float h = ImGui::GetTextLineHeight(); ImDrawList* dl = ImGui::GetWindowDrawList();
    const ImVec2 c(p.x + px(r), p.y + h * 0.5f); const float rr = px(r);
    if (shape == 1) dl->AddRectFilled(ImVec2(c.x - rr * 0.85f, c.y - rr * 0.85f), ImVec2(c.x + rr * 0.85f, c.y + rr * 0.85f), col, 1.5f);
    else if (shape == 2) dl->AddQuadFilled(ImVec2(c.x, c.y - rr * 1.15f), ImVec2(c.x + rr * 1.15f, c.y), ImVec2(c.x, c.y + rr * 1.15f), ImVec2(c.x - rr * 1.15f, c.y), col);
    else if (shape == 3) dl->AddTriangleFilled(ImVec2(c.x, c.y - rr * 1.1f), ImVec2(c.x + rr * 1.1f, c.y + rr * 0.9f), ImVec2(c.x - rr * 1.1f, c.y + rr * 0.9f), col);
    else dl->AddCircleFilled(c, rr, col, 16);
    ImGui::Dummy(ImVec2(rr * 2 + px(2), h));
}
inline void drawMarker(ImDrawList* dl, ImVec2 c, float rr, ImU32 col, int shape) {
    if (shape == 1) dl->AddRectFilled(ImVec2(c.x - rr * 0.85f, c.y - rr * 0.85f), ImVec2(c.x + rr * 0.85f, c.y + rr * 0.85f), col, 1.5f);
    else if (shape == 2) dl->AddQuadFilled(ImVec2(c.x, c.y - rr * 1.15f), ImVec2(c.x + rr * 1.15f, c.y), ImVec2(c.x, c.y + rr * 1.15f), ImVec2(c.x - rr * 1.15f, c.y), col);
    else if (shape == 3) dl->AddTriangleFilled(ImVec2(c.x, c.y - rr * 1.1f), ImVec2(c.x + rr * 1.1f, c.y + rr * 0.9f), ImVec2(c.x - rr * 1.1f, c.y + rr * 0.9f), col);
    else dl->AddCircleFilled(c, rr, col, 16);
}

// Mensaje de estado dentro de un recuadro (información, aviso, error)
inline void banner(const std::string& msg, int level = 0) {   // 0 info, 1 aviso, 2 error, 3 bien
    const unsigned bg = level == 2 ? CRIT_BG : level == 1 ? WARN_BG : level == 3 ? GOOD_BG : INFO_BG, ic = level == 2 ? CRIT : level == 1 ? WARN : level == 3 ? GOOD : ACCENT_HI;
    const char* icon = level == 2 ? ICON_FA_CIRCLE_XMARK : level == 1 ? ICON_FA_TRIANGLE_EXCLAMATION : level == 3 ? ICON_FA_CIRCLE_CHECK : ICON_FA_CIRCLE_INFO;
    const float w = ImGui::GetContentRegionAvail().x, pad = px(12), iw = px(24);
    ImGui::PushFont(F.small);
    const ImVec2 ts = ImGui::CalcTextSize(msg.c_str(), nullptr, false, w - 2 * pad - iw);
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    const float h = ts.y + 2 * px(9);
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), px(7));
    drawText(dl, F.small, ImVec2(p.x + pad, p.y + px(9)), hex(ic), icon);
    ImGui::SetCursorScreenPos(ImVec2(p.x + pad + iw, p.y + px(9)));
    ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + w - 2 * pad - iw); ImGui::PushStyleColor(ImGuiCol_Text, hex(TEXT)); ImGui::TextUnformatted(msg.c_str()); ImGui::PopStyleColor(); ImGui::PopTextWrapPos();
    ImGui::PopFont();
    ImGui::SetCursorScreenPos(ImVec2(p.x, p.y + h)); ImGui::Dummy(ImVec2(w, 0));
}

// Estado vacío centrado (icono grande, título, explicación)
inline void emptyState(const char* icon, const std::string& title, const std::string& body, float top = 60.f) {
    const float w = ImGui::GetContentRegionAvail().x; vspace(top);
    ImDrawList* dl = ImGui::GetWindowDrawList(); ImVec2 p = ImGui::GetCursorScreenPos();
    drawTextCentered(dl, F.iconL, ImVec2(p.x + w * 0.5f, p.y + px(20)), hex(TEXT4), icon);
    ImGui::Dummy(ImVec2(w, px(52)));
    p = ImGui::GetCursorScreenPos(); drawTextCentered(dl, F.h2, ImVec2(p.x + w * 0.5f, p.y + px(11)), hex(TEXT), title); ImGui::Dummy(ImVec2(w, px(28)));
    ImGui::PushFont(F.body);
    const float tw = std::min(w - px(40), px(520)); const ImVec2 ts = ImGui::CalcTextSize(body.c_str(), nullptr, false, tw);
    ImGui::SetCursorPosX(ImGui::GetCursorPosX() + (w - std::min(tw, ts.x)) * 0.5f);
    ImGui::PushTextWrapPos(ImGui::GetCursorPosX() + tw); ImGui::PushStyleColor(ImGuiCol_Text, hex(TEXT2)); ImGui::TextUnformatted(body.c_str()); ImGui::PopStyleColor(); ImGui::PopTextWrapPos();
    ImGui::PopFont();
}

// Gráfico de ImPlot con el estilo de la casa: sin marco, sin menús, rejilla tenue
inline bool beginPlot(const char* id, ImVec2 size, ImPlotFlags extra = 0) {
    ImGui::PushFont(F.small);
    const bool ok = ImPlot::BeginPlot(id, size, ImPlotFlags_NoTitle | ImPlotFlags_NoMenus | ImPlotFlags_NoBoxSelect | ImPlotFlags_NoMouseText | extra);
    if (!ok) ImGui::PopFont();
    return ok;
}
inline void endPlot() { ImPlot::EndPlot(); ImGui::PopFont(); }

} // namespace ui
