// evoviz: biblioteca de campañas. Une tres cosas:
//   1. el catálogo que arma evoviz/tools/evoviz_pack.py en cada máquina (qué campañas hay, cómo van, sus resultados),
//   2. la copia local de las campañas descargadas (paquetes livianos) y
//   3. la conexión: sube el empaquetador, lo ejecuta por SSH y trae los datos con rsync, con avance y cancelación.
// Sin dependencias gráficas. Todo lo remoto corre en hilos; la interfaz sólo llama a poll() una vez por cuadro.
#pragma once
#include <atomic>
#include <deque>
#include <functional>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

namespace evoviz {

struct Machine {
    std::string name;
    std::string kind = "ssh";                    // "ssh" (otra máquina) o "local" (carpeta de este equipo)
    std::string host, user; int port = 0;        // destino SSH: alias de ~/.ssh/config o nombre de la máquina
    std::string root = "~/aoSNN/neat-snn";       // carpeta neat-snn en esa máquina
    std::string runs_dir = "runs_cluster";       // dentro de root
    std::string python = "python3";
    bool enabled = true;
    std::string dest() const { return user.empty() ? host : user + "@" + host; }
};

// Resultados de un brazo en un entorno (una entrada por semilla; NAN = no hay dato)
struct Cell {
    std::vector<int> seeds, gen, neurons, conns;
    std::string state;                           // un carácter por semilla: d terminada, r corriendo, s detenida
    std::vector<double> exam, train, heldout;
    std::vector<int> curve_g; std::vector<double> curve_mean, curve_lo, curve_hi;   // curva reservada media por generación
};

struct FolderInfo {
    std::string name, study, machine;
    std::vector<std::string> envs, robots, conds;
    std::vector<int> seeds, ckpt_gens;
    int gens = 0, n_runs = 0, n_done = 0, n_running = 0, n_stalled = 0, expected = 0;
    double progress = 0, rate_h = 0, eta_s = -1, last_activity = 0, est_bytes = 0;
    bool consolidated = false;                                           // configuración consolidada del estudio (reglas del catálogo)
    bool packed = false; double packed_bytes = 0, packed_at = 0;        // paquete en la máquina de origen
    std::map<std::string, std::string> pheno;
    std::map<std::string, std::map<std::string, Cell>> cells;           // entorno -> brazo
    // copia en este equipo
    bool local = false; double local_bytes = 0, local_src_activity = 0; std::string local_path;
    bool outdated() const { return local && last_activity > local_src_activity + 1.0; }
    bool active() const { return n_running > 0; }
    bool complete() const { return expected > 0 && n_done >= expected; }
    const Cell* cell(const std::string& env, const std::string& cond) const {
        auto e = cells.find(env); if (e == cells.end()) return nullptr; auto c = e->second.find(cond); return c == e->second.end() ? nullptr : &c->second;
    }
};

struct OptunaTrial { int n = 0; std::string state; double value = 0, t0 = 0, t1 = 0; bool has_value = false; std::vector<double> rates; std::vector<std::pair<int, double>> inter; };
struct OptunaInfo {
    std::string name, study, machine, direction, error;
    int target = 0, done = 0, best = -1;
    std::map<std::string, int> states;
    std::vector<std::string> ops; std::vector<OptunaTrial> trials;
    double rate_h = 0, eta_s = -1, last_activity = 0;
    int count(const char* st) const { auto it = states.find(st); return it == states.end() ? 0 : it->second; }
    const OptunaTrial* trial(int n) const { for (auto& t : trials) if (t.n == n) return &t; return nullptr; }
};

struct StudyInfo {
    std::string id, title, phase, desc, ref, kind, machine;
    int order = 0;
    std::vector<int> folders, optuna;            // índices en Catalog::folders / Catalog::optuna
};

struct SlurmJob { std::string name, partition, reason; int running = 0, pending = 0, other = 0; };
struct MachineStatus {
    std::string hostname, user; double time = 0; int ncpu = 0, procs = 0, threads = 0;
    std::vector<double> load; double disk_free = 0, disk_total = 0;
    std::vector<std::string> tmux; std::vector<SlurmJob> slurm; bool has_slurm = false;
};

struct Catalog {
    bool ok = false; std::string machine, runs_root, error; double generated = 0;
    std::vector<StudyInfo> studies; std::vector<FolderInfo> folders; std::vector<OptunaInfo> optuna;
    MachineStatus status;
    const FolderInfo* folder(const std::string& name) const { for (auto& f : folders) if (f.name == name) return &f; return nullptr; }
    const StudyInfo* study(const std::string& id) const { for (auto& s : studies) if (s.id == id) return &s; return nullptr; }
};

struct Job {
    enum State { Queued = 0, Running = 1, Ok = 2, Failed = 3, Cancelled = 4 };
    int id = 0; std::string kind, machine, title; std::vector<std::string> folders;   // kind: test | refresh | download | remove
    std::atomic<int> state{Queued};
    std::atomic<float> progress{-1.f};           // -1 = sin porcentaje
    std::atomic<bool> cancel{false};
    double t_start = 0, t_end = 0; bool handled = false;
    void setStep(const std::string& s) { std::lock_guard<std::mutex> l(mu); step_ = s; }
    void addLog(const std::string& s) { std::lock_guard<std::mutex> l(mu); log_.push_back(s); if (log_.size() > 400) log_.pop_front(); }
    void setError(const std::string& s) { std::lock_guard<std::mutex> l(mu); error_ = s; }
    std::string step() { std::lock_guard<std::mutex> l(mu); return step_; }
    std::string error() { std::lock_guard<std::mutex> l(mu); return error_; }
    std::vector<std::string> log() { std::lock_guard<std::mutex> l(mu); return {log_.begin(), log_.end()}; }
    bool finished() const { return state.load() >= Ok; }
    std::function<void(Job&)> work;              // lo que ejecuta el hilo de la máquina
private:
    std::mutex mu; std::string step_, error_; std::deque<std::string> log_;
};

struct JobQueues;   // colas por máquina (compartidas con los hilos de trabajo)

class Library {
public:
    Library();
    // `app_root` = carpeta neat-snn de este equipo (modelos en data/mujoco; las herramientas salen de EVOVIZ_DIR/tools)
    void init(const std::string& app_root);
    std::string home, app_root;
    std::vector<Machine> machines;
    float ui_scale = 1.f;
    std::map<std::string, std::string> prefs;     // preferencias sueltas de la interfaz (última vista, etc.)
    void saveSettings() const;
    Machine* machine(const std::string& name);
    const Machine* machine(const std::string& name) const;

