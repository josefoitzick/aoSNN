// Validación del puerto C++ de InvertedDoublePendulum-v5 (mujoco_idp.cpp) contra Gymnasium.
// Reproduce las trazas de tools_mjidp_dump_trace.py (mismo qpos/qvel inicial y acciones) y compara observación y
// recompensa paso a paso. Modo --lqr N: corre N episodios con aleatoriedad propia y una ganancia LQR fija (la del
// volcador) para ver la distribución del retorno (debe tocar los 1000 pasos ≈ +9360 con ruido pequeño).
//   ./build/validate_mjidp tests/data/mjidp_traces.txt [--verbose <ep>]
//   ./build/validate_mjidp --lqr 20
#include "neat/mujoco_idp.hpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

using neat::MjIdpSim; using neat::MjIdpObs;

static int runLqr(int n) {
    const double K[6] = { 0.245, 2.105, 6.095, 0.36, 1.016, 0.934 };   // tools_mjidp_dump_trace.py (lqr_gain)
    std::vector<double> returns; int full = 0;
    for (int ep = 0; ep < n; ep++) {
        std::mt19937_64 rng(1234 + ep);
        std::uniform_real_distribution<double> u(-MjIdpSim::RESET_NOISE, MjIdpSim::RESET_NOISE);
        std::normal_distribution<double> g(0.0, 1.0);
        std::array<double, 3> qp, qv; for (auto& q : qp) q = u(rng); for (auto& v : qv) v = MjIdpSim::RESET_NOISE * g(rng);
        MjIdpSim sim; MjIdpObs o = sim.reset(qp, qv);
        double total = 0; int steps = 0; double noise = 0.1 * (ep % 4);
        while (!o.terminated && steps < 1000) {
            sim.state(qp, qv);
            double a = 0; for (int i = 0; i < 3; i++) a -= K[i] * qp[i] + K[3 + i] * qv[i];
            o = sim.step(a + noise * g(rng)); total += o.reward; steps++;
        }
        if (steps == 1000) full++;
        returns.push_back(total);
    }
    std::sort(returns.begin(), returns.end());
    double mean = 0; for (double r : returns) mean += r; mean /= n;
    std::printf("LQR C++ sobre %d episodios (ruido 0/0.1/0.2/0.3): media %.1f  mediana %.1f  min %.1f  max %.1f  completos (1000 pasos) %d/%d\n",
                n, mean, returns[n / 2], returns.front(), returns.back(), full, n);
    return 0;
}

int main(int argc, char** argv) {
    if (argc >= 2 && std::string(argv[1]) == "--lqr") return runLqr(argc >= 3 ? std::atoi(argv[2]) : 20);
    std::string path = argc >= 2 ? argv[1] : "tests/data/mjidp_traces.txt";
    int verbose_ep = argc >= 4 && std::string(argv[2]) == "--verbose" ? std::atoi(argv[3]) : -1;
    std::ifstream in(path);
    if (!in) { std::cerr << "no se puede abrir " << path << "\n"; return 2; }
    std::string line, tok;
    int episodes = 0, bad = 0;
    double worst_obs = 0, worst_rew = 0;
    MjIdpSim sim;
    while (std::getline(in, line)) {
        if (line.rfind("EPISODE", 0) != 0) continue;
        std::istringstream hs(line); int id, n; std::string pol; hs >> tok >> id >> pol >> n;
        std::array<double, 3> qp, qv; std::array<double, 9> s0;
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qp) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qv) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : s0) ss >> x; }
        MjIdpObs o = sim.reset(qp, qv);
        double max_obs = 0, max_rew = 0, tot_py = 0, tot_cpp = 0; int first_div = -1, steps_cpp = 0; bool cpp_term = false, py_term = false;
        for (int i = 0; i < 9; i++) max_obs = std::max(max_obs, std::fabs(o.s[i] - s0[i]));
        if (max_obs > 1e-6) first_div = 0;
        for (int k = 1; k <= n; k++) {
            std::getline(in, line); std::istringstream ss(line);
            double a, s[9], r; int t; ss >> tok >> a; for (auto& x : s) ss >> x; ss >> r >> t;
            if (cpp_term) continue;
            o = sim.step(a); tot_cpp += o.reward; tot_py += r; steps_cpp++;
            if (id == verbose_ep) {
                std::printf("k=%4d a=%+.4f py :", k, a); for (double x : s) std::printf(" %+9.5f", x); std::printf(" r=%+8.4f t=%d\n", r, t);
                std::printf("                 cpp:"); for (double x : o.s) std::printf(" %+9.5f", x); std::printf(" r=%+8.4f t=%d\n", o.reward, (int)o.terminated);
            }
            double e = 0; for (int i = 0; i < 9; i++) e = std::max(e, std::fabs(o.s[i] - s[i]));
            double er = std::fabs(o.reward - r);
            if ((e > 1e-6 || er > 1e-5) && first_div < 0) first_div = k;
            max_obs = std::max(max_obs, e); max_rew = std::max(max_rew, er);
            cpp_term = o.terminated; py_term = t;
        }
        bool ok = first_div < 0 && cpp_term == py_term && steps_cpp == n;
        if (!ok) bad++;
        episodes++;
        worst_obs = std::max(worst_obs, max_obs); worst_rew = std::max(worst_rew, max_rew);
        std::printf("ep %2d %-7s pasos py %4d cpp %4d | retorno py %+9.2f cpp %+9.2f | max|Δobs| %.2e max|Δr| %.2e | 1ª divergencia %s | %s\n",
                    id, pol.c_str(), n, steps_cpp, tot_py, tot_cpp, max_obs, max_rew,
                    first_div < 0 ? "ninguna" : std::to_string(first_div).c_str(), ok ? "OK" : "DIFIERE");
    }
    std::printf("%d episodios, %d con diferencias; peor |Δobs| %.2e, peor |Δr| %.2e\n", episodes, bad, worst_obs, worst_rew);
    return bad == 0 ? 0 : 1;
}
