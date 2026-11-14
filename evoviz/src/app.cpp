// evoviz: centro de mando de las campañas NEAT-SNN sobre robots MuJoCo.
//   evoviz                          abre la Biblioteca (catálogo de todas las máquinas; descarga y abre campañas con un clic)
//   evoviz <carpeta de campaña>...  abre esas carpetas directamente en el Visor   [--env E] [--root <neat-snn>] [--race] [--top]
// Pantallas: Biblioteca, Estudio (resultados), Visor (robots simulados con su red real), Estado (máquinas) y Máquinas (conexión).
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
#include "view_viewer.hpp"

static const char* EVOVIZ_VERSION = "2.1";

// Fuentes, estilo y mapas de color; `scale` = ajuste del usuario × escala de la pantalla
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
    if (a.last_auto == 0) { a.last_auto = a.now; a.noteChanges(); }
    if (a.autoRefresh() && a.now - a.last_auto > 600.0 && !a.lib.busy()) {       // cada 10 min, en silencio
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
            if (a.recording) { a.vw.close(); a.recording = false; a.toast("Video guardado: " + std::string(a.out_path) + " (" + std::to_string(a.vw.frames) + " cuadros)", 3); a.t = 0; }
            else if (a.carousel && !a.job && !a.race) a.stepGen(+1);
            else a.t = 0;
        }
        const int n = robotsInSelection(a);
        if (a.dirty && a.auto_load && !a.job && !a.camp_load && n > 0 && n <= 48 && !ImGui::GetIO().MouseDown[0]) a.requestLoad();
    }
    for (size_t i = 0; i < a.toasts.size();) { if (a.now - a.toasts[i].t0 > (a.toasts[i].level == 2 ? 10.0 : 5.0)) a.toasts.erase(a.toasts.begin() + i); else i++; }
}

