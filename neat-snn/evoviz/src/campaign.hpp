// evoviz: modelo de datos de una campaña NEAT-SNN tal como la dejan los lanzadores:
//   <campaña>/<env>/<cond>/s<semilla>/{config.txt, gen.csv, test.csv, ops.csv, best_genome.txt, checkpoint.txt, ckpt/gen_NNNNN.txt}
// Sin dependencias gráficas: se compila y prueba en cualquier máquina (tests/).
#pragma once
#include <filesystem>
#include <map>
#include <string>
#include <vector>
#include "neat/genome.hpp"

namespace evoviz {

struct GenRow  { int gen = 0; double best_fit = 0, mean_fit = 0, best_ever = 0; int n_species = 0, best_neurons = 0, best_conns = 0; double mean_neurons = 0, mean_conns = 0; };
struct TestRow { int gen = 0; double best_fit = 0, probe_gen_best = 0, best_ever_fit = 0, probe_best_ever = 0; };

// Grupos de condiciones con color y orden fijos (los mismos que render/render_mj.py)
struct Group { std::string cond, label; float rgb[3]; };
const std::vector<Group>& groups();
int groupIndex(const std::string& cond);          // índice en groups(); desconocido -> último + 1 (gris)
const Group& groupOf(const std::string& cond);
const Group& groupAt(int idx);                   // por índice de groupIndex(); fuera de rango -> gris

// Unidades del entorno: fitness / div = valor en `unit`
struct Units { double div = 1.0; std::string unit; std::string name; };
Units unitsFor(const std::string& env);

struct Run {
    std::filesystem::path dir;
    std::string env, cond;
    int seed = 0;
    std::map<std::string, std::string> config;    // config.txt
    std::vector<GenRow>  gens;                    // gen.csv
    std::vector<TestRow> tests;                   // test.csv (curva reservada): puede faltar
    std::vector<std::string> op_names;            // ops.csv
    std::vector<std::vector<float>> op_probs;     // [índice de gen][op], alineado con gens
    std::vector<int> ckpt_gens;                   // generaciones con ckpt/gen_NNNNN.txt (+ checkpoint.txt)
    bool finished = false;                        // best_genome.txt existe
    double exam = 0; bool has_exam = false;       // generalization.txt: test_mean

    int lastGen() const { return gens.empty() ? 0 : gens.back().gen; }
    // Generaciones en las que se puede reconstruir un genoma: puntos de control y, si terminó, la última (best_genome.txt)
    std::vector<int> availableGens() const;
    // Punto de control disponible más cercano por debajo de `gen` (o -1)
    int nearestGen(int gen) const;
    std::string ckptPath(int gen) const;
    const GenRow*  genRow(int gen) const;
    const TestRow* testRow(int gen) const;        // fila con gen <= `gen` más cercana
};

enum class Who { GenBest, BestEver, Population };

struct Campaign {
    std::filesystem::path dir;
    std::string name;
    std::vector<Run> runs;
    std::vector<std::string> envs, conds;
    std::vector<int> seedsOf(const std::string& env) const;
    std::vector<const Run*> select(const std::string& env, const std::vector<std::string>& conds, const std::vector<int>& seeds) const;
    // Unión de generaciones disponibles en los runs dados
    std::vector<int> gensOf(const std::vector<const Run*>& rs) const;
};

Campaign loadCampaign(const std::filesystem::path& dir);

// Genomas de una corrida en una generación: GenBest = mejor de la población guardada (o best_genome.txt en la última
// generación si no hay checkpoint), BestEver = mejor histórico del checkpoint, Population = los `top` mejores.
std::vector<neat::Genome> genomesAt(const Run& r, int gen, Who who, int top = 1);

} // namespace evoviz
