// evoviz: modelo de datos de una campaña NEAT-SNN tal como la dejan los lanzadores:
//   <campaña>/<env>/<cond>/s<semilla>/{config.txt, gen.csv, test.csv, ops.csv, best_genome.txt, checkpoint.txt, ckpt/gen_NNNNN.txt}
// Sin dependencias gráficas: se compila y prueba en cualquier máquina (tests/).
#pragma once
#include <atomic>
#include <filesystem>
#include <map>
#include <string>
#include <vector>
#include "neat/genome.hpp"

namespace evoviz {

struct GenRow  { int gen = 0; double best_fit = 0, mean_fit = 0, best_ever = 0; int n_species = 0, best_neurons = 0, best_conns = 0; double mean_neurons = 0, mean_conns = 0; };
struct PopRow  { int gen = 0, n = 0; double fmin = 0, p10 = 0, p25 = 0, p50 = 0, p75 = 0, p90 = 0, fmax = 0; int neurons_p50 = 0, neurons_max = 0, conns_p50 = 0, conns_max = 0, species = 0; };
struct TestRow { int gen = 0; double best_fit = 0, probe_gen_best = 0, best_ever_fit = 0, probe_best_ever = 0; };

// Estilo de un brazo (condición): etiqueta legible, familia de método y color. El color sigue a la familia (8 tonos fijos,
// validados para fondo oscuro) y la variante dentro de la familia cambia la claridad y el marcador: es función sólo del
// nombre del brazo, nunca de qué otros brazos hay en pantalla.
struct ArmStyle { std::string label, family; int fam = 0, variant = 0, order = 0; float rgb[3] = {0.55f, 0.57f, 0.6f}; bool reference = false; };
ArmStyle armStyle(const std::string& cond);
void setArmNames(const std::map<std::string, std::string>& names);      // nombres en palabras de los brazos de la campaña abierta (evoviz/numeros/corridas.json)
int armRole(const std::string& name);              // por el nombre en palabras: 9 mezcla fija, 10 mezcla afinada, 11 AOS sin estado, 12 AOS con estado, versiones anteriores, 13 AOS con estado de la tesis (Q-learning tabular), 0 otra cosa
void armRoleColor(int role, float rgb[3]);
std::string armShort(const std::string& name);           // el mismo nombre, corto: «AOS sin estado · uniforme»
std::string opWords(const std::string& code);           // operador en palabras: add_node -> agregar neurona
int armOrder(const std::string& cond);            // orden estable para listas y pistas (referencias primero)

// Unidades del entorno: fitness / div = valor en `unit`
struct Units { double div = 1.0; std::string unit; std::string name; };
Units unitsFor(const std::string& env);          // igual que unidades() en tools/evoviz_corridas.py
std::string taskName(const std::string& env);    // la tarea en palabras: «Hopper, gravedad de Marte»
bool walks(const std::string& env);              // los robots que avanzan (aunque su puntaje no sea una distancia)

struct Run {
    std::filesystem::path dir;
    std::string env, cond;
    int seed = 0;
    std::map<std::string, std::string> config;    // config.txt
    std::vector<GenRow>  gens;                    // gen.csv
    std::vector<TestRow> tests;                   // test.csv (curva reservada): puede faltar
    std::vector<std::string> op_names;            // ops.csv
    std::vector<std::vector<float>> op_probs;     // [índice de gen][op], alineado con gens
    std::vector<std::vector<float>> op_applied, op_improved;   // hijos creados por el operador y cuántos mejoraron al padre
    std::vector<PopRow> pop;                      // pop.csv (percentiles de la población; sólo en paquetes livianos)
    std::filesystem::path assets;                 // <campaña>/_assets (calibración que usó la corrida), si existe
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

// `progress` (opcional) se va llenando con las corridas leídas, para mostrar avance desde otro hilo.
Campaign loadCampaign(const std::filesystem::path& dir, std::atomic<int>* progress = nullptr);

// Red del campeón de una corrida: campeon.txt (todos los decimales, tools/evoviz_tabla.py) si está; si no, best_genome.txt, que redondea los pesos.
neat::Genome readChampion(const std::filesystem::path& dir);

// Genomas de una corrida en una generación: GenBest = mejor de la población guardada (o best_genome.txt en la última
// generación si no hay checkpoint), BestEver = mejor histórico del checkpoint, Population = los `top` mejores.
std::vector<neat::Genome> genomesAt(const Run& r, int gen, Who who, int top = 1);

} // namespace evoviz