static void topBar(App& a, const Layout& L) {
    ImGui::SetNextWindowPos(ImVec2(0, 0)); ImGui::SetNextWindowSize(ImVec2(static_cast<float>(L.ww), L.top));
    ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
    ImGui::Begin("##top", nullptr, ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoBringToFrontOnFocus | ImGuiWindowFlags_NoScrollbar);
    ImDrawList* dl = ImGui::GetWindowDrawList(); const float h = L.top, cy = h * 0.5f;
    dl->AddLine(ImVec2(0, h - 1), ImVec2(static_cast<float>(L.ww), h - 1), ui::hex(0x000000, 0.6f));
    // marca: el icono de la app (assets/icon) y el nombre; si falta el archivo, un bloque con degradado
    { const float x = ui::LOGO.ok ? ui::px(6) : ui::px(16), sz = ui::LOGO.ok ? ui::LOGO.size : ui::px(30);
      if (!ui::drawLogo(dl, ImVec2(x, cy - sz * 0.5f))) ui::gradRect(dl, ImVec2(x, cy - sz * 0.5f), ImVec2(x + sz, cy + sz * 0.5f), ui::px(9), ui::ACCENT, ui::MINT, 1.f, true);
      ui::drawText(dl, ui::F.h2, ImVec2(x + (ui::LOGO.ok ? sz * 0.96f : sz + ui::px(10)), cy - ui::F.h2->FontSize * 0.5f - ui::px(1)), ui::hex(ui::TEXT), "evoviz"); }
    // navegación: texto en negrita; la pantalla actual va en el color del acento y subrayada
    struct Nav { View v; const char* label; };
    static const Nav navs[] = {{View::Home, "Biblioteca"}, {View::Study, "Estudio"}, {View::Viewer, "Visor"}, {View::Status, "Estado"}, {View::Settings, "Máquinas"}};
    float x = ui::px(150);
    for (auto& n : navs) {
        const std::string txt = n.label; const ImVec2 ts = ui::textSize(ui::F.h3, txt); const float w = ts.x + ui::px(26);
        ImGui::SetCursorScreenPos(ImVec2(x, 0)); ImGui::InvisibleButton(n.label, ImVec2(w, h));
        const bool hov = ImGui::IsItemHovered(), sel = a.view == n.v;
        if (hov) ImGui::SetMouseCursor(ImGuiMouseCursor_Hand);
        if (ImGui::IsItemClicked()) a.view = n.v;
        ui::drawText(dl, ui::F.h3, ImVec2(x + ui::px(13), cy - ts.y * 0.5f), ui::hex(sel ? ui::ACCENT_HI : hov ? ui::ACCENT_HI : ui::TEXT), txt);
        if (sel) dl->AddRectFilled(ImVec2(x + ui::px(13), h - ui::px(3)), ImVec2(x + w - ui::px(13), h), ui::hex(ui::ACCENT_HI), ui::px(2));
        x += w + ui::px(4);
    }
    // a la derecha: máquinas y actualizar
    float rx = L.ww - ui::px(16);
    const bool busy = a.lib.busy(); const float bw = ui::px(128);
    rx -= bw; ImGui::SetCursorScreenPos(ImVec2(rx, cy - ui::px(16)));
    if (ui::button("refresh", busy ? "Trabajando" : "Actualizar", busy ? ui::BtnSecondary : ui::BtnPrimary, busy ? nullptr : ICON_FA_ARROWS_ROTATE, bw, !busy, ui::px(32))) a.lib.refreshAll();
    if (busy) ui::drawSpinner(dl, ImVec2(rx + ui::px(16), cy), ui::px(6));
    ui::tooltip("Lee de nuevo las campañas de todas las máquinas (F5)");
    for (auto it = a.lib.machines.rbegin(); it != a.lib.machines.rend(); ++it) {
        const Machine& m = *it; if (!m.enabled) continue;
        auto c = a.lib.catalogs.find(m.name); const bool ok = c != a.lib.catalogs.end() && c->second.ok;
        std::shared_ptr<Job> last; for (auto& j : a.lib.jobs) if (j->machine == m.name && j->finished() && j->kind != "remove") last = j;
        const bool failed = last && last->state.load() == Job::Failed; const double age = ok ? nowUnix() - c->second.generated : 1e18;
        const unsigned dot = failed ? ui::CRIT : !ok ? ui::TEXT4 : age < 20 * 60 ? ui::GOOD : ui::WARN;
        const std::string sub = failed ? "sin conexión" : !ok ? "sin leer" : humanAgo(age);
        const ImVec2 t1 = ui::textSize(ui::F.smallM, m.name), t2 = ui::textSize(ui::F.small, sub); const float w = t1.x + t2.x + ui::px(44);
        rx -= w + ui::px(8); const ImVec2 p(rx, cy - ui::px(15));
        ImGui::SetCursorScreenPos(p); ImGui::InvisibleButton(("mc" + m.name).c_str(), ImVec2(w, ui::px(30)));
        const bool hov = ImGui::IsItemHovered(); if (ImGui::IsItemClicked()) a.view = View::Status;
        dl->AddRectFilled(p, ImVec2(p.x + w, p.y + ui::px(30)), ui::hex(hov ? ui::BG4 : ui::BG3), ui::px(15));
        dl->AddCircleFilled(ImVec2(p.x + ui::px(14), cy), ui::px(4), ui::hex(dot));
        ui::drawText(dl, ui::F.smallM, ImVec2(p.x + ui::px(25), cy - t1.y * 0.5f), ui::hex(ui::TEXT), m.name);
        ui::drawText(dl, ui::F.small, ImVec2(p.x + ui::px(31) + t1.x, cy - t2.y * 0.5f), ui::hex(ui::TEXT3), sub);
        ui::tooltip(failed ? m.name + ": " + friendlyError(last->error()) : ok ? m.name + ": catálogo leído " + humanAgo(age) + ". Clic para ver su estado." : m.name + ": todavía no se ha leído.");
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
    topBar(a, L);
    const ImVec2 pos(0, L.top), size(static_cast<float>(L.ww), L.wh - L.top - L.status);
    switch (a.view) {
        case View::Home: viewHome(a, pos, size); break;
        case View::Study: viewStudy(a, pos, size); break;
        case View::Viewer: viewViewer(a, L, scene_drawn); break;
        case View::Status: viewStatus(a, pos, size); break;
        case View::Settings: viewSettings(a, pos, size, rebuild_fonts); break;
    }
    statusBar(a, L);
    drawToasts(a, L);
}

// Teclado y ratón
static void handleInput(App& a, const Layout& L) {
    ImGuiIO& io = ImGui::GetIO();
    if (!io.WantTextInput && ImGui::IsKeyPressed(ImGuiKey_F5)) a.lib.refreshAll();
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
        if (ImGui::IsKeyPressed(ImGuiKey_F)) a.cam_mode = (a.cam_mode + 1) % 3;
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
            for (size_t i = 0; i < a.order.size(); i++) { double p[3]; a.scene.robotAnchor(i, p); p[2] *= 0.6; float sx, sy; if (!a.scene.project(p, L.vw, L.vh, sx, sy)) continue;
                const float dx = L.smin.x + sx / L.fsx - io.MousePos.x, dy = L.smin.y + sy / L.fsy - io.MousePos.y, d = std::sqrt(dx * dx + dy * dy); if (d < best) { best = d; pick = static_cast<int>(i); } }
            if (pick >= 0) a.robot = pick;
        }
    }
}

