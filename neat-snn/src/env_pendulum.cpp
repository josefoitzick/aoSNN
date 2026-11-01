// Entornos de rl-tools (péndulo swing-up y memory). rl-tools define funciones no-inline en cabeceras,
// por lo que todos sus entornos deben vivir en esta única unidad de compilación.
#include <rl_tools/operations/cpu.h>
#include <rl_tools/rl/environments/pendulum/operations_cpu.h>
#include <rl_tools/rl/environments/memory/operations_cpu.h>
#include "neat/environment.hpp"
#include <cmath>
#include <random>

namespace neat {

namespace {

namespace rlt = rl_tools;
using T  = double;
using TI = size_t;
using DEVICE = rlt::devices::DefaultCPU;
using PendulumSpec = rlt::rl::environments::pendulum::Specification<T, TI>;
using Env = rlt::rl::environments::Pendulum<PendulumSpec>;
using RNG = rlt::devices::random::CPU::ENGINE<>;
using ActionMatrix = rlt::Matrix<rlt::matrix::Specification<T, TI, 1, 1, false>>;
using ObsMatrix    = rlt::Matrix<rlt::matrix::Specification<T, TI, 1, 3, false>>;

// `pendulum_p`: POPGym PositionOnlyPendulum (obs = cos θ, sin θ; sin θ̇) y `pendulum_np`: NoisyPositionOnlyPendulum
// (ruido N(0, 0.1) recortado a [-1, 1]). Misma física Pendulum-v1 (rl-tools), 200 pasos, fitness = retorno crudo de Gym
// (POPGym sólo lo reescala afínmente a [-1, 1]). Familia "-P" de Ni et al. 2022. Convención de uso: --episodes 8 --reseed.
class PendulumEnv : public Environment {
    bool position_only; double noise_sigma;
public:
    PendulumEnv(bool pos_only = false, double sigma = 0.0) : position_only(pos_only), noise_sigma(sigma) {}
    std::string name() const override { return position_only ? (noise_sigma > 0 ? "pendulum_np" : "pendulum_p") : "pendulum"; }
    int obsDim() const override { return position_only ? 2 : 3; }        // cos θ, sin θ [, θ̇/8]
    int numOutputs() const override { return 2; }    // torque = r0 - r1 ∈ [-1,1]
    double maxFitness() const override { return 0.0; }
    double solvedThreshold() const override { return -200.0; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        DEVICE device;
        RNG rng;
        rlt::init(device, rng, static_cast<TI>(seed));
        Env env;
        Env::Parameters params;
        rlt::initial_parameters(device, env, params);
        Env::State state;
        rlt::sample_initial_state(device, env, params, state, rng);

        SnnController ctrl(net, cfg);
        ctrl.reset();
        double total = 0.0;
        std::mt19937_64 nrng(seed ^ 0xA5A5A5A5ull);
        std::normal_distribution<double> gauss(0.0, 1.0);
        for (TI step = 0; step < Env::EPISODE_STEP_LIMIT; step++) {
            ObsMatrix obs_mat;
            rlt::rl::environments::pendulum::ObservationFourier<TI> obs_type;
            rlt::observe(device, env, params, state, obs_type, obs_mat, rng);
            std::vector<double> obs = { rlt::get(obs_mat, 0, 0), rlt::get(obs_mat, 0, 1) };
            if (!position_only) obs.push_back(rlt::get(obs_mat, 0, 2) / 8.0);
            if (noise_sigma > 0) for (auto& v : obs) v = std::max(-1.0, std::min(1.0, v + noise_sigma * gauss(nrng)));
            auto rates = ctrl.act(obs);
            ActionMatrix action;
            rlt::set(action, 0, 0, rates[0] - rates[1]);
            Env::State next;
            rlt::step(device, env, params, state, action, next, rng);
            total += rlt::reward(device, env, params, state, action, next, rng);
            state = next;
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return total;
    }
};

// Versión de supervivencia del mismo péndulo (ronda 4): misma física y observación que `pendulum`, pero
// fitness = pasos con |θ| < 12° (cos θ > cos 12°), y el episodio termina si, tras haber alcanzado la vertical,
// |θ| supera 36°. Arranca colgando (θ = -π ± 0.1, θ̇ = 0). Dos habilidades en serie: subir y luego sostener.
class PendulumBalanceEnv : public Environment {
    int max_steps;
public:
    explicit PendulumBalanceEnv(int L) : max_steps(L) {}
    std::string name() const override { return "pendulum_sb"; }
    int obsDim() const override { return 3; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return max_steps; }
    double solvedThreshold() const override { return max_steps; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        DEVICE device;
        RNG rng;
        rlt::init(device, rng, static_cast<TI>(seed));
        Env env;
        Env::Parameters params;
        rlt::initial_parameters(device, env, params);
        Env::State state;
        std::mt19937_64 srng(seed);
        std::uniform_real_distribution<double> u(-0.1, 0.1);
        state.theta = -M_PI + u(srng);
        state.theta_dot = 0.0;

        const double UP = std::cos(12.0 * M_PI / 180.0), FALL = std::cos(36.0 * M_PI / 180.0);
        SnnController ctrl(net, cfg);
        ctrl.reset();
        int balanced = 0; bool reached = false;
        for (int step = 0; step < max_steps; step++) {
            ObsMatrix obs_mat;
            rlt::rl::environments::pendulum::ObservationFourier<TI> obs_type;
            rlt::observe(device, env, params, state, obs_type, obs_mat, rng);
            std::vector<double> obs = { rlt::get(obs_mat, 0, 0), rlt::get(obs_mat, 0, 1),
                                        rlt::get(obs_mat, 0, 2) / 8.0 };
            auto rates = ctrl.act(obs);
            ActionMatrix action;
            rlt::set(action, 0, 0, rates[0] - rates[1]);
            Env::State next;
            rlt::step(device, env, params, state, action, next, rng);
            state = next;
            double c = std::cos(state.theta);
            if (c > UP) { balanced++; reached = true; }
            else if (reached && c < FALL) break;
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return static_cast<double>(balanced);
    }
};

} // namespace

std::unique_ptr<Environment> makePendulum() { return std::make_unique<PendulumEnv>(); }
std::unique_ptr<Environment> makePendulumPositionOnly(double noise_sigma) { return std::make_unique<PendulumEnv>(true, noise_sigma); }
std::unique_ptr<Environment> makePendulumBalance(int max_steps) { return std::make_unique<PendulumBalanceEnv>(max_steps); }

// Entorno `memory` de rl-tools (include/rl_tools/rl/environments/memory): tarea de conteo con memoria.
// Cada paso llega un bit (1 con prob. INPUT_PROBABILITY); la acción u ∈ [-1,1] debe igualar
// (nº de unos en los últimos HORIZON pasos)/10. Recompensa por paso = -10·|u - objetivo|.
// Fitness = suma de recompensas del episodio (máximo 0). No markoviano: la red debe integrar en el tiempo.
// Variantes: memory (HORIZON 10, 20 pasos, rl-tools por defecto), memory_long (HORIZON 10, 60 pasos; el objetivo count/10 de rl-tools exige HORIZON <= 10)
// y memory_sparse (HORIZON 10, 40 pasos, INPUT_PROBABILITY 0.2).
namespace {

template <TI H, TI STEPS, TI P10 = 5>
struct MemParams {
    constexpr static TI HORIZON = H;
    constexpr static T INPUT_PROBABILITY = (T)P10 / (T)10;   // P10 décimas
    constexpr static rlt::rl::environments::memory::Mode MODE = rlt::rl::environments::memory::Mode::COUNT_INPUT;
    static constexpr TI EPISODE_STEP_LIMIT = STEPS;
};

template <TI H, TI STEPS, TI P10 = 5>
class MemoryEnv : public Environment {
    using Spec = rlt::rl::environments::memory::Specification<T, TI, MemParams<H, STEPS, P10>>;
    using Env  = rlt::rl::environments::Memory<Spec>;
    using ActionMatrix = rlt::Matrix<rlt::matrix::Specification<T, TI, 1, 1, false>>;
    using ObsMatrix    = rlt::Matrix<rlt::matrix::Specification<T, TI, 1, 1, false>>;
    std::string nm;
public:
    explicit MemoryEnv(std::string n) : nm(std::move(n)) {}
    std::string name() const override { return nm; }
    int obsDim() const override { return 1; }
    int numOutputs() const override { return 2; }   // u = r0 - r1
    double maxFitness() const override { return 0.0; }
    double solvedThreshold() const override { return -0.5 * STEPS; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        DEVICE device;
        RNG rng;
        rlt::init(device, rng, static_cast<TI>(seed));
        Env env;
        typename Env::Parameters params;
        rlt::initial_parameters(device, env, params);
        typename Env::State state;
        rlt::sample_initial_state(device, env, params, state, rng);

        SnnController ctrl(net, cfg);
        ctrl.reset();
        double total = 0.0;
        for (TI step = 0; step < Env::EPISODE_STEP_LIMIT; step++) {
            ObsMatrix obs_mat;
            typename Env::Observation obs_type;
            rlt::observe(device, env, params, state, obs_type, obs_mat, rng);
            std::vector<double> obs = { rlt::get(obs_mat, 0, 0) };
            auto rates = ctrl.act(obs);
            ActionMatrix action;
            rlt::set(action, 0, 0, rates[0] - rates[1]);
            typename Env::State next;
            rlt::step(device, env, params, state, action, next, rng);
            total += rlt::reward(device, env, params, state, action, next, rng);
            state = next;
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return total;
    }
};

} // namespace

std::unique_ptr<Environment> makeMemory(const std::string& name) {
    if (name == "memory")      return std::make_unique<MemoryEnv<10, 20>>(name);
    if (name == "memory_long") return std::make_unique<MemoryEnv<10, 60>>(name);
    if (name == "memory_sparse") return std::make_unique<MemoryEnv<10, 40, 2>>(name);   // bits escasos (p=0.2): hay que retener más tiempo
    throw std::runtime_error("entorno memory desconocido: " + name);
}


std::unique_ptr<Environment> makeEnvironment(const std::string& name) {
    if (name == "pendulum")    return makePendulum();
    if (name == "pendulum_p")  return makePendulumPositionOnly(0.0);
    if (name == "pendulum_np") return makePendulumPositionOnly(0.1);
    if (name.rfind("memory", 0) == 0) return makeMemory(name);
    if (name.rfind("popgym", 0) == 0) return makePopGym(name);
    if (name.rfind("bsuite", 0) == 0) return makeBsuite(name);
    if (name.rfind("tmaze", 0) == 0) return makeTMaze(name);
    if (name == "cartpole")    return makeCartPole({false, true});
    if (name == "cartpole_nv") return makeCartPole({false, false});
    if (name == "dpole")       return makeCartPole({true, true});
    if (name == "dpole_nv")    return makeCartPole({true, false});
    if (name == "cartpole_su")    return makeCartPole({false, true, 1000, true});
    if (name == "cartpole_su_nv") return makeCartPole({false, false, 1000, true});
    if (name == "acrobot")     return makeAcrobot({true});
    if (name == "acrobot_bal")    return makeAcrobot({true, 1000, true});
    if (name == "acrobot_bal_nv") return makeAcrobot({false, 1000, true});
    if (name == "acrobot_nv")  return makeAcrobot({false});
    throw std::runtime_error("entorno desconocido: " + name);
}

} // namespace neat
