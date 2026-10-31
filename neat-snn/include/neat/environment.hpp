#pragma once
#include <cstdint>
#include <memory>
#include <string>
#include <vector>
#include "core/network.hpp"
#include "neat/config.hpp"

namespace neat {

struct EvalStats {
    double total_spikes   = 0.0;   // spikes de toda la red en el episodio
    double output_spikes  = 0.0;
    int    steps          = 0;     // pasos de entorno ejecutados
    double silent_fraction = 0.0;  // fracción de neuronas que nunca dispararon
};

// Controlador: envuelve una Network y la usa como política.
//  - Observación normalizada a [-1,1] -> corrientes en [0, i_max]
//    (con split_inputs: dos neuronas por observación, parte positiva y negativa)
//  - Simula window_ms por paso del entorno SIN reiniciar el estado de membrana
//  - Salida: tasa de disparo de cada neurona de salida en [0,1]
class SnnController {
    Network&            net;
    const Config&       cfg;
    std::vector<double> currents;
    std::vector<int>    spike_counts;   // por neurona, para silent_fraction
    EvalStats           stats;
public:
    SnnController(Network& n, const Config& c);
    static int inputNeuronsFor(int obs_dim, const Config& c) { return c.split_inputs ? 2 * obs_dim : obs_dim; }
    void reset();                                           // inicio de episodio
    std::vector<double> act(const std::vector<double>& obs); // obs en [-1,1]
    const EvalStats& getStats() const { return stats; }
    void finalizeStats();
};

class Environment {
public:
    virtual ~Environment() = default;
    virtual std::string name() const = 0;
    virtual int obsDim() const = 0;       // observaciones (antes del split)
    virtual int numOutputs() const = 0;   // neuronas de salida que necesita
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

// Tarea de memoria/conteo de rl-tools: memory (horizonte 10, 20 pasos), memory_long (10, 60).
std::unique_ptr<Environment> makeMemory(const std::string& name);

// POPGym RepeatPrevious (banco de episodios generado con la librería): popgym_rp4, popgym_rp8.
std::unique_ptr<Environment> makePopGym(const std::string& name);
std::unique_ptr<Environment> makeBsuite(const std::string& name);
std::unique_ptr<Environment> makeTMaze(const std::string& name);    // tmaze<N>   // bsuite_mem<L>[b<B>]

std::unique_ptr<Environment> makeEnvironment(const std::string& name);

} // namespace neat
