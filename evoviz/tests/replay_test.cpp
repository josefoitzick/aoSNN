// Prueba sin pantalla: carga una campaña, repite el campeón de una corrida con la red real y compone la escena (sin render).
//   evoviz_replay runs_cluster/N_walker_p_h0_g60 [env] [semilla]
#include <cstdio>
#include <cstdlib>
#include "campaign.hpp"
#include "replay.hpp"
#include "scene.hpp"
using namespace evoviz;
int main(int argc, char** argv) {
    if (argc < 2) { std::printf("uso: evoviz_replay <campaña> [env] [semilla]\n"); return 1; }
    Campaign c = loadCampaign(argv[1]);
    std::printf("campaña %s: %zu corridas, envs:", c.name.c_str(), c.runs.size());
    for (auto& e : c.envs) std::printf(" %s", e.c_str());
    std::printf("; condiciones:"); for (auto& k : c.conds) std::printf(" %s", k.c_str()); std::printf("\n");
    std::string env = argc > 2 ? argv[2] : c.envs[0]; int seed = argc > 3 ? std::atoi(argv[3]) : 1;
    auto rs = c.select(env, c.conds, {seed});
    if (rs.empty()) { std::printf("sin corridas para %s s%d\n", env.c_str(), seed); return 1; }
    std::vector<Trajectory> trs; std::vector<const Trajectory*> ptrs;
    for (const Run* r : rs) {
        auto gens = r->availableGens();
        std::printf("%s s%d: %zu gens en gen.csv, %zu puntos de control, terminada %d, gens disponibles %zu", r->cond.c_str(), r->seed, r->gens.size(), r->ckpt_gens.size(), r->finished, gens.size());
        if (gens.empty()) { std::printf("\n"); continue; }
        auto gs = genomesAt(*r, gens.back(), Who::GenBest);
        Trajectory t = replayPick(*r, gs[0], EVOVIZ_ROOT, 7000, 3);
        std::printf(" -> gen %d: %s, modelo %s, dt %.3f, %d pasos, fitness %.1f\n", gens.back(), t.ok ? "ok" : t.error.c_str(), t.model.c_str(), t.dt, t.steps, t.fitness);
        if (t.ok) trs.push_back(std::move(t));
    }
    for (auto& t : trs) ptrs.push_back(&t);
    if (ptrs.empty()) return 1;
    Scene sc; std::string err;
    if (!sc.load(EVOVIZ_ROOT, ptrs[0]->model, static_cast<int>(ptrs.size()), err)) { std::printf("escena: %s\n", err.c_str()); return 1; }
    sc.frame(ptrs, 1.0, SceneView());
    double p[3]; sc.robotAnchor(0, p);
    std::printf("escena ok: %zu robots, ancla del robot 0 en (%.2f, %.2f, %.2f), cámara dist %.1f lookat x %.2f\n", ptrs.size(), p[0], p[1], p[2], sc.cam.distance, sc.cam.lookat[0]);
    return 0;
}
