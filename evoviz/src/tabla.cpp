#include "tabla.hpp"
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include "json.hpp"
#include "nombres.hpp"
#include "operadores.hpp"

namespace fs = std::filesystem;

namespace evoviz {

static std::vector<double> nums(const Json& j) { std::vector<double> v; v.reserve(j.size()); for (size_t i = 0; i < j.size(); i++) v.push_back(j.at(i).num(NAN)); return v; }
static TablaCurve curveOf(const Json& j) { TablaCurve c; c.x = nums(j["x"]); c.mean = nums(j["media"]); c.lo = nums(j["lo"]); c.hi = nums(j["hi"]); if (c.mean.size() != c.x.size()) c = TablaCurve(); return c; }
static TablaRatio ratioOf(const Json& j) { TablaRatio r; r.id = j["id"].str(); r.text = j["texto"].str(); r.verdict = j["veredicto"].str(); r.paired = j["pares"].boolean(true); r.r = j["r"].num(NAN); r.lo = j["lo"].num(NAN); r.hi = j["hi"].num(NAN); r.n = j["n"].i(); return r; }
static std::vector<TablaItem> itemsOf(const Json& j) { std::vector<TablaItem> v; for (size_t i = 0; i < j.size(); i++) { const Json& q = j.at(i); v.push_back({q["id"].i(), shortOlder(q["nombre"].str()), shortOlder(q["corto"].str()), q["detalle"].str(), q["texto"].str()}); } return v; }

std::string numerosDir() { const char* e = std::getenv("EVOVIZ_NUMEROS"); return e && *e ? std::string(e) : std::string(EVOVIZ_DIR) + "/numeros"; }
std::string datosDir() {
    if (const char* h = std::getenv("EVOVIZ_DATOS")) if (*h) return h;
    return (fs::path(EVOVIZ_DIR) / ".." / ".." / "datos_tesis").lexically_normal().string();
}

static bool readJson(const std::string& path, Json& j, std::string& err) {
    std::ifstream f(path, std::ios::binary); if (!f) { err = "no existe " + path; return false; }
    const std::string txt((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); std::string e; j = Json::parse(asInThesis(txt), &e);
    if (!j.isObj()) { err = fs::path(path).filename().string() + ": " + e; return false; }
    return true;
}

bool Corridas::load(const std::string& json, std::string& err) {
    Json j; if (!readJson(json, j, err)) return false;
    *this = Corridas(); date = j["fecha"].str(); runs = j["corridas"].i(); const Json& S = j["secciones"];
    for (size_t i = 0; i < S.size(); i++) {
        const Json& q = S.at(i); RunSection s; s.id = q["id"].str(); s.name = q["nombre"].str(); s.detail = q["detalle"].str(); s.runs = q["corridas"].i();
        for (size_t k = 0; k < q["campanas"].size(); k++) {
            const Json& u = q["campanas"].at(k); RunCampaign c; c.name = u["nombre"].str(); c.detail = u["detalle"].str(); c.result = u["resultado"].str(); c.runs = u["corridas"].i();
            for (size_t n = 0; n < u["robots"].size(); n++) {
                const Json& w = u["robots"].at(n); RunRobot r; r.name = w["robot"].str(); r.unit = w["unidad"].str(); r.measure = w["medida"].str(); r.max = w["maximo"].num(0);
                for (size_t m = 0; m < w["brazos"].size(); m++) { const Json& z = w["brazos"].at(m); RunArm q{shortOlder(z["n"].str()), z["c"].str(), z["e"].str(), z["b"].str(), z["k"].i(), z["v"].num(NAN), z["lo"].num(NAN), z["hi"].num(NAN), 0, {}}; q.here = z.has("kc") ? z["kc"].i() : q.n; for (size_t y = 0; y < z["s"].size(); y++) q.seeds.push_back(z["s"].at(y).i()); r.arms.push_back(std::move(q)); }
                c.robots.push_back(std::move(r));
            }
            s.campaigns.push_back(std::move(c));
        }
        sections.push_back(std::move(s));
    }
    if (sections.empty()) { err = "corridas.json está vacío"; return false; }
    return true;
}

bool Tabla::load(const std::string& json, const std::string& runs, std::string& err) {
    Json j; if (!readJson(json, j, err)) return false;
    *this = Tabla(); dir = runs; date = j["fecha"].str(); paths = itemsOf(j["caminos"]); phases = itemsOf(j["fases"]); cases = itemsOf(j["casos"]);
    std::vector<std::string> codes;
    for (size_t i = 0; i < j["operadores"].size(); i++) {
        const Json& q = j["operadores"].at(i); const int k = opPlace(q["id"].str()); codes.push_back(q["id"].str());
        if (k >= 0) ops.push_back({codes.back(), OPERATORS[k].name, OPERATORS[k].group}); else ops.push_back({codes.back(), q["nombre"].str(), 0});
    }
    op_order = opOrder(codes);
    for (size_t i = 0; i < j["robots"].size(); i++) {
        const Json& q = j["robots"].at(i); TablaRobot r; r.id = q["id"].str(); r.env = q["env"].str(); r.name = q["nombre"].str(); r.brief = q["corto"].str(); r.unit = q["unidad"].str(); r.measure = q["medida"].str(); r.level = q["nivel"].str(); r.text = q["texto"].str();
        r.div = q["div"].num(1); r.max = q["maximo"].num(0); r.axis = q["eje"].num(0); robots.push_back(r);
    }
    const Json& cs = j["celdas"]; cells.reserve(cs.size());
    for (size_t i = 0; i < cs.size(); i++) {
        const Json& q = cs.at(i); TablaCell c; c.path = q["camino"].i(); c.phase = q["fase"].i(); c.kase = q["caso"].i(); c.mix = q["mezcla"].i(); c.robot = q["robot"].str(); c.title = shortOlder(q["titulo"].str()); c.what = q["que"].str(); c.reading = q["lectura"].str(); c.foot = q["pie"].str();
        c.mean = q["media"].num(); c.lo = q["lo"].num(NAN); c.hi = q["hi"].num(NAN); c.tuned = q["afinada"].num(NAN); c.fixed = q["fija"].num(NAN); c.same = q["igual"].boolean(); c.partial = q["parcial"].str();
        for (size_t k = 0; k < q["comparaciones"].size(); k++) c.ratios.push_back(ratioOf(q["comparaciones"].at(k)));
        if (q.has("nivel")) { c.level = ratioOf(q["nivel"]); c.has_level = true; }
        double div = 1; for (auto& r : robots) if (r.id == c.robot) div = r.div;
        for (size_t k = 0; k < q["corridas"].size(); k++) { const Json& u = q["corridas"].at(k); c.runs.push_back({u["dir"].str(), u["semilla"].i(), u["mezcla"].i(), u["examen"].num() / div, u["ocultas"].i(), u["conexiones"].i()}); }
        c.curve = curveOf(q["curva"]); c.curve_fixed = curveOf(q["curva_fija"]); c.curve_tuned = curveOf(q["curva_afinada"]); c.size = curveOf(q["tam"]); c.size_fixed = curveOf(q["tam_fija"]); c.size_tuned = curveOf(q["tam_afinada"]);
        for (size_t k = 0; k < q["mezclas"].size(); k++) { const Json& u = q["mezclas"].at(k); c.mixes.push_back({u["k"].i(), nums(u["inicio"]), nums(u["fin"])}); }
        c.ops_x = nums(q["ops"]["x"]); for (size_t k = 0; k < q["ops"]["p"].size(); k++) c.ops_p.push_back(nums(q["ops"]["p"].at(k)));
        if (c.ops_p.size() != c.ops_x.size()) { c.ops_x.clear(); c.ops_p.clear(); }
        cells.push_back(std::move(c));
    }
    if (robots.empty() || paths.size() < 2 || phases.size() < 3 || cases.size() < 3 || cells.empty()) { err = "tabla.json está incompleta"; return false; }
    return true;
}

const TablaCell* Tabla::find(int path, int phase, int kase, int robot, int mix) const {
    if (robot < 0 || robot >= static_cast<int>(robots.size())) return nullptr;
    for (auto& c : cells) if (c.path == path && c.phase == phase && c.kase == kase && c.mix == mix && c.robot == robots[robot].id) return &c;
    return nullptr;
}

StoryTrack Tabla::track(const TablaRun& r) { StoryTrack t; t.run_dir = r.dir; t.genome = "campeon.txt"; t.tray = r.dir + "/episodio.tray"; t.seed = r.seed; t.exam = r.value; return t; }

} // namespace evoviz
