#include "story.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iterator>
#include "json.hpp"
#include "nombres.hpp"
#include <cstring>

namespace fs = std::filesystem;

namespace evoviz {

static std::string slurp(const fs::path& p) { std::ifstream f(p, std::ios::binary); return f ? std::string((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()) : std::string(); }
static unsigned hexColor(const std::string& s, unsigned def) { char* e = nullptr; const unsigned long v = std::strtoul(s.c_str(), &e, 16); return s.size() == 6 && e && !*e ? static_cast<unsigned>(v) : def; }
static std::vector<double> nums(const Json& j) { std::vector<double> v; for (size_t i = 0; i < j.size(); i++) v.push_back(j.at(i).num(NAN)); return v; }

bool Story::load(const std::string& folder, std::string& err) {
    const std::string txt = slurp(fs::path(folder) / "historia.json");
    if (txt.empty()) { err = "no existe " + (fs::path(folder) / "historia.json").string(); return false; }
    std::string e; const Json j = Json::parse(asInThesis(txt), &e);
    if (!j.isObj()) { err = "historia.json: " + e; return false; }
    *this = Story(); dir = folder; date = j["fecha"].str();
    for (size_t i = 0; i < j["preguntas"].size(); i++) { const Json& q = j["preguntas"].at(i); questions.push_back({q["id"].str(), shortOlder(q["nombre"].str())}); }
    for (size_t i = 0; i < j["robots"].size(); i++) { const Json& r = j["robots"].at(i); robots.push_back({r["id"].str(), r["env"].str(), r["nombre"].str(), r["unidad"].str(), r["medida"].str(), r["div"].num(1), r["maximo"].num(0), r["eje"].num(0)}); }
    for (size_t i = 0; i < j["escenas"].size(); i++) {
        const Json& s = j["escenas"].at(i); StoryScene sc;
        sc.robot = s["robot"].str(); sc.question = s["pregunta"].str(); sc.title = s["titulo"].str(); sc.context = s["contexto"].str(); sc.reading = s["lectura"].str(); sc.foot = s["pie"].str(); sc.notice = s["aviso"].str(); sc.compare = s["comparan"].str();
        for (size_t k = 0; k < s["texto"].size(); k++) sc.text.push_back(s["texto"].at(k).str());
        for (size_t k = 0; k < s["pistas"].size(); k++) {
            const Json& p = s["pistas"].at(k); StoryTrack t; t.name = shortOlder(p["nombre"].str()); t.run_dir = p["corrida"].str(); t.genome = p["genoma"].str(); t.tray = p["tray"].str();
            const std::string col = p["color"].str(); if (col.rfind("gen:", 0) == 0) t.gen_frac = std::atof(col.c_str() + 4); else t.color = hexColor(col, t.color);
            t.gen = p["gen"].i(-1); t.seed = p["semilla"].i(); t.exam = p["examen"].num(); sc.tracks.push_back(std::move(t));
        }
        for (size_t k = 0; k < s["comparaciones"].size(); k++) { const Json& c = s["comparaciones"].at(k); sc.ratios.push_back({shortOlder(c["texto"].str()), c["veredicto"].str(), c["r"].num(), c["lo"].num(), c["hi"].num(), c["n"].i()}); }
        const Json& g = s["grafico"]; StoryChart& ch = sc.chart; ch.type = g["tipo"].str(); ch.title = g["titulo"].str();
        for (size_t k = 0; k < g["series"].size(); k++) { const Json& q = g["series"].at(k); ch.series.push_back({shortOlder(q["nombre"].str()), hexColor(q["color"].str(), 0xA9B4C2), q["media"].num(), nums(q["valores"])}); }
        for (size_t k = 0; k < g["filas"].size(); k++) { const Json& q = g["filas"].at(k); ch.rows.push_back({shortOlder(q["nombre"].str()), nums(q["valores"]), q["elegida"].boolean()}); }
        if (g.has("referencia")) { ch.ref_name = g["referencia"]["nombre"].str(); ch.ref = g["referencia"]["valor"].num(NAN); }
        ch.x = nums(g["x"]); ch.mean = nums(g["media"]); ch.lo = nums(g["lo"]); ch.hi = nums(g["hi"]);
        for (double v : nums(g["marcas"])) ch.marks.push_back(static_cast<int>(v));
        scenes.push_back(std::move(sc));
    }
    if (robots.empty() || questions.empty() || scenes.empty()) { err = "historia.json no tiene escenas"; return false; }
    // el eje de las barras es el mismo en todas las preguntas de un robot: si algún punto pasa del que trae el archivo, se alarga hasta un número par
    for (auto& r : robots) for (auto& s : scenes) if (s.robot == r.id && s.chart.type == "barras") for (auto& q : s.chart.series) {
        r.axis = std::max(r.axis, std::ceil(q.mean / 2) * 2);
        for (double v : q.values) r.axis = std::max(r.axis, std::ceil(v / 2) * 2);
    }
    return true;
}

StoryScene* Story::find(size_t robot, size_t question) {
    if (robot >= robots.size() || question >= questions.size()) return nullptr;
    for (auto& s : scenes) if (s.robot == robots[robot].id && s.question == questions[question].id) return &s;
    return nullptr;
}

bool Story::ensure(StoryScene& s) {
    if (s.ready) return true;
    s.err.clear();
    for (auto& t : s.tracks) {
        if (t.loaded) continue;
        std::string e, src;
        if (!loadTray((fs::path(dir) / t.tray).string(), t.tr, e, &src)) { s.err = e; return false; }
        if (src != traySource(t)) { s.err = t.tray + ": el episodio guardado es de otra corrida (volver a correr evoviz_historia)"; return false; }
        t.tr.label = t.name; t.tr.seed = t.seed; t.tr.gen = t.gen; t.loaded = true;
    }
    s.ready = !s.tracks.empty();
    return s.ready;
}

bool Story::openTrack(const std::string& folder, const StoryTrack& t, Run& run, neat::Genome& g, std::string& err) {
    const fs::path d = fs::path(folder) / t.run_dir; std::ifstream f(d / "config.txt");
    if (!f) { err = (d / "config.txt").string() + ": no existe"; return false; }
    run = Run(); run.dir = d; run.seed = t.seed; run.cond = d.parent_path().filename().string();
    for (std::string line; std::getline(f, line);) { const auto k = line.find('='); if (k != std::string::npos) run.config[line.substr(0, k)] = line.substr(k + 1); }
    run.env = run.config["env"];
    try {
        const std::string p = (d / t.genome).string();
        if (t.genome == "campeon.txt") g = readChampion(d);
        else if (t.genome == "best_genome.txt") g = neat::readGenomeText(p);
        else {                                                     // punto de control: el mejor de esa generación o, con «#campeon», el campeón de la corrida hasta ahí
            const auto k = p.rfind('#'); auto cp = neat::readCheckpointPopulation(p.substr(0, k));
            if (cp.genomes.empty()) { err = p + ": sin genomas"; return false; }
            g = k != std::string::npos ? cp.best_ever : *std::max_element(cp.genomes.begin(), cp.genomes.end(), [](const neat::Genome& a, const neat::Genome& b) { return a.fitness < b.fitness; });
        }
    } catch (const std::exception& e) { err = e.what(); return false; }
    return true;
}

std::string traySource(const StoryTrack& t) { return t.run_dir + "/" + t.genome; }

bool saveTray(const std::string& path, const StoryTrack& t, const Trajectory& tr, std::string& err) {
    if (tr.qpos.empty()) { err = "episodio vacío"; return false; }
    const size_t nq = tr.qpos[0].size();
    Json h = Json::object(); h.set("model", tr.model); h.set("dt", tr.dt); h.set("nq", static_cast<int>(nq)); h.set("rows", static_cast<int>(tr.qpos.size())); h.set("fitness", tr.fitness);
    h.set("steps", tr.steps); h.set("neurons", tr.neurons); h.set("conns", tr.conns); h.set("source", traySource(t));
    Json c = Json::array(); for (double v : tr.cand) c.push(v); h.set("episodes", c);
    fs::create_directories(fs::path(path).parent_path());
    const std::string tmp = path + ".tmp"; std::ofstream f(tmp, std::ios::binary);
    f << "EVZTRAY1\n" << h.dump() << "\n";
    std::vector<float> row(nq);
    for (auto& q : tr.qpos) { for (size_t k = 0; k < nq; k++) row[k] = static_cast<float>(k < q.size() ? q[k] : 0.0); f.write(reinterpret_cast<const char*>(row.data()), static_cast<std::streamsize>(nq * sizeof(float))); }
    f.close();
    if (!f) { err = "no se pudo escribir " + path; return false; }
    std::error_code ec; fs::rename(tmp, path, ec); if (ec) { err = ec.message(); return false; }
    return true;
}

bool loadTray(const std::string& path, Trajectory& tr, std::string& err, std::string* source) {
    const std::string b = slurp(path);
    if (b.empty()) { err = path + ": no existe (correr evoviz_historia)"; return false; }
    const size_t e1 = b.find('\n'), e2 = e1 == std::string::npos ? e1 : b.find('\n', e1 + 1);
    if (e2 == std::string::npos || b.compare(0, e1, "EVZTRAY1") != 0) { err = path + ": formato desconocido"; return false; }
    const Json h = Json::parse(b.substr(e1 + 1, e2 - e1 - 1)); const size_t nq = static_cast<size_t>(h["nq"].i()), rows = static_cast<size_t>(h["rows"].i());
    if (!nq || !rows || b.size() - e2 - 1 != nq * rows * sizeof(float)) { err = path + ": archivo incompleto"; return false; }
    tr = Trajectory(); tr.model = h["model"].str(); tr.dt = h["dt"].num(); tr.fitness = h["fitness"].num(); tr.steps = h["steps"].i(); tr.neurons = h["neurons"].i(); tr.conns = h["conns"].i(); tr.cand = nums(h["episodes"]);
    if (source) *source = h["source"].str();
    tr.qpos.assign(rows, std::vector<double>(nq)); std::vector<float> row(nq); const char* p = b.data() + e2 + 1;
    for (size_t i = 0; i < rows; i++, p += nq * sizeof(float)) { std::memcpy(row.data(), p, nq * sizeof(float)); for (size_t k = 0; k < nq; k++) tr.qpos[i][k] = row[k]; }
    tr.ok = true;
    return true;
}

} // namespace evoviz
