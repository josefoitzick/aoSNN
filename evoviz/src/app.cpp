// evoviz: la tesis entera en una app. Todo está en este equipo: no se conecta a los clusters.
//   evoviz                          abre «Tesis»: las figuras, las tablas y los textos del informe, por capítulo
//   evoviz <carpeta de campaña>...  abre esas carpetas directamente en el Visor   [--env E] [--root <neat-snn>] [--race] [--top]
//   evoviz --probar                 recorre todas las pantallas, pantalla completa y un video, dice si algo falla y se cierra (un minuto)
//   evoviz --avanzado               agrega el catálogo de campañas de los clusters (se conecta por ssh; ya no hace falta para mirar los resultados)
// Tres pestañas: Tesis (lo que arma evoviz/tools/tesis, más el avance y las notas del autor), Explicar (escenas preparadas con los robots) y Corridas:
// la Tabla (camino × caso × fase × robot), las Campañas, el Estudio (una casilla por dentro) y el Visor (cualquier corrida: sensores, motores,
// disparos y diagnóstico). Se vuelve siempre igual: con Esc o con las migas de pan.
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
#include "view_buscar.hpp"
#include "probar.hpp"
#include <csignal>

static const char* EVOVIZ_VERSION = "5.0";

// La letra crece con la ventana (13 pulgadas en Full HD, proyector en pantalla completa); «Tamaño de la letra» en Ajustes la multiplica
static float fitScale(float w, float h) { return std::max(1.f, std::min(2.f, std::round(std::min(w / 1480.f, h / 830.f) * 20.f) / 20.f)); }

// Fuentes, estilo y mapas de color; `display_scale` = escala de la pantalla × tamaño de la ventana
static void setupUI(App& a, float display_scale) {
    ui::loadFonts(std::string(EVOVIZ_DIR) + "/assets/fonts", std::max(0.6f, a.lib.ui_scale * display_scale)); a.refont = false;
    ui::setTheme(a.light()); ui::applyStyle(); ensureColormaps();
    ImGui::GetIO().IniFilename = nullptr;
}

// ---------------------------------------------------------------- lógica de cada cuadro

static std::set<int> g_quiet_jobs;      // trabajos automáticos: si fallan no interrumpen con un aviso

static void tick(App& a, double dt) {
    a.now = nowUnix(); tesisTick(a);
    if (ui::LIGHT != a.light()) { ui::setTheme(a.light()); ui::applyStyle(); ensureColormaps(); }      // claro u oscuro: aquí, fuera del cuadro de ImGui
    if (a.ts.present && a.view != View::Tesis) presentStop(a);
    if (isRuns(a.view)) a.runs_view = a.view;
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
    for (size_t i = 0; i < a.toasts.size();) { if (a.now - a.toasts[i].t0 > a.toasts[i].life()) a.toasts.erase(a.toasts.begin() + i); else i++; }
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
        const float age = static_cast<float>(a.now - it->t0), life = static_cast<float>(it->life()), al = std::min(1.f, std::min(age / 0.15f, (life - age) / 0.4f));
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
        case View::Tesis: viewTesis(a, pos, size); break;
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
    topBar(a, L, rebuild_fonts, EVOVIZ_VERSION); backStrip(a, L);
    if (L.status > 0) statusBar(a, L);
    if (a.ts.present && a.view == View::Tesis) viewPresent(a, L);
    else drawToasts(a, L);                               // al presentar no sale ningún aviso: lo proyectado queda limpio
    if (a.ts.find) viewFind(a, L);
}

// Esc retrocede siempre de a un paso, y primero cierra lo que esté encima
static void escape(App& a) {
    TesisState& s = a.ts;
    if (s.find) findClose(a);
    else if (ImGui::IsPopupOpen("", ImGuiPopupFlags_AnyPopupId | ImGuiPopupFlags_AnyPopupLevel)) ImGui::ClosePopupToLevel(0, true);
    else if (s.editor.active) { s.editor.active = false; notesFlush(a, true); }
    else if (ImGui::GetIO().WantTextInput) {}                    // un cuadro de texto lo usa para dejar de escribir
    else if (s.present) presentStop(a);
    else if (!stepBack(a) && a.fullscreen) a.toggle_full = true;
}

// ¿Se pidió buscar? Con Ctrl+K en cualquier parte, o con «/» si no se está escribiendo. Se mira el signo y no la tecla: en el teclado en español es Mayús+7
static bool wantsFind(const App& a) {
    const ImGuiIO& io = ImGui::GetIO(); if (a.ts.find) return false;
    if (io.KeyCtrl && ImGui::IsKeyPressed(ImGuiKey_K, false)) return true;
    if (io.WantTextInput || a.ts.editor.active) return false;
    for (ImWchar c : io.InputQueueCharacters) if (c == '/') return true;
    return false;
}

