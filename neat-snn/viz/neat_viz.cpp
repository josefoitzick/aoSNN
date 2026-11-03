// neat_viz: visualizador minimalista (raylib) de un campeón NEAT clásico y uno NEAT + AOS en el mismo episodio nuevo.
// Corre el episodio con el entorno y el controlador SNN reales (misma física que las campañas) y lo anima paso a paso.
//   ./build/neat_viz --env dpole_nv --static runs/.../static/s37/best_genome.txt --aos runs/.../mw_rank_lin/s37/best_genome.txt
//   ./build/neat_viz --env mjidp_p --window 100 --max-spikes 20 --static ... --aos ... [--seed 777]
// Teclas: espacio = pausa, R = nuevo episodio (otra semilla), +/- velocidad, Esc = salir.
#include "neat/environment.hpp"
#include "neat/genome.hpp"
#include "neat/config.hpp"
#include "neat/population.hpp"
#include <CLI/CLI.hpp>
#include <raylib.h>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

namespace neat { Network buildNetwork(const Genome&, const Config&); Genome readGenomeText(const std::string&); }

static int max_steps_hint = 1000;   // tope del episodio (para marcar "cayó" cuando termina antes)

struct Arm {
    std::string label, genome_path; Color color;
    neat::Genome genome;
    std::vector<std::vector<double>> trace;   // por paso: x, θ1, θ2, acción
    double fitness = 0;
};

static std::unique_ptr<neat::Environment> makeEnv(const std::string& env_name, int max_steps) {
    if (env_name.rfind("mjidp", 0) == 0) {
        neat::MjIdpSpec spec; spec.pos_only = env_name.rfind("mjidp_p", 0) == 0;
        auto fs = env_name.find("_fs"); if (fs != std::string::npos) spec.frame_skip = std::stoi(env_name.substr(fs + 3));
        spec.max_steps = max_steps > 0 ? max_steps : 1000 * 5 / spec.frame_skip;
        return neat::makeMjIdp(spec);
    }
    neat::CartPoleSpec spec; spec.double_pole = true; spec.velocities = env_name.find("_nv") == std::string::npos;
    spec.max_steps = max_steps > 0 ? max_steps : 1000;
    return neat::makeCartPole(spec);
}

static void runArm(Arm& a, neat::Environment& env, const neat::Config& cfg, uint64_t seed) {
    a.trace.clear();
    Network net = neat::buildNetwork(a.genome, cfg);
    neat::g_trace = &a.trace;
    a.fitness = env.evaluate(net, cfg, seed, nullptr);
    neat::g_trace = nullptr;
}

// Dibuja carro + dos pértigas. dpole: ángulos absolutos desde la vertical, largos 1.0 y 0.1 m, riel ±2.4 m.
// mjidp: ángulos de bisagra (el 2º relativo al 1º), eslabones 0.6 m, riel ±1 m.
static void drawPanel(const Arm& a, bool mujoco, int step, int x0, int y0, int w, int h) {
    DrawRectangleLines(x0, y0, w, h, Fade(a.color, 0.5f));
    DrawText(a.label.c_str(), x0 + 16, y0 + 12, 24, a.color);
    const double rail = mujoco ? 1.0 : 2.4, L1 = mujoco ? 0.6 : 1.0, L2 = mujoco ? 0.6 : 0.1;
    const double sx = (w - 80) / (2 * rail + 1.0);               // píxeles por metro
    const int cy = y0 + h - 70, cx0 = x0 + w / 2;
    DrawLine(x0 + 40, cy, x0 + w - 40, cy, GRAY);
    if (a.trace.empty()) return;
    int k = std::min<int>(step, (int)a.trace.size() - 1);
    const auto& s = a.trace[k];
    double x = s[0], t1 = s[1], t2 = mujoco ? s[1] + s[2] : s[2], act = s[3];
    int cx = cx0 + (int)(x * sx);
    DrawRectangle(cx - 30, cy - 14, 60, 28, a.color);
    int p1x = cx + (int)(L1 * sx * std::sin(t1)), p1y = cy - (int)(L1 * sx * std::cos(t1));
    DrawLineEx({(float)cx, (float)cy}, {(float)p1x, (float)p1y}, 6, DARKGRAY);
    int p2x = p1x + (int)(L2 * sx * std::sin(t2)), p2y = p1y - (int)(L2 * sx * std::cos(t2));
    DrawLineEx({(float)p1x, (float)p1y}, {(float)p2x, (float)p2y}, 6, BLACK);
    DrawCircle(p1x, p1y, 5, BLACK); DrawCircle(p2x, p2y, 5, MAROON);
    // acción (fuerza/torque normalizado): flecha bajo el carro
    double an = mujoco ? act : act / 10.0;
    DrawLineEx({(float)cx, (float)(cy + 24)}, {(float)(cx + an * 60), (float)(cy + 24)}, 4, ORANGE);
    DrawText(TextFormat("paso %d / %d", std::min(step, (int)a.trace.size()), (int)a.trace.size()), x0 + 16, y0 + 44, 20, DARKGRAY);
    DrawText(TextFormat("fitness %.0f", a.fitness), x0 + 16, y0 + 68, 20, DARKGRAY);
    if (step >= (int)a.trace.size() && (int)a.trace.size() < max_steps_hint) DrawText("cayo", x0 + w - 90, y0 + 12, 24, RED);
}

