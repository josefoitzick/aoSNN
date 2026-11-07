// Base genérica para puertos de entornos MuJoCo de Gymnasium: un mjModel compartido por XML (sólo lectura) y un mjData
// thread_local por modelo. Las tareas (InvertedPendulum, Swimmer, ...) se definen encima con reset/step propios.
#pragma once
#include <string>
#include <vector>
struct mjModel_; struct mjData_;
namespace neat {
class MjGymSim {
protected:
    const mjModel_* m = nullptr; mjData_* d = nullptr; int frame_skip = 1;
public:
    static const mjModel_* model(const std::string& xml_basename);   // carga perezosa de data/mujoco/<xml>
    MjGymSim(const std::string& xml_basename, int frame_skip_);
    int nq() const; int nv() const; int nu() const; double dt() const;   // dt = timestep * frame_skip
    void setState(const std::vector<double>& qpos, const std::vector<double>& qvel);   // mj_resetData + set + mj_forward
    void initState(std::vector<double>& qpos, std::vector<double>& qvel) const;        // qpos0 del modelo, qvel 0
    void stepRaw(const std::vector<double>& ctrl);                                     // frame_skip x mj_step + rnePostConstraint
    double qpos(int i) const; double qvel(int i) const;
    std::vector<double> qposVec() const;   // qpos actual (traza para el renderizador)
};
// InvertedPendulum-v5: obs [x, θ, ẋ, θ̇], recompensa 1 por paso no terminado, termina si |θ| > 0.2 o no finito; ruido U(±0.01)
struct MjIpObs { std::vector<double> s; double reward = 0; bool terminated = false; };
class MjIpSim : public MjGymSim {
public:
    static constexpr int FRAME_SKIP = 2; static constexpr double RESET_NOISE = 0.01, CTRL_MAX = 3.0;
    explicit MjIpSim(int fs = FRAME_SKIP) : MjGymSim("inverted_pendulum.xml", fs) {}
    MjIpObs reset(const std::vector<double>& qpos, const std::vector<double>& qvel);
    MjIpObs step(double ctrl);
};
// Swimmer-v5: obs [qpos[2:] (3), qvel (5)], recompensa = ẋ − 1e-4·|a|², sin término; ruido U(±0.1)
struct MjSwimmerObs { std::vector<double> s; double reward = 0; bool terminated = false; double x_velocity = 0; };
class MjSwimmerSim : public MjGymSim {
public:
    static constexpr int FRAME_SKIP = 4; static constexpr double RESET_NOISE = 0.1, CTRL_COST = 1e-4;
    explicit MjSwimmerSim(int fs = FRAME_SKIP) : MjGymSim("swimmer.xml", fs) {}
    MjSwimmerObs reset(const std::vector<double>& qpos, const std::vector<double>& qvel);
    MjSwimmerObs step(const std::vector<double>& ctrl);
};
// HalfCheetah-v5: obs [qpos[1:] (8), qvel (9)], recompensa = ẋ − 0.1·|a|², sin término; reset qpos U(±0.1), qvel 0.1·N(0,1)
struct MjHalfCheetahObs { std::vector<double> s; double reward = 0; bool terminated = false; double x_velocity = 0; };
class MjHalfCheetahSim : public MjGymSim {
public:
    static constexpr int FRAME_SKIP = 5; static constexpr double RESET_NOISE = 0.1, CTRL_COST = 0.1;
    explicit MjHalfCheetahSim(int fs = FRAME_SKIP) : MjGymSim("half_cheetah.xml", fs) {}
    MjHalfCheetahObs reset(const std::vector<double>& qpos, const std::vector<double>& qvel);
    MjHalfCheetahObs step(const std::vector<double>& ctrl);
};
// Reacher-v5: brazo plano de 2 eslabones; obs [cos θ (2), sin θ (2), objetivo (2), θ̇ (2), punta − objetivo (2)];
// recompensa = −|punta − objetivo| − |a|² (pesos 1 y 1 en Gymnasium 1.4), sin término, 50 pasos; reset qpos U(±0.1), objetivo
// U(±0.2)² con norma < 0.2, qvel U(±0.005) y 0 para el objetivo.
struct MjReacherObs { std::vector<double> s; double reward = 0; bool terminated = false; double dist = 0; };
class MjReacherSim : public MjGymSim {
    int b_tip = -1, b_target = -1;
public:
    static constexpr int FRAME_SKIP = 2; static constexpr double RESET_NOISE = 0.1, GOAL_RADIUS = 0.2, VEL_NOISE = 0.005, CTRL_COST = 1.0;
    explicit MjReacherSim(int fs = FRAME_SKIP);
    MjReacherObs reset(const std::vector<double>& qpos, const std::vector<double>& qvel);
    MjReacherObs step(const std::vector<double>& ctrl);
    void observe(MjReacherObs& o) const;
};
// Pusher-v5: brazo 3D de 7 juntas que empuja un cilindro a una meta fija; obs [qpos[:7], qvel[:7], com(tips_arm), com(object),
// com(goal)] (23); recompensa = −|objeto − meta| − 0.5·|objeto − punta| − 0.1·|a|² (a sin recortar, como la librería), sin término,
// 100 pasos; reset: qpos = qpos0 salvo el objeto, U(−0.3, 0) × U(−0.2, 0.2) con norma > 0.17; meta (0, 0); qvel U(±0.005), 0 en objeto/meta.
struct MjPusherObs { std::vector<double> s; double reward = 0; bool terminated = false; double dist = 0, near = 0; };
class MjPusherSim : public MjGymSim {
    int b_tip = -1, b_obj = -1, b_goal = -1;
public:
    static constexpr int FRAME_SKIP = 5; static constexpr double VEL_NOISE = 0.005, NEAR_W = 0.5, DIST_W = 1.0, CTRL_W = 0.1;
    explicit MjPusherSim(int fs = FRAME_SKIP);
    MjPusherObs reset(const std::vector<double>& qpos, const std::vector<double>& qvel);
    MjPusherObs step(const std::vector<double>& ctrl);
    void observe(MjPusherObs& o) const;
};
}
