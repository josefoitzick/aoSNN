#pragma once
#include <array>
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
    int    island         = 0;
};

class Population {
    GenStats genStats() const;
public:
    Population(Config cfg, std::unique_ptr<Environment> env);
    void run();
    void probeOperators();                      // --opprobe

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
    // Crédito pareado (§26): padres que no quedaron como élite, reevaluados en los episodios de la generación de sus hijos
    std::vector<Genome> pair_parents;
    struct Pending { int op; int gen; int ctx; };
    std::unordered_map<long, Pending> pending;          // pardelay: hijos no neutros que esperan su juicio
    std::ofstream par_log;

    void evaluate();
    void assignCredit();
    void speciate();
    void logGeneration(double elapsed_s);
    void reproduce();
    Genome makeChild(const Species& sp, const std::vector<size_t>& pool);
    void applyOperator(Genome& child);
    std::vector<int> mask_seen;                 // --op-mask: hijos de la generación que podían recibir cada operador
    // La red sana como señal (sección 62): encendida con --premio-sana > 0 o --q-estado sana
    bool   sana_on = false, caso_rama = false;  // caso_rama: case_probs vale también en la primera generación de una rama (--adopt)
    int    sana_tope = 0;                       // parte entera de (1 + sana_cuota) * neuronas iniciales; las que pasan de ahí sobran
    std::ofstream sana_log;                     // sana.csv, cada 25 generaciones
    std::array<int, 2> danoDe(const Genome& g) const;   // {sensores sueltos, neuronas que sobran}
    void   logSana();
    void removeCycles(Genome& g) const;
    // sa (fase 2, segunda vuelta): política de mutación heredada en el genoma
    std::vector<double> sa_base, sa_sum;   // mezcla base del caso; suma de las mezclas aplicadas en la generación (registro)
    int    sa_feats = 0, sa_cnt = 0;
    double sa_mean_neurons = 1.0, sa_x[4] = {0, 0, 0, 0};
    unsigned long long sa_rs = 0;
    double saUrand();
    std::vector<double> saProbs(const Genome& g) const;
    // Islas (§20)
    std::vector<std::vector<double>> isl_theta, isl_probs;   // logits por isla (free) y mezcla vigente por isla
    std::vector<double> isl_base, isl_d, isl_logged;         // mezcla base; diferencia normalizada isla 0 − isla 1 por generación de la ventana
    double isl_lambda_c = 0.0;
    int    isl_window = 0, isl_decisions = 0;
    unsigned long long isl_rs = 0;
    std::ofstream isl_log;
    double islUrand();
    void   islandMixes();        // recalcula isl_probs (antes de reproducir)
    void   islandStep();         // tras evaluar: acumula la ventana, decide, migra
    std::vector<double> islandLambda() const;
    // Crítico (§23)
    struct CritNode { int leaf, feat; double thr; int miss_left, left, right; double val; };
    std::vector<std::vector<CritNode>> crit_trees;
    std::vector<std::vector<double>>   crit_cands;
    double crit_base = 0.0, crit_scale = 1.0, crit_n0 = 0.0, crit_c0 = 1.0, crit_pg = 0.0, crit_pe = 0.0;
    int    crit_H = 4, crit_kmax = 15, crit_top = 40;
    std::vector<double> crit_probs, crit_L, crit_neur;       // mezcla vigente; nivel y tamaño relativo en cada punto de sonda
    std::vector<std::array<double, 7>> crit_ring;            // últimas 50 generaciones: best, mean, best_neur, mean_neur, mean_conns, especies, silent
    std::ofstream crit_log;
    void   loadCritic(const std::string& path);
    double critQ(const std::vector<double>& x) const;
    void   criticStep(bool early = false);
    // Política con estado (--policy): comparte con el crítico el estado, la mezcla vigente (crit_probs) y el bloque del punto de control
    struct Policy {
        struct Action { char kind; std::vector<double> v; };   // m = mezcla de destino, x = factores por operador, k = mantener
        std::vector<int> vars;                                  // índices del estado (orden de critico.csv)
        std::vector<Action> act;
        std::vector<std::vector<double>> cuts, q;               // tabla: cortes por variable y valor de cada acción por celda
        std::vector<double> mean, sd, w1, b1, w2, b2;           // red: entrada normalizada, una capa tanh de h unidades (0 = lineal)
        int h = 0; double step = 1.0, temp = 0.0, eps = 0.0, floor = 0.005; bool direct = false;
    } pol;
    std::ofstream pol_log;
    void   loadPolicy(const std::string& path);
    std::vector<double> policyScores(const std::vector<double>& x, int& cell) const;
    void   policyStep(const std::vector<double>& x);
    // Ramas (--adopt)
    int    adopt_gen = -1;                       // generación en que se tomó la población de otra corrida; -1 = no es una rama
    bool   adopt_now = false;                    // recién adoptada en este arranque (no reanudada)
    Genome best_post;                            // mejor individuo desde el cambio (best_ever puede ser anterior y tapar el efecto)
    void   rebuildCriticHistory();
    void writeBestGenome() const;
    void openLogs(bool resume);                 // trunca los logs a la generación del punto de control y sigue en append
    void saveCheckpoint() const;                // <out>/checkpoint.txt (atómico) [+ ckpt/gen_NNNNN.txt]
    bool loadCheckpoint(const std::string& path);
    void testGeneralization(const Genome& g, const std::string& suffix);   // --test-episodes: genoma sobre episodios no vistos
    double heldOut(const Genome& g, unsigned marker, int n);   // media de n episodios reservados (semillas marker+e)
    void probeGeneration();      // --test-every: test.csv
    void reevalChampion();       // --reeval-top
    std::ofstream test_log;
};

} // namespace neat
