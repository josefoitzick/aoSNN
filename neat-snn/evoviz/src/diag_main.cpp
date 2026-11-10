// evoviz_diag: diagnóstico en texto de los campeones de una o varias campañas, sin pantalla (sirve en el cluster).
//   evoviz_diag runs_cluster/P0_walker_current_count_g14 runs_cluster/P0_walker_current_trace20_g40 --seed 1 --full
//   evoviz_diag runs_cluster/P0_walker_current_*_g28 --brief
// Por cada corrida: repite N episodios nuevos con la red real, elige el mediano, lo repite con telemetría y lista las
// alertas (sensores saturados o invisibles, motores sin señal, salidas desconectadas, causa de término, inconsistencia).
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <set>
#include <string>
#include <thread>
#include <vector>
#include "campaign.hpp"
#include "replay.hpp"

using namespace evoviz;

int main(int argc, char** argv) {
    std::vector<std::string> dirs; std::string env, cond, root = EVOVIZ_ROOT;
    std::set<int> seeds; int gen = -1, episodes = 9, threads = 4; bool full = false, brief = false;
    for (int i = 1; i < argc; i++) {
        std::string s = argv[i];
        auto next = [&]() { return i + 1 < argc ? std::string(argv[++i]) : std::string(); };
        if (s == "--env") env = next();
        else if (s == "--cond") cond = next();
        else if (s == "--seed") seeds.insert(std::atoi(next().c_str()));
        else if (s == "--gen") gen = std::atoi(next().c_str());
        else if (s == "--episodes") episodes = std::atoi(next().c_str());
        else if (s == "--threads") threads = std::max(1, std::atoi(next().c_str()));
        else if (s == "--root") root = next();
        else if (s == "--full") full = true;
        else if (s == "--brief") brief = true;
        else if (s == "-h" || s == "--help") { dirs.clear(); break; }
        else dirs.push_back(s);
    }
    if (dirs.empty()) {
        std::printf("uso: evoviz_diag <campaña>... [--env E] [--cond C] [--seed S]... [--gen G] [--episodes 9] [--threads 4] [--full | --brief] [--root <neat-snn>]\n"
                    "  --full   añade las tablas por sensor y por motor\n  --brief  una línea por corrida (para comparar muchas celdas)\n");
        return 1;
    }
    struct Item { const Campaign* c; const Run* r; int gen; Trajectory tr; std::string err; };
    std::vector<Campaign> camps; camps.reserve(dirs.size());
    for (auto& d : dirs) { try { camps.push_back(loadCampaign(d)); } catch (const std::exception& e) { std::fprintf(stderr, "%s\n", e.what()); } }
    std::vector<Item> items;
    for (auto& c : camps) for (auto& r : c.runs) {
        if (!env.empty() && r.env != env) continue;
        if (!cond.empty() && r.cond != cond) continue;
        if (!seeds.empty() && !seeds.count(r.seed)) continue;
        auto gs = r.availableGens(); if (gs.empty()) continue;
        int g = gen < 0 ? gs.back() : r.nearestGen(gen); if (g < 0) g = gs.front();
        items.push_back({&c, &r, g, {}, ""});
    }
    if (items.empty()) { std::fprintf(stderr, "sin corridas terminadas ni puntos de control en la selección\n"); return 1; }
    std::atomic<size_t> next{0};
    std::vector<std::thread> pool;
    for (int t = 0; t < std::min<int>(threads, static_cast<int>(items.size())); t++) pool.emplace_back([&]() {
        for (size_t i = next++; i < items.size(); i = next++) {
            Item& it = items[i];
            try {
                auto gs = genomesAt(*it.r, it.gen, Who::GenBest);
                it.tr = replayPick(*it.r, gs[0], root, 7000, episodes);
                it.tr.gen = it.gen;
                if (!it.tr.ok) it.err = it.tr.error;
            } catch (const std::exception& e) { it.err = e.what(); }
        }
    });
    for (auto& th : pool) th.join();
    static const char* tag[] = {"ok   ", "AVISO", "GRAVE"};
    for (auto& it : items) {
        if (!it.err.empty()) { std::printf("%s s%d: error: %s\n", it.c->name.c_str(), it.r->seed, it.err.c_str()); continue; }
        if (brief) {
            const Units u = unitsFor(it.r->env); const Diagnosis& d = it.tr.diag;
            std::printf("%-40s %-14s s%-3d %8.2f %-2s %3d neur  [%s] %s\n", it.c->name.c_str(), it.r->cond.c_str(), it.r->seed, it.tr.fitness / u.div, u.unit.c_str(),
                        d.n_hidden, tag[d.worst()], d.alerts.empty() ? "sin alertas" : d.alerts.front().text.c_str());
        } else {
            std::printf("== %s\n%s\n", it.c->name.c_str(), reportText(*it.r, it.tr, full).c_str());
        }
    }
    return 0;
}
