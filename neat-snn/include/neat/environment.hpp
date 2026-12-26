#pragma once
#include <cstdint>
#include <memory>
#include <string>
#include <array>
#include <vector>
#include <random>
#include <utility>
#include "core/network.hpp"
#include "neat/config.hpp"
#include "neat/fast_net.hpp"
#include "neat/rate_net.hpp"

namespace neat {

struct EvalStats {
    double total_spikes   = 0.0;   // spikes de toda la red en el episodio
    double output_spikes  = 0.0;
    int    steps          = 0;     // pasos de entorno ejecutados
    double silent_fraction = 0.0;  // fracción de neuronas que nunca dispararon
};

// Controlador: envuelve una Network y la usa como política.
//  - Observación normalizada a [-1,1] -> entrada según cfg.encoder: current (corrientes en [0, i_max]; con split_inputs dos
//    neuronas por observación, parte positiva y negativa), poisson (spikes forzados con probabilidad |z|·i_max/100 por ms) o
//    population (pop_n neuronas por variable con campos receptivos gaussianos)
//  - Simula window_ms por paso del entorno SIN reiniciar el estado de membrana
//  - Salida: tasa de disparo de cada neurona de salida en [0,1]; con --motor-copias, un valor por canal: el promedio de sus copias
class SnnController {
    Network&            net;
    const Config&       cfg;
    std::vector<double> currents;
    std::vector<int>    spike_counts;   // por neurona, para silent_fraction
    std::vector<double> traces;         // decode=trace: traza exponencial por neurona de salida (persiste entre decisiones)
    EvalStats           stats;
    std::mt19937        rng;            // encoder=poisson: realización congelada por episodio (se resiembra en reset())
    std::vector<double> spike_prob;     // encoder=poisson: probabilidad de disparo por ms de cada neurona de entrada
    FastNet             fast;           // la misma red en arreglos contiguos: mismos números que net.step(), mucho más rápido
    RateNet             tasa;           // --neuronas tasa: la misma red sin pulsos
    std::vector<int>    in_ids, out_ids;
    std::vector<double> actTasa();
    std::vector<double> porCanal(const std::vector<double>& r) const;   // --motor-copias: de un valor por neurona de salida a uno por canal
public:
    SnnController(Network& n, const Config& c);
    static int inputNeuronsFor(int obs_dim, const Config& c) {
        if (c.encoder == "population") return c.pop_n * obs_dim;
        return c.split_inputs ? 2 * obs_dim : obs_dim;
    }
    // Neuronas de salida de la red para un entorno con n_out canales: la copia j del canal c es la salida j * n_out + c.
    static int outputNeuronsFor(int n_out, const Config& c) { return n_out * c.motor_copias; }
    void reset();                                           // inicio de episodio
    std::vector<double> act(const std::vector<double>& obs); // obs en [-1,1]
    const EvalStats& getStats() const { return stats; }
    void finalizeStats();
};

// Traza opcional para visualizar un episodio (--trace en --eval-genome): si no es nullptr, cada entorno que lo soporte
// agrega por paso un vector de estado (cartpole: x, θ1, θ2; mjidp: x, θ1, θ2 absolutos). Se usa en un solo hilo.
extern thread_local std::vector<std::vector<double>>* g_trace;   // thread_local: evoviz repite episodios en paralelo
// Robots MuJoCo (mjant, mjhopper, mjwalker, mjhalfcheetah, mjswimmer, mjip): cada fila es qpos completo (primera fila = estado
// inicial) y el entorno anota el XML y el dt por decisión, para repetir el episodio en el renderizador (neat-snn/render/).
struct TraceMeta { std::string model; double dt = 0.0; };
extern thread_local TraceMeta g_trace_meta;
// Telemetría opcional de un episodio (evoviz y evoviz_diag): si no es nullptr, SnnController::act agrega una fila por decisión
// con lo que entra a la red y lo que sale. Con el puntero en nullptr (siempre durante la evolución) no cambia nada.
// Los índices de neurona son los de la Network: primero entradas, luego salidas, luego ocultas (orden del genoma en cada rol).
struct Telemetry {
    int n_neurons = 0, n_inputs = 0, n_outputs = 0, window_steps = 0;
    std::vector<std::vector<float>> obs;       // observación tal como llega al controlador (ya con la escala fija del entorno)
    std::vector<std::vector<float>> z;         // normalizada ANTES del recorte a [-1, 1] (|z| > 1 = variable saturada)
    std::vector<std::vector<float>> cur;       // entrada por neurona de entrada: corriente (current/population) o prob. de spike por ms (poisson)
    std::vector<std::vector<float>> rates;     // salida del lector por neurona de salida, en [0, 1]
    std::vector<std::vector<float>> vend;      // potencial de membrana de cada neurona al final de la ventana (mV)
    std::vector<std::vector<uint8_t>> counts;  // disparos de cada neurona en la ventana (tope 255)
    std::vector<std::pair<uint32_t, uint16_t>> events;   // (paso de simulación desde el inicio del episodio, neurona): ráster
};
extern thread_local Telemetry* g_telemetry;
extern std::vector<std::array<double, 3>>* g_obs_stats;   // --dump-obs: por variable {n, suma, suma de cuadrados}
// Carga un archivo de --dump-obs (líneas "n suma suma2", sumables entre campeones) y llena cfg.obs_mean / obs_div.
void loadObsNorm(Config& cfg);

class Environment {
public:
    virtual ~Environment() = default;
    virtual std::string name() const = 0;
    virtual int obsDim() const = 0;       // observaciones (antes del split)
    virtual int numOutputs() const = 0;   // canales de salida que necesita (una neurona cada uno; con --motor-copias, varias)
    virtual double maxFitness() const = 0;
    virtual double solvedThreshold() const = 0;
    // Evalúa un episodio con semilla `seed` (determinista). Devuelve fitness.
    virtual double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) = 0;
};

