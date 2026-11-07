// Puerto C++ de Gymnasium Walker2d-v5 (MuJoCo): mismo XML (data/mujoco/walker2d.xml = walker2d_v5.xml), frame_skip 4 (dt 0.008 s),
// observación de 17 valores (qpos[1:] + clip(qvel, ±10)), recompensa = healthy_reward (si sano) + velocidad en x − 1e-3·|a|²,
// termina cuando deja de estar sano (z fuera de (0.8, 2.0) o ángulo del torso fuera de (−1, 1)). El ruido de reset lo inyecta el llamador.
#pragma once
#include <array>
#include <vector>
struct mjModel_; struct mjData_;
namespace neat {
struct MjWalkerObs { std::array<double, 17> s; double reward = 0.0; bool terminated = false; double x_velocity = 0.0; };
class MjWalkerSim {
    mjData_* d = nullptr;
    int frame_skip;
    double healthy_reward;
public:
    static constexpr int FRAME_SKIP = 4, NQ = 9, NV = 9, NU = 6;
    static constexpr double HEALTHY_REWARD = 1.0, CTRL_COST = 1e-3, RESET_NOISE = 5e-3;
    static const mjModel_* model();
    std::vector<double> qposVec() const;   // qpos actual (traza para el renderizador)
    double dt() const;                     // timestep · frame_skip
    explicit MjWalkerSim(int frame_skip_ = FRAME_SKIP, double healthy_reward_ = HEALTHY_REWARD);
    void initState(std::array<double, NQ>& qpos, std::array<double, NV>& qvel) const;
    MjWalkerObs reset(const std::array<double, NQ>& qpos, const std::array<double, NV>& qvel);
    MjWalkerObs step(const std::array<double, NU>& ctrl);
};
}
