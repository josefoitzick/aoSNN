#pragma once
#include <cstdint>
#include <iosfwd>
#include <map>
#include <random>
#include <string>
#include <utility>
#include <vector>
#include "core/network.hpp"
#include "neat/config.hpp"

namespace neat {

using Rng = std::mt19937_64;

enum class Role { Input, Hidden, Output };

struct NeuronGene {
    int        id;
    Role       role;
    NeuronType type;
    double     i_offset;
    double     tau_exc;
    double     tau_inh;
};

struct ConnectionGene {
    int    innov;
    int    pre;
    int    post;
    double magnitude;   // >= 0; el signo lo da `excitatory`
    bool   excitatory;
    bool   enabled;
    double signedWeight() const { return excitatory ? magnitude : -magnitude; }
};

// Números de innovación globales (histórico de toda la corrida).
struct InnovationTracker {
    std::map<std::pair<int,int>, int> conn_innov;  // (pre,post) -> innov
    std::map<int, int>                split_node;  // innov dividido -> id de neurona creada
    int next_innov = 0;
    int next_node  = 0;

    int connection(int pre, int post);
    int splitNode(int innov);        // id de la neurona que divide `innov` (creada si no existía)
    int freshNode() { return next_node++; }
};

struct Genome {
    long id = -1;
    std::vector<NeuronGene>     neurons;      // ordenadas por id
    std::vector<ConnectionGene> connections;  // ordenadas por innov

    double fitness          = 0.0;
    double adjusted_fitness = 0.0;
    int    species          = -1;

    // Linaje (para asignación de crédito del AOS y para el Experimento 0)
    long   parent_a       = -1;
    long   parent_b       = -1;
    int    op             = -1;      // índice del operador aplicado (-1: ninguno / élite)
    int    ctx            = 0;       // contexto (cubeta de rango del padre) con que se eligió el operador
    bool   from_crossover = false;
    double parent_fitness = 0.0;     // fitness del padre más apto
    int    parent_hidden  = 0;       // tamaño del padre más apto (para --size-penalty)
    int    parent_conns   = 0;
    // Estadísticas de la última evaluación (features para AOS contextual)
    double total_spikes   = 0.0;
    double silent_fraction = 0.0;
    std::vector<double> sa;          // política de mutación heredada (selector sa; vacío en los demás)
    int    island = 0;               // subpoblación aislada (--islands; 0 si no se usan)
    // Señal de la red sana (sección 62): lo que bajó el daño de esta red con su operador y la casilla en que quedó. Se usan al pagar los premios de la misma generación, antes de
    // cualquier punto de control: por eso no se guardan en él.
    double sana_r = 0.0;
    int    sana_sig = 0;

    const NeuronGene*     findNeuron(int nid) const;
    NeuronGene*           findNeuron(int nid);
    const ConnectionGene* findConnection(int innov) const;
    bool hasConnection(int pre, int post) const;         // sea o no enabled
    bool createsCycle(int pre, int post) const;           // sólo conexiones enabled
    bool directa(const ConnectionGene& c) const;          // va de un sensor a una neurona de salida, sin pasar por ocultas
    std::vector<char> atadas() const;                     // --sensor-atado: por conexión, 1 si es la única directa y encendida que le queda a su sensor
    int  sensoresSueltos(bool camino) const;              // sensores que no llegan a ninguna neurona de salida por conexiones encendidas y con peso distinto de cero: directas, o por cualquier camino
    void atarSensores();                                  // --sensor-atado, tras un cruce: al sensor que quedó sin ninguna directa encendida le enciende la más antigua que tenga apagada
    int  numInputs() const;
    int  numOutputs() const;
    int  numHidden() const;
    int  numEnabled() const;
    void sortGenes();
    std::string summary() const;
};

// Genoma mínimo: entradas totalmente conectadas a salidas (NEAT clásico).
Genome makeMinimalGenome(int n_inputs, int n_outputs, InnovationTracker& tracker,
                         Rng& rng, const Config& cfg);

// Fenotipo: red fresca construida desde el genoma.
Network buildNetwork(const Genome& g, const Config& cfg);

// Serialización completa (todos los campos, incluido el linaje) para los puntos de control (src/genome_io.cpp).
void   writeGenomeRaw(std::ostream& os, const Genome& g);
Genome readGenomeRaw(std::istream& is);

// Población guardada en un punto de control (checkpoint.txt / ckpt/gen_NNNNN.txt): sólo lo que necesita evoviz.
struct CheckpointPopulation { int generation = 0; long evaluations = 0; std::vector<Genome> genomes; Genome best_ever; };
CheckpointPopulation readCheckpointPopulation(const std::string& path);

// Lee un best_genome.txt escrito por Population::writeBestGenome (src/genome_io.cpp).
Genome readGenomeText(const std::string& path);
const char* typeName(NeuronType t);              // population.cpp
NeuronType  typeFromName(const std::string& n);  // genome_io.cpp

// Distancia de compatibilidad (especiación).
double compatibility(const Genome& a, const Genome& b, const Config& cfg);

// Cruce NEAT: `fit` es el padre más apto (sus genes disjuntos/excedentes se heredan).
Genome crossover(const Genome& fit, const Genome& other, bool equal_fitness,
                 Rng& rng, const Config& cfg);

} // namespace neat