static void tesisKeys(App& a) {
    TesisState& s = a.ts; const ImGuiIO& io = ImGui::GetIO(); if (io.WantTextInput || io.KeyCtrl || io.KeyAlt || !s.ok) return;
    const float line = ui::px(60), page = io.DisplaySize.y * 0.8f; auto hit = [](ImGuiKey k, bool repeat = true) { return ImGui::IsKeyPressed(k, repeat); };
    if (hit(ImGuiKey_DownArrow)) s.nudge = line; if (hit(ImGuiKey_UpArrow)) s.nudge = -line;
    if (hit(ImGuiKey_PageDown) || hit(ImGuiKey_Space)) s.nudge = page; if (hit(ImGuiKey_PageUp)) s.nudge = -page;
    if (hit(ImGuiKey_Home)) s.nudge = -1e6f; if (hit(ImGuiKey_End)) s.nudge = 1e6f;
    if (s.at.page != TsPlace::Item) return;
    const TsItem* go = hit(ImGuiKey_RightArrow, false) ? tesisNext(s.T, s.at.id, 1) : hit(ImGuiKey_LeftArrow, false) ? tesisNext(s.T, s.at.id, -1) : nullptr;
    if (go) { tesisGo(a, TsPlace::Item, go->id, Go::Side); return; }
    const TsItem* it = s.T.find(s.at.id); if (it && hit(ImGuiKey_P, false) && presentable(*it)) presentStart(a);
}

// Teclado y ratón
static void handleInput(App& a, const Layout& L) {
    ImGuiIO& io = ImGui::GetIO(); const bool covered = a.ts.find || a.ts.present || a.ts.editor.active;      // con algo encima, las teclas de la pantalla de abajo no actúan
    if (ImGui::IsKeyPressed(ImGuiKey_F11, false)) { a.toggle_full = true; a.ts.present_full = false; }
    if (wantsFind(a)) { a.ts.find = a.ts.find_new = true; return; }
    if (ImGui::IsKeyPressed(ImGuiKey_Escape, false)) { escape(a); return; }
    if (ImGui::IsMouseClicked(3) && !covered) { stepBack(a); return; }                                       // el botón «atrás» del ratón
    if (a.ts.present && !a.ts.find) { presentKeys(a); return; }
    if (covered) return;
    if (a.view == View::Tesis) { tesisKeys(a); return; }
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
        else if (s == "-h" || s == "--help") { std::fprintf(stderr, "uso: evoviz [carpeta de campaña...] [--probar] [--avanzado] [--env <env>] [--root <neat-snn>] [--race] [--top]\n     sin carpetas abre «Tesis»; con carpetas, el Visor; con --avanzado agrega el catálogo de los clusters\n"); return false; }
        else dirs.push_back(s);
    }
    return true;
}

// ---------------------------------------------------------------- main

#ifndef EVOVIZ_NO_MAIN
// ¿Hay algo moviéndose en la pantalla, o por llegar a ella? Si no, la página está quieta
static bool lively(const App& a, bool scene_drawn) {
    return scene_drawn || a.recording || a.job || a.camp_load || !a.toasts.empty() || a.lib.busy() || building(a) || Textures::get().busy() || ImGui::IsAnyMouseDown();
}

int main(int argc, char** argv) {
    std::signal(SIGPIPE, SIG_IGN);       // si ffmpeg muere a mitad de un video se avisa; sin esto se cerraría la app entera
    App a; std::vector<std::string> dirs; std::string want_env; bool advanced = false, probe = false;
    if (!parseArgs(a, argc, argv, dirs, want_env, advanced, probe)) return 1;
    a.lib.init(a.root);
    storyInit(a); tablaInit(a); corridasInit(a); graphsInit(a); tesisInit(a); a.advanced = advanced; a.view = advanced ? View::Home : View::Tesis;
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
    Probe autotest; Layout L; bool rebuild = false; int wx = 0, wy = 0, pw = win_w, ph = win_h; double slow = 0; int nslow = 0;
    const double REST = 0.25; double awake = glfwGetTime() + 3; bool scene_before = false;
    while (!glfwWindowShouldClose(win)) {
        // Con la página quieta se dibuja 4 veces por segundo y no 60: la app puede quedar abierta todo el día al lado del procesador de texto
        // sin calentar el equipo. El ratón, el teclado o un cambio de la ventana la despiertan en el acto
        if (probe || glfwGetTime() < awake || lively(a, scene_before)) glfwPollEvents();
        else { const double t0 = glfwGetTime(); glfwWaitEventsTimeout(REST); if (glfwGetTime() - t0 < 0.9 * REST) awake = glfwGetTime() + 1.5; }
        if (ImGui::GetCurrentContext()->InputEventsQueue.Size > 0) awake = glfwGetTime() + 1.5;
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
        if (rebuild || a.refont) { setupUI(a, display_scale * fit); ImGui_ImplOpenGL3_DestroyFontsTexture(); ImGui_ImplOpenGL3_CreateFontsTexture(); rebuild = false; }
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
        captureScene(a, L, scene_drawn); scene_before = scene_drawn;
        glfwSwapBuffers(win);
        if (probe && autotest.step(a, L, dt)) glfwSetWindowShouldClose(win, 1);
    }
    if (a.job) a.job->cancel = true;
    for (auto& j : a.lib.jobs) j->cancel = true;
    tesisClose(a);
    a.vw.close(); a.lib.saveSettings();
    ImGui_ImplOpenGL3_Shutdown(); ImGui_ImplGlfw_Shutdown(); ImPlot::DestroyContext(); ImGui::DestroyContext();
    glfwDestroyWindow(win); glfwTerminate();
    std::fflush(nullptr); std::_Exit(0);          // sin destructores globales: puede quedar un episodio simulándose en otro hilo
}
#endif
