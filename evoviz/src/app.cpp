// evoviz: los datos y las simulaciones de la tesis, sección por sección. Todo está en este equipo: no se conecta a los clusters.
//   evoviz                          abre «Explicar»: la historia de la tesis, por robot y por pregunta
//   evoviz <carpeta de campaña>...  abre esas carpetas directamente en el Visor   [--env E] [--root <neat-snn>] [--race] [--top]
//   evoviz --probar                 recorre todas las pantallas, pantalla completa y un video, dice si algo falla y se cierra (un minuto)
//   evoviz --avanzado               agrega el catálogo de campañas de los clusters (se conecta por ssh; ya no hace falta para mirar los resultados)
// Pestañas: Explicar (escenas preparadas), Gráficos (los esenciales de la tesis), Biblioteca (la tabla camino × caso × fase × robot, y todas las
// corridas), Estudio (una casilla por dentro) y Visor (cualquier corrida: sensores, motores, disparos y diagnóstico).
// Ventana GLFW + ImGui/ImPlot; la escena la dibuja MuJoCo. La lógica de cada cuadro no depende de GLFW: tests/shot.cpp la
// reutiliza con un contexto EGL sin pantalla (define EVOVIZ_NO_MAIN e incluye este archivo) para sacar capturas en el servidor.
#include <imgui.h>
#include <implot.h>
#include <backends/imgui_impl_opengl3.h>
#ifndef EVOVIZ_NO_MAIN
#define GLFW_INCLUDE_NONE   // sin cabeceras GL: la escena la dibuja MuJoCo (mjr) y la UI el backend de ImGui
#include <GLFW/glfw3.h>
#include <backends/imgui_impl_glfw.h>
#endif
#include "view_story.hpp"
#include "view_tabla.hpp"
#include "view_corridas.hpp"
#include "view_graficos.hpp"
#include <csignal>

static const char* EVOVIZ_VERSION = "4.0";

// La letra crece con la ventana (13 pulgadas en Full HD, proyector en pantalla completa); «Tamaño de la letra» en Ajustes la multiplica
static float fitScale(float w, float h) { return std::max(1.f, std::min(2.f, std::round(std::min(w / 1480.f, h / 830.f) * 20.f) / 20.f)); }

// Fuentes, estilo y mapas de color; `display_scale` = escala de la pantalla × tamaño de la ventana
static void setupUI(App& a, float display_scale) {
    ui::loadFonts(std::string(EVOVIZ_DIR) + "/assets/fonts", std::max(0.6f, a.lib.ui_scale * display_scale));
    ui::applyStyle(); ensureColormaps();
    ImGui::GetIO().IniFilename = nullptr;
}

// ---------------------------------------------------------------- lógica de cada cuadro

static std::set<int> g_quiet_jobs;      // trabajos automáticos: si fallan no interrumpen con un aviso