// Familia carro-péndulo (Wieland): single/double pole, con/sin velocidades.
struct CartPoleSpec {
    bool   double_pole = false;
    bool   velocities  = true;
    int    max_steps   = 1000;
    bool   swingup     = false;
    double pole2_half  = 0.05;   // media longitud del 2º poste (0.05 clásico; 0.1 = variante difícil de Wieland)  // péndulo simple que arranca colgando; fitness = 100 * media_t r(cos θ), r = 0.2(1+c) si c<0, 0.2+0.8c si c>=0
    bool   balance     = false;  // con swingup: fitness de SUPERVIVENCIA = pasos con |θ| < 12°; tras alcanzar la vertical, el
                                 // episodio termina si |θ| > 36° (cartpole_sb, cartpole_sb_nv). Ronda 4 (docs/notes/round4-survival.md)
    // Ronda 4b: segunda habilidad sobre el equilibrio (sufijos del nombre, p.ej. dpole_nv_n1, dpole_nv_g5, dpole_nv_a1)
    double obs_noise   = 0.0;    // _n<d>: ruido N(0, d/10) sumado a cada observación normalizada (como popgym_npcp)
    double gust_force  = 0.0;    // _g<F>: ráfagas de ±F N al carro, prob. 0.02 por paso, duración 10 pasos (0.2 s)
    double act_noise   = 0.0;    // _a<d>: ruido N(0, d/10 · FORCE_MAG) sumado a la fuerza
    bool   gruau       = false;  // _gruau: fitness de Gruau/Stanley para el doble péndulo: 0.1·t/max_steps + 0.9·f2, f2 = 0 si t < 100,
                                 // si no 0.75 / Σ_{últimos 100 pasos} (|x| + |ẋ| + |θ1| + |θ̇1|); premia amortiguar, no zigzaguear
};
std::unique_ptr<Environment> makeCartPole(const CartPoleSpec& spec);

// Acrobot swing-up (Sutton & Barto), torque continuo, fitness = altura media de la punta en [0,100].
struct AcrobotSpec {
    bool velocities = true;
    int  max_steps  = 500;
    bool balance    = false;  // arranca invertido; fitness = pasos hasta que la punta cae bajo h = 1.5
};
std::unique_ptr<Environment> makeAcrobot(const AcrobotSpec& spec);

// Péndulo swing-up de rl-tools (acción continua).
std::unique_ptr<Environment> makePendulum();
// POPGym PositionOnlyPendulum (pendulum_p) / NoisyPositionOnlyPendulum (pendulum_np, sigma 0.1): sin velocidad angular.
std::unique_ptr<Environment> makePendulumPositionOnly(double noise_sigma);
// Ídem con fitness de supervivencia (pendulum_sb): arranca colgando, fitness = pasos con |θ| < 12°,
// termina al caer (|θ| > 36°) tras haber llegado arriba; tope max_steps (dt 0.05 s).
std::unique_ptr<Environment> makePendulumBalance(int max_steps);

// Tarea de memoria/conteo de rl-tools: memory (horizonte 10, 20 pasos), memory_long (10, 60).
std::unique_ptr<Environment> makeMemory(const std::string& name);

// POPGym RepeatPrevious (banco de episodios generado con la librería): popgym_rp4, popgym_rp8.
std::unique_ptr<Environment> makePopGym(const std::string& name);
std::unique_ptr<Environment> makeBsuite(const std::string& name);
std::unique_ptr<Environment> makeTMaze(const std::string& name);    // tmaze<N>   // bsuite_mem<L>[b<B>]

// Gymnasium LunarLander-v3 discreto (Box2D), fitness = retorno de la librería; ver src/env_lunar.cpp.
struct LunarSpec {
    int    max_steps = 1000;   // TimeLimit de la librería
    double gravity   = -10.0;
    bool   wind      = false;  // `lunar_wind`: enable_wind=True de la librería (wind_power 15, turbulence_power 1.5)
    int    mask      = 0;      // 0 = observación completa; 1 = LunarLander-P (x, y, ángulo, patas: sin velocidades);
                               // 2 = LunarLander-V (ẋ, ẏ, θ̇, patas: sin posiciones). Wrappers de Ni et al. 2022 (pomdp-baselines)
};
std::unique_ptr<Environment> makeLunarLander(const LunarSpec& spec);

