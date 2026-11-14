#include "library.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <set>
#include <sstream>
#include <thread>
#include <unistd.h>
#include "json.hpp"
#include "proc.hpp"

namespace fs = std::filesystem;

namespace evoviz {

double nowUnix() { return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count(); }

std::string humanBytes(double b) {
    char s[32];
    if (b < 1024.0 * 1024.0) std::snprintf(s, sizeof s, "%.0f KB", std::max(1.0, b / 1024.0));
    else if (b < 1024.0 * 1024.0 * 1024.0) std::snprintf(s, sizeof s, b < 10.0 * 1024 * 1024 ? "%.1f MB" : "%.0f MB", b / (1024.0 * 1024.0));
    else if (b < 1024.0 * 1024.0 * 1024.0 * 1024.0) std::snprintf(s, sizeof s, b < 100.0 * 1024 * 1024 * 1024 ? "%.2f GB" : "%.0f GB", b / (1024.0 * 1024.0 * 1024.0));
    else std::snprintf(s, sizeof s, "%.2f TB", b / (1024.0 * 1024.0 * 1024.0 * 1024.0));
    return s;
}

std::string humanAgo(double s) {
    char b[48];
    if (s < 90) return "hace un momento";
    if (s < 3600) std::snprintf(b, sizeof b, "hace %d min", static_cast<int>(s / 60));
    else if (s < 48 * 3600) std::snprintf(b, sizeof b, "hace %d h", static_cast<int>(s / 3600));
    else std::snprintf(b, sizeof b, "hace %d días", static_cast<int>(s / 86400));
    return b;
}

std::string humanDuration(double s) {
    char b[48];
    if (s < 0) return "-";
    if (s < 60) std::snprintf(b, sizeof b, "%d s", static_cast<int>(s));
    else if (s < 3600) std::snprintf(b, sizeof b, "%d min", static_cast<int>(s / 60));
    else if (s < 86400) std::snprintf(b, sizeof b, "%d h %02d min", static_cast<int>(s / 3600), static_cast<int>(std::fmod(s, 3600) / 60));
    else std::snprintf(b, sizeof b, "%d d %d h", static_cast<int>(s / 86400), static_cast<int>(std::fmod(s, 86400) / 3600));
    return b;
}

static std::string lower(std::string s) { for (auto& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c))); return s; }

std::string friendlyError(const std::string& raw) {
    const std::string r = lower(raw);
    auto has = [&](const char* k) { return r.find(k) != std::string::npos; };
    if (has("permission denied")) return "Este equipo no está autorizado en la máquina: falta copiar la llave SSH (ver Máquinas, \"Configurar acceso\").";
    if (has("could not resolve hostname") || has("name or service not known")) return "No se encuentra la máquina: revisa el nombre o si la VPN está conectada.";
    if (has("timed out") || has("no route to host") || has("network is unreachable")) return "La máquina no responde: revisa la red o la VPN.";
    if (has("connection refused")) return "La máquina rechazó la conexión (revisa el puerto SSH).";
    if (has("host key verification failed")) return "La identidad de la máquina no está confirmada: conéctate una vez por terminal para aceptarla.";
    if (has("runs-missing") || (has("no such file or directory") && (has("cd:") || has("evoviz_pack")))) return "No se encontró la carpeta del proyecto en la máquina: revisa la ruta en Máquinas.";
    if (has("python") && (has("not found") || has("no se pudo ejecutar"))) return "La máquina no tiene python3 disponible.";
    if (has("rsync") && (has("not found") || has("no se pudo ejecutar"))) return "Falta rsync (en este equipo o en la máquina).";
    if (has("ssh: no se pudo ejecutar")) return "Este equipo no tiene el programa ssh instalado.";
    std::string last;
    std::istringstream ss(raw); std::string line;
    while (std::getline(ss, line)) if (!line.empty()) last = line;
    return last.empty() ? "falló sin mensaje" : last;
}

// ---------------------------------------------------------------- archivos y rutas