static void tick(App& a, double dt) {
    a.now = nowUnix();
    for (auto& j : a.lib.poll()) {
        const int st = j->state.load(); const bool quiet = g_quiet_jobs.count(j->id) > 0;
        if (st == Job::Failed && j->kind != "test" && !quiet) a.toast(j->title + ": " + friendlyError(j->error()), 2);
        else if (st == Job::Ok && j->kind == "download") a.toast(j->step(), 3);
        if (st != Job::Ok && j->kind == "download" && !a.pending_open.empty()) { a.pending_open.clear(); }
        if (st == Job::Ok && j->kind == "refresh") a.noteChanges();
    }
    if (a.recording && a.view != a.rec_view) storyStop(a, "Cambiaste de pestaña y el video quedó cortado ahí", 1);
    if (a.view == View::Story) storyTick(a, dt); else if (a.view == View::Cell) tablaTick(a, dt);
    if (a.last_auto == 0) { a.last_auto = a.now; if (a.advanced) a.noteChanges(); }
    const bool catalog = a.advanced && (a.view == View::Home || a.view == View::Study || a.view == View::Status || a.view == View::Settings);      // sin --avanzado la app no se conecta a nada
    if (catalog && !a.machines_read) {       // primera vez en el catálogo: leer el estado de las máquinas
        a.machines_read = true; a.last_auto = a.now;
        for (auto& m : a.lib.machines) if (m.enabled) if (auto j = a.lib.refresh(m.name)) g_quiet_jobs.insert(j->id);
    }
    if (catalog && a.autoRefresh() && a.now - a.last_auto > 600.0 && !a.lib.busy()) {       // cada 10 min, en silencio
        a.last_auto = a.now;
        for (auto& m : a.lib.machines) if (m.enabled) if (auto j = a.lib.refresh(m.name)) g_quiet_jobs.insert(j->id);
    }
    if (!a.pending_open.empty() && !a.lib.busy()) {     // lo que se pidió abrir ya está en este equipo
        bool all = true; for (auto& it : a.pending_open) if (a.lib.campaignPath(it.first, it.second).empty()) all = false;
        auto items = a.pending_open; a.pending_open.clear();
        if (all) a.openFolders(items, a.pending_title);
    }
    a.pollCampLoad(); a.pollJob();
    if (a.view == View::Viewer && a.hasCamps()) {
        if (a.recording) dt = 1.0 / a.fps;
        if (a.playing && !a.trajs.empty()) a.t += dt * (a.recording ? 1.0 : a.speed);
        const double total = a.totalDuration();
        if (!a.trajs.empty() && a.t > total + a.hold) {
            if (a.recording) { storyStop(a, "Video guardado", 3); a.t = 0; }
            else if (a.carousel && !a.job && !a.race) a.stepGen(+1);
            else a.t = 0;
        }
        const int n = robotsInSelection(a);
        if (a.dirty && a.auto_load && !a.job && !a.camp_load && hasBody(a.envName()) && n > 0 && n <= 48 && !ImGui::GetIO().MouseDown[0]) a.requestLoad();
    }
    for (size_t i = 0; i < a.toasts.size();) { if (a.now - a.toasts[i].t0 > (a.toasts[i].level == 2 ? 10.0 : 5.0)) a.toasts.erase(a.toasts.begin() + i); else i++; }
}

static void goTab(App& a, View v) { if (a.view == v) return; a.view = v; }