// Gymnasium InvertedDoublePendulum-v5 (MuJoCo), fitness = retorno de la librería; ver src/env_mjidp.cpp.
struct MjIdpSpec {
    int  max_steps = 1000;     // TimeLimit de la librería
    bool pos_only  = false;    // true = mjidp_p: sólo x, sin/cos de los dos ángulos (sin velocidades ni fuerza de restricción)
    int  frame_skip = 5;       // pasos de física de 10 ms por decisión (librería: 5). Ablación `_fs<k>`: k < 5 = decidir más seguido;
                               // el tope de pasos se escala (1000·5/k) para conservar el horizonte de 50 s
};
std::unique_ptr<Environment> makeMjIdp(const MjIdpSpec& spec);

// Gymnasium Hopper-v5 (MuJoCo), fitness = retorno de la librería; ver src/env_mjhopper.cpp.
struct MjHopperSpec {
    int  max_steps  = 1000;
    bool pos_only   = false;   // true = mjhopper_p (Hopper-P de Ni et al. 2022): sin velocidades
    int  frame_skip = 4;       // librería: 4 (dt 0.008 s); `_fs<k>` como ablación
    double healthy_reward = 1.0;   // argumento del constructor de la librería; `_h0` = 0: sólo avance − costo, termina al caer
};
std::unique_ptr<Environment> makeMjHopper(const MjHopperSpec& spec);

// Gymnasium Walker2d-v5 (MuJoCo), fitness = retorno de la librería; ver src/env_mjwalker.cpp.
struct MjWalkerSpec {
    int  max_steps  = 1000;
    bool pos_only   = false;      // true = mjwalker_p (Walker-P de Ni et al. 2022): sin velocidades
    int  frame_skip = 4;          // librería: 4
    double healthy_reward = 1.0;  // `_h0` = 0
    double reset_noise = 5e-3;    // `_rn<k>` = k/1000
};
std::unique_ptr<Environment> makeMjWalker(const MjWalkerSpec& spec);

// Gymnasium Ant-v5 (MuJoCo), fitness = retorno de la librería; ver src/env_mjant.cpp.
struct MjAntSpec {
    int  max_steps  = 1000;
    int  obs        = 1;          // 0 = mjant_p (13, sólo posiciones), 1 = mjant (27, sin contactos), 2 = mjant_c (105, por defecto de la librería)
    int  frame_skip = 5;          // librería: 5 (dt 0.05 s)
    double healthy_reward = 1.0;  // `_h0` = 0
    double reset_noise = 0.1;     // `_rn<k>` = k/100
};
std::unique_ptr<Environment> makeMjAnt(const MjAntSpec& spec);

// InvertedPendulum-v5 (mjip) y Swimmer-v5 (mjswimmer) sobre MjGymSim; ver src/env_mjgym.cpp.
struct MjGymSpec { int max_steps = 1000; bool pos_only = false; int frame_skip = 0; double reset_noise = -1.0; };   // frame_skip 0 / reset_noise < 0 = los de la librería; sufijos _fs<k>, _rn<k> (ruido = k/100)
std::unique_ptr<Environment> makeMjIp(const MjGymSpec& spec);
std::unique_ptr<Environment> makeMjSwimmer(const MjGymSpec& spec);
std::unique_ptr<Environment> makeMjHalfCheetah(const MjGymSpec& spec);   // HalfCheetah-v5 (mjhalfcheetah[_p])
std::unique_ptr<Environment> makeMjReacher(const MjGymSpec& spec);       // Reacher-v5 (mjreacher[_p]); max_steps 50 por defecto
std::unique_ptr<Environment> makeMjPusher(const MjGymSpec& spec);       // Pusher-v5 (mjpusher[_p]); max_steps 100 por defecto
// dm_control: dmc_cartpole_{swingup,swingup_sparse,balance,balance_sparse} | dmc_pointmass_{easy,hard} | dmc_reacher_{easy,hard} [_p]
struct DmcSpec { std::string task; bool pos_only = false; int max_steps = 1000; };
std::unique_ptr<Environment> makeDmc(const DmcSpec& spec);

// Sin robot: puntaje al azar (deriva neutral), neutro_<observaciones>_<salidas>[_e<k>: k % de empates]; ver src/env_neutro.cpp.
std::unique_ptr<Environment> makeNeutro(const std::string& name);

std::unique_ptr<Environment> makeEnvironment(const std::string& name);

// Entorno por nombre con todos los sufijos (src/env_factory.cpp). max_steps 1000 y pole2_half 0.05 son los defaults del binario.
std::unique_ptr<Environment> makeEnvironmentByName(const std::string& env_name, int max_steps = 1000, double pole2_half = 0.05);

} // namespace neat
