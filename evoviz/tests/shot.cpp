// evoviz_shot: capturas de la ventana completa SIN pantalla (servidor): crea un contexto OpenGL con EGL sobre un pbuffer,
// corre la misma lógica de cuadro que la app y guarda una imagen PPM por pantalla pedida.
//   evoviz_shot <salida> --shots tesis:inicio,tesis:cap:<id>,tesis:<id>,datos:<id>,presentar:<id>,buscar:<texto>      pestaña «Tesis»: una página, una
//               ficha, la ficha con «Explorar los datos», la presentación y el buscador (tesis: todas las páginas y fichas). La carpeta es la de EVOVIZ_TESIS
//   evoviz_shot <salida> --shots story:walker:limitados,story:idp:mala [--frac 0.5]      pantalla «Explicar» (todas: --shots story)
//   evoviz_shot <salida> --shots table,runs,graphs:<id>[:<opción>[:<opción>]]            la tabla, las campañas y los gráficos con selectores (todos: graphs)
//   evoviz_shot <salida> --shots cell:<camino>:<fase>:<caso>:<robot>:<pestaña 0 a 3>[:<mezcla>]     Estudio; en los cuatro primeros, «-» = todos
//   evoviz_shot <salida> --shots viewer:robot [carpetas de campaña...] [--env E] [--seeds 1,2] [--conds a,b] [--robot i] [--race] [--top]
//   evoviz_shot <salida> --avanzado --shots home,study,status,settings [--study máquina/estudio] [--open máquina/carpeta,...] [--phase "Fase 1"] [--refresh]
//   evoviz_shot <salida> --guion "clic 100,200; texto hola; tecla Escape; foto uno"      sigue esos pasos desde la primera captura pedida (ver follow)
//   Opciones de todas: [--size 1680x980] [--tema claro|oscuro] [--scale 1.0] (como «Tamaño de la letra»: multiplica al automático)
//               [--mouse x,y] el cursor sobre ese punto, para ver el detalle   [--clic x,y]... clics antes de capturar, en orden
//   evoviz_shot <salida> --mono 2000[:semilla]       prueba de resistencia: clics, teclas, rueda y arrastres al azar; usar HOME y EVOVIZ_HOME de prueba (graba videos y ajustes)
//   evoviz_shot <salida> --probar                    lo mismo que «evoviz --probar», sin abrir ninguna ventana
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

// ---------------------------------------------------------------- un ratón y un teclado de mentira

// at: dónde está el cursor (negativo: fuera de la ventana); frame: dibuja un cuadro
struct Hands {
    ImVec2 at{-1, -1}; std::function<void()> frame;
    void button(bool down) { ImGui::GetIO().AddMouseButtonEvent(0, down); frame(); }
    void point(float x, float y) { at = ImVec2(x, y); frame(); frame(); }              // dos cuadros: en el segundo la app ya sabe qué hay debajo
    void click(float x, float y, int times = 1) { point(x, y); while (times-- > 0) { button(true); button(false); } }
    void wheel(float n) { ImGui::GetIO().AddMouseWheelEvent(0, n); frame(); }
    void write(const std::string& t) { ImGui::GetIO().AddInputCharactersUTF8(t.c_str()); frame(); frame(); }
    void key(ImGuiKey k, bool ctrl = false) {
        ImGuiIO& io = ImGui::GetIO();
        if (ctrl) io.AddKeyEvent(ImGuiMod_Ctrl, true);
        io.AddKeyEvent(k, true); frame(); io.AddKeyEvent(k, false);
        if (ctrl) io.AddKeyEvent(ImGuiMod_Ctrl, false);
        frame();
    }
};

static ImGuiKey keyNamed(const std::string& name) {
    for (int q = ImGuiKey_NamedKey_BEGIN; q < ImGuiKey_NamedKey_END; q++) if (name == ImGui::GetKeyName(static_cast<ImGuiKey>(q))) return static_cast<ImGuiKey>(q);
    std::fprintf(stderr, "no conozco la tecla %s\n", name.c_str());
    return ImGuiKey_None;
}