// La barra de arriba: siempre la misma en todas las pestañas
static void topBar(App& a, const Layout& L, bool& rebuild_fonts) {
    const float h = Layout::bar(), cy = h * 0.5f; ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(L.ww), h));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##top", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); dl->AddLine(ImVec2(0, h - 1), ImVec2(static_cast<float>(L.ww), h - 1), ui::hex(ui::LINE));
    // marca: el icono de la app (assets/icon) y el nombre; si falta el archivo, un bloque con degradado
    float x = ui::LOGO.ok ? ui::px(10) : ui::px(16);
    { const float sz = ui::LOGO.ok ? ui::LOGO.size : ui::px(30);
      if (!ui::drawLogo(dl, ImVec2(x, cy - sz * 0.5f))) ui::gradRect(dl, ImVec2(x, cy - sz * 0.5f), ImVec2(x + sz, cy + sz * 0.5f), ui::px(9), ui::ACCENT, ui::MINT, 1.f, true);
      x += sz + ui::px(ui::LOGO.ok ? 6 : 10); ui::drawText(dl, ui::F.h2, ImVec2(x, cy - ui::F.h2->FontSize * 0.5f - ui::px(1)), ui::hex(ui::TEXT), "evoviz"); x += ui::textSize(ui::F.h2, "evoviz").x + ui::px(20); }
    // pestañas: la actual va en el color del acento y subrayada
    struct Nav { View v; const char* label; const char* tip; bool adv; };
    static const Nav navs[] = {{View::Story, "Explicar", "La historia de la tesis en cinco preguntas, con los robots", false}, {View::Graphs, "Gráficos", "Los gráficos esenciales para entender la tesis", false}, {View::Table, "Biblioteca", "Todos los resultados: camino, caso, fase y robot", false},
        {View::Cell, "Estudio", "Un experimento por dentro: robots, resultado, aprendizaje, operadores y red", false}, {View::Viewer, "Visor", "Cualquier corrida en detalle: sensores, motores, disparos y diagnóstico", false},
        {View::Home, "Catálogo", "Campañas de los clusters", true}, {View::Study, "Campaña", "Resultados de una campaña del catálogo", true}, {View::Status, "Estado", "Qué corre en cada cluster", true}, {View::Settings, "Máquinas", "Conexión con los clusters", true}};
    float need = 0; for (auto& n : navs) if (!n.adv || a.advanced) need += ui::textSize(ui::F.h3, n.label).x + ui::px(28); const float right = a.advanced ? ui::px(240) : ui::px(100); ImFont* f = x + need > L.ww - right ? ui::F.smallM : ui::F.h3;
    for (auto& n : navs) {
        if (n.adv && !a.advanced) continue;
        const std::string txt = n.label; const ImVec2 ts = ui::textSize(f, txt); const float w = ts.x + ui::px(f == ui::F.h3 ? 26 : 18);
        ImGui::SetCursorScreenPos(ImVec2(x, 0)); ImGui::InvisibleButton(n.label, ImVec2(w, h)); const bool hov = ImGui::IsItemHovered(), sel = a.view == n.v; if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand); if (ImGui::IsItemClicked()) goTab(a, n.v); ui::tooltip(n.tip);
        ui::drawText(dl, f, ImVec2(x + (w - ts.x) * 0.5f, cy - ts.y * 0.5f), ui::hex(sel || hov ? ui::ACCENT_HI : ui::TEXT), txt); if (sel) dl->AddRectFilled(ImVec2(x + (w - ts.x) * 0.5f, h - ui::px(3)), ImVec2(x + (w + ts.x) * 0.5f, h), ui::hex(ui::ACCENT_HI), ui::px(2));
        x += w + ui::px(2);
    }
    // a la derecha: pantalla completa y ajustes
    float rx = L.ww - ui::px(50); ImGui::SetCursorScreenPos(ImVec2(rx, cy - ui::px(18))); if (ui::iconButton("full", a.fullscreen ? ICON_FA_COMPRESS : ICON_FA_EXPAND, a.fullscreen ? "Salir de pantalla completa (F11 o Esc)" : "Pantalla completa (F11)", false, ui::px(36))) a.toggle_full = true;
    rx -= ui::px(42); ImGui::SetCursorScreenPos(ImVec2(rx, cy - ui::px(18))); if (ui::iconButton("prefs", ICON_FA_SLIDERS, "Ajustes", false, ui::px(36))) ImGui::OpenPopup("##prefs");
    ImGui::SetNextWindowPos(ImVec2(L.ww - ui::px(12), h + ui::px(6)), ImGuiCond_Always, ImVec2(1, 0)); ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(ui::px(18), ui::px(14)));
    if (ImGui::BeginPopup("##prefs")) {
        ui::caption("Tamaño de la letra"); static const char* sz[] = {"Chico", "Normal", "Grande", "Muy grande"}; static const float sv[] = {0.88f, 1.f, 1.15f, 1.3f}; int c = 1; for (int i = 0; i < 4; i++) if (std::fabs(a.lib.ui_scale - sv[i]) < std::fabs(a.lib.ui_scale - sv[c])) c = i;
        if (ui::segmented("size", sz, 4, &c)) { a.lib.ui_scale = sv[c]; rebuild_fonts = true; a.lib.saveSettings(); }
        ui::vspace(4); ui::caption("Imagen de los robots"); static const char* ql[] = {"Rápida", "Media", "Mejor"}; if (ui::segmented("quality", ql, 3, &a.quality)) a.lib.saveSettings(); ui::text(ui::F.tiny, ui::TEXT3, "Si los robots se ven a saltos, elige «Rápida».");
        ui::vspace(4); ui::caption("Datos"); ui::text(ui::F.small, ui::TEXT2, datosDir()); if (a.tb.ok) ui::text(ui::F.tiny, ui::TEXT3, "Números del " + a.tb.T.date + "  ·  evoviz " + EVOVIZ_VERSION); ui::text(ui::F.tiny, ui::TEXT3, "Para traer corridas nuevas: python3 evoviz/tools/evoviz_datos.py");
        ImGui::EndPopup();
    }
    ImGui::PopStyleVar();
    if (a.advanced) {
        const bool busy = a.lib.busy(); const float bw = ui::px(128); rx -= bw + ui::px(8); ImGui::SetCursorScreenPos(ImVec2(rx, cy - ui::px(16)));
        if (ui::button("refresh", busy ? "Trabajando" : "Actualizar", busy ? ui::BtnSecondary : ui::BtnPrimary, busy ? nullptr : ICON_FA_ARROWS_ROTATE, bw, !busy, ui::px(32))) a.lib.refreshAll(); if (busy) ui::drawSpinner(dl, ImVec2(rx + ui::px(16), cy), ui::px(6)); ui::tooltip("Lee de nuevo las campañas de todas las máquinas (F5)");
    }
    ImGui::End(); ImGui::PopStyleVar();
}

