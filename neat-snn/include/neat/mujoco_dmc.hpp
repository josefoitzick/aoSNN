// Puertos de tareas de la DeepMind Control Suite (dm_control) sobre MuJoCo: cartpole (swingup[_sparse], balance[_sparse]),
// point_mass (easy, hard) y reacher (easy, hard). Reproducen bit a bit control.Environment con legacy_step=True (por defecto):
// reset = mj_resetData + mj_forward sin actuación, initialize_episode, mj_forward sin actuación; paso = Euler: mj_step2 + mj_step1
// (RK4: mj_step + mj_step1); recompensa en [0,1] por paso con rewards.tolerance; 1000 pasos de control, sin término.
// Como point_mass y reacher modifican el modelo por episodio (ganancias de tendones, posición y tamaño del objetivo), cada hilo usa
// una COPIA privada del mjModel (mj_copyModel) y su propio mjData.
#pragma once
#include <string>
#include <vector>
struct mjModel_; struct mjData_;
namespace neat {
// rewards.tolerance de dm_control: 1 dentro de [lo, hi]; fuera decae con la sigmoide (gaussian | quadratic) hasta value_at_margin
// a distancia `margin` del borde; margin 0 = escalón.
double dmcTolerance(double x, double lo, double hi, double margin, double value_at_margin = 0.1, bool quadratic = false);
class DmcSim {
protected:
    mjModel_* m = nullptr; mjData_* d = nullptr; int n_sub = 1;
public:
    DmcSim(const std::string& xml_rel, int n_sub_steps = 1);   // xml_rel relativo a data/mujoco (p.ej. "dmc/cartpole.xml")
    void resetData();                                           // mj_resetData + forward sin actuación (physics.reset)
    void forwardNoActuation();                                  // after_reset
    void step(const std::vector<double>& ctrl);                 // set_control + paso legacy (n_sub sub-pasos)
    int nq() const; int nv() const; int nu() const; double timestep() const;
    double qpos(int i) const; double qvel(int i) const; double ctrl(int i) const;
    void setQpos(int i, double v); void setQvel(int i, double v);
    int bodyId(const char* name) const; int geomId(const char* name) const; int siteId(const char* name) const; int ncon() const;
    double bodyXpos(int body, int k) const; double siteXpos(int site, int k) const; double siteSize(int site, int k) const;
    double bodyXmat(int body, int k) const;                     // k en 0..8 (fila mayor)
    double geomXpos(int geom, int k) const;                     // k en 0..2
    double* geomPos(int geom); double* geomSize(int geom); double* wrapPrm(int k);   // parámetros del modelo (copia del hilo)
};
struct DmcObs { std::vector<double> s; double reward = 0; };
// cartpole: obs [x, cos θ, sin θ, ẋ, θ̇]; swing_up: parte colgando (π ± 0.01), si no cerca de vertical.
class DmcCartpole : public DmcSim {
    int b_pole = -1;
public:
    bool swing_up = true, sparse = true;
    DmcCartpole(bool swing_up_, bool sparse_);
    void initialize(const std::vector<double>& qpos, const std::vector<double>& qvel);   // valores ya muestreados
    DmcObs observe() const; double reward() const;
};
// point_mass: obs [x, y, ẋ, ẏ]; objetivo en el origen; hard: cada episodio mezcla las ganancias de los dos actuadores (wrap_prm).
class DmcPointMass : public DmcSim {
    int g_mass = -1, g_target = -1;
public:
    bool randomize_gains = true;
    explicit DmcPointMass(bool hard);
    void initialize(const std::vector<double>& qpos, const std::vector<double>& gains4);   // gains4 vacío = sin cambiar
    DmcObs observe() const; double reward() const;
};
// reacher: obs [θ_hombro, θ_muñeca, objetivo−dedo (x, y), θ̇×2]; objetivo en radio U(.05,.20) y ángulo U(0,2π); recompensa 1 si
// |dedo−objetivo| ≤ tamaño objetivo + 0.01 (easy .05, hard .015).
class DmcReacher : public DmcSim {
    int g_finger = -1, g_target = -1;
public:
    double target_size = 0.015;
    explicit DmcReacher(bool hard);
    void initialize(const std::vector<double>& qpos, double target_x, double target_y);
    DmcObs observe() const; double reward() const;
};
// ball_in_cup catch: copa (cup_x, cup_z) actuada, bola colgando de un hilo; obs [qpos (4), qvel (4)]; recompensa 1 si la bola está
// dentro del sitio objetivo de la copa; bola inicial x U(−.2,.2), z U(.2,.5) sin penetración; control 20 ms = 10 sub-pasos de 2 ms.
class DmcBallInCup : public DmcSim {
    int b_ball = -1, s_target = -1, g_ball = -1;
public:
    DmcBallInCup();
    bool initialize(double ball_x, double ball_z);   // false si hay penetración (volver a muestrear)
    DmcObs observe() const; double reward() const;
};
}