// --mono: n acciones al azar. Cada una se anota antes de hacerla: si la app se cae, la última línea dice con qué
static void monkey(App& a, Hands& h, int n, unsigned seed, int W, int H) {
    static const ImGuiKey keys[] = {
        ImGuiKey_LeftArrow, ImGuiKey_RightArrow, ImGuiKey_UpArrow, ImGuiKey_DownArrow, ImGuiKey_PageUp, ImGuiKey_PageDown, ImGuiKey_Home, ImGuiKey_End,
        ImGuiKey_Space, ImGuiKey_Enter, ImGuiKey_Tab, ImGuiKey_Backspace, ImGuiKey_Delete, ImGuiKey_Escape, ImGuiKey_Escape, ImGuiKey_F5, ImGuiKey_F11,
        ImGuiKey_C, ImGuiKey_F, ImGuiKey_P, ImGuiKey_R, ImGuiKey_T, ImGuiKey_1, ImGuiKey_2, ImGuiKey_3, ImGuiKey_4, ImGuiKey_5, ImGuiKey_6,
        ImGuiKey_Equal, ImGuiKey_Minus, ImGuiKey_LeftBracket, ImGuiKey_RightBracket};
    static const char* const words[] = {"/", "/", "opera", "año\n", "ñandú é", "  ", "q-learning", "(", "peores mezclas"};
    std::mt19937 rng(seed); std::map<View, int> seen; const auto t0 = std::chrono::steady_clock::now();
    auto any = [&](int k) { return static_cast<int>(rng() % static_cast<unsigned>(k)); };
    auto near = [&](float v, int most) { return std::max(0.f, std::min(most - 1.f, v + any(161) - 80)); };

    a.playing = true;
    for (int i = 0; i < n; i++) {
        const int k = any(100); const float x = static_cast<float>(any(W)), y = static_cast<float>(any(H));
        const char* what = k < 10 ? "pestaña" : k < 62 ? "clic" : k < 66 ? "doble clic" : k < 82 ? "tecla" : k < 87 ? "texto" : k < 93 ? "rueda" : "arrastre";
        std::fprintf(stderr, "%d vista %d %s %.0f,%.0f\n", i, static_cast<int>(a.view), what, x, y); seen[a.view]++;
        if (k < 10) h.click(60.f + any(W - 60), 28.f);
        else if (k < 62) h.click(x, y);
        else if (k < 66) h.click(x, y, 2);
        else if (k < 82) h.key(keys[any(static_cast<int>(std::size(keys)))]);
        else if (k < 87) h.write(words[any(static_cast<int>(std::size(words)))]);
        else if (k < 93) { h.point(x, y); h.wheel(any(7) - 3.f); }
        else {
            h.point(x, y); h.button(true);
            for (int q = 0; q < 5; q++) { h.at = ImVec2(near(h.at.x, W), near(h.at.y, H)); h.frame(); }
            h.button(false);
        }
        if (a.job && any(4) == 0) std::this_thread::sleep_for(std::chrono::milliseconds(20));
    }
    const double s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    std::printf("mono: %d acciones con la semilla %u sin caídas en %.0f s; por vista: Tesis %d, Explicar %d, Gráficos %d, Tabla y Campañas %d, Estudio %d, Visor %d\n",
                n, seed, s, seen[View::Tesis], seen[View::Story], seen[View::Graphs], seen[View::Table], seen[View::Cell], seen[View::Viewer]);
}

// --guion: pasos separados por «;»: clic x,y · doble x,y · raton x,y · rueda n · tecla Nombre (o Ctrl+K) · texto … · espera cuadros · foto nombre · donde
// rest: deja que la app termine lo que empezó; save: guarda una captura
static void follow(App& a, Hands& h, const std::string& script, const std::function<void()>& rest, const std::function<void(const std::string&)>& save) {
    for (std::string step : split(script, ';')) {
        step.erase(0, step.find_first_not_of(' '));
        const size_t sp = step.find(' '); const std::string what = step.substr(0, sp), arg = sp == std::string::npos ? "" : step.substr(sp + 1);
        float x = 0, y = 0; std::sscanf(arg.c_str(), "%f,%f", &x, &y);
        if (what == "clic") { h.click(x, y); rest(); }
        else if (what == "doble") { h.click(x, y, 2); rest(); }
        else if (what == "raton") { h.point(x, y); rest(); }
        else if (what == "rueda") { h.wheel(x); rest(); }
        else if (what == "texto") { h.write(arg); rest(); }
        else if (what == "tecla") {
            const bool ctrl = arg.compare(0, 5, "Ctrl+") == 0; const ImGuiKey k = keyNamed(ctrl ? arg.substr(5) : arg);
            if (k != ImGuiKey_None) { h.key(k, ctrl); rest(); }
        }
        else if (what == "espera") for (int i = 0; i < static_cast<int>(x); i++) { h.frame(); std::this_thread::sleep_for(std::chrono::milliseconds(33)); }
        else if (what == "foto") save(arg);
        else if (what == "donde") {
            const TesisState& s = a.ts;
            std::printf("donde: vista %d, página %d «%s», desplazado %.0f, atrás %zu, presentar %d, buscar %d, explorar %d\n", static_cast<int>(a.view),
                        static_cast<int>(s.at.page), s.at.id.c_str(), s.at.scroll, a.back.size(), s.present, s.find, s.explore);
        }
        else std::fprintf(stderr, "no conozco el paso «%s»\n", step.c_str());
    }
}

