// evoviz: tema y componentes de la interfaz (colores, tipografía, botones, chips, tarjetas, barras).
// Se incluye sólo desde app.cpp. Todo se dibuja con ImDrawList para controlar el aspecto al píxel.
#pragma once
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <algorithm>
#include <cctype>
#include <string>
#include <vector>
#include <imgui.h>
#include <implot.h>
#include <imgui_internal.h>   // ShadeVertsLinearColorGradientKeepAlpha (degradados en formas redondeadas)
#include "IconsFontAwesome6.h"

namespace ui {

// ---------------------------------------------------------------- colores
// Los colores de la app son variables: setTheme() los cambia todos de una vez, entre oscuro (referencia: la interfaz de la Crew Dragon, fondo
// casi negro con un punto de azul y líneas finas en vez de rellenos) y claro (el papel, para ver las figuras como quedan en el informe).
// Dos colores de marca: azul (ACCENT) y verde (MINT).
inline bool LIGHT = false;
inline unsigned BG0, BG1, BG2, BG3, BG4, LINE, LINE2, TEXT, TEXT2, TEXT3, TEXT4;
inline unsigned ACCENT, ACCENT_HI, ACCENT_LO, ACCENT_DOWN, ACCENT_HOVER, MINT, MINT_HI, MINT_LO;
inline unsigned GOOD, WARN, SERIOUS, CRIT, GOOD_BG, WARN_BG, CRIT_BG, INFO_BG;      // estado: siempre con icono y texto, nunca sólo color
inline unsigned GOOD_TX, WARN_TX, CRIT_TX, INFO_TX;                                 // texto sobre los fondos de estado
inline unsigned INK;                                                                // «tinta»: rejillas tenues, marcas y cifras sobre el fondo. Sobre ACCENT el texto es siempre blanco
inline unsigned SAY;                                                                // la respuesta de una ficha o de un gráfico

struct Tone { unsigned* v; unsigned dark, light; };
inline const Tone TONES[] = {
    {&BG0, 0x05070b, 0xf4f6f9}, {&BG1, 0x0b0f16, 0xffffff}, {&BG2, 0x10151e, 0xf7f9fb}, {&BG3, 0x18202c, 0xecf0f5}, {&BG4, 0x232e3e, 0xdce3eb},
    {&LINE, 0x1b2635, 0xdfe5ec}, {&LINE2, 0x30405a, 0xb9c4d0},
    {&TEXT, 0xf0f5fa, 0x141b24}, {&TEXT2, 0xa9b7c9, 0x3f4c5c}, {&TEXT3, 0x70819a, 0x64728a}, {&TEXT4, 0x46546a, 0xa3aebc},
    {&ACCENT, 0x2a8cff, 0x1f6fd6}, {&ACCENT_HI, 0x7fbcff, 0x1a5fba}, {&ACCENT_LO, 0x0f2a4d, 0xe0ebfb}, {&ACCENT_DOWN, 0x1c72dc, 0x1759ae}, {&ACCENT_HOVER, 0x4a9dff, 0x3a83e4},
    {&MINT, 0x2fdc9b, 0x12845a}, {&MINT_HI, 0x9af2cf, 0x0e6b49}, {&MINT_LO, 0x0e3a2c, 0xdff3ea},
    {&GOOD, 0x2fc46f, 0x1d8a4b}, {&WARN, 0xfab219, 0xb06a00}, {&SERIOUS, 0xec835a, 0xc0531d}, {&CRIT, 0xd03b3b, 0xb3261e},
    {&GOOD_BG, 0x0f2a1d, 0xe2f4e9}, {&WARN_BG, 0x33290f, 0xfdf1d8}, {&CRIT_BG, 0x361719, 0xfbe6e4}, {&INFO_BG, 0x0f2a4d, 0xe4eefb},
    {&GOOD_TX, 0xa6efc6, 0x12663a}, {&WARN_TX, 0xf6d98f, 0x7a4b00}, {&CRIT_TX, 0xf2a9a6, 0x8f1f18}, {&INFO_TX, 0xbcdcff, 0x174f99},
    {&INK, 0xffffff, 0x141b24}, {&SAY, 0xb9d6ff, 0x1a4f96}};
inline void setTheme(bool light) { LIGHT = light; for (auto& t : TONES) *t.v = light ? t.light : t.dark; }
inline const bool THEME_READY = (setTheme(false), true);

// Los colores de las series vienen escritos en los datos (graficos.json, historia.json) y en el código de los gráficos, pensados para fondo oscuro.
// En claro cada uno cambia por su pareja de papel (evoviz/docs/tesis.md, punto 7): se traduce aquí, en un solo lugar.
inline unsigned onPaper(unsigned v) {
    switch (v) {
        case 0xA9B4C2: case 0xB7C2CF: return 0x55606e;      // mezcla fija, uniforme
        case 0xFF8A3D: return 0xd4610f;                     // AOS sin estado
        case 0x2FDC9B: return 0x12845a;                     // AOS con estado (Q-learning tabular)
        case 0x6FA38D: return 0x6f8f80; case 0x4E7266: return 0x9eb3a9; case 0x3B574F: return 0xc3d0ca;      // su versión anterior (árboles) y sus dos tonos apagados
        case 0xA99DF6: return 0x6a5cd6; case 0xF2B93B: return 0x9c5a10; case 0x219CB9: return 0x0f8ea6; case 0xE0578A: return 0xd1477a; case 0x6F9130: return 0x7a9524;      // grupos de operadores
        case 0x4F9BFF: case 0x9cc6ff: return 0x2368c4;      // mezcla afinada (Optuna) y su rótulo
        case 0x55616F: return 0xb4bdc7;                     // mezcla mala
        case 0x7F8DA0: return 0x8793a1;                     // tasas estándar, líneas de referencia
        case 0xE0526A: case 0xF0908C: return 0xb3261e;      // lo que fracasa
        case 0x9085E9: return 0x6a5acd; case 0xC98500: return 0xa86c00; case 0x1E9DB0: return 0x137a8a; case 0xD55181: return 0xb8386a; case 0x7F9C2E: return 0x647d1e;      // las líneas del Visor
        case 0x714326: return 0xf0c3a3; case 0x9D592D: return 0xe39a68;       // AOS sin estado, apagado
        case 0x4D545E: return 0xc6ced8; case 0x6A727D: return 0xa0abb8; case 0x93989F: return 0x7c8794; case 0xEDF3FA: case 0xD5DCE6: return 0x3a4654;
        case 0x9CECBF: return 0x12663a; case 0xFFB0AC: case 0xFFB3B0: return 0x8f1f18; case 0x10311F: case 0x14452A: return 0xdff3e6; case 0x391B1D: case 0x5A2629: case 0x4A1F20: return 0xf9dedb;      // casillas de la tabla
        case 0x7FD97F: return 0x2c7a2c; case 0x8FBDF3: return 0x2f6fc0; case 0x6F8098: return 0x64728a;
        default: return v;
    }
}
// Lo mismo para un color cualquiera (las variantes de un brazo, la rampa de las generaciones): se oscurece conservando el tono y el orden de claridad
inline void onPaper(const float* c, float* out) {
    float lin[3], y = 0; static const float W[3] = {0.2126f, 0.7152f, 0.0722f};
    for (int k = 0; k < 3; k++) { lin[k] = std::pow(std::max(0.f, std::min(1.f, c[k])), 2.2f); y += W[k] * lin[k]; }
    const float want = std::min(y, 0.09f + 0.22f * y), f = y > 1e-5f ? want / y : 1.f;
    for (int k = 0; k < 3; k++) out[k] = std::pow(lin[k] * f, 1.f / 2.2f);
}
inline unsigned packed(const float* c) { auto b = [&](int k) { return static_cast<unsigned>(std::max(0.f, std::min(1.f, c[k])) * 255.f + 0.5f); }; return b(0) << 16 | b(1) << 8 | b(2); }

inline ImVec4 hex4(unsigned v, float a = 1.f) { if (LIGHT) v = onPaper(v); return ImVec4(((v >> 16) & 255) / 255.f, ((v >> 8) & 255) / 255.f, (v & 255) / 255.f, a); }
inline ImU32 hex(unsigned v, float a = 1.f) { if (LIGHT) v = onPaper(v); return IM_COL32((v >> 16) & 255, (v >> 8) & 255, v & 255, static_cast<int>(a * 255.f + 0.5f)); }
inline ImVec4 rgb4(const float* c, float a = 1.f) {
    if (!LIGHT) return ImVec4(c[0], c[1], c[2], a);
    const unsigned v = packed(c); if (onPaper(v) != v) return hex4(v, a);
    float q[3]; onPaper(c, q); return ImVec4(q[0], q[1], q[2], a);
}
inline ImU32 rgbf(const float* c, float a = 1.f) { const ImVec4 q = rgb4(c, a); return IM_COL32(static_cast<int>(q.x * 255), static_cast<int>(q.y * 255), static_cast<int>(q.z * 255), static_cast<int>(a * 255)); }

// Rectángulo redondeado con degradado horizontal (azul -> verde por defecto): la firma de color de la app
inline void gradRect(ImDrawList* dl, ImVec2 a, ImVec2 b, float rounding, unsigned c0 = ACCENT, unsigned c1 = MINT, float alpha = 1.f, bool diagonal = false) {
    const int v0 = dl->VtxBuffer.Size; dl->AddRectFilled(a, b, IM_COL32(255, 255, 255, static_cast<int>(alpha * 255)), rounding); const int v1 = dl->VtxBuffer.Size;
    ImGui::ShadeVertsLinearColorGradientKeepAlpha(dl, v0, v1, a, diagonal ? b : ImVec2(b.x, a.y), hex(c0), hex(c1));
}

// ---------------------------------------------------------------- icono de la app
// El icono vive en assets/icon/ como RGBA crudo de 256 x 256 (lo genera el autor desde su diseño; ver assets/icon/README.txt).
// Para dibujarlo sin llamadas propias a OpenGL se copia, ya reducido al tamaño exacto en pantalla, dentro del atlas de fuentes.
inline bool loadRgba256(const std::string& file, std::vector<unsigned char>& out) {
    out.assign(256 * 256 * 4, 0); FILE* f = std::fopen(file.c_str(), "rb"); if (!f) { out.clear(); return false; }
    const size_t n = std::fread(out.data(), 1, out.size(), f); std::fclose(f);
    if (n != out.size()) { out.clear(); return false; }
    return true;
}
// Reducción por promedio de área con alfa premultiplicado (bordes limpios); src es de sn x sn, sale de n x n
inline std::vector<unsigned char> resizeRgba(const std::vector<unsigned char>& src, int sn, int n) {
    std::vector<unsigned char> out(static_cast<size_t>(n) * n * 4, 0); const double k = static_cast<double>(sn) / n;
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) {
        double acc[4] = {0, 0, 0, 0}, wsum = 0; const double y0 = y * k, y1 = (y + 1) * k, x0 = x * k, x1 = (x + 1) * k;
        for (int sy = static_cast<int>(y0); sy < sn && sy < y1; sy++) for (int sx = static_cast<int>(x0); sx < sn && sx < x1; sx++) {
            const double w = (std::min<double>(sy + 1, y1) - std::max<double>(sy, y0)) * (std::min<double>(sx + 1, x1) - std::max<double>(sx, x0));
            const unsigned char* p = &src[(static_cast<size_t>(sy) * sn + sx) * 4]; const double a = p[3] / 255.0;
            acc[0] += w * a * p[0]; acc[1] += w * a * p[1]; acc[2] += w * a * p[2]; acc[3] += w * a; wsum += w;
        }
        unsigned char* q = &out[(static_cast<size_t>(y) * n + x) * 4];
        if (acc[3] > 1e-9) for (int c = 0; c < 3; c++) q[c] = static_cast<unsigned char>(std::min(255.0, acc[c] / acc[3] + 0.5));
        q[3] = static_cast<unsigned char>(std::min(255.0, 255.0 * acc[3] / std::max(1e-9, wsum) + 0.5));
    }
    return out;
}
struct Logo { bool ok = false; ImVec2 uv0, uv1; float size = 0; };
inline Logo LOGO;
// Dibuja el icono con su esquina superior izquierda en p (tamaño LOGO.size); devuelve false si no está cargado
inline bool drawLogo(ImDrawList* dl, ImVec2 p) {
    if (!LOGO.ok) return false;
    p = ImVec2(std::floor(p.x), std::floor(p.y));
    dl->AddImage(ImGui::GetIO().Fonts->TexID, p, ImVec2(p.x + LOGO.size, p.y + LOGO.size), LOGO.uv0, LOGO.uv1);
    return true;
}