static void statusBar(App& a, const Layout& L) {
    ImGui::SetNextWindowPos(ImVec2(0, L.wh - L.status)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(L.ww), L.status));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##statusbar", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float y0 = L.wh - L.status, cy = y0 + L.status * 0.5f;
    dl->AddLine(ImVec2(0, y0), ImVec2(static_cast<float>(L.ww), y0), ui::hex(ui::LINE));
    float x = ui::px(14);
    if (auto job = a.lib.activeJob()) {
        ui::drawSpinner(dl, ImVec2(x + ui::px(6), cy), ui::px(5.5f), ui::ACCENT_HI, 1.6f); x += ui::px(20);
        const std::string t = job->title + "  ·  " + job->step(); ui::drawText(dl, ui::F.small, ImVec2(x, cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT), ui::ellipsize(ui::F.small, t, L.ww * 0.5f));
        x += std::min(ui::textSize(ui::F.small, t).x, L.ww * 0.5f) + ui::px(14);
        const float pr = job->progress.load(); if (pr >= 0) { ui::drawProgress(dl, ImVec2(x, cy - ui::px(2.5f)), pr, ui::px(150), ui::px(5)); x += ui::px(160); }
        ImGui::SetCursorScreenPos(ImVec2(x, y0 + ui::px(2))); if (ui::iconButton("canceljob", ICON_FA_XMARK, "Cancelar", false, ui::px(24))) job->cancel = true;
    } else {
        std::shared_ptr<Job> last; for (auto& j : a.lib.jobs) if (j->finished()) last = j;
        std::string t = "Listo";
        if (last) t = last->state.load() == Job::Ok ? last->title + ": " + last->step() : last->state.load() == Job::Cancelled ? last->title + ": cancelado" : last->title + ": " + friendlyError(last->error());
        ui::drawText(dl, ui::F.small, ImVec2(x, cy - ui::F.small->FontSize * 0.5f), ui::hex(last && last->state.load() == Job::Failed ? ui::WARN : ui::TEXT3), ui::ellipsize(ui::F.small, t, L.ww * 0.7f));
    }
    ui::drawTextRight(dl, ui::F.small, ImVec2(L.ww - ui::px(14), cy - ui::F.small->FontSize * 0.5f), ui::hex(ui::TEXT3), std::string("evoviz ") + EVOVIZ_VERSION + "  ·  descargas " + humanBytes(a.lib.localBytes()));
    ImGui::End(); ImGui::PopStyleVar();
}

static void drawToasts(App& a, const Layout& L) {
    ImDrawList* dl = ImGui::GetForegroundDrawList(); float y = L.wh - L.status - ui::px(14);
    for (auto it = a.toasts.rbegin(); it != a.toasts.rend(); ++it) {
        const float w = ui::px(400), pad = ui::px(12); ImFont* f = ui::F.small;
        const ImVec2 ts = f->CalcTextSizeA(f->FontSize, FLT_MAX, w - 2 * pad - ui::px(24), it->msg.c_str());
        const float h = ts.y + 2 * pad; const ImVec2 p(L.ww - w - ui::px(16), y - h);
        const unsigned ic = it->level == 2 ? ui::CRIT : it->level == 1 ? ui::WARN : it->level == 3 ? ui::GOOD : ui::ACCENT_HI;
        const float age = static_cast<float>(a.now - it->t0), life = it->level == 2 ? 10.f : 5.f, al = std::min(1.f, std::min(age / 0.15f, (life - age) / 0.4f));
        dl->AddRectFilled(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::BG3, al), ui::px(9)); dl->AddRect(p, ImVec2(p.x + w, p.y + h), ui::hex(ui::LINE2, al), ui::px(9));
        dl->AddRectFilled(p, ImVec2(p.x + ui::px(4), p.y + h), ui::hex(ic, al), ui::px(9), ImDrawFlags_RoundCornersLeft);
        dl->AddText(f, f->FontSize, ImVec2(p.x + pad + ui::px(6), p.y + pad), ui::hex(ui::TEXT, al), it->msg.c_str(), nullptr, w - 2 * pad - ui::px(24));
        y -= h + ui::px(8);
    }
}

