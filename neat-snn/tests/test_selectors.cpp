// Auditoría de los selectores AOS sobre un bandido sintético con respuesta conocida (docs/metodologia-aos.md).
// 11 operadores, 150 hijos por generación, recompensas que llegan al final de la generación (como en la población real).
// Fase 1 (gens 1–100): el mejor operador es el 3; fase 2 (gens 101–200): pasa a ser el 8 y el 3 deja de servir.
// Cada selector debe (a) concentrar jugadas en el mejor de la fase 1 y (b) seguir el cambio en la fase 2.
// Criterio: en las últimas 20 generaciones de cada fase, la fracción de jugadas del mejor operador >= 0.25 (azar = 0.09)
// y mayor que la del mejor operador de la otra fase.
//   test_selectors [--verbose]
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <vector>
#include "neat/selector.hpp"

using namespace neat;

struct Case { std::string label, kind, credit; AosParams prm; double eta; };

int main(int argc, char** argv) {
    const bool verbose = argc > 1 && !std::strcmp(argv[1], "--verbose");
    const int K = 11, POP = 150, GENS = 200, SWITCH = 100;
    const std::vector<double> uniform(K, 1.0 / K);
    auto P = [](int window, double pmin, double beta, double c, double decay, double cap) {
        AosParams p; p.window = window; p.p_min = pmin; p.beta = beta; p.ucb_c = c; p.decay = decay; p.ts_cap = cap; return p; };
    std::vector<Case> cases = {
        {"pm raw",        "pm",      "raw",  P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"ap raw",        "ap",      "raw",  P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"mw raw",        "mw",      "raw",  P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"mw rank",       "mw",      "rank", P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"ucb raw",       "ucb",     "raw",  P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"frrmab C1",     "frrmab",  "-",    P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"frrmab C5",     "frrmab",  "-",    P(300, 0.02, 0.3, 5.0, 1.0, 100), 1.0},
        {"aucmab C0.5",   "aucmab",  "-",    P(300, 0.02, 0.3, 0.5, 0.5, 100), 1.0},
        {"aucmab C0.1",   "aucmab",  "-",    P(300, 0.02, 0.3, 0.1, 0.5, 100), 1.0},
        {"faucmab C0.5",  "faucmab", "-",    P(300, 0.02, 0.3, 0.5, 0.5, 100), 1.0},
        {"faucmab C0.1",  "faucmab", "-",    P(300, 0.02, 0.3, 0.1, 0.5, 100), 1.0},
        {"faucmab C.1 D1","faucmab", "-",    P(300, 0.02, 0.3, 0.1, 1.0, 100), 1.0},
        {"recpm g0.46",   "recpm",   "-",    P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"recpm g0.1",    "recpm",   "-",    P(300, 0.02, 0.3, 1.0, 1.0, 100), 0.1},
        {"dyts C100",     "dyts",    "-",    P(300, 0.02, 0.3, 1.0, 1.0, 100), 1.0},
        {"dyts C1000",    "dyts",    "-",    P(300, 0.02, 0.3, 1.0, 1.0, 1000), 1.0},
    };
    int fails = 0;
    std::printf("%-14s  fase 1: op3 / op8     fase 2: op3 / op8     veredicto\n", "selector");
    for (const auto& c : cases) {
        Rng rng(12345);
        auto sel = makeSelector(c.kind, uniform, c.prm, c.eta, 1, c.kind == "recpm" && c.eta < 1.0 ? c.eta : 0.46);
        double share[2][2] = {{0, 0}, {0, 0}};
        for (int g = 1; g <= GENS; g++) {
            const int best = g <= SWITCH ? 3 : 8;
            std::vector<int> op(POP); std::vector<double> delta(POP);
            std::uniform_real_distribution<double> u(0.0, 1.0);
            for (int i = 0; i < POP; i++) {
                op[i] = sel->select(rng);
                const double p_imp = op[i] == best ? 0.30 : 0.08;          // probabilidad de mejorar
                const double mag = op[i] == best ? 20.0 : 6.0;             // tamaño de la mejora
                delta[i] = u(rng) < p_imp ? u(rng) * mag : -u(rng) * 5.0;
            }
            std::vector<double> cr(delta);
            if (c.credit == "rank") {                                       // rango normalizado en [0, 1], como en la población
                std::vector<int> ord(POP); for (int i = 0; i < POP; i++) ord[i] = i;
                std::sort(ord.begin(), ord.end(), [&](int a, int b) { return delta[a] < delta[b]; });
                for (int r = 0; r < POP; r++) cr[ord[r]] = static_cast<double>(r) / (POP - 1);
            }
            for (int i = 0; i < POP; i++) { sel->reward(op[i], cr[i]); sel->observe(op[i], 100.0 + delta[i], 100.0); }
            sel->endGeneration();
            const int phase = g <= SWITCH ? 0 : 1;
            if ((g > SWITCH - 20 && g <= SWITCH) || g > GENS - 20)
                for (int i = 0; i < POP; i++) { if (op[i] == 3) share[phase][0] += 1; if (op[i] == 8) share[phase][1] += 1; }
            if (verbose && g % 20 == 0) {
                std::printf("  %-12s g%3d:", c.label.c_str(), g);
                std::vector<int> cnt(K, 0); for (int o : op) cnt[o]++;
                for (int k = 0; k < K; k++) std::printf(" %3d", cnt[k]);
                std::printf("\n");
            }
        }
        for (auto& ph : share) for (auto& v : ph) v /= 20.0 * POP;
        const bool ok = share[0][0] >= 0.25 && share[0][0] > share[0][1] && share[1][1] >= 0.25 && share[1][1] > share[1][0];
        if (!ok) fails++;
        std::printf("%-14s  %.2f / %.2f           %.2f / %.2f           %s\n", c.label.c_str(), share[0][0], share[0][1], share[1][0], share[1][1],
                    ok ? "ok" : (share[0][0] < 0.25 ? "NO encuentra el mejor" : "NO sigue el cambio"));
    }
    std::printf("\n%d de %zu configuraciones no pasan (no es un error del código por sí solo: indica una configuración que no aprende)\n", fails, cases.size());
    return 0;
}
