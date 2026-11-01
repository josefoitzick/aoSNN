#pragma once
// Puerto a C++ de Gymnasium LunarLander-v3 (gymnasium/envs/box2d/lunar_lander.py, Box2D), versión discreta.
// Misma escena, constantes, recompensa y observación que la librería. La aleatoriedad (alturas del terreno,
// fuerza inicial y dispersión de los motores) se inyecta desde fuera para poder (a) sembrarla por episodio en
// el entorno NEAT y (b) reproducir trazas de la versión Python en tests/validate_lunar_vs_gym.cpp.
// Las partículas visuales de la librería no se simulan: en Gymnasium sólo existen con render_mode y no
// interactúan con el módulo (máscara de colisión 0x001 = sólo suelo).
#include <array>
#include <memory>
#include <vector>

namespace neat {

struct LunarObs { std::array<double, 8> s; double reward; bool terminated; };

class LunarSim {
public:
    static constexpr int    FPS   = 50;
    static constexpr double SCALE = 30.0;
    static constexpr int    CHUNKS = 11;
    static constexpr double INITIAL_RANDOM = 1000.0;
    static constexpr double W = 600.0 / SCALE, H = 400.0 / SCALE;   // VIEWPORT_W/SCALE, VIEWPORT_H/SCALE

    // enable_wind / wind_power / turbulence_power: opción `enable_wind` de la librería (viento lateral y turbulencia
    // deterministas a partir de dos índices enteros sorteados en reset; se aplican mientras ninguna pata toca el suelo).
    explicit LunarSim(double gravity = -10.0, bool enable_wind = false, double wind_power = 15.0, double turbulence_power = 1.5);
    ~LunarSim();
    LunarSim(const LunarSim&) = delete;
    LunarSim& operator=(const LunarSim&) = delete;

    // heights: CHUNKS+1 alturas uniformes en [0, H/2] (las 5 centrales se sobreescriben con el helipuerto, como en
    // la librería); force: fuerza inicial uniforme en [-INITIAL_RANDOM, INITIAL_RANDOM]^2 aplicada al centro.
    // Devuelve la observación del primer paso (acción 0), como reset() de Gymnasium.
    // wind_idx, torque_idx: enteros uniformes en [-9999, 9999) (np_random.integers de la librería); sólo con viento.
    LunarObs reset(const std::vector<double>& heights, double fx, double fy, int wind_idx = 0, int torque_idx = 0);
    // action: 0 nada, 1 motor lateral izq., 2 motor principal, 3 motor lateral der.
    // disp0, disp1: uniformes en [-1, 1] (la librería los divide por SCALE internamente; aquí también).
    LunarObs step(int action, double disp0, double disp1);
    // Depuración/validación: ángulo y velocidad de la junta de la pata k (0 izquierda, 1 derecha).
    void legJoint(int k, double& angle, double& speed) const;

private:
    struct Impl;
    std::unique_ptr<Impl> p;
};

} // namespace neat
