// Validación de los puertos dm_control contra trazas de tools_dmc_dump_trace.py:
//   ./build/validate_dmc cartpole_swingup_sparse tests/data/dmc_cartpole_swingup_sparse_traces.txt
#include "neat/mujoco_dmc.hpp"
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
using namespace neat;
int main(int argc, char** argv) {
    if (argc < 3) { std::fprintf(stderr, "uso: validate_dmc <task> trazas.txt\n"); return 2; }
    std::string task = argv[1], path = argv[2]; std::ifstream in(path); if (!in) { std::fprintf(stderr, "no se puede abrir %s\n", path.c_str()); return 2; }
    bool cp = task.rfind("cartpole", 0) == 0, pm = task.rfind("pointmass", 0) == 0, bc = task.rfind("ballincup", 0) == 0;
    bool hp = task.rfind("hopper", 0) == 0, wk = task.rfind("walker", 0) == 0;
    DmcHopper shp; DmcWalker swk;
    DmcBallInCup sbc;
    DmcCartpole scp(task.find("swingup") != std::string::npos, task.find("sparse") != std::string::npos);
    DmcPointMass spm(task.find("hard") != std::string::npos); DmcReacher sre(task.find("hard") != std::string::npos);
    DmcSim& base = hp ? static_cast<DmcSim&>(shp) : wk ? static_cast<DmcSim&>(swk) : cp ? static_cast<DmcSim&>(scp) : pm ? static_cast<DmcSim&>(spm) : bc ? static_cast<DmcSim&>(sbc) : static_cast<DmcSim&>(sre);
    int NQ = base.nq(), NV = base.nv(), NU = base.nu(), NO = hp ? 15 : wk ? 24 : cp ? 5 : pm ? 4 : bc ? 8 : 6;
    std::string line, tok; int episodes = 0, bad = 0; double worst_obs = 0, worst_rew = 0;
    while (std::getline(in, line)) {
        if (line.rfind("EPISODE", 0) != 0) continue;
        std::istringstream hs(line); int id, n; std::string pol; hs >> tok >> id >> pol >> n;
        std::vector<double> qp(NQ), qv(NV), prm, s0(NO);
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qp) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qv) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; double v; while (ss >> v) prm.push_back(v); }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : s0) ss >> x; }
        std::vector<double> obs; double rew = 0;
        if (hp) { shp.initialize(qp); obs = shp.observe().s; }
        else if (wk) { swk.initialize(qp); obs = swk.observe().s; }
        else if (cp) { scp.initialize(qp, qv); obs = scp.observe().s; }
        else if (pm) { spm.initialize(qp, prm); obs = spm.observe().s; }
        else if (bc) { sbc.initialize(qp[2], qp[3]); obs = sbc.observe().s; }
        else { sre.initialize(qp, prm[0], prm[1]); obs = sre.observe().s; }
        double max_obs = 0, max_rew = 0, tot_py = 0, tot_cpp = 0; int first_div = -1, steps = 0;
        for (int i = 0; i < NO; i++) max_obs = std::max(max_obs, std::fabs(obs[i] - s0[i]));
        if (max_obs > 1e-9) first_div = 0;
        for (int k = 1; k <= n; k++) {
            std::getline(in, line); std::istringstream ss(line); std::vector<double> a(NU), s(NO); double r;
            ss >> tok; for (auto& x : a) ss >> x; for (auto& x : s) ss >> x; ss >> r;
            if (hp) { shp.step(a); rew = shp.reward(); obs = shp.observe().s; } else if (wk) { swk.step(a); rew = swk.reward(); obs = swk.observe().s; }
            else if (cp) { scp.step(a); rew = scp.reward(); obs = scp.observe().s; } else if (pm) { spm.step(a); rew = spm.reward(); obs = spm.observe().s; } else if (bc) { sbc.step(a); rew = sbc.reward(); obs = sbc.observe().s; } else { sre.step(a); rew = sre.reward(); obs = sre.observe().s; }
            tot_cpp += rew; tot_py += r; steps++;
            double e = 0; for (int i = 0; i < NO; i++) e = std::max(e, std::fabs(obs[i] - s[i])); double er = std::fabs(rew - r);
            if ((e > 1e-9 || er > 1e-9) && first_div < 0) first_div = k;
            max_obs = std::max(max_obs, e); max_rew = std::max(max_rew, er);
        }
        bool ok = first_div < 0; if (!ok) bad++; episodes++; worst_obs = std::max(worst_obs, max_obs); worst_rew = std::max(worst_rew, max_rew);
        std::printf("ep %2d %-7s pasos %4d | retorno py %+9.4f cpp %+9.4f | max|Δobs| %.2e max|Δr| %.2e | 1ª div %s | %s\n",
                    id, pol.c_str(), steps, tot_py, tot_cpp, max_obs, max_rew, first_div < 0 ? "ninguna" : std::to_string(first_div).c_str(), ok ? "OK" : "DIFIERE");
    }
    std::printf("%d episodios, %d con diferencias; peor |Δobs| %.2e, peor |Δr| %.2e\n", episodes, bad, worst_obs, worst_rew);
    return bad == 0 ? 0 : 1;
}
