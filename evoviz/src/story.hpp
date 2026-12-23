// evoviz: datos de la pantalla «Explicar». Escenas ya preparadas que viajan con el repositorio (evoviz/historia/):
//   historia.json   preguntas, robots, textos, números y qué corrida se muestra en cada pista  (tools/evoviz_historia.py)
//   corridas/...    config.txt, genoma y examen de cada robot que se ve
//   tray/*.bin      el episodio ya simulado con la red real (evoviz_historia), para que la pantalla abra al instante y sin red
// Sin dependencias gráficas.
#pragma once
#include <cmath>
#include <string>
#include <vector>
#include "replay.hpp"

namespace evoviz {

struct StoryTrack {
    std::string name, run_dir, genome, tray; unsigned color = 0xA9B4C2;
    double gen_frac = -1;                 // >= 0: el color sale de la rampa de generaciones
    int gen = -1, seed = 0; double exam = 0;
    Trajectory tr; bool loaded = false;
};
struct StoryRatio { std::string text, verdict; double r = 0, lo = 0, hi = 0; int n = 0; };      // verdict: más | menos | empate
struct StorySeries { std::string name; unsigned color = 0xA9B4C2; double mean = 0; std::vector<double> values; };
struct StoryRow { std::string name; std::vector<double> values; bool chosen = false; };
struct StoryChart {
    std::string type, title;              // barras | puntos | curva
    std::vector<StorySeries> series; std::vector<StoryRow> rows; std::string ref_name; double ref = NAN;
    std::vector<double> x, mean, lo, hi; std::vector<int> marks;
};
struct StoryScene {
    std::string robot, question, title, context, reading, foot, notice, compare; std::vector<std::string> text;      // compare: rótulo sobre las comparaciones, si todas son del mismo AOS
    std::vector<StoryTrack> tracks; std::vector<StoryRatio> ratios; StoryChart chart;
    std::string err; bool ready = false;  // ready = episodios leídos
};
struct StoryRobot { std::string id, env, name, unit, measure; double div = 1, max = 0, axis = 0; };      // max: máximo posible de la tarea (0 = no tiene); axis: tope del eje de las barras
struct StoryQuestion { std::string id, name; };

struct Story {
    std::string dir, date; std::vector<StoryRobot> robots; std::vector<StoryQuestion> questions; std::vector<StoryScene> scenes;
    bool load(const std::string& folder, std::string& err);                   // sólo historia.json
    StoryScene* find(size_t robot, size_t question);                          // nullptr si esa combinación no existe
    bool ensure(StoryScene& s);                                               // lee los episodios de la escena (tray/*.bin)
    // Corrida (config.txt) y genoma de una pista, para simularla
    static bool openTrack(const std::string& folder, const StoryTrack& t, Run& run, neat::Genome& g, std::string& err);
};

// Episodio guardado: una línea EVZTRAY1, una línea JSON y las posturas en float32
bool saveTray(const std::string& path, const StoryTrack& t, const Trajectory& tr, std::string& err);
bool loadTray(const std::string& path, Trajectory& tr, std::string& err, std::string* source = nullptr);     // source = corrida/genoma de donde salió
std::string traySource(const StoryTrack& t);

} // namespace evoviz
