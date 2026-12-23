// evoviz_shot: capturas de la ventana completa SIN pantalla (servidor): crea un contexto OpenGL con EGL sobre un pbuffer,
// corre la misma lógica de cuadro que la app y guarda una imagen PPM por pantalla pedida.
//   evoviz_shot <salida> --shots story:walker:limitados,story:idp:mala [--frac 0.5]      pantalla «Explicar» (todas: --shots story)
//   evoviz_shot <salida> --shots table,runs,graphs:<id>[:<opción>[:<opción>]]            Biblioteca, todas las corridas y Gráficos (todos: graphs)
//   evoviz_shot <salida> --shots cell:<camino>:<fase>:<caso>:<robot>:<pestaña 0 a 3>[:<mezcla>]     Estudio; en los cuatro primeros, «-» = todos
//   evoviz_shot <salida> --shots viewer:robot [carpetas de campaña...] [--env E] [--seeds 1,2] [--conds a,b] [--robot i] [--race] [--top]
//   evoviz_shot <salida> --avanzado --shots home,study,status,settings [--study máquina/estudio] [--open máquina/carpeta,...] [--phase "Fase 1"] [--refresh]
//               opciones comunes: [--size 1680x980] [--scale 1.0] (como «Tamaño de la letra»: multiplica al automático)   [--mouse x,y] cursor sobre ese punto (para ver el detalle)   [--clic x,y]... clics antes de capturar, en orden
//   evoviz_shot <salida> --mono 2000[:semilla]       prueba de resistencia: clics, teclas, rueda y arrastres al azar; usar HOME y EVOVIZ_HOME de prueba (graba videos y ajustes)
//   evoviz_shot <salida> --shots story --fps 60      además mide cuánto tarda en dibujarse cada cuadro (sin y con reflejos y sombras)
// Los datos salen de la biblioteca de EVOVIZ_HOME (por defecto ~/.local/share/evoviz). No usa GLFW ni cabeceras de GL/EGL.
#define EVOVIZ_NO_MAIN
#include "../src/app.cpp"
#include <dlfcn.h>
#include <fstream>
#include <random>

extern "C" {
typedef void* EGLDisplay; typedef void* EGLConfig; typedef void* EGLSurface; typedef void* EGLContext;
typedef int EGLint; typedef unsigned int EGLBoolean; typedef unsigned int EGLenum;
EGLDisplay eglGetPlatformDisplay(EGLenum platform, void* native_display, const long* attrib_list);
EGLBoolean eglInitialize(EGLDisplay, EGLint*, EGLint*);
EGLBoolean eglBindAPI(EGLenum);
EGLBoolean eglChooseConfig(EGLDisplay, const EGLint*, EGLConfig*, EGLint, EGLint*);
EGLSurface eglCreatePbufferSurface(EGLDisplay, EGLConfig, const EGLint*);
EGLContext eglCreateContext(EGLDisplay, EGLConfig, EGLContext, const EGLint*);
EGLBoolean eglMakeCurrent(EGLDisplay, EGLSurface, EGLSurface, EGLContext);
EGLint eglGetError(void);
}

static bool makeGL(int w, int h) {
    const EGLenum EGL_PLATFORM_SURFACELESS_MESA = 0x31DD, EGL_OPENGL_API = 0x30A2;
    EGLDisplay dpy = eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA, nullptr, nullptr);
    if (!dpy || !eglInitialize(dpy, nullptr, nullptr)) { std::fprintf(stderr, "EGL: sin display (0x%x)\n", eglGetError()); return false; }
    eglBindAPI(EGL_OPENGL_API);
    const EGLint cfg_attr[] = {0x3033 /*SURFACE_TYPE*/, 0x0001 /*PBUFFER*/, 0x3040 /*RENDERABLE_TYPE*/, 0x0008 /*OPENGL*/,
                               0x3024, 8, 0x3023, 8, 0x3022, 8, 0x3021, 8, 0x3025 /*DEPTH*/, 24, 0x3026 /*STENCIL*/, 8, 0x3038 /*NONE*/};
    EGLConfig cfg; EGLint n = 0;
    if (!eglChooseConfig(dpy, cfg_attr, &cfg, 1, &n) || n < 1) { std::fprintf(stderr, "EGL: sin configuración (0x%x)\n", eglGetError()); return false; }
    const EGLint pb_attr[] = {0x3057 /*WIDTH*/, w, 0x3056 /*HEIGHT*/, h, 0x3038};
    EGLSurface surf = eglCreatePbufferSurface(dpy, cfg, pb_attr);
    EGLContext ctx = eglCreateContext(dpy, cfg, nullptr, nullptr);
    if (!surf || !ctx || !eglMakeCurrent(dpy, surf, surf, ctx)) { std::fprintf(stderr, "EGL: sin contexto (0x%x)\n", eglGetError()); return false; }
    return true;
}