static std::string readFile(const fs::path& p) {
    std::ifstream f(p, std::ios::binary); std::ostringstream ss; ss << f.rdbuf(); return ss.str();
}

static bool writeFile(const fs::path& p, const std::string& s) {
    std::error_code ec; fs::create_directories(p.parent_path(), ec);
    fs::path tmp = p; tmp += ".tmp";
    { std::ofstream f(tmp, std::ios::binary); if (!f) return false; f << s; }
    fs::rename(tmp, p, ec);
    return !ec;
}

static std::string expandHome(const std::string& p) {
    if (!p.empty() && p[0] == '~') { const char* h = std::getenv("HOME"); return std::string(h ? h : "") + p.substr(1); }
    return p;
}

static std::string hostName() { char b[256] = {0}; gethostname(b, sizeof b - 1); std::string h = b; auto k = h.find('.'); return k == std::string::npos ? h : h.substr(0, k); }

struct JobQueues { std::mutex mu; std::map<std::string, std::deque<std::shared_ptr<Job>>> q; std::set<std::string> active; };

Library::Library() : queues(std::make_shared<JobQueues>()) {}

Machine* Library::machine(const std::string& name) { for (auto& m : machines) if (m.name == name) return &m; return nullptr; }
const Machine* Library::machine(const std::string& name) const { for (auto& m : machines) if (m.name == name) return &m; return nullptr; }

std::string Library::libraryDir(const Machine& m) const {
    if (m.kind == "local") return expandHome(m.root) + "/evoviz_data";
    return home + "/library/" + m.name;
}

void Library::init(const std::string& root) {
    app_root = root;
    if (const char* h = std::getenv("EVOVIZ_HOME")) home = h;
    else if (const char* x = std::getenv("XDG_DATA_HOME")) home = std::string(x) + "/evoviz";
    else home = expandHome("~/.local/share/evoviz");
    std::error_code ec; fs::create_directories(home + "/ssh", ec);
    std::string err; Json j = Json::parse(readFile(home + "/settings.json"), &err);
    machines.clear();
    if (j.isObj()) {
        ui_scale = static_cast<float>(j["ui_scale"].num(1.0));
        for (auto& m : j["machines"].a) {
            Machine x; x.name = m["name"].str(); x.kind = m["kind"].str("ssh"); x.host = m["host"].str(); x.user = m["user"].str(); x.port = m["port"].i(0);
            x.root = m["root"].str("~/aoSNN/neat-snn"); x.runs_dir = m["runs_dir"].str("runs_cluster"); x.python = m["python"].str("python3"); x.enabled = m["enabled"].boolean(true);
            if (!x.name.empty()) machines.push_back(x);
        }
        for (auto& kv : j["prefs"].o) prefs[kv.first] = kv.second.str();
    } else {
        // Primera vez: este equipo (si tiene corridas) y los dos clusters del proyecto
        const std::string me = hostName();
        if (fs::is_directory(fs::path(app_root) / "runs_cluster")) {
            Machine x; x.name = (me == "mullo" || me == "xi") ? me : "este equipo"; x.kind = "local"; x.root = app_root; machines.push_back(x);
        }
        for (const char* n : {"mullo", "xi"}) if (me != n) { Machine x; x.name = n; x.host = n; machines.push_back(x); }
        saveSettings();
    }
    reloadAll();
}

void Library::saveSettings() const {
    Json j = Json::object(); j.set("ui_scale", static_cast<double>(ui_scale));
    Json ms = Json::array();
    for (auto& m : machines) {
        Json x = Json::object();
        x.set("name", m.name).set("kind", m.kind).set("host", m.host).set("user", m.user).set("port", m.port).set("root", m.root)
         .set("runs_dir", m.runs_dir).set("python", m.python).set("enabled", m.enabled);
        ms.push(x);
    }
    j.set("machines", ms);
    Json p = Json::object(); for (auto& kv : prefs) p.set(kv.first, kv.second);
    j.set("prefs", p);
    writeFile(home + "/settings.json", j.dump(2) + "\n");
}

