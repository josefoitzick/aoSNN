// evoviz_shot: capturas de la ventana completa SIN pantalla (servidor): crea un contexto OpenGL con EGL sobre un pbuffer,
// corre la misma lógica de cuadro que la app y guarda una imagen PPM por pantalla pedida.
//   evoviz_shot <salida> --shots home,study,status,settings,viewer:robot [--study máquina/estudio] [--open máquina/carpeta,...]
//               [carpetas de campaña...] [--env E] [--seeds 1,2] [--conds a,b] [--frac 0.5] [--robot i] [--race] [--top]
//               [--size 1680x980] [--scale 1.0] [--phase "Fase 1"] [--refresh]
// Los datos salen de la biblioteca de EVOVIZ_HOME (por defecto ~/.local/share/evoviz). No usa GLFW ni cabeceras de GL/EGL.
#define EVOVIZ_NO_MAIN
#include "../src/app.cpp"
#include <dlfcn.h>
#include <fstream>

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
    if (argc < 2) { std::fprintf(stderr, "uso: evoviz_shot <salida> --shots home,study,status,settings,viewer:robot [--study m/id] [--open m/carpeta,...] [carpetas...]\n"); return 1; }
    const std::string out = argv[1];
    std::vector<std::string> shots = {"home"}, dirs, open; std::string seeds, conds, study, phase, want_env; double frac = 0.5; int robot = -1, W = 1680, H = 980; float scale = 1.f; bool refresh = false;
    App a;
    for (int i = 2; i < argc; i++) {
        std::string s = argv[i];
        auto next = [&]() { return i + 1 < argc ? std::string(argv[++i]) : std::string(); };
        if (s == "--shots") shots = split(next(), ','); else if (s == "--seeds") seeds = next(); else if (s == "--conds") conds = next(); else if (s == "--frac") frac = std::atof(next().c_str());
        else if (s == "--robot") robot = std::atoi(next().c_str()); else if (s == "--study") study = next(); else if (s == "--open") open = split(next(), ',');
        else if (s == "--size") { std::string z = next(); std::sscanf(z.c_str(), "%dx%d", &W, &H); } else if (s == "--scale") scale = static_cast<float>(std::atof(next().c_str()));
        else if (s == "--phase") phase = next(); else if (s == "--env") want_env = next(); else if (s == "--race") a.race = true; else if (s == "--top") a.top_view = true;
        else if (s == "--refresh") refresh = true; else if (s == "--sel") a.home_sel = next(); else if (s == "--root") a.root = next(); else dirs.push_back(s);
    }
    a.lib.init(a.root); a.lib.ui_scale = scale;
    if (!makeGL(W, H)) return 1;
    void* gl = dlopen("libGL.so.1", RTLD_NOW | RTLD_GLOBAL); if (!gl) gl = dlopen("libOpenGL.so.0", RTLD_NOW | RTLD_GLOBAL);
    auto glReadPixels = reinterpret_cast<void (*)(int, int, int, int, unsigned, unsigned, void*)>(gl ? dlsym(gl, "glReadPixels") : nullptr);
    auto glPixelStorei = reinterpret_cast<void (*)(unsigned, int)>(gl ? dlsym(gl, "glPixelStorei") : nullptr);
    auto glClearColor = reinterpret_cast<void (*)(float, float, float, float)>(gl ? dlsym(gl, "glClearColor") : nullptr);
    auto glClear = reinterpret_cast<void (*)(unsigned)>(gl ? dlsym(gl, "glClear") : nullptr);
    auto glViewport = reinterpret_cast<void (*)(int, int, int, int)>(gl ? dlsym(gl, "glViewport") : nullptr);
    if (!glReadPixels) { std::fprintf(stderr, "no se encontró glReadPixels\n"); return 1; }
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    setupUI(a, 1.f);
    ImGuiIO& io = ImGui::GetIO(); io.DisplaySize = ImVec2(static_cast<float>(W), static_cast<float>(H)); io.DeltaTime = 1.f / 30;
    io.BackendPlatformName = "evoviz_shot";
    ImGui_ImplOpenGL3_Init("#version 130");
    Layout L; L.set(W, H, W, H);
    a.playing = false;
    bool rebuild = false;
    auto frame = [&]() {
        tick(a, 0.0);
        if (glViewport && glClear) { glViewport(0, 0, W, H); glClearColor(0.05f, 0.055f, 0.07f, 1.f); glClear(0x4000 | 0x100); }
        const bool drawn = a.view == View::Viewer && drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, drawn, rebuild);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        return drawn;
    };
    auto wait = [&](const std::function<bool()>& pending, int max_frames = 6000) { for (int i = 0; i < max_frames && pending(); i++) { frame(); std::this_thread::sleep_for(std::chrono::milliseconds(30)); } };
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
    bool viewer_ready = false;
    for (auto& shot : shots) {
        const std::string kind = shot.substr(0, shot.find(':')), arg = shot.find(':') == std::string::npos ? "" : shot.substr(shot.find(':') + 1);
        if (kind == "home") { a.view = View::Home; a.f_phase = phase; }
        else if (kind == "study") { const std::string st = arg.empty() ? study : arg; const auto k = st.find('/'); if (k != std::string::npos) a.openStudy(st.substr(0, k), st.substr(k + 1)); else a.view = View::Study; }
        else if (kind == "status") a.view = View::Status;
        else if (kind == "settings") a.view = View::Settings;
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
        for (int i = 0; i < (kind == "viewer" ? 50 : 6); i++) frame();   // la cámara se acerca suavizada: dejarla llegar
        std::string name = shot; for (auto& ch : name) if (ch == ':' || ch == '/') ch = '_';
        save(name);
    }
    if (a.job) a.job->cancel = true;
    return 0;
}