int main(int argc, char** argv) {
    CLI::App app{"neat_viz: NEAT clasico vs NEAT + AOS en el mismo episodio"};
    std::string env_name = "dpole_nv", g_static, g_aos; uint64_t seed = 777; int max_steps = 0; double speed = 1.0;
    neat::Config cfg;
    app.add_option("--env", env_name, "dpole_nv | mjidp_p");
    app.add_option("--static", g_static, "best_genome.txt de NEAT clasico")->required();
    app.add_option("--aos", g_aos, "best_genome.txt de NEAT + AOS")->required();
    app.add_option("--seed", seed, "semilla del episodio (estado inicial nuevo)");
    app.add_option("--max-steps", max_steps, "tope de pasos (0 = el del entorno)");
    app.add_option("--window", cfg.window_ms, "ms de SNN por decision (100 en mjidp_p)");
    app.add_option("--max-spikes", cfg.max_spikes, "divisor de tasa (20 en mjidp_p)");
    app.add_option("--max-hidden", cfg.max_hidden, "tope de ocultas (512 en las campanas recientes)");
    app.add_option("--speed", speed, "pasos de simulacion por frame");
    CLI11_PARSE(app, argc, argv);
    cfg.max_hidden = std::max(cfg.max_hidden, 512);
    bool mujoco = env_name.rfind("mjidp", 0) == 0;
    auto env = makeEnv(env_name, max_steps);
    max_steps_hint = max_steps > 0 ? max_steps : 1000;
    Arm arms[2] = { {"NEAT clasico", g_static, {106, 113, 121, 255}}, {"NEAT + AOS", g_aos, {200, 81, 26, 255}} };
    for (auto& a : arms) a.genome = neat::readGenomeText(a.genome_path);
    auto runAll = [&]() { for (auto& a : arms) runArm(a, *env, cfg, 0x5EED0000ull + seed * 1000003ull); };
    runAll();

    const int W = 1280, H = 560;
    InitWindow(W, H, "neat_viz");
    SetTargetFPS(60);
    double step = 0; bool paused = false;
    const double dt_env = mujoco ? 0.05 : 0.02;
    while (!WindowShouldClose()) {
        if (IsKeyPressed(KEY_SPACE)) paused = !paused;
        if (IsKeyPressed(KEY_R)) { seed++; runAll(); step = 0; }
        if (IsKeyPressed(KEY_KP_ADD) || IsKeyPressed(KEY_EQUAL)) speed *= 1.5;
        if (IsKeyPressed(KEY_KP_SUBTRACT) || IsKeyPressed(KEY_MINUS)) speed /= 1.5;
        if (!paused) step += speed;   // `speed` pasos de entorno por frame (60 fps)
        size_t longest = std::max(arms[0].trace.size(), arms[1].trace.size());
        if (step > (double)longest + 60) { step = (double)longest + 60; }
        BeginDrawing();
        ClearBackground({251, 251, 248, 255});
        DrawText(TextFormat("%s   semilla %llu   t = %.2f s   x%.2f   [espacio] pausa  [R] otro episodio  [+/-] velocidad", env_name.c_str(), (unsigned long long)seed, step * dt_env, speed), 16, 12, 20, DARKGRAY);
        drawPanel(arms[0], mujoco, (int)step, 16, 48, W / 2 - 24, H - 64);
        drawPanel(arms[1], mujoco, (int)step, W / 2 + 8, 48, W / 2 - 24, H - 64);
        EndDrawing();
    }
    CloseWindow();
    return 0;
}