// ---------------------------------------------------------------- tipografía
struct Fonts {
    ImFont *body = nullptr, *bodyM = nullptr, *small = nullptr, *smallM = nullptr, *tiny = nullptr, *h3 = nullptr, *h2 = nullptr, *h1 = nullptr,
           *kpi = nullptr, *mono = nullptr, *monoS = nullptr, *iconL = nullptr;
};
inline Fonts F;
inline float S = 1.f;                                   // escala de la interfaz
inline float px(float v) { return std::floor(v * S + 0.5f); }

// Signos que entran al atlas de fuentes: los de siempre más los que traiga tesis.json (fórmulas, nombres con acentos poco comunes). Barlow, Inter y
// JetBrains Mono, en ese orden, los cubren entre las tres. Se rehace en cada loadFonts(); el puntero tiene que vivir hasta que el atlas esté construido.
inline std::string EXTRA_SIGNS;
inline ImVector<ImWchar> TEXT_RANGES;
inline void buildTextRanges() {
    ImFontGlyphRangesBuilder b; b.AddRanges(ImGui::GetIO().Fonts->GetGlyphRangesDefault());
    b.AddText(u8"·–—…→←↑↓≥≤×±−σμτΔ•°²≈∞✓αβγδεηθλπρφω«»“”‘’≠∑√∂⁄½¼ʹ▸");
    b.AddText(EXTRA_SIGNS.c_str());
    TEXT_RANGES.clear(); b.BuildRanges(&TEXT_RANGES);
}
inline const ImWchar* iconRanges() {
    static ImVector<ImWchar> r;
    if (r.empty()) {
        ImFontGlyphRangesBuilder b;
        b.AddText(ICON_FA_HOUSE ICON_FA_PLAY ICON_FA_PAUSE ICON_FA_GEAR ICON_FA_DOWNLOAD ICON_FA_ROTATE ICON_FA_CHART_LINE ICON_FA_ROBOT ICON_FA_SERVER
                  ICON_FA_CIRCLE_CHECK ICON_FA_TRIANGLE_EXCLAMATION ICON_FA_CIRCLE_XMARK ICON_FA_MAGNIFYING_GLASS ICON_FA_FOLDER_OPEN ICON_FA_CUBE
                  ICON_FA_DIAGRAM_PROJECT ICON_FA_STETHOSCOPE ICON_FA_VIDEO ICON_FA_CAMERA ICON_FA_BACKWARD_STEP ICON_FA_FORWARD_STEP ICON_FA_ROTATE_LEFT
                  ICON_FA_ARROW_LEFT ICON_FA_CHEVRON_LEFT ICON_FA_CHEVRON_RIGHT ICON_FA_CHEVRON_DOWN ICON_FA_XMARK ICON_FA_CHECK ICON_FA_CLOCK ICON_FA_DATABASE ICON_FA_BOLT
                  ICON_FA_LAYER_GROUP ICON_FA_EYE ICON_FA_TRASH ICON_FA_PLUG ICON_FA_CIRCLE ICON_FA_SLIDERS ICON_FA_TABLE_CELLS ICON_FA_WAVE_SQUARE
                  ICON_FA_MICROCHIP ICON_FA_FLAG_CHECKERED ICON_FA_LOCATION_CROSSHAIRS ICON_FA_ARROWS_ROTATE ICON_FA_CIRCLE_INFO ICON_FA_TERMINAL
                  ICON_FA_COPY ICON_FA_HARD_DRIVE ICON_FA_LIST ICON_FA_BARS_PROGRESS ICON_FA_FLASK ICON_FA_SITEMAP ICON_FA_CLOUD_ARROW_DOWN ICON_FA_STOP
                  ICON_FA_FILM ICON_FA_CROSSHAIRS ICON_FA_BINOCULARS ICON_FA_GAUGE_HIGH ICON_FA_TIMELINE ICON_FA_REPEAT ICON_FA_LINK ICON_FA_KEY ICON_FA_PEN
                  ICON_FA_BUG ICON_FA_CODE_BRANCH ICON_FA_NETWORK_WIRED ICON_FA_HEART_PULSE ICON_FA_PERSON_RUNNING ICON_FA_EXPAND ICON_FA_HOURGLASS_HALF
                  ICON_FA_BAN ICON_FA_CIRCLE_PAUSE ICON_FA_CIRCLE_PLAY ICON_FA_ANGLES_RIGHT ICON_FA_RANKING_STAR ICON_FA_TROPHY ICON_FA_SCALE_BALANCED
                  ICON_FA_DNA ICON_FA_BRAIN ICON_FA_FILTER ICON_FA_SATELLITE_DISH ICON_FA_TOWER_BROADCAST ICON_FA_SIGNAL ICON_FA_WIFI ICON_FA_SHUFFLE ICON_FA_COMPRESS
                  ICON_FA_BOOK ICON_FA_BOOK_OPEN ICON_FA_SUN ICON_FA_MOON ICON_FA_FILE_PDF ICON_FA_FILE_IMAGE ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE ICON_FA_DISPLAY
                  ICON_FA_QUOTE_LEFT ICON_FA_TABLE ICON_FA_FILE_CSV ICON_FA_FILE_CODE ICON_FA_FOLDER ICON_FA_GLOBE ICON_FA_CIRCLE_QUESTION ICON_FA_SQUARE_ROOT_VARIABLE
                  ICON_FA_IMAGE ICON_FA_CHART_SIMPLE ICON_FA_FILE_LINES ICON_FA_CHEVRON_UP ICON_FA_ARROW_RIGHT ICON_FA_LIGHTBULB ICON_FA_CIRCLE_HALF_STROKE
                  ICON_FA_PEN_TO_SQUARE ICON_FA_FILE_WORD ICON_FA_FILE_ZIPPER ICON_FA_CIRCLE_EXCLAMATION);
        b.BuildRanges(&r);
    }
    return r.Data;
}

