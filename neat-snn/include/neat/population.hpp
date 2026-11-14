#pragma once
#include <fstream>
#include <unordered_map>
#include <memory>
#include <vector>
#include "neat/config.hpp"
#include "neat/environment.hpp"
#include "neat/genome.hpp"
#include "neat/operators.hpp"
#include "neat/selector.hpp"

namespace neat {

struct Species {
    int    id;
    Genome representative;
    std::vector<size_t> members;     // índices en Population::genomes
    double best_fitness   = -1e300;
    int    last_improved  = 0;
    int    age            = 0;
    double adj_sum        = 0.0;
    int    offspring      = 0;
};

class Population {
public:
    Population(Config cfg, std::unique_ptr<Environment> env);
    void run();

private:
    Config                             cfg;
    Rng                                rng;
    InnovationTracker                  tracker;
    std::vector<OperatorEntry>         ops;
    std::unique_ptr<OperatorSelector>  selector;
    std::vector<double> case_probs;        // tasas del caso (--probs): primera generación de los AOS sin distribución inicial
    std::unique_ptr<Environment>       env;

    std::vector<Genome>  genomes;
    std::vector<Species> species;
    int    next_species_id = 0;
    long   next_genome_id  = 0;
    int    generation      = 0;
    long   evaluations     = 0;
    Genome best_ever;
    bool   solved          = false;
    int    solved_gen      = -1;

    std::ofstream gen_log, op_log, lineage_log;

    // Para el crédito diferido por linaje: operador y padre de genomas recientes
    struct AncestorRecord { int op; long parent_a; int gen; int ctx; };
    std::vector<double> fitness_edges;   // umbrales de fitness de la generación actual para los contextos (ctx_edges)
    std::ofstream ctx_log;
    int contextOf(double parent_fitness) const;
    std::unordered_map<long, AncestorRecord> ancestry;

    void evaluate();
    void assignCredit();
    void speciate();
    void logGeneration(double elapsed_s);
    void reproduce();
    Genome makeChild(const Species& sp, const std::vector<size_t>& pool);
    void applyOperator(Genome& child);
    void removeCycles(Genome& g) const;
    void writeBestGenome() const;
    void openLogs(bool resume);                 // trunca los logs a la generación del punto de control y sigue en append
    void saveCheckpoint() const;                // <out>/checkpoint.txt (atómico) [+ ckpt/gen_NNNNN.txt]
    bool loadCheckpoint(const std::string& path);
    void testGeneralization();   // --test-episodes: mejor genoma sobre episodios no vistos
    double heldOut(const Genome& g, unsigned marker, int n);   // media de n episodios reservados (semillas marker+e)
    void probeGeneration();      // --test-every: test.csv
    void reevalChampion();       // --reeval-top
    std::ofstream test_log;
};

} // namespace neat
