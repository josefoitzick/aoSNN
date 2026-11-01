// Validación del puerto C++ de LunarLander (lunar_sim.cpp) contra Gymnasium LunarLander-v3.
// Reproduce las trazas de tools_lunar_dump_trace.py (mismas alturas, fuerza inicial, acciones y dispersiones) y
// compara observación y recompensa paso a paso. Además, modo --heuristic N: corre el controlador heurístico de la
// librería (portado abajo) sobre N episodios con aleatoriedad propia e imprime la distribución del retorno, que debe
// parecerse a la de Python (media ≈ +200, algunos episodios fallidos).
//   ./build/validate_lunar tests/data/lunar_traces.txt
//   ./build/validate_lunar --heuristic 100
#include "neat/lunar_sim.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

using neat::LunarSim; using neat::LunarObs;

static int heuristic(const std::array<double, 8>& s) {
    double angle_targ = std::max(-0.4, std::min(0.4, s[0] * 0.5 + s[2] * 1.0));
    double hover_targ = 0.55 * std::fabs(s[0]);
    double angle_todo = (angle_targ - s[4]) * 0.5 - s[5] * 1.0;
    double hover_todo = (hover_targ - s[1]) * 0.5 - s[3] * 0.5;
    if (s[6] > 0 || s[7] > 0) { angle_todo = 0; hover_todo = -s[3] * 0.5; }
    if (hover_todo > std::fabs(angle_todo) && hover_todo > 0.05) return 2;
    if (angle_todo < -0.05) return 3;
    if (angle_todo > 0.05) return 1;
    return 0;
}

static int runHeuristic(int n) {
    std::vector<double> returns; int landed = 0;
    for (int ep = 0; ep < n; ep++) {
        std::mt19937_64 rng(1234 + ep);
        std::uniform_real_distribution<double> uh(0.0, LunarSim::H / 2), uf(-LunarSim::INITIAL_RANDOM, LunarSim::INITIAL_RANDOM), ud(-1, 1);
        std::vector<double> h(LunarSim::CHUNKS + 1); for (auto& x : h) x = uh(rng);
        double fx = uf(rng), fy = uf(rng);
        LunarSim sim; LunarObs o = sim.reset(h, fx, fy);
        double total = 0; int steps = 0;
        while (!o.terminated && steps < 1000) { int a = heuristic(o.s); double d0 = ud(rng), d1 = ud(rng); o = sim.step(a, d0, d1); total += o.reward; steps++; }
        if (o.terminated && o.reward == 100) landed++;
        returns.push_back(total);
    }
    std::sort(returns.begin(), returns.end());
    double mean = 0; for (double r : returns) mean += r; mean /= n;
    std::printf("heuristic C++ sobre %d episodios: media %.1f  mediana %.1f  min %.1f  max %.1f  aterrizajes (+100) %d/%d\n",
                n, mean, returns[n / 2], returns.front(), returns.back(), landed, n);
    return 0;
}

int main(int argc, char** argv) {
    if (argc >= 2 && std::string(argv[1]) == "--heuristic") return runHeuristic(argc >= 3 ? std::atoi(argv[2]) : 100);
    std::string path = argc >= 2 ? argv[1] : "tests/data/lunar_traces.txt";
    int verbose_ep = argc >= 4 && std::string(argv[2]) == "--verbose" ? std::atoi(argv[3]) : -1;   // imprime py/cpp paso a paso
    std::ifstream in(path);
    if (!in) { std::cerr << "no se puede abrir " << path << "\n"; return 2; }
    std::string line, tok;
    int episodes = 0, bad = 0;
    double worst_obs = 0, worst_rew = 0;
    while (std::getline(in, line)) {
        if (line.rfind("EPISODE", 0) != 0) continue;
        std::istringstream hs(line); int id, n; std::string pol; hs >> tok >> id >> pol >> n;
        std::getline(in, line); std::istringstream hh(line); hh >> tok; std::vector<double> h(LunarSim::CHUNKS + 1); for (auto& x : h) hh >> x;
        std::getline(in, line); std::istringstream hf(line); double fx, fy; hf >> tok >> fx >> fy;
        bool wind = pol.find("_wind") != std::string::npos; int wi = 0, ti = 0;
        if (wind) { std::getline(in, line); std::istringstream hw(line); hw >> tok >> wi >> ti; }
        LunarSim sim(-10.0, wind);
        double max_obs = 0, max_rew = 0, tot_py = 0, tot_cpp = 0; int first_div = -1, steps_cpp = 0; bool cpp_term = false, py_term = false;
        LunarObs o;
        for (int k = 0; k < n; k++) {
            std::getline(in, line); std::istringstream ss(line);
            int a, t; double d0, d1, s[8], r; ss >> tok >> a >> d0 >> d1; for (auto& x : s) ss >> x; ss >> r >> t;
            if (k == 0) { o = sim.reset(h, fx, fy, wi, ti); }
            else if (!cpp_term) { o = sim.step(a, d0, d1); tot_cpp += o.reward; tot_py += r; steps_cpp++; }
            if (cpp_term) continue;
            if (id == verbose_ep) {
                std::printf("k=%3d a=%d py :", k, a); for (double x : s) std::printf(" %+9.5f", x); std::printf(" r=%+8.4f t=%d\n", r, t);
                std::printf("          cpp:"); for (double x : o.s) std::printf(" %+9.5f", x); std::printf(" r=%+8.4f t=%d", o.reward, (int)o.terminated);
                double ja, js, jb, jt; sim.legJoint(0, ja, js); sim.legJoint(1, jb, jt);
                std::printf("  joint=%+.4f,%+.4f speed=%+.4f,%+.4f\n", ja, jb, js, jt);
            }
            double e = 0; for (int i = 0; i < 8; i++) e = std::max(e, std::fabs(o.s[i] - s[i]));
            double er = k == 0 ? 0 : std::fabs(o.reward - r);
            if ((e > 1e-3 || er > 1e-2) && first_div < 0) first_div = k;
            max_obs = std::max(max_obs, e); max_rew = std::max(max_rew, er);
            cpp_term = o.terminated; py_term = t;
        }
        bool ok = (first_div < 0) && cpp_term == py_term && steps_cpp == n - 1;
        if (!ok) bad++;
        episodes++;
        worst_obs = std::max(worst_obs, max_obs); worst_rew = std::max(worst_rew, max_rew);
        std::printf("ep %2d %-14s pasos py %4d cpp %4d | retorno py %+8.2f cpp %+8.2f | max|Δobs| %.2e max|Δr| %.2e | 1ª divergencia %s | %s\n",
                    id, pol.c_str(), n - 1, steps_cpp, tot_py, tot_cpp, max_obs, max_rew,
                    first_div < 0 ? "ninguna" : std::to_string(first_div).c_str(), ok ? "OK" : "DIFIERE");
    }
    std::printf("%d episodios, %d con diferencias; peor |Δobs| %.2e, peor |Δr| %.2e\n", episodes, bad, worst_obs, worst_rew);
    return bad == 0 ? 0 : 1;
}