// Deja a la vista lo que pide una captura de la pestaña «Tesis». kind: tesis, datos, presentar o buscar
static void openTesis(App& a, const std::string& kind, const std::string& arg, const std::function<void()>& frame) {
    TesisState& s = a.ts; const auto v = split(arg, ':');
    if (kind == "tesis" && v.size() > 1 && v[0] == "cap") tesisGo(a, TsPlace::Chapter, v[1], Go::Fresh);
    else if (kind == "buscar" || v.empty() || v[0] == "inicio") tesisGo(a, TsPlace::Home, "", Go::Fresh);
    else tesisGo(a, TsPlace::Item, v[0], Go::Fresh);

    const TsItem* it = s.T.find(s.at.id);
    if (s.at.page != TsPlace::Home && !it && !s.T.chapter(s.at.id)) std::fprintf(stderr, "no hay «%s» en tesis.json\n", s.at.id.c_str());
    if (kind == "datos" && it) {
        const int g = graphIndex(a, it->chart);
        if (g >= 0) { frame(); graphGo(a, g); s.explore = true; } else std::fprintf(stderr, "%s no tiene gráfico que explorar\n", it->id.c_str());
    }
    if (kind == "presentar" && it) {
        presentStart(a); a.toggle_full = s.present_full = false;
        if (v.size() < 2) s.present_from = -9;           // los botones, sólo con presentar:<id>:botones
    }
    if (kind == "buscar") { s.find = s.find_new = true; frame(); std::snprintf(s.query, sizeof s.query, "%s", arg.c_str()); }
    for (int i = 0; i < 12; i++) frame();
}