// Carga Inter (texto), JetBrains Mono (cifras) y Font Awesome (iconos, fusionados en las fuentes de texto).
// Si faltan los archivos queda la fuente por defecto de ImGui: la app funciona igual, sólo se ve peor.
inline void loadFonts(const std::string& dir, float scale) {
    S = scale; ImGuiIO& io = ImGui::GetIO(); io.Fonts->Clear(); buildTextRanges();
    auto exists = [](const std::string& f) { FILE* t = std::fopen(f.c_str(), "rb"); if (t) std::fclose(t); return t != nullptr; };
    const std::string inter = dir + "/Inter-Regular.ttf", mono = dir + "/JetBrainsMono-Regular.ttf", fa = dir + "/fa-solid-900.ttf";
    if (!exists(inter)) { ImFont* d = io.Fonts->AddFontDefault(); F = Fonts{d, d, d, d, d, d, d, d, d, d, d, d}; return; }
    // Barlow para todo el texto (grotesca tipo DIN, como la de las cabinas); Inter cubre los signos que no trae (flechas,
    // griegas) y es el respaldo si faltan sus archivos; JetBrains Mono, los de las fórmulas que Inter no tiene
    const bool pj = exists(dir + "/Barlow-Regular.ttf");
    const std::string reg = pj ? dir + "/Barlow-Regular.ttf" : inter, med = pj ? dir + "/Barlow-Medium.ttf" : dir + "/Inter-Medium.ttf",
                      semi = pj ? dir + "/Barlow-SemiBold.ttf" : dir + "/Inter-SemiBold.ttf", bold = pj ? dir + "/Barlow-Bold.ttf" : semi;
    const float k = pj ? 1.f : 0.9f;      // Inter es más ancha: si es el respaldo, un poco más chica
    auto add = [&](const std::string& file, float size, bool icons, float icon_size = 0.f) {
        ImFontConfig cfg; cfg.OversampleH = 2; cfg.OversampleV = 2; cfg.PixelSnapH = false;
        ImFont* f = io.Fonts->AddFontFromFileTTF(file.c_str(), px(size * (file == mono ? 1.f : k)), &cfg, TEXT_RANGES.Data);
        for (const std::string& other : {inter, mono}) if (file != other && exists(other)) {      // respaldos: sólo aportan los signos que faltan
            ImFontConfig fb; fb.MergeMode = true; fb.OversampleH = 2; fb.OversampleV = 2; io.Fonts->AddFontFromFileTTF(other.c_str(), px(size * (other == mono ? 0.92f : 1.f)), &fb, TEXT_RANGES.Data);
        }
        if (icons) {
            ImFontConfig ic; ic.MergeMode = true; ic.PixelSnapH = true; ic.GlyphMinAdvanceX = px(icon_size > 0 ? icon_size : size) + 2; ic.GlyphOffset = ImVec2(0, px(0.5f));
            io.Fonts->AddFontFromFileTTF(fa.c_str(), px((icon_size > 0 ? icon_size : size) * 0.92f), &ic, iconRanges());
        }
        return f ? f : io.Fonts->AddFontDefault();
    };
    F.body = add(reg, 17.5f, true); F.bodyM = add(semi, 17.5f, true); F.small = add(med, 15.5f, true); F.smallM = add(semi, 15.5f, true);
    F.tiny = add(semi, 13.5f, true); F.h3 = add(semi, 19.5f, true); F.h2 = add(semi, 24, true); F.h1 = add(semi, 34, false); F.kpi = add(semi, 34, false);
    F.mono = add(mono, 14.5f, false); F.monoS = add(mono, 13, false); F.iconL = add(reg, 34, true, 34);
    io.FontDefault = F.body;
    // icono de la app dentro del atlas, al tamaño exacto de la barra superior
    LOGO = Logo(); std::vector<unsigned char> master;
    if (loadRgba256(dir + "/../icon/logo_256.rgba", master)) {
        const int n = static_cast<int>(px(46)); const int id = io.Fonts->AddCustomRectRegular(n + 2, n + 2);
        unsigned char* tex = nullptr; int tw = 0, th = 0; io.Fonts->GetTexDataAsRGBA32(&tex, &tw, &th);       // construye el atlas
        const ImFontAtlasCustomRect* rc = id >= 0 ? io.Fonts->GetCustomRectByIndex(id) : nullptr;
        if (tex && rc && rc->IsPacked()) {
            const std::vector<unsigned char> img = resizeRgba(master, 256, n);
            for (int y = 0; y < n + 2; y++) for (int x = 0; x < n + 2; x++) {
                unsigned char* q = tex + (static_cast<size_t>(rc->Y + y) * tw + rc->X + x) * 4; const bool in = x >= 1 && y >= 1 && x <= n && y <= n;
                const unsigned char* s = in ? &img[(static_cast<size_t>(y - 1) * n + (x - 1)) * 4] : nullptr;
                q[0] = in ? s[0] : 0; q[1] = in ? s[1] : 0; q[2] = in ? s[2] : 0;
                q[3] = in ? s[3] : 0;
            }
            LOGO.ok = true; LOGO.size = static_cast<float>(n);
            LOGO.uv0 = ImVec2((rc->X + 1.f) / tw, (rc->Y + 1.f) / th); LOGO.uv1 = ImVec2((rc->X + 1.f + n) / tw, (rc->Y + 1.f + n) / th);
        }
    }
}