    std::map<std::string, Catalog> catalogs;      // por máquina
    void reloadCatalog(const std::string& machine);
    void reloadAll();
    std::string libraryDir(const Machine& m) const;                       // dónde vive catalog.json y campaigns/ de esa máquina
    std::string campaignPath(const std::string& machine, const std::string& folder) const;   // "" si no está en este equipo
    double localBytes() const;                    // lo que ocupan las descargas

    // Trabajos (devuelven el trabajo encolado)
    std::shared_ptr<Job> test(const std::string& machine);
    std::shared_ptr<Job> refresh(const std::string& machine);
    std::shared_ptr<Job> download(const std::string& machine, const std::vector<std::string>& folders);
    std::shared_ptr<Job> removeLocal(const std::string& machine, const std::string& folder);
    void refreshAll();
    std::vector<std::shared_ptr<Job>> jobs;       // historial, el más nuevo al final
    std::shared_ptr<Job> activeJob(const std::string& machine = "") const;   // el que corre ahora (de esa máquina o de cualquiera)
    std::shared_ptr<Job> jobFor(const std::string& machine, const std::string& folder) const;   // descarga pendiente o en curso de esa carpeta
    bool busy() const;
    // Una vez por cuadro: recarga los catálogos de los trabajos que terminaron. Devuelve los recién terminados.
    std::vector<std::shared_ptr<Job>> poll();

private:
    std::shared_ptr<Job> enqueue(const std::string& kind, const std::string& machine, const std::string& title, const std::vector<std::string>& folders);
    std::shared_ptr<JobQueues> queues;
    int next_id = 1;
};

// Texto corto y accionable para un error de conexión (llave sin autorizar, máquina inalcanzable, ruta inexistente...)
std::string friendlyError(const std::string& raw);
std::string humanBytes(double b);
std::string humanAgo(double seconds);          // "hace 3 min"
std::string humanDuration(double seconds);     // "2 h 10 min"
double nowUnix();

} // namespace evoviz
