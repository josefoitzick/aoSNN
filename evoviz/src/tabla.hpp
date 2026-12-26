// evoviz: la tabla de la tesis (camino × caso × fase × robot) con todas sus corridas en este equipo; la usan la Tabla y el Estudio.
//   evoviz/numeros/tabla.json                                     números, curvas, mezclas y qué corridas tiene cada casilla (en el repositorio)
//   evoviz/numeros/corridas.json                                  todas las campañas de la tesis, por sección (en el repositorio)
//   <datos>/corridas/<cluster>/<carpeta>/<env>/<brazo>/s<semilla>/   config.txt, red del campeón, examen, curvas y episodio.tray (en este equipo)
// Los dos JSON y la carpeta de datos los arma tools/evoviz_datos.py; los episodios, el programa evoviz_tabla. Sin dependencias gráficas.
#pragma once
#include <cmath>
#include <string>
#include <vector>
#include "story.hpp"

namespace evoviz {

struct TablaOp { std::string id, name; int group = 0; };                                // name y group: los de operadores.hpp
struct TablaRobot { std::string id, env, name, brief, unit, measure, level, text; double div = 1, max = 0, axis = 0; };      // max: máximo posible (0 = no tiene); axis: tope del eje
struct TablaItem { int id = 0; std::string name, brief, detail, text; };                 // un camino, una fase o un caso
struct TablaRun { std::string dir; int seed = 0, mix = 0; double value = 0; int hidden = 0, conns = 0; };       // value: examen en la unidad de la tarea
struct TablaRatio { std::string id, text, verdict; bool paired = true; double r = NAN, lo = NAN, hi = NAN; int n = 0; };        // verdict: más | menos | empate
struct TablaCurve { std::vector<double> x, mean, lo, hi; bool empty() const { return x.size() < 2; } };
struct TablaMix { int k = 0; std::vector<double> start, end; };                          // k = 0: la partida no es una de las aleatorias
struct TablaCell {
    int path = 0, phase = 0, kase = 0, mix = 0; std::string robot, title, what, reading, foot;      // mix = 0: todas las mezclas aleatorias juntas, o no aplica
    double mean = 0, lo = 0, hi = 0, tuned = NAN, fixed = NAN; bool same = false; std::string partial;       // tuned y fixed: medias de su propia tanda. same: la afinada es la uniforme. partial: «9 de 10» si faltan corridas por terminar
    std::vector<TablaRatio> ratios; TablaRatio level; bool has_level = false;            // level: contra la mezcla afinada (falta si la casilla es la referencia)
    std::vector<TablaRun> runs; TablaCurve curve, curve_fixed, curve_tuned, size, size_fixed, size_tuned;
    std::vector<TablaMix> mixes; std::vector<double> ops_x; std::vector<std::vector<double>> ops_p;      // ops_p[instante][operador]
    const TablaRatio* ratio(const std::string& id) const { for (auto& r : ratios) if (r.id == id) return &r; return nullptr; }
};

struct Tabla {
    std::string dir, date;      // dir: carpeta de las corridas
    std::vector<TablaOp> ops; std::vector<size_t> op_order;                                        // ops: en el orden de los datos; op_order: en el que se muestran
    std::vector<TablaRobot> robots; std::vector<TablaItem> paths, phases, cases; std::vector<TablaCell> cells;
    bool load(const std::string& json, const std::string& runs, std::string& err);
    const TablaCell* find(int path, int phase, int kase, int robot, int mix = 0) const;             // robot = índice; nullptr si todavía no hay datos
    static StoryTrack track(const TablaRun& r);                                                    // pista para leerla o simularla con las funciones de story.hpp
};

// Todas las campañas de la tesis, por sección (también las que no están en la tabla): cada una con sus brazos y su resultado medio
struct RunArm { std::string name, folder, env, arm; int n = 0; double mean = NAN, lo = NAN, hi = NAN; int here = 0; std::vector<int> seeds; };          // folder: «cluster/carpeta», relativa a la carpeta de las corridas; here: cuántas de las n están en ella; seeds: cuáles abrir (vacío = las que haya)
struct RunRobot { std::string name, unit, measure; double max = 0; std::vector<RunArm> arms; };
struct RunCampaign { std::string name, detail, result; int runs = 0; std::vector<RunRobot> robots; };
struct RunSection { std::string id, name, detail; int runs = 0; std::vector<RunCampaign> campaigns; };
struct Corridas { std::string date; int runs = 0; std::vector<RunSection> sections; bool load(const std::string& json, std::string& err); };

std::string numerosDir();        // evoviz/numeros, o $EVOVIZ_NUMEROS (para probar números nuevos sin tocar los del repositorio)
std::string datosDir();          // $EVOVIZ_DATOS, o la carpeta datos_tesis al lado del repositorio

} // namespace evoviz