inline void applyStyle() {
    ImGuiStyle& st = ImGui::GetStyle(); st = ImGuiStyle();
    st.WindowRounding = 0; st.ChildRounding = px(12); st.FrameRounding = px(8); st.PopupRounding = px(10); st.GrabRounding = px(8); st.TabRounding = px(8); st.ScrollbarRounding = px(6);
    st.WindowPadding = ImVec2(px(16), px(14)); st.FramePadding = ImVec2(px(11), px(7)); st.ItemSpacing = ImVec2(px(8), px(8)); st.ItemInnerSpacing = ImVec2(px(6), px(4));
    st.CellPadding = ImVec2(px(8), px(5)); st.ScrollbarSize = px(11); st.GrabMinSize = px(10); st.WindowBorderSize = 0; st.ChildBorderSize = 1; st.FrameBorderSize = 0;
    st.PopupBorderSize = 1; st.TabBorderSize = 0; st.IndentSpacing = px(16); st.SeparatorTextBorderSize = 1; st.SeparatorTextPadding = ImVec2(0, px(4));
    st.AntiAliasedLines = true; st.AntiAliasedFill = true; st.WindowMenuButtonPosition = ImGuiDir_None;
    ImVec4* c = st.Colors;
    c[ImGuiCol_Text] = hex4(TEXT); c[ImGuiCol_TextDisabled] = hex4(TEXT3); c[ImGuiCol_WindowBg] = hex4(BG1); c[ImGuiCol_ChildBg] = hex4(0, 0); c[ImGuiCol_PopupBg] = hex4(BG2);
    c[ImGuiCol_Border] = hex4(LINE); c[ImGuiCol_BorderShadow] = hex4(0, 0); c[ImGuiCol_FrameBg] = hex4(BG2); c[ImGuiCol_FrameBgHovered] = hex4(BG4); c[ImGuiCol_FrameBgActive] = hex4(BG4);
    c[ImGuiCol_TitleBg] = hex4(BG1); c[ImGuiCol_TitleBgActive] = hex4(BG1); c[ImGuiCol_TitleBgCollapsed] = hex4(BG1); c[ImGuiCol_MenuBarBg] = hex4(BG1);
    c[ImGuiCol_ScrollbarBg] = hex4(0, 0); c[ImGuiCol_ScrollbarGrab] = hex4(BG4); c[ImGuiCol_ScrollbarGrabHovered] = hex4(LINE2); c[ImGuiCol_ScrollbarGrabActive] = hex4(TEXT3);
    c[ImGuiCol_CheckMark] = hex4(ACCENT_HI); c[ImGuiCol_SliderGrab] = hex4(ACCENT); c[ImGuiCol_SliderGrabActive] = hex4(ACCENT_HI);
    c[ImGuiCol_Button] = hex4(BG3); c[ImGuiCol_ButtonHovered] = hex4(BG4); c[ImGuiCol_ButtonActive] = hex4(LINE2);
    c[ImGuiCol_Header] = hex4(ACCENT, 0.28f); c[ImGuiCol_HeaderHovered] = hex4(BG3); c[ImGuiCol_HeaderActive] = hex4(BG4);
    c[ImGuiCol_Separator] = hex4(LINE); c[ImGuiCol_SeparatorHovered] = hex4(LINE2); c[ImGuiCol_SeparatorActive] = hex4(ACCENT);
    c[ImGuiCol_ResizeGrip] = hex4(0, 0); c[ImGuiCol_ResizeGripHovered] = hex4(LINE2); c[ImGuiCol_ResizeGripActive] = hex4(ACCENT);
    c[ImGuiCol_Tab] = hex4(0, 0); c[ImGuiCol_TabHovered] = hex4(BG3); c[ImGuiCol_TabActive] = hex4(BG3); c[ImGuiCol_TabUnfocused] = hex4(0, 0); c[ImGuiCol_TabUnfocusedActive] = hex4(BG3);
    c[ImGuiCol_PlotLines] = hex4(ACCENT); c[ImGuiCol_PlotHistogram] = hex4(ACCENT); c[ImGuiCol_TableHeaderBg] = hex4(BG1); c[ImGuiCol_TableBorderStrong] = hex4(0, 0);
    c[ImGuiCol_TableBorderLight] = hex4(LINE); c[ImGuiCol_TableRowBg] = hex4(0, 0); c[ImGuiCol_TableRowBgAlt] = hex4(INK, 0.022f);
    c[ImGuiCol_TextSelectedBg] = hex4(ACCENT, 0.35f); c[ImGuiCol_NavHighlight] = hex4(ACCENT); c[ImGuiCol_ModalWindowDimBg] = hex4(0, 0.6f);
    ImPlotStyle& ps = ImPlot::GetStyle(); ps = ImPlotStyle();
    ps.LineWeight = 2.f * S; ps.MarkerSize = 4.f * S; ps.MarkerWeight = 1.5f; ps.FillAlpha = 1.f; ps.PlotBorderSize = 0; ps.MinorAlpha = 0.f;
    ps.PlotPadding = ImVec2(px(8), px(8)); ps.LabelPadding = ImVec2(px(5), px(4)); ps.LegendPadding = ImVec2(px(8), px(6)); ps.LegendInnerPadding = ImVec2(px(6), px(4));
    ps.LegendSpacing = ImVec2(px(8), px(2)); ps.MajorTickLen = ImVec2(0, 0); ps.MinorTickLen = ImVec2(0, 0); ps.MajorGridSize = ImVec2(1, 1); ps.PlotMinSize = ImVec2(px(80), px(60));
    ImVec4* pc = ps.Colors;
    pc[ImPlotCol_FrameBg] = hex4(0, 0); pc[ImPlotCol_PlotBg] = hex4(0, 0); pc[ImPlotCol_PlotBorder] = hex4(0, 0); pc[ImPlotCol_LegendBg] = hex4(BG2, 0.92f);
    pc[ImPlotCol_LegendBorder] = hex4(LINE); pc[ImPlotCol_LegendText] = hex4(TEXT2); pc[ImPlotCol_TitleText] = hex4(TEXT); pc[ImPlotCol_InlayText] = hex4(TEXT2);
    pc[ImPlotCol_AxisText] = hex4(TEXT3); pc[ImPlotCol_AxisGrid] = hex4(INK, LIGHT ? 0.10f : 0.07f); pc[ImPlotCol_AxisTick] = hex4(0, 0); pc[ImPlotCol_AxisBg] = hex4(0, 0);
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
// Un texto que sigue: «en NEAT.» → «en NEAT…», sin el punto, la coma o el espacio en que justo se cortó
inline std::string goesOn(std::string s) {
    while (!s.empty() && std::string(" .,;:").find(s.back()) != std::string::npos) s.pop_back();
    return s + "…";
}
// Texto recortado con "…" si no cabe en `w`
inline std::string ellipsize(ImFont* f, const std::string& s, float w) {
    if (textSize(f, s).x <= w) return s;
    std::string out = s;
    while (!out.empty()) {
        for (bool tail = true; tail && !out.empty(); out.pop_back()) tail = (static_cast<unsigned char>(out.back()) & 0xC0) == 0x80;   // una letra entera, con todos sus bytes
        if (const std::string t = goesOn(out); textSize(f, t).x <= w) return t;
    }
    return "…";
}
// Línea de texto en el flujo de ImGui con fuente y color dados
inline void text(ImFont* f, unsigned col, const std::string& s) { ImGui::PushFont(f); ImGui::PushStyleColor(ImGuiCol_Text, hex(col)); ImGui::TextUnformatted(s.c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
// Reparte un texto en líneas de ancho `w` cortando sólo en los espacios, sin separar un número de su unidad. (ImGui corta también después
// de un punto o una coma: dejaba «14.» en un renglón y «6 m» en el siguiente)
inline std::string wrapLines(ImFont* f, const std::string& s, float w) {
    std::string out; size_t i = 0;
    while (i <= s.size()) {
        const size_t e = std::min(s.find('\n', i), s.size()); std::vector<std::string> words;
        for (size_t j = i; j < e;) {
            const size_t b = std::min(s.find(' ', j), e); std::string t = s.substr(j, b - j); j = b + 1; if (t.empty()) continue;
            std::string u = t; while (!u.empty() && std::string(".,;:)").find(u.back()) != std::string::npos) u.pop_back();
            if (!words.empty() && std::isdigit(static_cast<unsigned char>(words.back().back())) && (u == "m" || u == "s" || u == "%")) words.back() += " " + t; else words.push_back(t);
        }
        std::string line;
        for (auto& t : words) { const std::string c = line.empty() ? t : line + " " + t; if (!line.empty() && textSize(f, c).x > w) { out += line + "\n"; line = t; } else line = c; }
        out += line; if (e < s.size()) out += "\n"; i = e + 1;
    }
    return out;
}
// Texto centrado que se reparte en varias líneas si no cabe en `w`; crece hacia abajo. Devuelve el alto usado
inline float drawTextBlock(ImDrawList* dl, ImFont* f, ImVec2 c, ImU32 col, const std::string& s, float w) {
    const std::string t = wrapLines(f, s, w); float y = c.y; size_t p = 0;
    while (p <= t.size()) { size_t e = t.find('\n', p); if (e == std::string::npos) e = t.size(); drawTextCentered(dl, f, ImVec2(c.x, y), col, t.substr(p, e - p)); y += f->FontSize * 1.2f; p = e + 1; }
    return y - c.y;
}
inline void textWrapped(ImFont* f, unsigned col, const std::string& s) { ImGui::PushFont(f); ImGui::PushStyleColor(ImGuiCol_Text, hex(col)); ImGui::TextWrapped("%s", wrapLines(f, s, ImGui::GetContentRegionAvail().x - 1.f).c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
// Rótulo de grupo (encabezado pequeño, en negrita)
inline void caption(const std::string& s) { ImGui::PushFont(F.smallM); ImGui::PushStyleColor(ImGuiCol_Text, hex(TEXT2)); ImGui::TextUnformatted(s.c_str()); ImGui::PopStyleColor(); ImGui::PopFont(); }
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
    ImFont* f = F.smallM; const float h = height > 0 ? height : px(34);
    const std::string txt = icon ? std::string(icon) + (label.empty() ? "" : "  " + label) : label;
    const ImVec2 ts = textSize(f, txt); const float w = std::max(width, ts.x + px(label.empty() ? 16 : 24));
    const ImVec2 p = ImGui::GetCursorScreenPos();
    ImGui::InvisibleButton(id, ImVec2(w, h));
    const bool hov = enabled && ImGui::IsItemHovered(), act = enabled && ImGui::IsItemActive(), clicked = enabled && ImGui::IsItemClicked();
    if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
    ImDrawList* dl = ImGui::GetWindowDrawList();
    unsigned bg = BG3, fg = TEXT, border = LINE2; float bga = 1.f;
    if (style == BtnPrimary) { bg = act ? ACCENT_DOWN : hov ? ACCENT_HOVER : ACCENT; fg = 0xffffff; border = bg; }
    else if (style == BtnGhost) { bg = hov ? BG3 : BG0; bga = hov ? 1.f : 0.f; border = 0; fg = hov ? TEXT : TEXT2; }
    else if (style == BtnDanger) { bg = hov ? CRIT_BG : BG3; fg = hov ? CRIT_TX : TEXT2; border = hov ? CRIT : 0; }
    else { bg = act ? BG4 : hov ? BG3 : BG1; border = hov ? ACCENT : LINE2; }
    if (!enabled) { fg = TEXT4; if (style == BtnPrimary) { bg = BG3; border = 0; } }
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg, bga), px(8));
    if (border && style != BtnPrimary && style != BtnGhost) dl->AddRect(p, ImVec2(p.x + w, p.y + h), hex(border), px(8));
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
    if (active) dl->AddRectFilled(p, ImVec2(p.x + s, p.y + s), hex(ACCENT_LO), px(8));
    else if (hov) dl->AddRectFilled(p, ImVec2(p.x + s, p.y + s), hex(BG4), px(8));
    drawTextCentered(dl, F.body, ImVec2(p.x + s * 0.5f, p.y + s * 0.5f), hex(!enabled ? TEXT4 : active ? ACCENT_HI : hov ? TEXT : TEXT2), icon);
    if (!tip.empty()) tooltip(tip);
    return clicked;
}

// Etiqueta redondeada (estado, categoría). Avanza el cursor como un item normal: usar ImGui::SameLine() entre chips.
inline void chip(const std::string& txt, unsigned fg = TEXT2, unsigned bg = BG3, const char* icon = nullptr, unsigned icon_col = 0) {
    ImFont* f = F.tiny; const std::string ic = icon ? std::string(icon) : "";
    const ImVec2 ts = textSize(f, txt); const float iw = icon ? textSize(F.small, ic).x + px(5) : 0.f;
    const float h = px(24), w = ts.x + iw + px(18);
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    if (icon) drawText(dl, F.small, ImVec2(p.x + px(9), p.y + (h - textSize(F.small, ic).y) * 0.5f), hex(icon_col ? icon_col : fg), ic);
    drawText(dl, f, ImVec2(p.x + px(9) + iw, p.y + (h - ts.y) * 0.5f), hex(fg), txt);
    ImGui::Dummy(ImVec2(w, h));
}
inline void chipGood(const std::string& t) { chip(t, GOOD_TX, GOOD_BG, ICON_FA_CIRCLE_CHECK, GOOD); }
inline void chipWarn(const std::string& t) { chip(t, WARN_TX, WARN_BG, ICON_FA_TRIANGLE_EXCLAMATION, WARN); }
inline void chipCrit(const std::string& t) { chip(t, CRIT_TX, CRIT_BG, ICON_FA_CIRCLE_XMARK, CRIT); }
inline void chipInfo(const std::string& t, const char* icon = nullptr) { chip(t, INFO_TX, INFO_BG, icon, ACCENT_HI); }
inline void chipLive(const std::string& t) { chip(t, 0xffffff, ACCENT, ICON_FA_CIRCLE, 0xffffff); }

inline void progressBar(float frac, float w, float h, unsigned col = ACCENT, unsigned bg = BG4) {
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    frac = std::max(0.f, std::min(1.f, frac));
    if (frac > 0) { const ImVec2 q(p.x + std::max(h, w * frac), p.y + h); if (col == ACCENT) gradRect(dl, p, q, h * 0.5f, ACCENT, MINT); else dl->AddRectFilled(p, q, hex(col), h * 0.5f); }
    ImGui::Dummy(ImVec2(w, h));
}
inline void drawProgress(ImDrawList* dl, ImVec2 p, float frac, float w, float h, unsigned col = ACCENT, unsigned bg = BG4) {
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), h * 0.5f);
    frac = std::max(0.f, std::min(1.f, frac));
    if (frac > 0) { const ImVec2 q(p.x + std::max(h, w * frac), p.y + h); if (col == ACCENT) gradRect(dl, p, q, h * 0.5f, ACCENT, MINT); else dl->AddRectFilled(p, q, hex(col), h * 0.5f); }
}