// ---------------------------------------------------------------- catálogo

static std::vector<double> numList(const Json& j) { std::vector<double> v; v.reserve(j.a.size()); for (auto& x : j.a) v.push_back(x.type == Json::Num ? x.n : NAN); return v; }
static std::vector<int> intList(const Json& j) { std::vector<int> v; v.reserve(j.a.size()); for (auto& x : j.a) v.push_back(x.i(-1)); return v; }
static std::vector<std::string> strList(const Json& j) { std::vector<std::string> v; for (auto& x : j.a) v.push_back(x.str()); return v; }

static Catalog parseCatalog(const std::string& text, const std::string& machine) {
    Catalog c; c.machine = machine;
    if (text.empty()) { c.error = "sin catálogo todavía: pulsa Actualizar"; return c; }
    std::string err; Json j = Json::parse(text, &err);
    if (!j.isObj()) { c.error = "catálogo ilegible: " + err; return c; }
    c.generated = j["generated"].num(); c.runs_root = j["runs_root"].str();
    for (auto& f : j["folders"].a) {
        FolderInfo fi; fi.machine = machine;
        fi.name = f["name"].str(); fi.study = f["study"].str(); fi.envs = strList(f["envs"]); fi.robots = strList(f["robots"]); fi.conds = strList(f["conds"]);
        fi.seeds = intList(f["seeds"]); fi.ckpt_gens = intList(f["ckpt_gens"]); fi.gens = f["gens"].i(); fi.n_runs = f["n_runs"].i(); fi.n_done = f["n_done"].i();
        fi.n_running = f["n_running"].i(); fi.n_stalled = f["n_stalled"].i(); fi.expected = f["expected"].i(); fi.progress = f["progress"].num();
        fi.rate_h = f["rate_h"].num(); fi.eta_s = f["eta_s"].num(-1); fi.last_activity = f["last_activity"].num(); fi.est_bytes = f["est_bytes"].num();
        fi.consolidated = f["final"].boolean();
        if (f["packed"].isObj()) { fi.packed = true; fi.packed_bytes = f["packed"]["bytes"].num(); fi.packed_at = f["packed"]["at"].num(); }
        for (auto& kv : f["pheno"].o) fi.pheno[kv.first] = kv.second.str();
        for (auto& ekv : f["cells"].o) for (auto& ckv : ekv.second.o) {
            const Json& x = ckv.second; Cell cell;
            cell.seeds = intList(x["seeds"]); cell.gen = intList(x["gen"]); cell.neurons = intList(x["neurons"]); cell.conns = intList(x["conns"]);
            cell.state = x["state"].str(); cell.exam = numList(x["exam"]); cell.train = numList(x["train"]); cell.heldout = numList(x["heldout"]);
            cell.curve_g = intList(x["curve"]["g"]); cell.curve_mean = numList(x["curve"]["mean"]); cell.curve_lo = numList(x["curve"]["lo"]); cell.curve_hi = numList(x["curve"]["hi"]);
            fi.cells[ekv.first][ckv.first] = std::move(cell);
        }
        c.folders.push_back(std::move(fi));
    }
    for (auto& o : j["optuna"].a) {
        OptunaInfo oi; oi.machine = machine; oi.name = o["name"].str(); oi.study = o["study"].str(); oi.direction = o["direction"].str("MAXIMIZE"); oi.error = o["error"].str();
        oi.target = o["target"].i(); oi.done = o["done"].i(); oi.best = o["best"].isNull() ? -1 : o["best"].i(); oi.ops = strList(o["ops"]);
        oi.rate_h = o["rate_h"].num(); oi.eta_s = o["eta_s"].num(-1); oi.last_activity = o["last_activity"].num();
        for (auto& kv : o["states"].o) oi.states[kv.first] = kv.second.i();
        for (auto& t : o["trials"].a) {
            OptunaTrial tr; tr.n = t["n"].i(); tr.state = t["state"].str(); tr.has_value = t["value"].type == Json::Num; tr.value = t["value"].num();
            tr.t0 = t["t0"].num(); tr.t1 = t["t1"].num(); tr.rates = numList(t["rates"]);
            for (auto& p : t["inter"].a) tr.inter.push_back({p.at(0).i(), p.at(1).num()});
            oi.trials.push_back(std::move(tr));
        }
        c.optuna.push_back(std::move(oi));
    }
    for (auto& s : j["studies"].a) {
        StudyInfo si; si.machine = machine; si.id = s["id"].str(); si.title = s["title"].str(); si.phase = s["phase"].str(); si.desc = s["desc"].str();
        si.ref = s["ref"].str(); si.kind = s["kind"].str("campaign"); si.order = s["order"].i();
        c.studies.push_back(si);
    }
    auto studyIndex = [&](const std::string& id) {
        for (size_t i = 0; i < c.studies.size(); i++) if (c.studies[i].id == id) return i;
        StudyInfo si; si.machine = machine; si.id = id; si.title = id; si.phase = "Archivo"; si.order = 5000; si.kind = "campaign"; c.studies.push_back(si);
        return c.studies.size() - 1;
    };
    for (size_t i = 0; i < c.folders.size(); i++) c.studies[studyIndex(c.folders[i].study)].folders.push_back(static_cast<int>(i));
    for (size_t i = 0; i < c.optuna.size(); i++) c.studies[studyIndex(c.optuna[i].study)].optuna.push_back(static_cast<int>(i));
    for (auto& st : c.studies) std::stable_partition(st.folders.begin(), st.folders.end(), [&](int i) { return c.folders[i].consolidated; });   // lo consolidado, primero
    std::stable_sort(c.studies.begin(), c.studies.end(), [](const StudyInfo& a, const StudyInfo& b) { return a.order < b.order; });
    const Json& st = j["status"]; MachineStatus& ms = c.status;
    ms.hostname = st["hostname"].str(); ms.user = st["user"].str(); ms.time = st["time"].num(); ms.ncpu = st["ncpu"].i(); ms.procs = st["procs"].i(); ms.threads = st["threads"].i();
    ms.load = numList(st["load"]); ms.disk_free = st["disk_free"].num(); ms.disk_total = st["disk_total"].num(); ms.tmux = strList(st["tmux"]); ms.has_slurm = st["has_slurm"].boolean();
    for (auto& s : st["slurm"].a) { SlurmJob sj; sj.name = s["name"].str(); sj.partition = s["partition"].str(); sj.reason = s["reason"].str(); sj.running = s["running"].i(); sj.pending = s["pending"].i(); sj.other = s["other"].i(); ms.slurm.push_back(sj); }
    c.ok = true;
    return c;
}