// Después de dibujar la UI: cuadro del video o captura de la escena (con sus rótulos)
static void captureScene(App& a, const Layout& L, bool scene_drawn) {
    if (!scene_drawn) { a.want_png = false; return; }
    if (a.recording && a.vw.isOpen()) { a.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); a.vw.write(a.pixels); }
    if (a.want_png) {
        a.want_png = false;
        std::string png = std::string(a.out_path); auto k = png.rfind('.'); png = (k == std::string::npos ? png : png.substr(0, k)) + ".png";
        a.scene.readPixels(a.pixels, L.vx, L.vy, L.vw, L.vh); std::string err;
        if (writePng(png, a.pixels, L.vw, L.vh, err)) a.toast("Captura guardada: " + png, 3); else a.toast(err, 2);
    }
}

// Argumentos: carpetas de campaña para abrir directo en el visor
static bool parseArgs(App& a, int argc, char** argv, std::vector<std::string>& dirs, std::string& want_env) {
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        if (s == "--root" && i + 1 < argc) a.root = argv[++i];
        else if (s == "--env" && i + 1 < argc) want_env = argv[++i];
        else if (s == "--race") a.race = true;
        else if (s == "--top") a.top_view = true;
        else if (s == "-h" || s == "--help") { std::fprintf(stderr, "uso: evoviz [carpeta de campaña...] [--env <env>] [--root <neat-snn>] [--race] [--top]\n     sin carpetas abre la Biblioteca\n"); return false; }
        else dirs.push_back(s);
    }
    return true;
}

// ---------------------------------------------------------------- main

#ifndef EVOVIZ_NO_MAIN
int main(int argc, char** argv) {
    App a; std::vector<std::string> dirs; std::string want_env;
    if (!parseArgs(a, argc, argv, dirs, want_env)) return 1;
    a.lib.init(a.root);
    { auto it = a.lib.prefs.find("quality"); if (it != a.lib.prefs.end()) a.quality = std::max(0, std::min(2, std::atoi(it->second.c_str()))); }

    if (!glfwInit()) { std::fprintf(stderr, "glfwInit falló\n"); return 1; }
    glfwWindowHint(GLFW_SAMPLES, a.quality >= 2 ? 4 : a.quality == 1 ? 2 : 0);     // suavizado de bordes según la calidad (se aplica al abrir)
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
    setupUI(a, display_scale);
    ImGui_ImplGlfw_InitForOpenGL(win, true); ImGui_ImplOpenGL3_Init("#version 130");

    if (!dirs.empty()) { a.openDirs(dirs, dirs.size() == 1 ? std::filesystem::path(dirs[0]).filename().string() : std::to_string(dirs.size()) + " campañas"); if (a.camp_load) a.camp_load->want_env = want_env; }
    for (auto& m : a.lib.machines) if (m.enabled) if (auto j = a.lib.refresh(m.name)) g_quiet_jobs.insert(j->id);     // al abrir, leer el estado de las máquinas

    auto last = std::chrono::steady_clock::now();
    Layout L; bool rebuild = false;
    while (!glfwWindowShouldClose(win)) {
        glfwPollEvents();
        glfwGetFramebufferSize(win, &W, &H); glfwGetWindowSize(win, &ww, &wh);
        if (rebuild) { setupUI(a, display_scale); ImGui_ImplOpenGL3_DestroyFontsTexture(); ImGui_ImplOpenGL3_CreateFontsTexture(); rebuild = false; }
        L.set(W, H, ww, wh);
        auto now = std::chrono::steady_clock::now(); double dt = std::chrono::duration<double>(now - last).count(); last = now;
        tick(a, dt);
        const bool scene_drawn = a.view == View::Viewer && drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui_ImplGlfw_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, scene_drawn, rebuild);
        handleInput(a, L);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        captureScene(a, L, scene_drawn);
        glfwSwapBuffers(win);
    }
    if (a.job) a.job->cancel = true;
    for (auto& j : a.lib.jobs) j->cancel = true;
    a.vw.close(); a.lib.saveSettings();
    ImGui_ImplOpenGL3_Shutdown(); ImGui_ImplGlfw_Shutdown(); ImPlot::DestroyContext(); ImGui::DestroyContext();
    glfwDestroyWindow(win); glfwTerminate();
    return 0;
}
#endif
