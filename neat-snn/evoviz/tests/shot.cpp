// evoviz_shot: capturas de la ventana completa SIN pantalla (servidor): crea un contexto OpenGL con EGL sobre un pbuffer,
// corre la misma lógica de cuadro que la app (tick, drawScene, drawUI) y guarda una imagen PPM por pestaña.
//   evoviz_shot <carpeta de salida> <campaña>... [--env E] [--race] [--top] [--seeds 1,2] [--frac 0.5]
// Sirve para revisar la interfaz donde no hay monitor (mullo, xi). No usa GLFW ni cabeceras de EGL (declaradas abajo).
#define EVOVIZ_NO_MAIN
#include "../src/app.cpp"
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

int main(int argc, char** argv) {
    if (argc < 3) { std::fprintf(stderr, "uso: evoviz_shot <salida> <campaña>... [--env E] [--race] [--top] [--seeds 1,2] [--frac 0.5]\n"); return 1; }
    const std::string out = argv[1];
    std::vector<char*> rest = {argv[0]}; std::string seeds; double frac = 0.5; int robot = -1;
    for (int i = 2; i < argc; i++) {
        std::string s = argv[i];
        if (s == "--seeds" && i + 1 < argc) seeds = argv[++i];
        else if (s == "--frac" && i + 1 < argc) frac = std::atof(argv[++i]);
        else if (s == "--robot" && i + 1 < argc) robot = std::atoi(argv[++i]);
        else rest.push_back(argv[i]);
    }
    App a;
    if (!loadArgs(a, static_cast<int>(rest.size()), rest.data())) return 1;
    if (!seeds.empty()) { a.all_seeds = false; a.seeds.clear(); size_t p = 0; while (p < seeds.size()) { a.seeds.insert(std::atoi(seeds.c_str() + p)); p = seeds.find(',', p); if (p == std::string::npos) break; p++; } a.refreshGens(); }
    const int W = 1680, H = 950;
    if (!makeGL(W, H)) return 1;
    IMGUI_CHECKVERSION(); ImGui::CreateContext(); ImPlot::CreateContext();
    styleUI();
    ImGuiIO& io = ImGui::GetIO(); io.DisplaySize = ImVec2(static_cast<float>(W), static_cast<float>(H)); io.DeltaTime = 1.f / 30;
    io.BackendPlatformName = "evoviz_shot";
    ImGui_ImplOpenGL3_Init("#version 130");
    Layout L; L.set(W, H, W, H);
    a.playing = false; a.requestLoad();
    auto frame = [&]() {
        tick(a, 0.0);
        const bool drawn = drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, drawn);
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        return drawn;
    };
    for (int i = 0; i < 6000 && (a.job || a.trajs.empty()); i++) { frame(); std::this_thread::sleep_for(std::chrono::milliseconds(50)); if (a.status.rfind("error", 0) == 0 && !a.job) break; }
    if (a.trajs.empty()) { std::fprintf(stderr, "no se cargó ningún robot: %s %s\n", a.status.c_str(), a.scene_err.c_str()); return 1; }
    std::printf("%s\n", a.status.c_str());
    if (robot >= 0) a.robot = std::min(robot, static_cast<int>(a.order.size()) - 1);
    a.t = frac * a.totalDuration();
    std::vector<unsigned char> rgb(static_cast<size_t>(W) * H * 3);
    static const char* names[] = {"fitness", "operadores", "robot", "red", "diagnostico"};
    for (int tab = 0; tab < 5; tab++) {
        a.force_tab = tab;
        bool drawn = false;
        for (int i = 0; i < 45; i++) drawn = frame();   // la cámara se acerca suavizada: dejarla llegar
        mjrRect vp{0, 0, W, H};
        mjr_readPixels(rgb.data(), nullptr, vp, &a.scene.context());
        const std::string path = out + "/" + names[tab] + ".ppm";
        std::ofstream f(path, std::ios::binary);
        f << "P6\n" << W << " " << H << "\n255\n";
        for (int y = H - 1; y >= 0; y--) f.write(reinterpret_cast<const char*>(rgb.data()) + static_cast<size_t>(y) * W * 3, static_cast<std::streamsize>(W) * 3);
        std::printf("%s (%s)\n", path.c_str(), drawn ? "con escena" : "sin escena");
    }
    if (a.job) a.job->cancel = true;
    return 0;
}