// Anillo de avance (arco de azul a verde sobre un aro tenue), con el porcentaje al centro
inline void drawRing(ImDrawList* dl, ImVec2 c, float r, float frac, float thick, const std::string& center = "", ImFont* f = nullptr, unsigned c0 = ACCENT, unsigned c1 = MINT) {
    const float PI = 3.14159265f; frac = std::max(0.f, std::min(1.f, frac));
    dl->PathArcTo(c, r, 0.f, 2 * PI, 64); dl->PathStroke(hex(LINE2), ImDrawFlags_Closed, thick * 0.55f);
    const int seg = std::max(2, static_cast<int>(64 * frac));
    for (int i = 0; i < seg && frac > 0; i++) {
        const float t0 = static_cast<float>(i) / seg, t1 = static_cast<float>(i + 1) / seg, a0 = -PI / 2 + 2 * PI * frac * t0, a1 = -PI / 2 + 2 * PI * frac * t1 + 0.02f;
        auto mixc = [&](int sh) { const float x = static_cast<float>((c0 >> sh) & 255), y = static_cast<float>((c1 >> sh) & 255); return static_cast<unsigned>(x + (y - x) * t0 * frac + 0.5f) << sh; };
        dl->PathArcTo(c, r, a0, a1, 4); dl->PathStroke(hex(mixc(16) | mixc(8) | mixc(0)), 0, thick);
    }
    if (frac > 0) { const float a = -PI / 2 + 2 * PI * frac; dl->AddCircleFilled(ImVec2(c.x + r * std::cos(a), c.y + r * std::sin(a)), thick * 0.5f, hex(frac >= 1.f ? c1 : INK), 12); }
    if (!center.empty() && f) drawTextCentered(dl, f, c, hex(TEXT), center);
}

