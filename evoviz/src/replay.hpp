// evoviz: repite un episodio con la red REAL (SNN de Izhikevich) y el entorno REAL (MuJoCo) de una corrida, con la misma
// configuración del controlador que registró su config.txt, y devuelve la postura del robot (qpos) en cada paso.
#pragma once
#include <atomic>
#include <algorithm>
#include <string>
#include <vector>
#include "campaign.hpp"
#include "diag.hpp"
#include "neat/config.hpp"

namespace evoviz {

struct Trajectory {
    std::string model;                        // XML de MuJoCo (data/mujoco/<model>)
    double dt = 0.0;                          // segundos por decisión
    std::vector<std::vector<double>> qpos;    // fila 0 = estado inicial
    double fitness = 0.0;
    int steps = 0;
    // etiquetas
    std::string cond, label; int seed = 0, gen = 0, group = 0;   // group = orden estable del brazo (armOrder)
    float rgb[3] = {0.55f, 0.57f, 0.6f};      // color del brazo (armStyle)
    int neurons = 0, conns = 0;
    neat::Genome genome;
    bool ok = false; std::string error;
    // para repetir el mismo episodio con telemetría y para el diagnóstico
    const Run* run = nullptr; uint64_t ep_seed = 0;
    std::vector<double> cand;                 // fitness de los episodios probados por replayPick (consistencia)
    Diagnosis diag;
    // presentación (carrera de generaciones): pista explícita y color propio
    int lane = -1; bool has_tint = false; float tint[4] = {1, 1, 1, 1};
    double duration() const { return qpos.empty() ? 0.0 : (qpos.size() - 1) * dt; }
    const std::vector<double>& at(double t_s) const {          // postura en el tiempo t (se congela al final)
        static const std::vector<double> none;
        if (qpos.empty()) return none;
        size_t i = dt > 0 && t_s > 0 ? static_cast<size_t>(t_s / dt) : 0;
        return qpos[std::min(i, qpos.size() - 1)];
    }
    bool ended(double t_s) const { return dt > 0 && t_s > duration(); }
};

// Config del controlador a partir de config.txt (ventana, ganancia, max_spikes, decodificación, normalización, split).
// `root` = carpeta neat-snn (para resolver rutas relativas como data/obsnorm/x.txt).
neat::Config configFromRun(const Run& r, const std::string& root);

// Semilla del episodio k con base `base` (misma fórmula que `neat_snn --eval-genome --eval-seed`).
uint64_t episodeSeed(unsigned long base, int k);

// Un episodio; seguro de llamar desde varios hilos a la vez (cada hilo crea su entorno).
Trajectory replay(const Run& r, const neat::Genome& g, const std::string& root, uint64_t seed);

// Repite el episodio `seed` registrando la telemetría del controlador (sensores, corrientes, disparos, salidas).
neat::Telemetry telemetry(const Run& r, const neat::Genome& g, const std::string& root, uint64_t seed);

// Elige el episodio mediano (o el mejor) entre `candidates` semillas consecutivas: lo honesto para mostrar un campeón.
// Si `stop` pasa a verdadero, corta entre un episodio y otro y devuelve una trayectoria vacía.
Trajectory replayPick(const Run& r, const neat::Genome& g, const std::string& root, unsigned long base, int candidates, bool best = false, bool with_diag = true, const std::atomic<bool>* stop = nullptr);

} // namespace evoviz
