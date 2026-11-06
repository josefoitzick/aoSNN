// Validación de los puertos InvertedPendulum-v5 (mjip) y Swimmer-v5 (mjswimmer) contra trazas de tools_mjgym_dump_trace.py.
//   ./build/validate_mjgym mjip tests/data/mjip_traces.txt ; ./build/validate_mjgym mjswimmer tests/data/mjswimmer_traces.txt
#include "neat/mujoco_gym.hpp"
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
using namespace neat;
int main(int argc, char** argv) {
    if (argc < 3) { std::fprintf(stderr, "uso: validate_mjgym mjip|mjswimmer trazas.txt\n"); return 2; }
    std::string env = argv[1], path = argv[2]; bool ip = env == "mjip", hc = env == "mjhalfcheetah", re = env == "mjreacher", pu = env == "mjpusher";
    std::ifstream in(path); if (!in) { std::fprintf(stderr, "no se puede abrir %s\n", path.c_str()); return 2; }
    MjIpSim sip; MjSwimmerSim ssw; MjHalfCheetahSim shc; MjReacherSim sre; MjPusherSim spu; const MjGymSim& base = pu ? static_cast<const MjGymSim&>(spu) : ip ? static_cast<const MjGymSim&>(sip) : hc ? static_cast<const MjGymSim&>(shc) : re ? static_cast<const MjGymSim&>(sre) : static_cast<const MjGymSim&>(ssw);
    int NQ = base.nq(), NV = base.nv(), NU = base.nu(), NO = pu ? 23 : ip ? 4 : hc ? 17 : re ? 10 : 8;
    std::string line, tok; int episodes = 0, bad = 0; double worst_obs = 0, worst_rew = 0;
    while (std::getline(in, line)) {
        if (line.rfind("EPISODE", 0) != 0) continue;
        std::istringstream hs(line); int id, n; std::string pol; hs >> tok >> id >> pol >> n;
        std::vector<double> qp(NQ), qv(NV), s0(NO);
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qp) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : qv) ss >> x; }
        std::getline(in, line); { std::istringstream ss(line); ss >> tok; for (auto& x : s0) ss >> x; }
        std::vector<double> obs; double rew = 0; bool term = false;
        if (pu) { auto o = spu.reset(qp, qv); obs = o.s; } else if (ip) { auto o = sip.reset(qp, qv); obs = o.s; } else if (hc) { auto o = shc.reset(qp, qv); obs = o.s; } else if (re) { auto o = sre.reset(qp, qv); obs = o.s; } else { auto o = ssw.reset(qp, qv); obs = o.s; }
        double max_obs = 0, max_rew = 0, tot_py = 0, tot_cpp = 0; int first_div = -1, steps = 0; bool py_term = false;
        for (int i = 0; i < NO; i++) max_obs = std::max(max_obs, std::fabs(obs[i] - s0[i]));
        if (max_obs > 1e-6) first_div = 0;
        for (int k = 1; k <= n; k++) {
            std::getline(in, line); std::istringstream ss(line); std::vector<double> a(NU), s(NO); double r; int t;
            ss >> tok; for (auto& x : a) ss >> x; for (auto& x : s) ss >> x; ss >> r >> t;
            if (term) continue;
            if (pu) { auto o = spu.step(a); obs = o.s; rew = o.reward; term = o.terminated; } else if (ip) { auto o = sip.step(a[0]); obs = o.s; rew = o.reward; term = o.terminated; } else if (hc) { auto o = shc.step(a); obs = o.s; rew = o.reward; term = o.terminated; } else if (re) { auto o = sre.step(a); obs = o.s; rew = o.reward; term = o.terminated; } else { auto o = ssw.step(a); obs = o.s; rew = o.reward; term = o.terminated; }
            tot_cpp += rew; tot_py += r; steps++;
            double e = 0; for (int i = 0; i < NO; i++) e = std::max(e, std::fabs(obs[i] - s[i])); double er = std::fabs(rew - r);
            if ((e > 1e-6 || er > 1e-5) && first_div < 0) first_div = k;
            max_obs = std::max(max_obs, e); max_rew = std::max(max_rew, er); py_term = t;
        }
        bool ok = first_div < 0 && term == py_term && steps == n; if (!ok) bad++; episodes++;
        worst_obs = std::max(worst_obs, max_obs); worst_rew = std::max(worst_rew, max_rew);
        std::printf("ep %2d %-7s pasos py %4d cpp %4d | retorno py %+9.3f cpp %+9.3f | max|Δobs| %.2e max|Δr| %.2e | 1ª div %s | %s\n",
                    id, pol.c_str(), n, steps, tot_py, tot_cpp, max_obs, max_rew, first_div < 0 ? "ninguna" : std::to_string(first_div).c_str(), ok ? "OK" : "DIFIERE");
    }
    std::printf("%d episodios, %d con diferencias; peor |Δobs| %.2e, peor |Δr| %.2e\n", episodes, bad, worst_obs, worst_rew);
    return bad == 0 ? 0 : 1;
}