// Indicador de actividad (arco que gira)
inline void drawSpinner(ImDrawList* dl, ImVec2 c, float r, unsigned col = ACCENT_HI, float thick = 2.f) {
    const float t = static_cast<float>(ImGui::GetTime()) * 5.5f;
    dl->PathArcTo(c, r, t, t + 4.2f, 24); dl->PathStroke(hex(col), 0, thick * S);
}

// Control segmentado (opciones excluyentes en una fila). Devuelve si cambió la elegida; hit: si se pulsó alguna, aunque ya lo estuviera
struct SegTone { unsigned fill, text; };                    // con qué colores se ve elegida cada opción; sin ellos, todas en azul
inline bool segmented(const char* id, const char* const* items, int n, int* cur, float width = 0.f, const SegTone* tones = nullptr, bool* hit = nullptr) {
    ImFont* f = F.smallM; const float h = px(32); float total = 0; std::vector<float> ws(n);
    for (int i = 0; i < n; i++) { ws[i] = textSize(f, items[i]).x + px(22); total += ws[i]; }
    if (width > 0 && total > width) f = F.small;
    if (width > 0) { for (int i = 0; i < n; i++) ws[i] *= width / total; total = width; }
    const ImVec2 p = ImGui::GetCursorScreenPos(); ImDrawList* dl = ImGui::GetWindowDrawList();
    dl->AddRectFilled(p, ImVec2(p.x + total, p.y + h), hex(BG1), h * 0.5f); dl->AddRect(p, ImVec2(p.x + total, p.y + h), hex(LINE2), h * 0.5f);
    bool changed = false; float x = p.x;
    ImGui::PushID(id);
    for (int i = 0; i < n; i++) {
        ImGui::SetCursorScreenPos(ImVec2(x, p.y));
        ImGui::InvisibleButton(items[i], ImVec2(ws[i], h));
        const bool hov = ImGui::IsItemHovered();
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked()) { changed |= *cur != i; *cur = i; if (hit) *hit = true; }
        if (*cur == i) dl->AddRectFilled(ImVec2(x + px(2), p.y + px(2)), ImVec2(x + ws[i] - px(2), p.y + h - px(2)), hex(tones ? tones[i].fill : ACCENT), h * 0.5f);
        const ImVec2 ts = textSize(f, items[i]);
        drawText(dl, f, ImVec2(x + (ws[i] - ts.x) * 0.5f, p.y + (h - ts.y) * 0.5f), hex(*cur == i ? (tones ? tones[i].text : 0xffffff) : hov ? TEXT : TEXT2), items[i]);
        x += ws[i];
    }
    ImGui::PopID();
    ImGui::SetCursorScreenPos(p); ImGui::Dummy(ImVec2(total, h));
    return changed;
}