int main(int argc, char** argv) {
    if (argc < 2) { std::fprintf(stderr, "uso: evoviz_shot <salida> --shots story,table,runs,graphs,cell:2:1:1:idp:0,viewer:robot [--size 1680x980] [carpetas...]\n"); return 1; }
    const std::string out = argv[1];
    std::vector<std::string> shots = {"table"}, dirs, open; std::vector<ImVec2> clicks; Hands hands;
    std::string seeds, conds, study, phase, want_env, theme, script; double frac = 0.5; float scale = 1.f;
    int W = 1680, H = 980, robot = -1, fps = 0, mono = 0; unsigned mono_seed = 1; bool refresh = false, probe = false;
    App a; NO_EXTERNAL = true;                // nada de abrir archivos ni programas en la pantalla de quien lo corre
    for (int i = 2; i < argc; i++) {
        const std::string s = argv[i];
        auto next = [&]() { return i + 1 < argc ? std::string(argv[++i]) : std::string(); };
        auto point = [&]() { ImVec2 q; std::sscanf(next().c_str(), "%f,%f", &q.x, &q.y); return q; };
        if (s == "--shots") shots = split(next(), ',');
        else if (s == "--size") std::sscanf(next().c_str(), "%dx%d", &W, &H);
        else if (s == "--scale") scale = static_cast<float>(std::atof(next().c_str()));
        else if (s == "--tema") theme = next();
        else if (s == "--mouse") hands.at = point();
        else if (s == "--clic") clicks.push_back(point());
        else if (s == "--mono") std::sscanf(next().c_str(), "%d:%u", &mono, &mono_seed);
        else if (s == "--guion") script = next();
        else if (s == "--probar") probe = true;
        else if (s == "--fps") fps = std::atoi(next().c_str());
        else if (s == "--frac") frac = std::atof(next().c_str());
        else if (s == "--seeds") seeds = next();
        else if (s == "--conds") conds = next();
        else if (s == "--robot") robot = std::atoi(next().c_str());
        else if (s == "--env") want_env = next();
        else if (s == "--race") a.race = true;
        else if (s == "--top") a.top_view = true;
        else if (s == "--avanzado") a.advanced = true;
        else if (s == "--study") study = next();
        else if (s == "--open") open = split(next(), ',');
        else if (s == "--phase") phase = next();
        else if (s == "--refresh") refresh = true;
        else if (s == "--sel") a.home_sel = next();
        else if (s == "--root") a.root = next();
        else dirs.push_back(s);
    }
    a.lib.init(a.root); a.lib.ui_scale = scale; if (!theme.empty()) a.lib.prefs["tema"] = theme;
    a.ts.keep = std::getenv("EVOVIZ_TESIS") != nullptr; tesisInit(a);             // con la carpeta de verdad no se escriben las notas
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
    a.playing = false; const bool acts = mono > 0 || !script.empty();               // acts: hay teclas y clics que atender
    bool rebuild = false; double step = mono ? 1.0 / 30 : 0.0;                         // step: lo que avanza el tiempo en cada cuadro
    auto frame = [&]() {
        if ((acts && rebuild) || a.refont) {
            setupUI(a, fitScale(static_cast<float>(W), static_cast<float>(H))); rebuild = false;
            ImGui_ImplOpenGL3_DestroyFontsTexture(); ImGui_ImplOpenGL3_CreateFontsTexture();
        }
        tick(a, step); L.set(W, H, W, H, a);
        if (hands.at.x >= 0) io.AddMousePosEvent(hands.at.x, hands.at.y);
        if (glViewport && glClear) { glViewport(0, 0, W, H); glClearColor(0.05f, 0.055f, 0.07f, 1.f); glClear(0x4000 | 0x100); }
        const bool drawn = a.view == View::Story ? drawStory(a, L) : a.view == View::Cell ? drawTabla(a, L) : a.view == View::Viewer && drawScene(a, L);
        ImGui_ImplOpenGL3_NewFrame(); ImGui::NewFrame();
        drawUI(a, L, drawn, rebuild); if (acts) { handleInput(a, L); a.toggle_full = false; }
        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (mono || probe) captureScene(a, L, drawn);
    };
    hands.frame = frame;
    auto wait = [&](const std::function<bool()>& pending, int max_frames = 6000) { for (int i = 0; i < max_frames && pending(); i++) { frame(); std::this_thread::sleep_for(std::chrono::milliseconds(30)); } };
    a.machines_read = true;       // las capturas no se conectan a los clusters salvo que se pida
    storyInit(a); tablaInit(a); corridasInit(a); graphsInit(a); for (auto* e : {&a.story.err, &a.tb.err, &a.rn.err, &a.gr.err}) if (!e->empty()) std::fprintf(stderr, "%s\n", e->c_str());
    if (!a.ts.ok) std::fprintf(stderr, "%s\n", a.ts.err.c_str());
    if (shots.size() == 1 && shots[0] == "tesis") {
        shots = {"tesis:inicio"};
        for (auto& c : a.ts.T.chapters) shots.push_back("tesis:cap:" + c.id);
        for (auto& it : a.ts.T.items) shots.push_back("tesis:" + it.id);
    }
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
        monkey(a, hands, mono, mono_seed, W, H); save("mono");
        if (a.job) a.job->cancel = true;
        tesisClose(a); a.vw.close(); return 0;
    }
    if (probe) {                                         // sin ventana no hay pantalla completa: sólo se anota
        a.playing = true; Probe autotest; auto last = std::chrono::steady_clock::now();
        for (;;) {
            if (a.toggle_full) { a.toggle_full = false; a.fullscreen = !a.fullscreen; }
            const auto now = std::chrono::steady_clock::now(); step = std::chrono::duration<double>(now - last).count(); last = now;
            frame(); if (autotest.step(a, L, step)) break;
        }
        a.vw.close(); return 0;
    }
    bool viewer_ready = false;
    for (auto& shot : shots) {
        const std::string kind = shot.substr(0, shot.find(':')), arg = shot.find(':') == std::string::npos ? "" : shot.substr(shot.find(':') + 1);
        if (a.ts.find) { a.ts.find = false; frame(); }                 // un cuadro sin el buscador: así su texto no pasa a la captura siguiente
        a.ts.present = false; a.back.clear(); if (a.view == View::Tesis) a.view = View::Table;      // cada captura parte de cero, sin la franja «Volver a la ficha»
        if (kind == "tesis" || kind == "datos" || kind == "presentar" || kind == "buscar") {
            openTesis(a, kind, arg, frame); wait([&]() { return Textures::get().busy(); }, 400);
        }
        else if (kind == "home") { a.view = View::Home; a.f_phase = phase; }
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
        for (auto& q : clicks) { hands.click(q.x, q.y); wait([&]() { return a.camp_load || a.dirty || a.job; }, 1500); for (int i = 0; i < 50; i++) frame(); }
        std::string name = shot; for (auto& ch : name) if (ch == ':' || ch == '/' || ch == ' ') ch = '_';
        if (script.empty()) save(name); else break;      // con un guion, la primera captura sólo dice de dónde se parte
    }
    if (!script.empty()) {
        auto rest = [&]() { for (int i = 0; i < 5; i++) frame(); wait([&]() { return Textures::get().busy() || a.camp_load || a.job; }, 600); };
        follow(a, hands, script, rest, save);
    }
    if (a.job) a.job->cancel = true;
    tesisClose(a);
    return 0;
}
