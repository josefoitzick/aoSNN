// Puerto C++ de Gymnasium Hopper-v5 (MuJoCo): mismo XML (data/mujoco/hopper.xml), frame_skip 4 (dt 0.008 s), observación de 11
// valores (qpos[1:] + clip(qvel, ±10)), recompensa = 1 (sano) + velocidad en x − 1e-3·|a|², termina cuando deja de estar sano
// (z ≤ 0.7, |ángulo| ≥ 0.2 o estado fuera de ±100). Ruido de reset U(-5e-3, 5e-3) en qpos y qvel, inyectado por el llamador.
#pragma once
#include <array>
#include <vector>
struct mjModel_; struct mjData_;
namespace neat {
struct MjHopperObs { std::array<double, 11> s; double reward = 0.0; bool terminated = false; double x_velocity = 0.0; };
class MjHopperSim {
    mjData_* d = nullptr;
    int frame_skip;
    double healthy_reward = HEALTHY_REWARD;
public:
    static constexpr int FRAME_SKIP = 4, NQ = 6, NV = 6, NU = 3;
    static constexpr double HEALTHY_REWARD = 1.0, CTRL_COST = 1e-3, RESET_NOISE = 5e-3;
    static const mjModel_* model();
    std::vector<double> qposVec() const;   // qpos actual (traza para el renderizador)
    double dt() const;                     // timestep · frame_skip
    explicit MjHopperSim(int frame_skip_ = FRAME_SKIP, double healthy_reward_ = HEALTHY_REWARD);
    void initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const;   // init_qpos (qpos0 del modelo) e init_qvel (0)
    MjHopperObs reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel);
    MjHopperObs step(const std::array<double, NU>& ctrl);
    void state(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const;
};
}
