#include "campaign.hpp"
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <initializer_list>
#include <map>
#include <mutex>
#include <set>
#include <sstream>
#include <stdexcept>

namespace fs = std::filesystem;

namespace evoviz {

// Tonos de las 8 familias (paleta categórica para fondo oscuro; orden fijo)
static const float HUES[13][3] = {
    {0.224f, 0.529f, 0.898f},   // 0 azul     referencias (clásico, 1/11, tasas fijas)
    {0.851f, 0.349f, 0.149f},   // 1 naranja  MW (pesos multiplicativos)
    {0.098f, 0.620f, 0.439f},   // 2 aqua     FRRMAB
    {0.788f, 0.522f, 0.000f},   // 3 amarillo PM
    {0.835f, 0.318f, 0.506f},   // 4 magenta  RecPM
    {0.000f, 0.514f, 0.000f},   // 5 verde    AP
    {0.565f, 0.522f, 0.914f},   // 6 violeta  AUC-MAB / UCB
    {0.902f, 0.404f, 0.404f},   // 7 rojo     DYTS
    {0.545f, 0.565f, 0.604f},   // 8 gris     otros
    {0.663f, 0.706f, 0.761f},   // 9          mezcla fija       (9 a 12: los mismos colores que en Explicar, Gráficos y Estudio)
    {0.310f, 0.608f, 1.000f},   // 10         mezcla afinada
    {1.000f, 0.541f, 0.239f},   // 11         AOS sin estado
    {0.184f, 0.863f, 0.608f},   // 12         AOS con estado
};
static const char* FAMILY[13] = {"Referencia", "MW", "FRRMAB", "PM", "RecPM", "AP", "AUC-MAB", "DYTS", "Otros", "Mezcla fija", "Mezcla afinada", "AOS sin estado", "AOS con estado"};
static std::map<std::string, std::pair<std::string, int>> g_names;          // brazo -> nombre en palabras y su lugar en la lista
static std::mutex g_names_mx;                                               // también se consulta desde los hilos que leen y simulan
void setArmNames(const std::map<std::string, std::string>& names) {
    std::vector<std::pair<std::string, std::string>> v; for (auto& kv : names) v.push_back({kv.second, kv.first}); std::sort(v.begin(), v.end());
    std::lock_guard<std::mutex> lk(g_names_mx); g_names.clear(); for (size_t i = 0; i < v.size(); i++) g_names[v[i].second] = {v[i].first, static_cast<int>(i)};
}

int armRole(const std::string& n) {
    auto has = [&](const char* q) { return n.find(q) != std::string::npos; };
    auto any = [&](std::initializer_list<const char*> v) { for (auto q : v) if (n.rfind(q, 0) == 0) return true; return false; };
    if (has("AOS con estado") || has("con estado") || any({"Freno", "Timón", "MW con compuerta"})) return 12;
    if (has("AOS sin estado")) return any({"AOS"}) ? 11 : 0;                       // «Al 25 %: la del AOS sin estado» es una mezcla, no un AOS
    if (any({"MW", "AP", "PM", "PPM", "UCB", "AUC-MAB", "F-AUC-MAB", "FRRMAB", "DYTS", "RecPM", "Q-learning", "Mezcla heredada", "Dos islas con", "Dos islas que"})) return 11;
    if (any({"Afinada"})) return 10;
    if (has(", fija") || any({"Uniforme", "Por defecto", "Cargada", "Fija", "NEAT clásico", "Mezcla", "Dos islas, sin", "Según la", "La mitad", "Corriente", "Poisson", "Poblacional"})) return 9;
    return 0;
}
void armRoleColor(int role, float rgb[3]) { for (int k = 0; k < 3; k++) rgb[k] = HUES[role >= 9 && role <= 12 ? role : 9][k]; }

std::string armShort(const std::string& name) {
    static const std::pair<const char*, const char*> R[] = {{", desde la ", " · "}, {" anterior (MW)", " (MW)"}, {" (4 variables)", ""}, {" del primer Optuna, fija", " (primer Optuna)"}};
    std::string s = name; for (auto& r : R) { const auto k = s.find(r.first); if (k != std::string::npos) s.replace(k, std::string(r.first).size(), r.second); }
    return s;
}
std::string opWords(const std::string& c) {
    static const std::map<std::string, std::string> M = {{"perturb_w", "perturbar pesos"}, {"perturb_w_fine", "perturbar pesos, fino"}, {"reassign_w", "reasignar un peso"}, {"add_conn", "agregar conexión"}, {"add_node", "agregar neurona"},
        {"toggle", "activar/desactivar"}, {"flip", "invertir signo"}, {"flip_polarity", "invertir signo"}, {"neuron_type", "cambiar tipo"}, {"i_offset", "corriente base"}, {"tau", "constante tau"}, {"del_conn", "borrar conexión"}, {"del_node", "borrar neurona"}};
    const auto i = M.find(c); return i == M.end() ? c : i->second;
}

ArmStyle armStyle(const std::string& cond) {
    auto starts = [&](const char* p) { return cond.rfind(p, 0) == 0; };
    ArmStyle a; a.label = cond; a.fam = 8;
    struct Known { const char* name; const char* label; int fam, variant; };
    static const Known known[] = {
        {"static", "NEAT clásico", 0, 0}, {"uniform", "1/11", 0, 0}, {"default", "Tasas por defecto", 0, 1}, {"optuna", "Tasas Optuna", 0, 2},
        {"static_tuned", "Clásico afinado", 0, 3}, {"mw_rank_lin", "mw_rank_lin", 1, 0}, {"mw_base", "mw_base", 1, 0}, {"mw", "mw", 1, 0},
        {"frrmab_c1", "frrmab_c1", 2, 0}, {"frrmab_base", "frrmab_base", 2, 0}, {"frrmab_c5", "frrmab_c5", 2, 1}, {"pm", "pm", 3, 0}, {"pm_base", "pm_base", 3, 0},
        {"recpm", "recpm", 4, 0}, {"recpm_base", "recpm_base", 4, 0}, {"ap", "ap", 5, 0}, {"aucmab", "aucmab", 6, 0}, {"faucmab", "faucmab", 6, 1},
        {"dyts", "dyts", 7, 0},
    };
    bool found = false;
    for (auto& k : known) if (cond == k.name) { a.label = k.label; a.fam = k.fam; a.variant = k.variant; found = true; break; }
    if (!found) {
        if (starts("static") || starts("uniform") || starts("default") || starts("optuna")) a.fam = 0;
        else if (starts("mw")) a.fam = 1;
        else if (starts("frrmab")) a.fam = 2;
        else if (starts("pm")) a.fam = 3;
        else if (starts("recpm")) a.fam = 4;
        else if (starts("ap")) a.fam = 5;
        else if (starts("aucmab") || starts("faucmab") || starts("ucb")) a.fam = 6;
        else if (starts("dyts")) a.fam = 7;
        unsigned h = 2166136261u; for (unsigned char c : cond) h = (h ^ c) * 16777619u;
        a.variant = 1 + static_cast<int>(h % 3);                 // 1..3: la variante 0 queda para el brazo base de la familia
    }
    bool named = false; std::pair<std::string, int> nm; { std::lock_guard<std::mutex> lk(g_names_mx); const auto it = g_names.find(cond); if (it != g_names.end()) { named = true; nm = it->second; } }
    if (named) {
        const std::string& n = nm.first; a.label = n; const int f = armRole(n);
        if (f) { a.fam = f; bool plain = f == 10 || n.rfind("Uniforme", 0) == 0 || n.find("desde la uniforme") != std::string::npos; a.variant = plain ? 0 : 1 + nm.second % 3; }
    }
    a.family = FAMILY[a.fam]; a.reference = a.fam == 0 || a.fam == 9 || a.fam == 10;
    // claridad por variante: 0 tono base, 1 más claro, 2 más oscuro, 3 el más claro
    static const float mix[4] = {0.f, 0.38f, -0.28f, 0.62f};
    for (int k = 0; k < 3; k++) {
        const float c = HUES[a.fam][k], m = mix[a.variant & 3];
        a.rgb[k] = m >= 0 ? c + (0.93f - c) * m : c * (1.f + m);
    }
    unsigned h = 0; for (unsigned char c : cond) h = h * 131u + c;
    a.order = a.fam * 100000 + a.variant * 10000 + static_cast<int>(h % 10000);
    if (named) { a.order = (a.fam >= 9 ? a.fam - 9 : 4) * 10000 + nm.second; return a; }
    if (cond == "static" || cond == "uniform") a.order = 0; else if (cond == "default") a.order = 1; else if (cond == "optuna") a.order = 2;
    return a;
}

int armOrder(const std::string& cond) { return armStyle(cond).order; }

Units unitsFor(const std::string& env) {
    auto starts = [&](const char* p) { return env.rfind(p, 0) == 0; };
    // puntos por segundo o por metro: depende de cada cuánto decide la red (_fs<k> = pasos del simulador por decisión)
    const auto p = env.find("_fs"); const int fs = p == std::string::npos ? 0 : std::atoi(env.c_str() + p + 3); auto per = [&](double dt, int usual) { return 1.0 / (dt * (fs > 0 ? fs : usual)); };
    const bool dist = env.find("_h0") != std::string::npos;            // con el premio por mantenerse de pie, el puntaje de Hopper, Walker2d y Ant no es una distancia
    auto body = [&](double div, const char* name) { return dist ? Units{div, "m", name} : Units{1.0, "", name}; };
    if (starts("mjhopper"))      return body(per(0.002, 4), "Hopper");
    if (starts("mjwalker"))      return body(per(0.002, 4), "Walker2d");
    if (starts("mjant"))         return body(per(0.01, 5), "Ant");
    if (starts("mjhalfcheetah")) return {per(0.01, 5), "m", "HalfCheetah"};
    if (starts("mjidp"))         return {9.35 * per(0.01, 5), "s", "Doble péndulo"};
    if (starts("mjip"))          return {per(0.02, 2), "s", "Péndulo simple"};
    if (starts("mjswimmer"))     return {per(0.01, 4), "m", "Swimmer"};
    if ((starts("dpole") && env.find("gruau") == std::string::npos) || starts("popgym_npcp") || starts("popgym_vocp")) return {1.0, "pasos", env};
    return {1.0, "", env};
}

std::string taskName(const std::string& env) {
    static const std::pair<const char*, const char*> base[] = {{"mjidp", "Doble péndulo"}, {"mjhopper", "Hopper"}, {"mjwalker", "Walker2d"}, {"mjant", "Ant"}, {"mjhalfcheetah", "HalfCheetah"}, {"mjswimmer", "Swimmer"},
        {"mjip", "Péndulo simple"}, {"mjreacher", "Reacher"}, {"mjpusher", "Pusher"}, {"dmc_cartpole", "Carro (DeepMind)"}, {"dmc_pointmass", "Masa puntual"}, {"dmc_reacher", "Brazo (DeepMind)"}, {"dmc_ballincup", "Pelota en la copa"},
        {"dpole_nv", "Doble poste"}, {"popgym_npcp1", "Carro, ruido 0.1"}, {"popgym_npcp2", "Carro, ruido 0.2"}, {"popgym_rp4", "Repetir cartas"}, {"popgym_vocp", "Carro sin posición"}, {"popgym_bandit", "Bandido"},
        {"lunar", "Alunizaje"}, {"pendulum", "Péndulo (rl-tools)"}};
    static const std::map<std::string, const char*> word = {{"p", "sin velocidades"}, {"v", "sólo velocidades"}, {"np", "posición con ruido"}, {"c", "con fuerzas de contacto"}, {"bk", "hacia atrás"}, {"inv", "motor invertido"},
        {"wind", "con viento"}, {"hard", "difícil"}, {"easy", "fácil"}, {"swingup", "levantar el poste"}, {"sparse", "premio escaso"}, {"gruau", "puntaje de Gruau"}, {"sb", "premio por sobrevivir"}, {"gv17", "gravedad de la Luna"}, {"gv40", "gravedad de Marte"}};
    std::string out; size_t len = 0;
    for (auto& b : base) { const std::string k = b.first; if (k.size() > len && env.compare(0, k.size(), k) == 0) { out = b.second; len = k.size(); } }
    if (!len) return env;
    std::stringstream rest(env.substr(len)); std::string t; bool dist = false;
    while (std::getline(rest, t, '_')) {
        if (t.empty()) continue;
        if (t == "h0") { dist = true; continue; }
        const auto w = word.find(t); const int k = t.size() > 2 ? std::atoi(t.c_str() + 2) : 0; char num[64] = "";
        if (w != word.end()) { out += std::string(", ") + w->second; continue; }
        if (t.rfind("sl", 0) == 0) std::snprintf(num, sizeof num, ", subida de %g°", k / 10.0);
        else if (t.rfind("rn", 0) == 0) std::snprintf(num, sizeof num, ", ruido inicial %g", k / 100.0);
        else if (t.rfind("fs", 0) == 0) std::snprintf(num, sizeof num, ", decide cada %g ms", k * (env.rfind("mjhopper", 0) == 0 || env.rfind("mjwalker", 0) == 0 ? 2.0 : env.rfind("mjip", 0) == 0 ? 20.0 : 10.0));
        else if (t[0] == 'l' && t.size() > 1 && std::isdigit(static_cast<unsigned char>(t[1]))) std::snprintf(num, sizeof num, ", tope de %d pasos", std::atoi(t.c_str() + 1));
        out += num;
    }
    if (!dist) for (const char* b : {"mjhopper", "mjwalker", "mjant"}) if (env.rfind(b, 0) == 0) out += ", con premio por estar de pie";
    return out;
}

bool walks(const std::string& env) { for (const char* p : {"mjhopper", "mjwalker", "mjant", "mjhalfcheetah", "mjswimmer"}) if (env.rfind(p, 0) == 0) return true; return false; }

// ---------------------------------------------------------------- lectura de archivos

static std::vector<std::vector<std::string>> readCsv(const fs::path& p) {
    std::vector<std::vector<std::string>> rows;
    std::ifstream f(p, std::ios::binary);
    if (!f) return rows;
    std::string text((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    size_t i = 0; const size_t n = text.size();
    while (i < n) {
        size_t e = text.find('\n', i); if (e == std::string::npos) e = n;
        if (e > i) {
            std::vector<std::string> cells; size_t a = i;
            while (true) {
                size_t c = text.find(',', a);
                if (c == std::string::npos || c >= e) { size_t end = e; if (end > a && text[end - 1] == '\r') end--; cells.emplace_back(text, a, end - a); break; }
                cells.emplace_back(text, a, c - a); a = c + 1;
            }
            rows.push_back(std::move(cells));
        }
        i = e + 1;
    }
    return rows;
}

static double num(const std::string& s) { return s.empty() ? 0.0 : std::atof(s.c_str()); }

// Corridas que siguieron con la tarea cambiada (carpetas F3_*): el mejor de toda la corrida puede ser una red de antes del cambio; vale la que se volvió a elegir en la tarea nueva
static bool reelected(const fs::path& dir) { bool f3 = false; for (auto& p : dir) f3 |= p.string().rfind("F3_", 0) == 0; return f3 && fs::exists(dir / "best_genome_reeval.txt"); }

static Run loadRun(const fs::path& dir, const std::string& env, const std::string& cond, int seed) {
    Run r; r.dir = dir; r.env = env; r.cond = cond; r.seed = seed;
    {
        std::ifstream f(dir / "config.txt"); std::string line;
        while (std::getline(f, line)) { auto k = line.find('='); if (k != std::string::npos) r.config[line.substr(0, k)] = line.substr(k + 1); }
    }
    auto g = readCsv(dir / "gen.csv");
    for (size_t i = 1; i < g.size(); i++) {
        const auto& c = g[i]; if (c.size() < 11) continue;
        GenRow row; row.gen = std::atoi(c[0].c_str()); row.best_fit = num(c[2]); row.mean_fit = num(c[3]); row.best_ever = num(c[4]);
        row.n_species = std::atoi(c[5].c_str()); row.best_neurons = std::atoi(c[7].c_str()); row.best_conns = std::atoi(c[8].c_str());
        row.mean_neurons = num(c[9]); row.mean_conns = num(c[10]);
        r.gens.push_back(row);
    }
    auto t = readCsv(dir / "test.csv");
    for (size_t i = 1; i < t.size(); i++) {
        const auto& c = t[i]; if (c.size() < 5) continue;
        r.tests.push_back({std::atoi(c[0].c_str()), num(c[1]), num(c[2]), num(c[3]), num(c[4])});
    }
    auto o = readCsv(dir / "ops.csv");
    if (o.size() > 1) {
        std::map<int, size_t> gen_index; for (size_t i = 0; i < r.gens.size(); i++) gen_index[r.gens[i].gen] = i;
        int first_gen = std::atoi(o[1][0].c_str());
        for (size_t i = 1; i < o.size() && std::atoi(o[i][0].c_str()) == first_gen; i++) r.op_names.push_back(o[i][2]);
        r.op_probs.assign(r.gens.size(), std::vector<float>(r.op_names.size(), 0.f));
        r.op_applied = r.op_probs; r.op_improved = r.op_probs;
        for (size_t i = 1; i < o.size(); i++) {
            const auto& c = o[i]; if (c.size() < 4) continue;
            auto it = gen_index.find(std::atoi(c[0].c_str())); int op = std::atoi(c[1].c_str());
            if (it != gen_index.end() && op >= 0 && op < static_cast<int>(r.op_names.size())) {
                r.op_probs[it->second][op] = static_cast<float>(num(c[3]));
                if (c.size() > 5) { r.op_applied[it->second][op] = static_cast<float>(num(c[4])); r.op_improved[it->second][op] = static_cast<float>(num(c[5])); }
            }
        }
    }
    auto pp = readCsv(dir / "pop.csv");
    for (size_t i = 1; i < pp.size(); i++) {
        const auto& c = pp[i]; if (c.size() < 14) continue;
        PopRow w; w.gen = std::atoi(c[0].c_str()); w.n = std::atoi(c[1].c_str()); w.fmin = num(c[2]); w.p10 = num(c[3]); w.p25 = num(c[4]); w.p50 = num(c[5]);
        w.p75 = num(c[6]); w.p90 = num(c[7]); w.fmax = num(c[8]); w.neurons_p50 = std::atoi(c[9].c_str()); w.neurons_max = std::atoi(c[10].c_str());
        w.conns_p50 = std::atoi(c[11].c_str()); w.conns_max = std::atoi(c[12].c_str()); w.species = std::atoi(c[13].c_str());
        r.pop.push_back(w);
    }
    if (fs::exists(dir / "ckpt")) {
        for (auto& e : fs::directory_iterator(dir / "ckpt")) {
            int gen; if (std::sscanf(e.path().filename().string().c_str(), "gen_%d.txt", &gen) == 1) r.ckpt_gens.push_back(gen);
        }
    }
    if (fs::exists(dir / "checkpoint.txt")) {
        std::ifstream f(dir / "checkpoint.txt"); std::string tag; int ver, gen;
        if (f >> tag >> ver >> gen && tag == "neat_ckpt") r.ckpt_gens.push_back(gen);
    }
    std::sort(r.ckpt_gens.begin(), r.ckpt_gens.end());
    r.ckpt_gens.erase(std::unique(r.ckpt_gens.begin(), r.ckpt_gens.end()), r.ckpt_gens.end());
    r.finished = fs::exists(dir / "best_genome.txt");
    const fs::path exam = dir / (reelected(dir) && fs::exists(dir / "generalization_reeval.txt") ? "generalization_reeval.txt" : "generalization.txt");
    if (fs::exists(exam)) {
        std::ifstream f(exam); std::string line;
        while (std::getline(f, line)) if (line.rfind("test_mean=", 0) == 0) { r.exam = num(line.substr(10)); r.has_exam = true; }
    }
    return r;
}

std::vector<int> Run::availableGens() const {
    std::vector<int> v = ckpt_gens;
    if (finished && !gens.empty()) v.push_back(gens.back().gen);
    std::sort(v.begin(), v.end()); v.erase(std::unique(v.begin(), v.end()), v.end());
    return v;
}

int Run::nearestGen(int gen) const {
    int best = -1;
    for (int g : availableGens()) if (g <= gen) best = g;
    return best;
}

std::string Run::ckptPath(int gen) const {
    char name[32]; std::snprintf(name, sizeof name, "gen_%05d.txt", gen);
    fs::path p = dir / "ckpt" / name;
    if (fs::exists(p)) return p.string();
    p = dir / "checkpoint.txt";
    if (fs::exists(p)) {
        std::ifstream f(p); std::string tag; int ver, g;
        if (f >> tag >> ver >> g && g == gen) return p.string();
    }
    return "";
}

const GenRow* Run::genRow(int gen) const {
    for (const auto& g : gens) if (g.gen == gen) return &g;
    return nullptr;
}

const TestRow* Run::testRow(int gen) const {
    const TestRow* best = nullptr;
    for (const auto& t : tests) if (t.gen <= gen) best = &t;
    return best;
}

// ---------------------------------------------------------------- campaña

Campaign loadCampaign(const fs::path& dir, std::atomic<int>* progress) {
    if (!fs::is_directory(dir)) throw std::runtime_error("no es una carpeta de campaña: " + dir.string());
    Campaign c; c.dir = dir; c.name = dir.filename().string();
    std::set<std::string> envs, conds;
    for (auto& e : fs::directory_iterator(dir)) {
        if (!e.is_directory() || e.path().filename().string().rfind("_", 0) == 0) continue;
        for (auto& cd : fs::directory_iterator(e.path())) {
            if (!cd.is_directory()) continue;
            for (auto& sd : fs::directory_iterator(cd.path())) {
                int seed;
                if (!sd.is_directory() || std::sscanf(sd.path().filename().string().c_str(), "s%d", &seed) != 1) continue;
                if (!fs::exists(sd.path() / "config.txt")) continue;
                c.runs.push_back(loadRun(sd.path(), e.path().filename().string(), cd.path().filename().string(), seed));
                if (fs::is_directory(dir / "_assets")) c.runs.back().assets = dir / "_assets";
                if (progress) (*progress)++;
                envs.insert(c.runs.back().env); conds.insert(c.runs.back().cond);
            }
        }
    }
    c.envs.assign(envs.begin(), envs.end());
    c.conds.assign(conds.begin(), conds.end());
    std::sort(c.conds.begin(), c.conds.end(), [](const std::string& a, const std::string& b) { return armOrder(a) < armOrder(b); });
    std::sort(c.runs.begin(), c.runs.end(), [](const Run& a, const Run& b) {
        if (a.env != b.env) return a.env < b.env;
        if (a.seed != b.seed) return a.seed < b.seed;
        return armOrder(a.cond) < armOrder(b.cond);
    });
    return c;
}

std::vector<int> Campaign::seedsOf(const std::string& env) const {
    std::set<int> s; for (const auto& r : runs) if (r.env == env) s.insert(r.seed);
    return {s.begin(), s.end()};
}

std::vector<const Run*> Campaign::select(const std::string& env, const std::vector<std::string>& cs, const std::vector<int>& seeds) const {
    std::vector<const Run*> out;
    for (const auto& r : runs)
        if (r.env == env && std::find(cs.begin(), cs.end(), r.cond) != cs.end() && std::find(seeds.begin(), seeds.end(), r.seed) != seeds.end())
            out.push_back(&r);
    return out;
}

std::vector<int> Campaign::gensOf(const std::vector<const Run*>& rs) const {
    std::set<int> s; for (const Run* r : rs) for (int g : r->availableGens()) s.insert(g);
    return {s.begin(), s.end()};
}

// ---------------------------------------------------------------- genomas

neat::Genome readChampion(const fs::path& dir) {
    if (reelected(dir)) return neat::readGenomeText((dir / "best_genome_reeval.txt").string());
    std::ifstream f(dir / "campeon.txt");
    if (f && f.peek() == 'g') return neat::readGenomeRaw(f);
    return neat::readGenomeText((dir / "best_genome.txt").string());
}

std::vector<neat::Genome> genomesAt(const Run& r, int gen, Who who, int top) {
    std::string ck = r.ckptPath(gen);
    if (ck.empty()) {
        if (r.finished && gen == r.lastGen()) return {readChampion(r.dir)};
        throw std::runtime_error(r.dir.string() + ": no hay punto de control de la generación " + std::to_string(gen));
    }
    auto cp = neat::readCheckpointPopulation(ck);
    if (who == Who::BestEver) return {cp.best_ever};
    std::sort(cp.genomes.begin(), cp.genomes.end(), [](const neat::Genome& a, const neat::Genome& b) { return a.fitness > b.fitness; });
    if (who == Who::GenBest) top = 1;
    top = std::max(1, std::min(top, static_cast<int>(cp.genomes.size())));
    return {cp.genomes.begin(), cp.genomes.begin() + top};
}

} // namespace evoviz
