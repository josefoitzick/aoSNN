#include "campaign.hpp"
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <set>
#include <sstream>
#include <stdexcept>

namespace fs = std::filesystem;

namespace evoviz {

const std::vector<Group>& groups() {
    static const std::vector<Group> g = {
        {"static",              "NEAT clásico",   {0.16f, 0.42f, 0.86f}},
        {"mw_rank_lin",         "AOS",            {0.89f, 0.47f, 0.07f}},
        {"mwctx3_rank_lin",     "AOS con estado", {0.55f, 0.30f, 0.75f}},
        {"mw_rank_lin_uni",     "AOS uniforme",   {0.15f, 0.65f, 0.55f}},
        {"mwctx3_rank_lin_uni", "AOS estado unif.", {0.80f, 0.20f, 0.45f}},
        {"uniform",             "uniforme",       {0.50f, 0.55f, 0.20f}},
        {"static_tuned",        "clásico afinado", {0.10f, 0.60f, 0.80f}},
    };
    return g;
}

int groupIndex(const std::string& cond) {
    const auto& g = groups();
    for (size_t i = 0; i < g.size(); i++) if (g[i].cond == cond) return static_cast<int>(i);
    return static_cast<int>(g.size());
}

const Group& groupOf(const std::string& cond) {
    static const Group other = {"", "otra", {0.45f, 0.45f, 0.45f}};
    int i = groupIndex(cond);
    return i < static_cast<int>(groups().size()) ? groups()[i] : other;
}

const Group& groupAt(int idx) {
    return idx >= 0 && idx < static_cast<int>(groups().size()) ? groups()[idx] : groupOf("");
}

Units unitsFor(const std::string& env) {
    auto starts = [&](const char* p) { return env.rfind(p, 0) == 0; };
    if (starts("mjhopper"))      return {125.0, "m", "Hopper"};
    if (starts("mjwalker"))      return {125.0, "m", "Walker2d"};
    if (starts("mjant"))         return {20.0, "m", "Ant"};
    if (starts("mjhalfcheetah")) return {20.0, "m", "HalfCheetah"};
    if (starts("mjidp"))         return {187.0, "s", "Doble péndulo"};
    if (starts("mjip"))          return {20.0, "s", "Péndulo"};
    if (starts("mjswimmer"))     return {1.0, "", "Swimmer"};
    return {1.0, "", env};
}

// ---------------------------------------------------------------- lectura de archivos

static std::vector<std::vector<std::string>> readCsv(const fs::path& p) {
    std::vector<std::vector<std::string>> rows;
    std::ifstream f(p);
    std::string line;
    while (std::getline(f, line)) {
        if (line.empty()) continue;
        std::vector<std::string> cells; std::string c; std::stringstream ss(line);
        while (std::getline(ss, c, ',')) cells.push_back(c);
        rows.push_back(std::move(cells));
    }
    return rows;
}

static double num(const std::string& s) { return s.empty() ? 0.0 : std::atof(s.c_str()); }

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
        for (size_t i = 1; i < o.size(); i++) {
            const auto& c = o[i]; if (c.size() < 4) continue;
            auto it = gen_index.find(std::atoi(c[0].c_str())); int op = std::atoi(c[1].c_str());
            if (it != gen_index.end() && op >= 0 && op < static_cast<int>(r.op_names.size())) r.op_probs[it->second][op] = static_cast<float>(num(c[3]));
        }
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
    if (fs::exists(dir / "generalization.txt")) {
        std::ifstream f(dir / "generalization.txt"); std::string line;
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

Campaign loadCampaign(const fs::path& dir) {
    if (!fs::is_directory(dir)) throw std::runtime_error("no es una carpeta de campaña: " + dir.string());
    Campaign c; c.dir = dir; c.name = dir.filename().string();
    std::set<std::string> envs, conds;
    for (auto& e : fs::directory_iterator(dir)) {
        if (!e.is_directory()) continue;
        for (auto& cd : fs::directory_iterator(e.path())) {
            if (!cd.is_directory()) continue;
            for (auto& sd : fs::directory_iterator(cd.path())) {
                int seed;
                if (!sd.is_directory() || std::sscanf(sd.path().filename().string().c_str(), "s%d", &seed) != 1) continue;
                if (!fs::exists(sd.path() / "config.txt")) continue;
                c.runs.push_back(loadRun(sd.path(), e.path().filename().string(), cd.path().filename().string(), seed));
                envs.insert(c.runs.back().env); conds.insert(c.runs.back().cond);
            }
        }
    }
    c.envs.assign(envs.begin(), envs.end());
    c.conds.assign(conds.begin(), conds.end());
    std::sort(c.conds.begin(), c.conds.end(), [](const std::string& a, const std::string& b) { return groupIndex(a) < groupIndex(b); });
    std::sort(c.runs.begin(), c.runs.end(), [](const Run& a, const Run& b) {
        if (a.env != b.env) return a.env < b.env;
        if (a.seed != b.seed) return a.seed < b.seed;
        return groupIndex(a.cond) < groupIndex(b.cond);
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

std::vector<neat::Genome> genomesAt(const Run& r, int gen, Who who, int top) {
    std::string ck = r.ckptPath(gen);
    if (ck.empty()) {
        if (r.finished && gen == r.lastGen()) return {neat::readGenomeText((r.dir / "best_genome.txt").string())};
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
