// Prueba sin pantalla de la biblioteca: evoviz_lib <status|refresh|download|remove|test> [máquina] [carpetas...]
// Usa EVOVIZ_HOME como carpeta de datos (por defecto ~/.local/share/evoviz).
#include <chrono>
#include <cstdio>
#include <thread>
#include "library.hpp"
using namespace evoviz;

static int wait(Library& lib, const std::shared_ptr<Job>& j) {
    if (!j) { std::printf("máquina desconocida\n"); return 1; }
    std::string last;
    while (!j->finished()) {
        std::string s = j->step(); float p = j->progress.load();
        if (s != last) { std::printf("  [%3.0f %%] %s\n", p < 0 ? 0.f : 100 * p, s.c_str()); last = s; }
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
    lib.poll();
    std::printf("%s: %s%s\n", j->title.c_str(), j->state == Job::Ok ? "OK · " : j->state == Job::Cancelled ? "cancelado · " : "FALLÓ · ", j->state == Job::Ok ? j->step().c_str() : friendlyError(j->error()).c_str());
    if (j->state != Job::Ok) std::printf("--- salida ---\n%s\n", j->error().c_str());
    return j->state == Job::Ok ? 0 : 1;
}

int main(int argc, char** argv) {
    Library lib; lib.init(EVOVIZ_ROOT);
    std::string cmd = argc > 1 ? argv[1] : "status", m = argc > 2 ? argv[2] : "";
    if (cmd == "refresh") return wait(lib, lib.refresh(m));
    if (cmd == "test") return wait(lib, lib.test(m));
    if (cmd == "remove") return wait(lib, lib.removeLocal(m, argc > 3 ? argv[3] : ""));
    if (cmd == "download") { std::vector<std::string> f; for (int i = 3; i < argc; i++) f.push_back(argv[i]); return wait(lib, lib.download(m, f)); }
    std::printf("datos en %s\n", lib.home.c_str());
    for (auto& mc : lib.machines) {
        std::printf("máquina %-12s %-5s %s%s%s\n", mc.name.c_str(), mc.kind.c_str(), mc.kind == "ssh" ? (mc.dest() + ":").c_str() : "", mc.root.c_str(), mc.enabled ? "" : " (desactivada)");
        auto it = lib.catalogs.find(mc.name); if (it == lib.catalogs.end()) continue;
        const Catalog& c = it->second;
        if (!c.ok) { std::printf("   %s\n", c.error.c_str()); continue; }
        std::printf("   catálogo %s: %zu estudios, %zu carpetas, %zu Optuna; carga %.0f de %d; %d procesos nuestros (%d hebras)\n", humanAgo(nowUnix() - c.generated).c_str(),
                    c.studies.size(), c.folders.size(), c.optuna.size(), c.status.load.empty() ? 0.0 : c.status.load[0], c.status.ncpu, c.status.procs, c.status.threads);
        for (auto& s : c.studies) {
            int runs = 0, done = 0, local = 0; for (int i : s.folders) { runs += c.folders[i].n_runs; done += c.folders[i].n_done; local += c.folders[i].local; }
            std::printf("   %-28s %-48s carpetas %3zu (%d aquí)  corridas %5d/%5d  optuna %zu\n", s.phase.c_str(), s.title.c_str(), s.folders.size(), local, done, runs, s.optuna.size());
        }
    }
    return 0;
}