// Todo ImGui (entre NewFrame y Render). `rebuild_fonts` queda en true si el usuario cambió el tamaño de la interfaz.
static void drawUI(App& a, const Layout& L, bool scene_drawn, bool& rebuild_fonts) {
    const View v = a.view; const ImVec2 pos(0, L.top), size(static_cast<float>(L.ww), L.wh - L.top - L.status);       // v: la pestaña con la que se calculó L (un clic puede cambiarla a mitad del cuadro)
    switch (v) {
        case View::Story: viewStory(a, L, scene_drawn); break;
        case View::Graphs: viewGraphs(a, pos, size); break;
        case View::Table: viewTable(a, pos, size); break;
        case View::Cell: viewCell(a, L, scene_drawn); break;
        case View::Viewer: viewViewer(a, L, scene_drawn); break;
        case View::Home: viewHome(a, pos, size); break;
        case View::Study: viewStudy(a, pos, size); break;
        case View::Status: viewStatus(a, pos, size); break;
        case View::Settings: viewSettings(a, pos, size, rebuild_fonts); break;
    }
    topBar(a, L, rebuild_fonts);
    if (L.status > 0) statusBar(a, L);
    drawToasts(a, L);
}

// Teclado y ratón
static void handleInput(App& a, const Layout& L) {
    ImGuiIO& io = ImGui::GetIO();
    if (ImGui::IsKeyPressed(ImGuiKey_F11, false) || (a.fullscreen && ImGui::IsKeyPressed(ImGuiKey_Escape, false))) a.toggle_full = true;
    if (a.view == View::Story) { storyKeys(a, L); return; }
    if (a.view == View::Cell) { tablaKeys(a, L); return; }
    if (a.view == View::Graphs) { graphKeys(a); return; }
    if (a.advanced && !io.WantTextInput && ImGui::IsKeyPressed(ImGuiKey_F5)) a.lib.refreshAll();
    if (a.view != View::Viewer || !a.hasCamps()) return;
    if (!io.WantTextInput) {
        if (ImGui::IsKeyPressed(ImGuiKey_Space)) a.playing = !a.playing;
        if (ImGui::IsKeyPressed(ImGuiKey_R)) a.t = 0;
        if (ImGui::IsKeyPressed(ImGuiKey_RightArrow)) a.stepGen(+1);
        if (ImGui::IsKeyPressed(ImGuiKey_LeftArrow)) a.stepGen(-1);
        if (ImGui::IsKeyPressed(ImGuiKey_Equal) || ImGui::IsKeyPressed(ImGuiKey_KeypadAdd)) a.speed = std::min(4.f, a.speed * 2.f);
        if (ImGui::IsKeyPressed(ImGuiKey_Minus) || ImGui::IsKeyPressed(ImGuiKey_KeypadSubtract)) a.speed = std::max(0.25f, a.speed / 2.f);
        if (ImGui::IsKeyPressed(ImGuiKey_C)) a.carousel = !a.carousel;
        if (ImGui::IsKeyPressed(ImGuiKey_T)) a.top_view = !a.top_view;
        if (ImGui::IsKeyPressed(ImGuiKey_F)) a.follow = !a.follow;
        if (!a.order.empty() && ImGui::IsKeyPressed(ImGuiKey_RightBracket)) a.robot = (a.robot + 1) % static_cast<int>(a.order.size());
        if (!a.order.empty() && ImGui::IsKeyPressed(ImGuiKey_LeftBracket)) a.robot = (a.robot + static_cast<int>(a.order.size()) - 1) % static_cast<int>(a.order.size());
    }
    const bool in_scene = io.MousePos.x >= L.smin.x && io.MousePos.x < L.smax.x && io.MousePos.y >= L.smin.y && io.MousePos.y < L.smax.y;
    if (!io.WantCaptureMouse && in_scene) {
        if (ImGui::IsMouseDragging(ImGuiMouseButton_Left, 3.f)) { ImVec2 d = io.MouseDelta; a.scene.user_azim += d.x * 0.3; a.scene.user_elev = std::max(-85.0, std::min(85.0, a.scene.user_elev - d.y * 0.3)); }
        if (io.MouseWheel != 0) a.scene.user_zoom = std::max(0.2, std::min(5.0, a.scene.user_zoom * std::pow(0.9, io.MouseWheel)));
        if (ImGui::IsMouseDoubleClicked(ImGuiMouseButton_Left)) { a.scene.user_azim = a.scene.user_elev = 0; a.scene.user_zoom = 1; }
        else if (ImGui::IsMouseReleased(ImGuiMouseButton_Left) && ImGui::GetMouseDragDelta(ImGuiMouseButton_Left, 0.f).x == 0 && ImGui::GetMouseDragDelta(ImGuiMouseButton_Left, 0.f).y == 0 && a.scene.hasContext()) {
            // clic sobre un robot: elegirlo
            float best = ui::px(60); int pick = -1;
            for (size_t i = 0; i < a.order.size(); i++) { double p[3]; a.scene.robotMiddle(i, p); float sx, sy; if (!a.scene.project(p, L.vw, L.vh, sx, sy)) continue;
                const float dx = L.smin.x + sx / L.fsx - io.MousePos.x, dy = L.smin.y + sy / L.fsy - io.MousePos.y, d = std::sqrt(dx * dx + dy * dy); if (d < best) { best = d; pick = static_cast<int>(i); } }
            if (pick >= 0) a.robot = pick;
        }
    }
}