void Library::reloadCatalog(const std::string& name) {
    const Machine* m = machine(name);
    if (!m) { catalogs.erase(name); return; }
    const std::string lib = libraryDir(*m);
    Catalog c = parseCatalog(readFile(lib + "/catalog.json"), name);
    for (auto& f : c.folders) {
        const fs::path pk = fs::path(lib) / "campaigns" / f.name;
        std::error_code ec;
        if (fs::exists(pk / "manifest.json", ec)) {
            Json man = Json::parse(readFile(pk / "manifest.json"));
            f.local = true; f.local_bytes = man["bytes"].num(); f.local_src_activity = man["src_activity"].num(); f.local_path = pk.string();
        } else if (m->kind == "local") {
            f.local = true; f.local_bytes = 0; f.local_src_activity = f.last_activity; f.local_path = expandHome(m->root) + "/" + m->runs_dir + "/" + f.name;
        }
    }
    catalogs[name] = std::move(c);
}

void Library::reloadAll() {
    catalogs.clear();
    for (auto& m : machines) if (m.enabled) reloadCatalog(m.name);
}

std::string Library::campaignPath(const std::string& mname, const std::string& folder) const {
    auto it = catalogs.find(mname); if (it == catalogs.end()) return "";
    const FolderInfo* f = it->second.folder(folder);
    return f && f->local ? f->local_path : "";
}

