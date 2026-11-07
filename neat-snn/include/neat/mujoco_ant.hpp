// Puerto C++ de Gymnasium Ant-v5 (MuJoCo): mismo XML (data/mujoco/ant.xml), frame_skip 5 (dt 0.05 s), 8 actuadores.
// Observación completa de la librería (105): qpos[2:] (13) + qvel (14) + clip(cfrc_ext[1:], ±1) (13 × 6 = 78).
// Recompensa = vel. x del torso (por xpos, como la librería) + healthy_reward (si sano) − 0.5·|a|² − 5e-4·Σ clip(cfrc_ext)²;
// termina cuando deja de estar sano (estado no finito o z del torso fuera de [0.2, 1.0]). El ruido de reset lo inyecta el llamador.
#pragma once
#include <array>
#include <vector>
struct mjModel_; struct mjData_;
namespace neat {
struct MjAntObs { std::array<double, 105> s; double reward = 0.0; bool terminated = false; double x_velocity = 0.0; };
class MjAntSim {
    mjData_* d = nullptr;
    int frame_skip;
    double healthy_reward;
public:
    static constexpr int FRAME_SKIP = 5, NQ = 15, NV = 14, NU = 8, NBODY = 14;
    static constexpr double HEALTHY_REWARD = 1.0, CTRL_COST = 0.5, CONTACT_COST = 5e-4, RESET_NOISE = 0.1;
    static const mjModel_* model();
    std::vector<double> qposVec() const;   // qpos actual (traza para el renderizador)
    double dt() const;                     // timestep · frame_skip
    explicit MjAntSim(int frame_skip_ = FRAME_SKIP, double healthy_reward_ = HEALTHY_REWARD);
    void initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const;
    MjAntObs reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel);
    MjAntObs step(const std::array<double, NU>& ctrl);
};
}