// Después de dibujar la UI: cuadro del video o captura de la escena (con sus rótulos)
static void captureScene(App& a, const Layout& L, bool scene_drawn) {
    if (!scene_drawn) { a.want_png = false; return; }
    if (a.recording && a.view != a.rec_view) return;         // recién se cambió de pestaña: tick() la detiene en el cuadro que viene
    if (a.view == View::Story) {
        if (!a.recording || !a.vw.isOpen()) return;
        if (a.rec_new) { a.rec_new = false; return; }        // este cuadro se dibujó antes de apretar el botón
        if (L.vw != a.rec_w || L.vh != a.rec_h) { storyStop(a, "Cambió el tamaño de la ventana y el video quedó cortado ahí", 1); return; }
        a.story.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); if (!a.vw.write(a.pixels)) storyStop(a, "Video cortado", 1);
        return;
    }
    if (a.recording && a.vw.isOpen()) {
        if (a.rec_new) a.rec_new = false;                    // este cuadro se dibujó antes de apretar el botón
        else if (L.vw != a.rec_w || L.vh != a.rec_h) storyStop(a, "Cambió el tamaño de la ventana y el video quedó cortado ahí", 1);
        else { a.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); if (!a.vw.write(a.pixels)) storyStop(a, "Video cortado", 1); }
    }
    if (a.want_png) {
        a.want_png = false;
        const std::string png = freePath(std::filesystem::path(a.viewer_path).replace_extension(".png").string());
        a.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); std::string err;
        if (writePng(png, a.pixels, L.vw, L.vh, err)) a.toast("Captura guardada: " + png, 3); else a.toast(err, 2);
    }
}

// Argumentos: carpetas de campaña para abrir directo en el visor
static bool parseArgs(App& a, int argc, char** argv, std::vector<std::string>& dirs, std::string& want_env, bool& advanced, bool& probe) {
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        if (s == "--root" && i + 1 < argc) a.root = argv[++i];
        else if (s == "--env" && i + 1 < argc) want_env = argv[++i];
        else if (s == "--race") a.race = true;
        else if (s == "--top") a.top_view = true;
        else if (s == "--avanzado") advanced = true;
        else if (s == "--probar") probe = true;
        else if (s == "-h" || s == "--help") { std::fprintf(stderr, "uso: evoviz [carpeta de campaña...] [--probar] [--avanzado] [--env <env>] [--root <neat-snn>] [--race] [--top]\n     sin carpetas abre «Explicar»; con --avanzado agrega el catálogo de los clusters\n"); return false; }
        else dirs.push_back(s);
    }
    return true;
}

