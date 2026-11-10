// evoviz: diagnóstico de un episodio. A partir de la telemetría del controlador (qué entra a la red, qué dispara, qué sale)
// y de la trayectoria del robot, calcula estadísticas por sensor y por motor y una lista de alertas que explican por qué un
// robot falla (sensores saturados o invisibles, motores sin señal, salidas desconectadas, causa de término, inconsistencia).
// Sin dependencias gráficas: lo usan la ventana (pestañas Robot / Red / Diagnóstico) y la herramienta de texto evoviz_diag.
#pragma once
#include <string>
#include <vector>
#include "campaign.hpp"
#include "neat/config.hpp"
#include "neat/environment.hpp"

namespace evoviz {

struct Trajectory;

struct Alert { int level = 0; std::string text; };   // 0 = nota, 1 = aviso, 2 = grave

struct SensorStat {
    std::string name;
    double mean_obs = 0, mean_z = 0, sd_z = 0;
    double frac_sat = 0;        // fracción de decisiones con |z| >= 1 (recortada)
    double max_in = 0;          // entrada máxima a sus neuronas (corriente, o prob. por ms con poisson)
    double rate_hz = 0;         // tasa media de sus neuronas de entrada
    bool fires = false;         // alguna de sus neuronas de entrada disparó
    bool connected = false;     // alguna de sus neuronas de entrada tiene una conexión activa de salida
};

struct MotorStat {
    std::string name;
    double mean = 0, sd = 0;    // acción = salida(+) − salida(−), en [-1, 1]
    double frac_sat = 0;        // fracción de decisiones con |acción| >= 0.98
    double rate_pos = 0, rate_neg = 0;   // media del lector de cada neurona de salida
    bool reach_pos = false, reach_neg = false;   // hay camino desde alguna entrada
};

struct Diagnosis {
    bool ok = false;
    std::vector<Alert> alerts;
    std::vector<SensorStat> sensors;
    std::vector<MotorStat> motors;
    int n_in = 0, n_out = 0, n_hidden = 0, hidden_silent = 0, hidden_useless = 0, conns = 0;
    double mean_rate_hz = 0;    // tasa media de disparo de ocultas y salidas
    std::string end_cause;      // por qué terminó el episodio
    double distance = 0, drift = 0;   // avance en x y desvío lateral (m), si aplica
    int worst() const { int w = 0; for (auto& a : alerts) w = a.level > w ? a.level : w; return w; }
    int count(int level) const { int n = 0; for (auto& a : alerts) n += a.level == level; return n; }
};

// Nombres de las variables de observación y de los motores de un modelo MuJoCo (data/mujoco/<model>); genéricos si no se conoce.
std::vector<std::string> sensorNames(const std::string& model, int n);
std::vector<std::string> motorNames(const std::string& model, int n);

// Índice en la Network (entradas, salidas, ocultas) -> id de la neurona en el genoma, y a la inversa.
std::vector<int> netOrder(const neat::Genome& g);

Diagnosis diagnose(const Run& r, const Trajectory& tr, const neat::Telemetry& tel, const neat::Config& cfg);

// Informe en texto (evoviz_diag). `full` añade las tablas por sensor y por motor.
std::string reportText(const Run& r, const Trajectory& tr, bool full);

} // namespace evoviz