double Library::localBytes() const {
    double b = 0;
    for (auto& kv : catalogs) for (auto& f : kv.second.folders) b += f.local_bytes;
    return b;
}

// ---------------------------------------------------------------- trabajos

static std::string joinArgs(const std::vector<std::string>& v) { std::string s; for (auto& a : v) { if (!s.empty()) s += ' '; s += a.find(' ') == std::string::npos ? a : shellQuote(a); } return s; }

static std::vector<std::string> sshBase(const std::string& home, const Machine& m) {
    const char* prog = std::getenv("EVOVIZ_SSH");
    std::vector<std::string> v = {prog && *prog ? prog : "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=12", "-o", "ServerAliveInterval=20",
                                  "-o", "StrictHostKeyChecking=accept-new"};
    // Reutilizar la conexión entre comandos (más rápido). El socket necesita una ruta corta y sin espacios.
    std::vector<std::string> dirs;
    if (const char* x = std::getenv("XDG_RUNTIME_DIR")) dirs.push_back(std::string(x) + "/evoviz");
    dirs.push_back(home + "/ssh");
    for (auto& d : dirs) {
        std::error_code ec; fs::create_directories(d, ec);
        if (ec || d.find(' ') != std::string::npos || d.size() + 45 > 100) continue;
        v.insert(v.end(), {"-o", "ControlMaster=auto", "-o", "ControlPath=" + d + "/cm-%C", "-o", "ControlPersist=120"});
        break;
    }
    if (m.port > 0) { v.push_back("-p"); v.push_back(std::to_string(m.port)); }
    return v;
}

// Ejecuta un paso del trabajo. Interpreta el avance del empaquetador (@progress i n texto) y de rsync (--info=progress2).
// Devuelve false (y deja el estado del trabajo en Failed / Cancelled) si el paso no termina bien.
static bool runStep(Job& job, const std::string& label, const std::vector<std::string>& argv, const std::string& cwd, float p0, float p1,
                    std::vector<std::string>* output = nullptr) {
    job.setStep(label); job.addLog("$ " + joinArgs(argv));
    if (p0 >= 0) job.progress = p0;
    std::vector<std::string> out;
    const int rc = runProcess(argv, [&](const std::string& line) {
        if (line.rfind("@progress ", 0) == 0) {
            int i = 0, n = 0, used = 0;
            if (std::sscanf(line.c_str(), "@progress %d %d %n", &i, &n, &used) >= 2 && n > 0) {
                if (p0 >= 0) job.progress = p0 + (p1 - p0) * std::min(1.f, static_cast<float>(i) / n);
                job.setStep(label + " · " + std::to_string(i) + "/" + std::to_string(n));
            }
            return;
        }
        const size_t pc = line.find('%');
        if (pc != std::string::npos && line.find("/s") != std::string::npos) {            // avance de rsync
            size_t a = pc; while (a > 0 && (std::isdigit(static_cast<unsigned char>(line[a - 1])))) a--;
            const float pct = static_cast<float>(std::atof(line.substr(a, pc - a).c_str())) / 100.f;
            if (p0 >= 0) job.progress = p0 + (p1 - p0) * std::max(0.f, std::min(1.f, pct));
            std::istringstream ss(line); std::string tok, speed; while (ss >> tok) if (tok.size() > 2 && tok.compare(tok.size() - 2, 2, "/s") == 0) speed = tok;
            job.setStep(label + " · " + std::to_string(static_cast<int>(pct * 100)) + " %" + (speed.empty() ? "" : " · " + speed));
            return;
        }
        out.push_back(line); job.addLog(line);
    }, &job.cancel, cwd);
    if (output) *output = out;
    if (rc == -2) { job.state = Job::Cancelled; job.setError("cancelado"); return false; }
    if (rc != 0) {
        std::string err; const size_t from = out.size() > 6 ? out.size() - 6 : 0;
        for (size_t i = from; i < out.size(); i++) err += out[i] + "\n";
        job.setError(err.empty() ? "el paso \"" + label + "\" falló (código " + std::to_string(rc) + ")" : err);
        job.state = Job::Failed; return false;
    }
    if (p1 >= 0) job.progress = p1;
    return true;
}