// ---------------------------------------------------------------- main

#ifndef EVOVIZ_NO_MAIN
int main(int argc, char** argv) {
    std::signal(SIGPIPE, SIG_IGN);       // si ffmpeg muere a mitad de un video se avisa; sin esto se cerraría la app entera
    App a; std::vector<std::string> dirs; std::string want_env; bool advanced = false, probe = false;
    if (!parseArgs(a, argc, argv, dirs, want_env, advanced, probe)) return 1;
    a.lib.init(a.root);
    storyInit(a); tablaInit(a); corridasInit(a); graphsInit(a); a.advanced = advanced; if (advanced) a.view = View::Home; else if (a.story.ok && dirs.empty()) a.view = View::Story;
    if (!a.story.ok) { a.now = nowUnix(); a.toast("«Explicar» no se pudo abrir: " + a.story.err, 2); }

    if (!glfwInit()) { std::fprintf(stderr, "glfwInit falló\n"); return 1; }
    glfwWindowHint(GLFW_SAMPLES, 4);     // suavizado de bordes
    glfwWindowHint(GLFW_AUTO_ICONIFY, GLFW_FALSE);     // a pantalla completa en el proyector: que no se minimice al hacer clic en otra ventana
#ifdef GLFW_X11_CLASS_NAME
    // nombre de la aplicación para el escritorio: con él Ubuntu asocia la ventana a evoviz.desktop y muestra su icono en el dock
    glfwWindowHintString(GLFW_X11_CLASS_NAME, "evoviz"); glfwWindowHintString(GLFW_X11_INSTANCE_NAME, "evoviz");
#endif
#ifdef GLFW_WAYLAND_APP_ID
    glfwWindowHintString(GLFW_WAYLAND_APP_ID, "evoviz");
#endif
    int win_w = 1680, win_h = 980;
    if (GLFWmonitor* mon = glfwGetPrimaryMonitor()) {     // ventana a la medida de la pantalla
        int mx, my, mw = 0, mh = 0; float sx = 1.f, sy = 1.f; glfwGetMonitorWorkarea(mon, &mx, &my, &mw, &mh); glfwGetMonitorContentScale(mon, &sx, &sy);
        if (mw > 0 && mh > 0) { win_w = std::min(static_cast<int>(mw * 0.96), static_cast<int>(1680 * std::max(1.f, sx))); win_h = std::min(static_cast<int>(mh * 0.94), static_cast<int>(980 * std::max(1.f, sx))); }
    }
    GLFWwindow* win = glfwCreateWindow(win_w, win_h, "evoviz", nullptr, nullptr);
    if (!win) { std::fprintf(stderr, "no se pudo crear la ventana\n"); return 1; }
    {   // icono de la ventana (barra de título y cambio de ventanas en X11)
        std::vector<unsigned char> master;
        if (ui::loadRgba256(std::string(EVOVIZ_DIR) + "/assets/icon/icon_256.rgba", master)) {
            std::vector<unsigned char> i128 = ui::resizeRgba(master, 256, 128), i48 = ui::resizeRgba(master, 256, 48);
            GLFWimage imgs[3] = {{256, 256, master.data()}, {128, 128, i128.data()}, {48, 48, i48.data()}};
            glfwSetWindowIcon(win, 3, imgs);
        }
    }
    glfwMakeContextCurrent(win); glfwSwapInterval(1);
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    float xs = 1.f, ys = 1.f; glfwGetWindowContentScale(win, &xs, &ys);
    int W, H, ww, wh; glfwGetFramebufferSize(win, &W, &H); glfwGetWindowSize(win, &ww, &wh);
    // En pantallas donde el framebuffer ya viene escalado (macOS, Wayland) ImGui escala solo; donde no (X11), se agrandan las fuentes
    float display_scale = (ww > 0 && W > ww) ? 1.f : std::max(1.f, xs);
    float fit = fitScale(ww / display_scale, wh / display_scale), fit_next = fit; double fit_t = 0;
    setupUI(a, display_scale * fit);
    ImGui_ImplGlfw_InitForOpenGL(win, true); ImGui_ImplOpenGL3_Init("#version 130");

    if (!dirs.empty()) { a.openDirs(dirs, dirs.size() == 1 ? std::filesystem::path(dirs[0]).filename().string() : std::to_string(dirs.size()) + " campañas"); if (a.camp_load) a.camp_load->want_env = want_env; }

    auto last = std::chrono::steady_clock::now();
    Layout L; bool rebuild = false; int wx = 0, wy = 0, pw = win_w, ph = win_h; double slow = 0; int nslow = 0;
    while (!glfwWindowShouldClose(win)) {
        glfwPollEvents();
        if (a.toggle_full) {       // pantalla completa en el monitor donde está la ventana (sirve con proyector) y vuelta
            a.toggle_full = false;
            if (!a.fullscreen) {
                glfwGetWindowPos(win, &wx, &wy); glfwGetWindowSize(win, &pw, &ph);
                int nm = 0; GLFWmonitor** ms = glfwGetMonitors(&nm); GLFWmonitor* mon = glfwGetPrimaryMonitor(); const int mxc = wx + pw / 2, myc = wy + ph / 2;
                for (int i = 0; i < nm; i++) { int x, y; glfwGetMonitorPos(ms[i], &x, &y); const GLFWvidmode* v = glfwGetVideoMode(ms[i]); if (v && mxc >= x && mxc < x + v->width && myc >= y && myc < y + v->height) mon = ms[i]; }
                if (const GLFWvidmode* v = mon ? glfwGetVideoMode(mon) : nullptr) { glfwSetWindowMonitor(win, mon, 0, 0, v->width, v->height, v->refreshRate); a.fullscreen = true; }
            } else { glfwSetWindowMonitor(win, nullptr, wx, wy, pw, ph, 0); a.fullscreen = false; }
            glfwSwapInterval(1);
        }
        glfwGetFramebufferSize(win, &W, &H); glfwGetWindowSize(win, &ww, &wh);
        const float f = ww > 0 && wh > 0 ? fitScale(ww / display_scale, wh / display_scale) : fit;      // al soltar el borde de la ventana, no en cada paso del arrastre
        if (f != fit_next) { fit_next = f; fit_t = glfwGetTime(); } else if (f != fit && glfwGetTime() - fit_t > 0.15) { fit = f; rebuild = true; }
        if (rebuild) { setupUI(a, display_scale * fit); ImGui_ImplOpenGL3_DestroyFontsTexture(); ImGui_ImplOpenGL3_CreateFontsTexture(); rebuild = false; }
        L.set(W, H, ww, wh, a);
        auto now = std::chrono::steady_clock::now(); double dt = std::chrono::duration<double>(now - last).count(); last = now;
        const View before = a.view; tick(a, dt); if (a.view != before) L.set(W, H, ww, wh, a);
        const bool scene_drawn = a.view == View::Story ? drawStory(a, L) : a.view == View::Cell ? drawTabla(a, L) : a.view == View::Viewer && drawScene(a, L);
        // calidad automática: si el equipo no llega a unos 30 cuadros por segundo de forma sostenida, primero se van los reflejos y después las sombras
        if (scene_drawn && !a.recording && dt < 0.25) { slow += dt; if (++nslow == 90) { if (slow / nslow > 0.036 && a.quality > 0) a.quality--; slow = 0; nslow = 0; } }
        ImGui_ImplOpenGL3_NewFrame(); ImGui_ImplGlfw_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, scene_drawn, rebuild);
        handleInput(a, L);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        captureScene(a, L, scene_drawn);
        glfwSwapBuffers(win);
        if (probe) { if (storyProbe(a, L, dt)) glfwSetWindowShouldClose(win, 1); }
    }
    if (a.job) a.job->cancel = true;
    for (auto& j : a.lib.jobs) j->cancel = true;
    a.vw.close(); a.lib.saveSettings();
    ImGui_ImplOpenGL3_Shutdown(); ImGui_ImplGlfw_Shutdown(); ImPlot::DestroyContext(); ImGui::DestroyContext();
    glfwDestroyWindow(win); glfwTerminate();
    std::fflush(nullptr); std::_Exit(0);          // sin destructores globales: puede quedar un episodio simulándose en otro hilo
}
#endif