// Tarjeta: superficie elevada con borde. Entre beginCard y endCard va contenido normal de ImGui.
inline bool beginCard(const char* id, ImVec2 size, unsigned bg = BG2, float pad = 16.f, ImGuiWindowFlags flags = 0) {
    ImGui::PushStyleColor(ImGuiCol_ChildBg, hex(bg == BG2 ? BG1 : bg)); ImGui::PushStyleColor(ImGuiCol_Border, hex(LINE));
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
    dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), hex(bg), px(10));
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
    p = ImGui::GetCursorScreenPos();
    ImGui::Dummy(ImVec2(w, drawTextBlock(dl, F.body, ImVec2(p.x + w * 0.5f, p.y + F.body->FontSize * 0.6f), hex(TEXT2), body, std::min(w - px(40), px(620)))));
}

// Gráfico de ImPlot con el estilo de la casa: sin marco, sin menús, rejilla tenue
inline bool beginPlot(const char* id, ImVec2 size, ImPlotFlags extra = 0) {
    ImGui::PushFont(F.small); ImPlot::PushStyleVar(ImPlotStyleVar_PlotPadding, ImVec2(px(20), px(8)));          // que el último número del eje no se corte (ImPlot lo lee al dibujar: se quita en endPlot)
    const bool ok = ImPlot::BeginPlot(id, size, ImPlotFlags_NoTitle | ImPlotFlags_NoMenus | ImPlotFlags_NoBoxSelect | ImPlotFlags_NoMouseText | extra);
    if (!ok) { ImPlot::PopStyleVar(); ImGui::PopFont(); }
    return ok;
}
inline void endPlot() { ImPlot::EndPlot(); ImPlot::PopStyleVar(); ImGui::PopFont(); }
inline bool checkbox(const char* label, bool* v) {          // con borde: sobre el fondo casi negro la casilla vacía no se veía
    ImGui::PushStyleVar(ImGuiStyleVar_FrameBorderSize, 1.f); ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(px(3), px(3))); ImGui::PushStyleColor(ImGuiCol_Border, hex(LINE2)); const bool r = ImGui::Checkbox(label, v); ImGui::PopStyleColor(); ImGui::PopStyleVar(2); return r;
}

} // namespace ui