// Resultado del empaquetador: última línea JSON de la salida
static Json packerResult(const std::vector<std::string>& out) {
    for (auto it = out.rbegin(); it != out.rend(); ++it) if (!it->empty() && it->front() == '{') return Json::parse(*it);
    return Json();
}

std::shared_ptr<Job> Library::enqueue(const std::string& kind, const std::string& mname, const std::string& title, const std::vector<std::string>& folders) {
    auto job = std::make_shared<Job>();
    job->id = next_id++; job->kind = kind; job->machine = mname; job->title = title; job->folders = folders;
    jobs.push_back(job);
    while (jobs.size() > 80 && jobs.front()->finished()) jobs.erase(jobs.begin());
    return job;
}

static void startWorker(const std::shared_ptr<JobQueues>& qs, const std::string& mname, const std::shared_ptr<Job>& job) {
    std::lock_guard<std::mutex> l(qs->mu);
    qs->q[mname].push_back(job);
    if (qs->active.count(mname)) return;
    qs->active.insert(mname);
    std::thread([qs, mname]() {
        while (true) {
            std::shared_ptr<Job> j;
            { std::lock_guard<std::mutex> l2(qs->mu); auto& q = qs->q[mname]; if (q.empty()) { qs->active.erase(mname); return; } j = q.front(); q.pop_front(); }
            j->t_start = nowUnix();
            if (j->cancel) { j->state = Job::Cancelled; j->t_end = nowUnix(); continue; }
            j->state = Job::Running;
            try { j->work(*j); } catch (const std::exception& e) { j->setError(e.what()); j->state = Job::Failed; }
            j->t_end = nowUnix();
            if (j->state == Job::Running) j->state = Job::Ok;
        }
    }).detach();
}

// Sube el empaquetador y sus reglas a la máquina (así no depende de qué versión del repositorio tenga allá)
static bool pushTool(Job& job, const Machine& m, const std::string& home, const std::string& /*app_root*/, float p0, float p1) {
    auto ssh = sshBase(home, m);
    auto a = ssh; a.push_back(m.dest()); a.push_back("mkdir -p " + m.root + "/evoviz_data/.tool");
    if (!runStep(job, "conectando con " + m.name, a, "", p0, (p0 + p1) / 2)) return false;
    std::vector<std::string> r = {"rsync", "-az", "-e", joinArgs(ssh), std::string(EVOVIZ_DIR) + "/tools/evoviz_pack.py", std::string(EVOVIZ_DIR) + "/tools/catalog_rules.json",
                                  m.dest() + ":" + m.root + "/evoviz_data/.tool/"};
    return runStep(job, "preparando " + m.name, r, "", (p0 + p1) / 2, p1);
}

