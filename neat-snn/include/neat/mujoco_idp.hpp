// Puerto C++ de Gymnasium InvertedDoublePendulum-v5 (MuJoCo): mismo modelo XML (data/mujoco/inverted_double_pendulum.xml,
// copiado de gymnasium 1.4.0), frame_skip 5 (dt 0.05), observación de 9 valores, recompensa y terminación de la librería.
// El modelo se carga una vez (compartido, sólo lectura); cada hilo usa su propio mjData (thread_local), así que
// evaluate() es seguro bajo OpenMP. La aleatoriedad del reset (qpos + U(-0.1, 0.1), qvel + 0.1 N(0,1)) la inyecta el
// llamador para que la validación pueda reproducir trazas de Python.
#pragma once
#include <array>

struct mjModel_; struct mjData_;

namespace neat {

struct MjIdpObs {
    std::array<double, 9> s;   // x, sin q1, sin q2, cos q1, cos q2, clip(qvel, ±10) x3, clip(qfrc_constraint[0], ±10)
    double reward = 0.0;
    bool terminated = false;   // y_tip <= 1
};

class MjIdpSim {
    mjData_* d = nullptr;      // thread_local del hilo que construyó el objeto
public:
    static constexpr int FRAME_SKIP = 5;   // valor de la librería (dt 0.05 s por decisión)
    int frame_skip = FRAME_SKIP;           // ablación: pasos de física (10 ms) por decisión
    static constexpr double HEALTHY_REWARD = 10.0, RESET_NOISE = 0.1;
    static const mjModel_* model();                 // carga perezosa (busca el XML en data/mujoco/ relativo al cwd o al repo)
    explicit MjIdpSim(int frame_skip_ = FRAME_SKIP);
    MjIdpObs reset(const std::array<double, 3>& qpos, const std::array<double, 3>& qvel);
    MjIdpObs step(double ctrl);                      // ctrl en [-1, 1] (ctrlrange del motor, gear 500)
    void state(std::array<double, 3>& qpos, std::array<double, 3>& qvel) const;
};

} // namespace neat
