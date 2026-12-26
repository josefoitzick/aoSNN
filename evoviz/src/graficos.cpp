#include "graficos.hpp"
#include <cstdlib>
#include <fstream>
#include <iterator>
#include "nombres.hpp"

namespace evoviz {

static std::vector<double> nums(const Json& j) { std::vector<double> v; v.reserve(j.size()); for (size_t i = 0; i < j.size(); i++) v.push_back(j.at(i).num(NAN)); return v; }
static std::vector<std::string> strs(const Json& j) { std::vector<std::string> v; for (size_t i = 0; i < j.size(); i++) v.push_back(j.at(i).str()); return v; }
static unsigned colorOf(const Json& j, unsigned def) { const std::string s = j.str(); return s.size() == 7 && s[0] == '#' ? static_cast<unsigned>(std::strtoul(s.c_str() + 1, nullptr, 16)) : def; }
static GrLink linkOf(const Json& j) {
    GrLink l; if (!j.isObj()) return l;
    l.text = j["texto"].str(); l.env = j["env"].str(); l.arms = strs(j["brazos"]);
    if (j.has("carpeta")) { l.kind = 2; l.folder = j["carpeta"].str(); } else { l.kind = 1; l.path = j["camino"].i(); l.phase = j["fase"].i(); l.kase = j["caso"].i(); l.mix = j["mezcla"].i(); l.robot = j["robot"].str(); }
    return l;
}
static GrAxis axisOf(const Json& j) {
    GrAxis a; a.lo = j["lo"].num(0); a.hi = j["hi"].num(1); a.ref = j["ref"].num(NAN); a.log = j["log"].boolean(); a.ticks = nums(j["marcas"]); a.name = j["nombre"].str(); a.unit = j["unidad"].str(); a.ref_name = j["ref_nombre"].str(); a.ref_color = colorOf(j["ref_color"], a.ref_color);
    return a;
}

bool Graficos::load(const std::string& file, std::string& err) {
    std::ifstream f(file, std::ios::binary); if (!f) { err = "no existe " + file; return false; }
    const std::string txt((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>()); std::string e; const Json j = Json::parse(asInThesis(txt), &e);
    if (!j.isObj()) { err = file + ": " + e; return false; }
    *this = Graficos(); date = j["fecha"].str();
    for (size_t i = 0; i < j["secciones"].size(); i++) { const Json& q = j["secciones"].at(i); sections.push_back({q["id"].str(), shortOlder(q["nombre"].str()), q["detalle"].str()}); }
    for (size_t i = 0; i < j["graficos"].size(); i++) {
        const Json& q = j["graficos"].at(i); Grafico g; g.id = q["id"].str(); g.section = q["seccion"].str(); g.brief = q["corto"].str(); g.question = q["pregunta"].str(); g.answer = q["respuesta"].str(); g.how = q["leer"].str(); g.source = q["fuente"].str(); g.key = q["esencial"].boolean();
        for (size_t k = 0; k < q["selectores"].size(); k++) g.picks.push_back({q["selectores"].at(k)["nombre"].str(), strs(q["selectores"].at(k)["opciones"])});
        for (size_t k = 0; k < q["vistas"].size(); k++) {
            const Json& u = q["vistas"].at(k); GrView v; for (double x : nums(u["clave"])) v.key.push_back(static_cast<int>(x));
            v.answer = u["respuesta"].str(); v.how = u["leer"].str(); v.type = u["tipo"].str(); v.x = axisOf(u["x"]); v.y = axisOf(u["y"]); v.link = linkOf(u["ver"]);
            for (size_t m = 0; m < u["leyenda"].size(); m++) { const Json& c = u["leyenda"].at(m); v.keys.push_back({c["nombre"].str(), colorOf(c["color"], 0xA9B4C2), c["forma"].i()}); }
            for (size_t m = 0; m < u["filas"].size(); m++) {
                const Json& c = u["filas"].at(m); GrRow r; r.name = c["nombre"].str(); r.note = c["nota"].str(); r.value = c["valor"].str(); r.tip = c["detalle"].str(); r.head = c["titulo"].boolean(); r.on = c["resaltada"].boolean(); r.join = c["une"].boolean();
                r.bar = c["barra"].num(NAN); r.tick = c["marca"].num(NAN); r.bar_color = colorOf(c["color"], 0x4F9BFF); r.link = linkOf(c["ver"]); r.click = r.link.kind != 0;
                for (size_t n = 0; n < c["puntos"].size(); n++) {
                    const Json& d = c["puntos"].at(n); GrDot o; o.v = d["v"].num(NAN); o.lo = d["lo"].num(NAN); o.hi = d["hi"].num(NAN); o.color = colorOf(d["color"], 0xA9B4C2); o.shape = d["forma"].i(); o.tip = d["detalle"].str();
                    o.size = static_cast<float>(d["tam"].num(1)); o.alpha = static_cast<float>(d["alfa"].num(1)); r.dots.push_back(o);
                }
                for (size_t n = 0; n < c["partes"].size(); n++) { const Json& d = c["partes"].at(n); r.parts.push_back({d["v"].num(0), colorOf(d["color"], 0xA9B4C2), d["texto"].str()}); }
                v.rows.push_back(std::move(r));
            }
            for (size_t m = 0; m < u["series"].size(); m++) { const Json& c = u["series"].at(m); GrSeries s; s.name = c["nombre"].str(); s.color = colorOf(c["color"], 0xA9B4C2); s.dashed = c["guiones"].boolean(); s.width = static_cast<float>(c["grosor"].num(1)); s.x = nums(c["x"]); s.y = nums(c["y"]); s.lo = nums(c["lo"]); s.hi = nums(c["hi"]); v.series.push_back(std::move(s)); }
            for (size_t m = 0; m < u["puntos"].size(); m++) { const Json& c = u["puntos"].at(m); v.points.push_back({c["x"].num(), c["y"].num(), colorOf(c["color"], 0xA9B4C2), c["forma"].i(), c["resaltado"].boolean(), c["nombre"].str(), c["detalle"].str()}); }
            g.views.push_back(std::move(v));
        }
        if (g.views.empty()) { err = "el gráfico «" + g.id + "» no tiene vistas"; return false; }
        items.push_back(std::move(g));
    }
    if (items.empty()) { err = "graficos.json está vacío"; return false; }
    return true;
}

} // namespace evoviz