std::shared_ptr<Job> Library::test(const std::string& mname) {
    const Machine* mp = machine(mname); if (!mp) return nullptr;
    auto job = enqueue("test", mname, "Probar conexión con " + mname, {});
    const Machine m = *mp; const std::string h = home;
    job->work = [m, h](Job& j) {
        std::vector<std::string> out;
        if (m.kind == "local") {
            const std::string root = expandHome(m.root);
            if (!fs::is_directory(root + "/" + m.runs_dir)) { j.setError("runs-missing: no existe " + root + "/" + m.runs_dir); j.state = Job::Failed; return; }
            if (!runStep(j, "probando python", {m.python, "-V"}, "", -1, -1, &out)) return;
            j.setStep("carpeta local disponible"); return;
        }
        auto a = sshBase(h, m); a.push_back(m.dest());
        a.push_back("echo evoviz-ok; hostname; " + m.python + " -V 2>&1; if [ -d " + m.root + "/" + m.runs_dir + " ]; then echo runs-ok; else echo runs-missing; fi");
        if (!runStep(j, "conectando con " + m.name, a, "", -1, -1, &out)) return;
        bool ok = false, runs = false, py = false; std::string host;
        for (size_t i = 0; i < out.size(); i++) { if (out[i] == "evoviz-ok") { ok = true; if (i + 1 < out.size()) host = out[i + 1]; } if (out[i] == "runs-ok") runs = true; if (out[i].rfind("Python 3", 0) == 0) py = true; }
        if (!ok) { j.setError("la máquina respondió algo inesperado"); j.state = Job::Failed; return; }
        if (!py) { j.setError("python3 not found en " + m.name); j.state = Job::Failed; return; }
        if (!runs) { j.setError("runs-missing: no existe " + m.root + "/" + m.runs_dir + " en " + m.name); j.state = Job::Failed; return; }
        j.setStep("conexión correcta (" + host + ")");
    };
    startWorker(queues, mname, job);
    return job;
}

std::shared_ptr<Job> Library::refresh(const std::string& mname) {
    const Machine* mp = machine(mname); if (!mp) return nullptr;
    for (auto& j : jobs) if (!j->finished() && j->kind == "refresh" && j->machine == mname) return j;     // ya hay uno pendiente
    auto job = enqueue("refresh", mname, "Actualizar " + mname, {});
    const Machine m = *mp; const std::string h = home, root = app_root, lib = libraryDir(m);
    job->work = [m, h, root, lib](Job& j) {
        std::vector<std::string> out;
        if (m.kind == "local") {
            const std::string r = expandHome(m.root);
            if (!runStep(j, "leyendo campañas", {m.python, std::string(EVOVIZ_DIR) + "/tools/evoviz_pack.py", "scan", "--runs", m.runs_dir, "--out", "evoviz_data", "--machine", m.name}, r, 0.05f, 1.f, &out)) return;
        } else {
            if (!pushTool(j, m, h, root, 0.02f, 0.2f)) return;
            auto a = sshBase(h, m); a.push_back(m.dest());
            a.push_back("cd " + m.root + " && " + m.python + " evoviz_data/.tool/evoviz_pack.py scan --runs " + shellQuote(m.runs_dir) + " --out evoviz_data --machine " + shellQuote(m.name));
            if (!runStep(j, "leyendo campañas en " + m.name, a, "", 0.2f, 0.85f, &out)) return;
            std::error_code ec; fs::create_directories(lib, ec);
            std::vector<std::string> r = {"rsync", "-az", "-e", joinArgs(sshBase(h, m)), m.dest() + ":" + m.root + "/evoviz_data/catalog.json", lib + "/catalog.json"};
            if (!runStep(j, "trayendo el catálogo", r, "", 0.85f, 1.f)) return;
        }
        Json res = packerResult(out);
        if (res.isObj() && !res["ok"].boolean(true)) { j.setError(res["error"].str("el empaquetador falló")); j.state = Job::Failed; return; }
        j.setStep(res.isObj() ? std::to_string(res["folders"].i()) + " campañas, " + std::to_string(res["runs"].i()) + " corridas" : "catálogo actualizado");
    };
    startWorker(queues, mname, job);
    return job;
}

