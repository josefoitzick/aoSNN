// evoviz_tabla: repite, con la red real de cada corrida de la tabla, los 100 episodios de su examen y guarda uno junto a ella (episodio.tray).
//   evoviz_tabla [carpeta de las corridas] [--root <neat-snn>] [--hilos N] [--robot idp|hopper|walker|ant] [--max N] [--todo]
// Sólo hace lo que falta (se puede cortar y volver a lanzar). La media de los 100 se compara con la del examen que calculó el cluster.
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <map>
#include <mutex>
#include <set>
#include <thread>
#include "exam.hpp"
#include "tabla.hpp"

using namespace evoviz;

int main(int argc, char** argv) {
    std::string dir = datosDir() + "/corridas", root = EVOVIZ_ROOT, only; bool all = false; size_t most = 0; int threads = static_cast<int>(std::max(2u, std::thread::hardware_concurrency())) - 1;
    for (int i = 1; i < argc; i++) {
        const std::string s = argv[i]; const bool v = i + 1 < argc;
        if (s == "--root" && v) root = argv[++i]; else if (s == "--hilos" && v) threads = std::max(1, std::atoi(argv[++i])); else if (s == "--robot" && v) only = argv[++i]; else if (s == "--max" && v) most = static_cast<size_t>(std::atoi(argv[++i])); else if (s == "--todo") all = true; else dir = s;
    }
    Tabla t; std::string err; if (!t.load(numerosDir() + "/tabla.json", dir, err)) { std::fprintf(stderr, "%s\n", err.c_str()); return 1; }
    struct Task { TablaRun run; std::string robot; size_t turn; };
    std::vector<Task> tasks; std::set<std::string> seen; size_t kept = 0;
    for (auto& c : t.cells) { if (!only.empty() && c.robot != only) continue; std::map<int, size_t> turn; for (auto& r : c.runs) { const size_t k = turn[r.mix]++; if (seen.insert(r.dir).second) tasks.push_back({r, c.robot, k}); } }
    if (!all) { std::vector<Task> todo; for (auto& q : tasks) { Trajectory old; std::string e, src; const StoryTrack tk = Tabla::track(q.run); if (loadTray(dir + "/" + tk.tray, old, e, &src) && src == traySource(tk) && old.cand.size() == EXAM_EPISODES) kept++; else todo.push_back(q); } tasks = todo; }
    std::stable_sort(tasks.begin(), tasks.end(), [](const Task& a, const Task& b) { return a.turn < b.turn; });      // primero una corrida de cada casilla: así la app sirve desde temprano
    if (most && tasks.size() > most) tasks.resize(most);
    std::printf("%zu corridas por simular, %zu ya guardadas, %d hilos\n", tasks.size(), kept, threads); std::fflush(stdout);
    std::atomic<size_t> next{0}, done{0}; std::atomic<int> bad{0}, off{0}; std::mutex mu; std::vector<std::thread> pool; const auto t0 = std::chrono::steady_clock::now();
    for (int k = 0; k < threads; k++) pool.emplace_back([&]() {
        for (size_t i = next++; i < tasks.size(); i = next++) {
            const Task& q = tasks[i]; const StoryTrack tk = Tabla::track(q.run); Run run; neat::Genome g; std::string e; bool ok = Story::openTrack(dir, tk, run, g, e); Trajectory tr; const auto a = std::chrono::steady_clock::now();
            if (ok) { tr = replayExam(run, g, root, {}, q.robot == "idp"); ok = tr.ok; e = tr.error; }
            if (ok) ok = saveTray(dir + "/" + tk.tray, tk, tr, e);
            const double sec = std::chrono::duration<double>(std::chrono::steady_clock::now() - a).count(), all_s = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            const Units u = unitsFor(run.env); double m = 0; for (double v : tr.cand) m += v / tr.cand.size() / u.div;
            const bool differs = ok && std::fabs(m - q.run.value) > std::max(0.02, 0.005 * std::fabs(q.run.value)); off += differs; bad += !ok; const size_t n = ++done;
            std::lock_guard<std::mutex> lk(mu);
            if (!ok) std::printf("ERROR %s: %s\n", q.run.dir.c_str(), e.c_str()); else std::printf("%5zu/%zu %6.0f s  %-52s media %6.2f  examen %6.2f %s  (%.1f s)%s\n", n, tasks.size(), all_s, q.run.dir.c_str(), m, q.run.value, u.unit.c_str(), sec, differs ? "  DISTINTO" : "");
            std::fflush(stdout);
        }
    });
    for (auto& th : pool) th.join();
    std::printf("%zu simuladas, %d con error, %d con la media distinta de la del cluster\n", done.load(), bad.load(), off.load());
    return bad ? 1 : 0;
}
