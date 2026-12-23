// evoviz_historia: simula con la red real los episodios de la pantalla «Explicar» y los guarda en <historia>/tray/*.bin.
//   evoviz_historia [carpeta historia] [--root <neat-snn>] [--todo] [--mirar]
// De cada robot se repiten los 100 episodios de su examen (mismas semillas que Population::testGeneralization) y se guarda uno, el que elige
// `typicalEpisode`; la media se compara con la del examen guardado. Sin --todo sólo simula lo que falta o cambió; --mirar no guarda nada.
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <mutex>
#include <thread>
#include "exam.hpp"
#include "story.hpp"

using namespace evoviz;

int main(int argc, char** argv) {
    std::string dir = std::string(EVOVIZ_DIR) + "/historia", root = EVOVIZ_ROOT; bool all = false, look = false;
    for (int i = 1; i < argc; i++) { const std::string s = argv[i]; if (s == "--root" && i + 1 < argc) root = argv[++i]; else if (s == "--todo") all = true; else if (s == "--mirar") all = look = true; else dir = s; }
    Story st; std::string err;
    if (!st.load(dir, err)) { std::fprintf(stderr, "%s\n", err.c_str()); return 1; }
    struct Task { const StoryScene* s; const StoryTrack* t; std::vector<double> known; };
    std::vector<Task> tasks; int kept = 0;
    for (auto& s : st.scenes) for (auto& t : s.tracks) {
        Trajectory old; std::string e, src; std::vector<double> known;
        if (!all && loadTray(dir + "/" + t.tray, old, e, &src) && src == traySource(t) && old.cand.size() == EXAM_EPISODES) known = old.cand;
        if (!known.empty() && old.fitness == known[typicalEpisode(known, s.robot == "idp")]) { kept++; continue; }
        tasks.push_back({&s, &t, known});
    }
    std::stable_sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) { return (a.s->robot == "ant") > (b.s->robot == "ant"); });      // los episodios más largos primero
    std::printf("%zu episodios por simular, %d ya guardados\n", tasks.size(), kept);
    std::atomic<size_t> next{0}; std::atomic<int> bad{0}; std::mutex mu; std::vector<std::thread> pool;
    const unsigned hw = std::max(2u, std::thread::hardware_concurrency());
    for (unsigned k = 0; k + 1 < hw; k++) pool.emplace_back([&]() {
        for (size_t i = next++; i < tasks.size(); i = next++) {
            const Task& q = tasks[i]; Run run; neat::Genome g; std::string e; bool ok = Story::openTrack(dir, *q.t, run, g, e); Trajectory tr;
            if (ok) { tr = replayExam(run, g, root, q.known, q.s->robot == "idp"); ok = tr.ok; e = tr.error; }
            if (ok && !look) ok = saveTray(dir + "/" + q.t->tray, *q.t, tr, e);
            std::lock_guard<std::mutex> lk(mu);
            const Units u = unitsFor(run.env); double m = 0; for (double v : tr.cand) m += v / tr.cand.size();
            if (ok) std::printf("%-34s %-22s se muestra %6.1f %s (%.1f s)   media %6.2f   examen guardado %6.2f   red %d/%d\n", q.t->tray.c_str(), q.t->name.c_str(), tr.fitness / u.div, u.unit.c_str(), tr.duration(), m / u.div, q.t->exam / u.div, tr.neurons, tr.conns);
            else { std::printf("%-34s ERROR %s\n", q.t->tray.c_str(), e.c_str()); bad++; }
            std::fflush(stdout);
        }
    });
    for (auto& t : pool) t.join();
    return bad ? 1 : 0;
}