std::shared_ptr<Job> Library::download(const std::string& mname, const std::vector<std::string>& folders) {
    const Machine* mp = machine(mname); if (!mp || folders.empty()) return nullptr;
    auto job = enqueue("download", mname, folders.size() == 1 ? "Descargar " + folders[0] : "Descargar " + std::to_string(folders.size()) + " campañas de " + mname, folders);
    const Machine m = *mp; const std::string h = home, root = app_root, lib = libraryDir(m);
    job->work = [m, h, root, lib, folders](Job& j) {
        std::vector<std::string> out; std::string list;
        for (auto& f : folders) list += " " + shellQuote(f);
        if (m.kind == "local") {
            std::vector<std::string> a = {m.python, std::string(EVOVIZ_DIR) + "/tools/evoviz_pack.py", "pack", "--runs", m.runs_dir, "--out", "evoviz_data"};
            a.insert(a.end(), folders.begin(), folders.end());
            if (!runStep(j, "preparando", a, expandHome(m.root), 0.02f, 1.f, &out)) return;
        } else {
            if (!pushTool(j, m, h, root, 0.f, 0.04f)) return;
            auto a = sshBase(h, m); a.push_back(m.dest());
            a.push_back("cd " + m.root + " && " + m.python + " evoviz_data/.tool/evoviz_pack.py pack --runs " + shellQuote(m.runs_dir) + " --out evoviz_data" + list);
            if (!runStep(j, "empaquetando en " + m.name, a, "", 0.04f, 0.4f, &out)) return;
            for (size_t k = 0; k < folders.size(); k++) {
                const std::string dst = lib + "/campaigns/" + folders[k];
                std::error_code ec; fs::create_directories(dst, ec);
                std::vector<std::string> r = {"rsync", "-az", "--delete", "--exclude=.sig", "--info=progress2", "-e", joinArgs(sshBase(h, m)),
                                              m.dest() + ":" + m.root + "/evoviz_data/campaigns/" + folders[k] + "/", dst + "/"};
                const float p0 = 0.4f + 0.6f * k / folders.size(), p1 = 0.4f + 0.6f * (k + 1) / folders.size();
                if (!runStep(j, "descargando " + folders[k], r, "", p0, p1)) return;
            }
        }
        Json res = packerResult(out);
        if (res.isObj() && !res["ok"].boolean(true)) { j.setError(res["errors"].size() ? res["errors"].at(0).str() : "el empaquetador falló"); j.state = Job::Failed; return; }
        j.setStep(folders.size() == 1 ? folders[0] + " lista" : std::to_string(folders.size()) + " campañas listas");
    };
    startWorker(queues, mname, job);
    return job;
}

std::shared_ptr<Job> Library::removeLocal(const std::string& mname, const std::string& folder) {
    const Machine* mp = machine(mname); if (!mp) return nullptr;
    auto job = enqueue("remove", mname, "Quitar " + folder + " de este equipo", {folder});
    const std::string base = libraryDir(*mp) + "/campaigns/";
    job->work = [base, folder](Job& j) {
        if (folder.empty() || folder.find('/') != std::string::npos || folder.find("..") != std::string::npos) { j.setError("nombre de carpeta inválido"); j.state = Job::Failed; return; }
        std::error_code ec; fs::remove_all(base + folder, ec);
        if (ec) { j.setError(ec.message()); j.state = Job::Failed; return; }
        j.setStep(folder + " quitada");
    };
    startWorker(queues, mname, job);
    return job;
}

void Library::refreshAll() { for (auto& m : machines) if (m.enabled) refresh(m.name); }

std::shared_ptr<Job> Library::activeJob(const std::string& mname) const {
    for (auto& j : jobs) if (j->state.load() == Job::Running && (mname.empty() || j->machine == mname)) return j;
    for (auto& j : jobs) if (j->state.load() == Job::Queued && (mname.empty() || j->machine == mname)) return j;
    return nullptr;
}

std::shared_ptr<Job> Library::jobFor(const std::string& mname, const std::string& folder) const {
    for (auto& j : jobs) if (!j->finished() && j->machine == mname && (j->kind == "download" || j->kind == "remove") && std::find(j->folders.begin(), j->folders.end(), folder) != j->folders.end()) return j;
    return nullptr;
}

bool Library::busy() const { for (auto& j : jobs) if (!j->finished()) return true; return false; }

std::vector<std::shared_ptr<Job>> Library::poll() {
    std::vector<std::shared_ptr<Job>> done;
    for (auto& j : jobs) {
        if (!j->finished() || j->handled) continue;
        j->handled = true;
        if (j->kind != "test") reloadCatalog(j->machine);
        done.push_back(j);
    }
    return done;
}

} // namespace evoviz
