// Validación del puerto de Ant-v5 contra trazas de Gymnasium (tools_mjant_dump_trace.py).
#include "neat/mujoco_ant.hpp"
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
using neat::MjAntSim; using neat::MjAntObs;
int main(int argc, char** argv) {
    std::string path = argc >= 2 ? argv[1] : "tests/data/mjant_traces.txt";
    std::ifstream in(path); if (!in) { std::fprintf(stderr, "no se puede abrir %s\n", path.c_str()); return 2; }
    std::string line, tok; int episodes = 0, bad = 0; double worst_obs = 0, worst_rew = 0; MjAntSim sim;
    while (std::getline(in, line)) {
        if (line.rfind("EPISODE", 0) != 0) continue;
        std::istringstream hs(line); int id, n; std::string pol; hs >> tok >> id >> pol >> n;
        std::array<double, 15> qp; std::array<double, 14> qv; std::array<double, 105> s0;
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qp) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qv) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : s0) ss >> x; }
        MjAntObs o = sim.reset(qp, qv);
        double max_obs = 0, max_rew = 0, tot_py = 0, tot_cpp = 0; int first_div = -1, steps = 0; bool cpp_term = false, py_term = false;
        for (int i = 0; i < 105; i++) max_obs = std::max(max_obs, std::fabs(o.s[i] - s0[i]));
        if (max_obs > 1e-6) first_div = 0;
        for (int k = 1; k <= n; k++) {
            std::getline(in, line); std::istringstream ss(line); std::array<double, 8> a; double s[105], r; int t;
            ss >> tok; for (auto& x : a) ss >> x; for (auto& x : s) ss >> x; ss >> r >> t;
            if (cpp_term) continue;
            o = sim.step(a); tot_cpp += o.reward; tot_py += r; steps++;
            double e = 0; for (int i = 0; i < 105; i++) e = std::max(e, std::fabs(o.s[i] - s[i]));
            double er = std::fabs(o.reward - r);
            if ((e > 1e-6 || er > 1e-5) && first_div < 0) first_div = k;
            max_obs = std::max(max_obs, e); max_rew = std::max(max_rew, er); cpp_term = o.terminated; py_term = t;
        }
        bool ok = first_div < 0 && cpp_term == py_term && steps == n; if (!ok) bad++; episodes++;
        worst_obs = std::max(worst_obs, max_obs); worst_rew = std::max(worst_rew, max_rew);
        std::printf("ep %2d %-7s pasos py %4d cpp %4d | retorno py %+9.3f cpp %+9.3f | max|Δobs| %.2e max|Δr| %.2e | 1ª divergencia %s | %s\n",
                    id, pol.c_str(), n, steps, tot_py, tot_cpp, max_obs, max_rew, first_div < 0 ? "ninguna" : std::to_string(first_div).c_str(), ok ? "OK" : "DIFIERE");
    }
    std::printf("%d episodios, %d con diferencias; peor |Δobs| %.2e, peor |Δr| %.2e\n", episodes, bad, worst_obs, worst_rew);
    return bad == 0 ? 0 : 1;
}