static std::vector<std::string> split(const std::string& s, char sep) { std::vector<std::string> v; size_t p = 0; while (p <= s.size()) { size_t e = s.find(sep, p); if (e == std::string::npos) e = s.size(); if (e > p) v.push_back(s.substr(p, e - p)); p = e + 1; } return v; }

int main(int argc, char** argv) {
    if (argc < 2) { std::fprintf(stderr, "uso: evoviz_shot <salida> --shots story,table,runs,graphs,cell:2:1:1:idp:0,viewer:robot [--size 1680x980] [carpetas...]\n"); return 1; }
    const std::string out = argv[1];
    std::vector<std::string> shots = {"table"}, dirs, open; std::string seeds, conds, study, phase, want_env; double frac = 0.5; float mx = -1, my = -1; std::vector<ImVec2> clicks; int mono = 0; unsigned mono_seed = 1; int robot = -1, W = 1680, H = 980, fps = 0; float scale = 1.f; bool refresh = false;
    App a;
    for (int i = 2; i < argc; i++) {
        std::string s = argv[i];
        auto next = [&]() { return i + 1 < argc ? std::string(argv[++i]) : std::string(); };
        if (s == "--shots") shots = split(next(), ','); else if (s == "--seeds") seeds = next(); else if (s == "--conds") conds = next(); else if (s == "--frac") frac = std::atof(next().c_str());
        else if (s == "--robot") robot = std::atoi(next().c_str()); else if (s == "--study") study = next(); else if (s == "--open") open = split(next(), ',');
        else if (s == "--size") { std::string z = next(); std::sscanf(z.c_str(), "%dx%d", &W, &H); } else if (s == "--fps") fps = std::atoi(next().c_str()); else if (s == "--scale") scale = static_cast<float>(std::atof(next().c_str()));
        else if (s == "--phase") phase = next(); else if (s == "--env") want_env = next(); else if (s == "--race") a.race = true; else if (s == "--top") a.top_view = true;
        else if (s == "--refresh") refresh = true; else if (s == "--avanzado") a.advanced = true; else if (s == "--mouse") std::sscanf(next().c_str(), "%f,%f", &mx, &my); else if (s == "--clic") { ImVec2 q; std::sscanf(next().c_str(), "%f,%f", &q.x, &q.y); clicks.push_back(q); } else if (s == "--mono") std::sscanf(next().c_str(), "%d:%u", &mono, &mono_seed); else if (s == "--sel") a.home_sel = next(); else if (s == "--root") a.root = next(); else dirs.push_back(s);
    }
    a.lib.init(a.root); a.lib.ui_scale = scale;
    if (!makeGL(W, H)) return 1;
    void* gl = dlopen("libGL.so.1", RTLD_NOW | RTLD_GLOBAL); if (!gl) gl = dlopen("libOpenGL.so.0", RTLD_NOW | RTLD_GLOBAL);
    auto glReadPixels = reinterpret_cast<void (*)(int, int, int, int, unsigned, unsigned, void*)>(gl ? dlsym(gl, "glReadPixels") : nullptr);
    auto glPixelStorei = reinterpret_cast<void (*)(unsigned, int)>(gl ? dlsym(gl, "glPixelStorei") : nullptr);
    auto glClearColor = reinterpret_cast<void (*)(float, float, float, float)>(gl ? dlsym(gl, "glClearColor") : nullptr);
    auto glClear = reinterpret_cast<void (*)(unsigned)>(gl ? dlsym(gl, "glClear") : nullptr);
    auto glFinish = reinterpret_cast<void (*)()>(gl ? dlsym(gl, "glFinish") : nullptr);
    auto glViewport = reinterpret_cast<void (*)(int, int, int, int)>(gl ? dlsym(gl, "glViewport") : nullptr);
    if (!glReadPixels) { std::fprintf(stderr, "no se encontró glReadPixels\n"); return 1; }
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    setupUI(a, fitScale(static_cast<float>(W), static_cast<float>(H)));
    ImGuiIO& io = ImGui::GetIO(); io.DisplaySize = ImVec2(static_cast<float>(W), static_cast<float>(H)); io.DeltaTime = 1.f / 30;
    io.BackendPlatformName = "evoviz_shot";
    ImGui_ImplOpenGL3_Init("#version 130");
    Layout L; L.set(W, H, W, H, a);
    a.playing = false;
    bool rebuild = false;
    auto frame = [&]() {
        if (mono && rebuild) { setupUI(a, fitScale(static_cast<float>(W), static_cast<float>(H))); ImGui_ImplOpenGL3_DestroyFontsTexture(); ImGui_ImplOpenGL3_CreateFontsTexture(); rebuild = false; }
        tick(a, mono ? 1.0 / 30 : 0.0); L.set(W, H, W, H, a); if (mx >= 0) io.AddMousePosEvent(mx, my);
        if (glViewport && glClear) { glViewport(0, 0, W, H); glClearColor(0.05f, 0.055f, 0.07f, 1.f); glClear(0x4000 | 0x100); }
        const bool drawn = a.view == View::Story ? drawStory(a, L) : a.view == View::Cell ? drawTabla(a, L) : a.view == View::Viewer && drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, drawn, rebuild); if (mono) { handleInput(a, L); a.toggle_full = false; }
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (mono) captureScene(a, L, drawn);
        return drawn;
    };
    auto wait = [&](const std::function<bool()>& pending, int max_frames = 6000) { for (int i = 0; i < max_frames && pending(); i++) { frame(); std::this_thread::sleep_for(std::chrono::milliseconds(30)); } };
    a.machines_read = true;       // las capturas no se conectan a los clusters salvo que se pida
    storyInit(a); tablaInit(a); corridasInit(a); graphsInit(a); for (auto* e : {&a.story.err, &a.tb.err, &a.rn.err, &a.gr.err}) if (!e->empty()) std::fprintf(stderr, "%s\n", e->c_str());
    if (shots.size() == 1 && shots[0] == "story") { shots.clear(); for (auto& e : a.story.st.scenes) shots.push_back("story:" + e.robot + ":" + e.question); }
    if (shots.size() == 1 && shots[0] == "graphs") { shots.clear(); for (auto& g : a.gr.G.items) shots.push_back("graphs:" + g.id); }
    if (refresh) { a.lib.refreshAll(); wait([&]() { return a.lib.busy(); }); }
    std::vector<unsigned char> rgb(static_cast<size_t>(W) * H * 3);
    auto save = [&](const std::string& name) {
        glPixelStorei(0x0D05 /*PACK_ALIGNMENT*/, 1);
        glReadPixels(0, 0, W, H, 0x1907 /*RGB*/, 0x1401 /*UNSIGNED_BYTE*/, rgb.data());
        const std::string path = out + "/" + name + ".ppm";
        std::ofstream f(path, std::ios::binary);
        f << "P6\n" << W << " " << H << "\n255\n";
        for (int y = H - 1; y >= 0; y--) f.write(reinterpret_cast<const char*>(rgb.data()) + static_cast<size_t>(y) * W * 3, static_cast<std::streamsize>(W) * 3);
        std::printf("%s\n", path.c_str());
    };
    if (mono > 0) {
        std::mt19937 rng(mono_seed); auto U = [&](int n) { return static_cast<int>(rng() % static_cast<unsigned>(n)); }; int visits[9] = {}; const auto t0 = std::chrono::steady_clock::now();
        static const ImGuiKey keys[] = {ImGuiKey_LeftArrow, ImGuiKey_RightArrow, ImGuiKey_UpArrow, ImGuiKey_DownArrow, ImGuiKey_Space, ImGuiKey_R, ImGuiKey_1, ImGuiKey_2, ImGuiKey_3, ImGuiKey_4, ImGuiKey_5, ImGuiKey_6, ImGuiKey_Equal, ImGuiKey_Minus,
                                        ImGuiKey_PageUp, ImGuiKey_PageDown, ImGuiKey_Escape, ImGuiKey_C, ImGuiKey_T, ImGuiKey_F, ImGuiKey_LeftBracket, ImGuiKey_RightBracket, ImGuiKey_F11, ImGuiKey_F5, ImGuiKey_Enter, ImGuiKey_Tab};
        auto click = [&](float x, float y, int n) { mx = x; my = y; frame(); for (int k = 0; k < n; k++) { io.AddMouseButtonEvent(0, true); frame(); io.AddMouseButtonEvent(0, false); frame(); } };
        a.view = View::Story; a.playing = true;
        for (int i = 0; i < mono; i++) {
            const int k = U(100), x = U(W), y = U(H), vista = static_cast<int>(a.view); if (vista >= 0 && vista < 9) visits[vista]++;
            const char* que = k < 10 ? "pestaña" : k < 62 ? "clic" : k < 66 ? "doble clic" : k < 86 ? "tecla" : k < 93 ? "rueda" : "arrastre";
            std::fprintf(stderr, "%d vista %d %s %d,%d\n", i, vista, que, x, y);
            if (k < 10) click(150.f + U(430), 28.f, 1); else if (k < 62) click(static_cast<float>(x), static_cast<float>(y), 1); else if (k < 66) click(static_cast<float>(x), static_cast<float>(y), 2);
            else if (k < 86) { const ImGuiKey q = keys[U(static_cast<int>(sizeof keys / sizeof keys[0]))]; io.AddKeyEvent(q, true); frame(); io.AddKeyEvent(q, false); frame(); }
            else if (k < 93) { mx = static_cast<float>(x); my = static_cast<float>(y); frame(); io.AddMouseWheelEvent(0, static_cast<float>(U(7) - 3)); frame(); }
            else { mx = static_cast<float>(x); my = static_cast<float>(y); frame(); io.AddMouseButtonEvent(0, true); frame(); for (int q = 0; q < 5; q++) { mx = std::max(0.f, std::min(W - 1.f, mx + U(161) - 80)); my = std::max(0.f, std::min(H - 1.f, my + U(161) - 80)); frame(); } io.AddMouseButtonEvent(0, false); frame(); }
            if (a.job && U(4) == 0) std::this_thread::sleep_for(std::chrono::milliseconds(20));
        }
        std::printf("mono: %d acciones con la semilla %u sin caídas en %.0f s; por vista: Explicar %d, Gráficos %d, Biblioteca %d, Estudio %d, Visor %d\n", mono, mono_seed, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(),
                    visits[static_cast<int>(View::Story)], visits[static_cast<int>(View::Graphs)], visits[static_cast<int>(View::Table)], visits[static_cast<int>(View::Cell)], visits[static_cast<int>(View::Viewer)]);
        save("mono"); if (a.job) a.job->cancel = true; a.vw.close(); return 0;
    }
    bool viewer_ready = false;
    for (auto& shot : shots) {
        const std::string kind = shot.substr(0, shot.find(':')), arg = shot.find(':') == std::string::npos ? "" : shot.substr(shot.find(':') + 1);
        if (kind == "home") { a.view = View::Home; a.f_phase = phase; }
        else if (kind == "study") { const std::string st = arg.empty() ? study : arg; const auto k = st.find('/'); if (k != std::string::npos) a.openStudy(st.substr(0, k), st.substr(k + 1)); else a.view = View::Study; }
        else if (kind == "story") {
            a.view = View::Story; const auto k = arg.find(':'); const std::string rb = arg.substr(0, k), qu = k == std::string::npos ? "" : arg.substr(k + 1); int r = 0, q = 0; const Story& st = a.story.st;
            for (size_t i = 0; i < st.robots.size(); i++) if (st.robots[i].id == rb) r = static_cast<int>(i);
            for (size_t i = 0; i < st.questions.size(); i++) if (st.questions[i].id == qu) q = static_cast<int>(i);
            storyGo(a, r, q); frame(); a.story.playing = false; a.story.t = frac * a.story.total();
        }
        else if (kind == "table" || kind == "runs") { a.view = View::Table; a.tb.part = kind == "runs"; if (kind == "table") a.tb.versus = arg == "fija"; else if (!arg.empty()) std::sscanf(arg.c_str(), "%d:%d:%d", &a.rn.section, &a.rn.campaign, &a.rn.robot); }
        else if (kind == "graphs") {
            a.view = View::Graphs; const auto v = split(arg, ':'); for (size_t i = 0; i < a.gr.G.items.size(); i++) if (!v.empty() && a.gr.G.items[i].id == v[0]) { a.gr.all = !a.gr.G.items[i].key; graphGo(a, static_cast<int>(i)); std::fill(a.gr.pick.begin(), a.gr.pick.end(), 0); for (size_t k = 1; k < v.size() && k <= a.gr.pick.size(); k++) a.gr.pick[k - 1] = std::atoi(v[k].c_str()); }
        }
        else if (kind == "cell") {
            const auto v = split(arg, ':'); auto num = [&](size_t k, int all) { return k < v.size() && v[k] != "-" ? std::atoi(v[k].c_str()) : all; }; int r = -1; for (size_t i = 0; i < a.tb.T.robots.size(); i++) if (v.size() > 3 && a.tb.T.robots[i].id == v[3]) r = static_cast<int>(i);
            tablaGo(a, num(0, 0), num(1, -1), num(2, 0), r, num(5, 0)); a.tb.tab = num(4, 0); frame(); a.tb.playing = false; a.tb.t = frac * a.tb.total(); if (robot >= 0 && robot < static_cast<int>(a.tb.order.size())) a.tb.sel = robot;
            if (a.tb.tab == 3) { for (int i = 0; i < 3; i++) frame(); wait([&]() { return a.tb.tel && !a.tb.tel->done; }, 800); }
        }
        else if (kind == "status") a.view = View::Status;
        else if (kind == "settings") a.view = View::Settings;
        else if (kind == "example") {          // example:<robot>[:pestaña]: el botón «Empieza por un robot» del Visor
            const auto v = split(arg, ':'); int r = 0; for (size_t i = 0; i < a.tb.T.robots.size(); i++) if (!v.empty() && a.tb.T.robots[i].id == v[0]) r = static_cast<int>(i);
            a.view = View::Viewer; viewerExample(a, r); wait([&]() { return a.camp_load != nullptr; }); wait([&]() { return a.hasCamps() && (a.dirty || a.job != nullptr); }); a.t = frac * a.totalDuration();
            static const char* names[] = {"curvas", "operadores", "robot", "red", "diagnostico", "exportar"}; for (int i = 0; i < 6; i++) if (v.size() > 1 && v[1] == names[i]) a.force_tab = i;
        }
        else if (kind == "viewer") {
            a.view = View::Viewer;
            if (!viewer_ready) {
                if (!open.empty()) { std::vector<std::pair<std::string, std::string>> items; for (auto& o : open) { const auto k = o.find('/'); if (k != std::string::npos) items.push_back({o.substr(0, k), o.substr(k + 1)}); } a.openFolders(items, items.size() == 1 ? items[0].second : std::to_string(items.size()) + " campañas"); }
                else if (!dirs.empty()) a.openDirs(dirs, dirs.size() == 1 ? std::filesystem::path(dirs[0]).filename().string() : std::to_string(dirs.size()) + " campañas");
                if (a.camp_load) a.camp_load->want_env = want_env;
                wait([&]() { return a.camp_load != nullptr || a.lib.busy() || !a.pending_open.empty(); });
                if (a.hasCamps()) {
                    if (!seeds.empty()) { a.all_seeds = false; a.seeds.clear(); for (auto& s : split(seeds, ',')) a.seeds.insert(std::atoi(s.c_str())); }
                    if (!conds.empty()) { auto want = split(conds, ','); for (size_t i = 0; i < a.C().conds.size(); i++) a.cond_on[i] = std::find(want.begin(), want.end(), a.C().conds[i]) != want.end(); }
                    a.refreshGens(); a.requestLoad();
                    wait([&]() { return a.job != nullptr; });
                    std::printf("visor: %s\n", a.status.c_str());
                    if (robot >= 0) a.robot = std::min(robot, std::max(0, static_cast<int>(a.order.size()) - 1));
                    a.t = frac * a.totalDuration();
                }
                viewer_ready = true;
            }
            static const char* names[] = {"curvas", "operadores", "robot", "red", "diagnostico", "exportar"};
            for (int i = 0; i < 6; i++) if (arg == names[i]) a.force_tab = i;
        }
        for (int i = 0; i < (kind == "viewer" || kind == "example" || kind == "story" || kind == "cell" ? 50 : 6); i++) frame();   // la cámara se acerca suavizada: dejarla llegar
        if (fps > 0 && glFinish) for (int q = 0; q <= 2; q++) {
            const int keep = a.quality; a.quality = q; frame(); glFinish(); const auto t0 = std::chrono::steady_clock::now();
            for (int i = 0; i < fps; i++) { if (kind == "story") a.story.t = a.story.total() * i / fps; frame(); } glFinish();
            const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / fps; a.quality = keep;
            std::printf("%-26s calidad %d: %5.1f ms por cuadro (%.0f por segundo)\n", shot.c_str(), q, ms, 1000 / ms);
            if (q == 2 && kind == "story") { a.story.t = frac * a.story.total(); for (int i = 0; i < 50; i++) frame(); }
        }
        for (auto& q : clicks) { mx = q.x; my = q.y; frame(); frame(); io.AddMouseButtonEvent(0, true); frame(); io.AddMouseButtonEvent(0, false); frame(); wait([&]() { return a.camp_load || a.dirty || a.job; }, 1500); for (int i = 0; i < 50; i++) frame(); }
        std::string name = shot; for (auto& ch : name) if (ch == ':' || ch == '/') ch = '_';
        save(name);
    }
    if (a.job) a.job->cancel = true;
    return 0;
}
