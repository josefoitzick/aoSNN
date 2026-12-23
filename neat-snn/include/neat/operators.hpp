#pragma once
#include <memory>
#include <string>
#include <vector>
#include "neat/genome.hpp"

namespace neat {

struct MutationContext {
    Genome&            g;
    Rng&               rng;
    InnovationTracker& tracker;
    const Config&      cfg;
};

// Un operador de mutación. apply() devuelve false si no era aplicable al
// genoma (p. ej. no quedan pares libres para AddConnection); en ese caso el
// genoma no cambia y el selector puede elegir otro.
class Operator {
public:
    virtual ~Operator() = default;
    virtual std::string name() const = 0;
    virtual bool apply(MutationContext& ctx) = 0;
    // ¿Este genoma puede recibir el operador? Lo consulta --op-mask; no consume números aleatorios ni cambia nada.
    virtual bool applicable(const Genome& /*g*/, const Config& /*cfg*/) const { return true; }
    // Sonda (--opprobe): el hijo nace de un cruce con otro padre de la misma especie en vez de ser copia del padre.
    virtual bool wantsMate() const { return false; }
};

// Portafolio completo, en orden fijo (el índice es el id del operador en los logs).
struct OperatorEntry {
    std::unique_ptr<Operator> op;
    double static_prob;   // tasa del baseline "NEAT estático"
};
std::vector<OperatorEntry> makeOperatorPortfolio(double fine_rate = 0.0);
// Portafolio v2: 6 operadores-estrategia (afinar, sacudir, recablear, crecer, podar, neuronas), todos a 1/6.
std::vector<OperatorEntry> makeOperatorPortfolioV2();
// Portafolio leído de un archivo (--portfolio <archivo>, --opprobe <archivo>). Una línea por operador: «nombre tasa tipo [clave=valor ...]».
//   tipos sobre conexiones: pesos (sigma) | reasignar | signo | toggle | menos_conex       tipos sobre neuronas: tipo | corriente (sigma) | tau (sigma)
//   estructura: mas_conex | mas_neurona | menos_neurona       otros: varios (k operadores clásicos al azar) | cruce (sin mutación)
//   cuántos genes toca: n=3 (tres distintos) o frac=0.1 (cada uno con esa probabilidad, al menos uno); por defecto n=1
std::vector<OperatorEntry> makeOperatorPortfolioFile(const std::string& path);

// Operadores individuales
class AddNode          : public Operator { public: std::string name() const override { return "add_node"; }        bool apply(MutationContext&) override; bool applicable(const Genome&, const Config&) const override; };
class AddConnection    : public Operator { public: std::string name() const override { return "add_conn"; }        bool apply(MutationContext&) override; bool applicable(const Genome&, const Config&) const override; };
class DeleteConnection : public Operator { public: std::string name() const override { return "del_conn"; }        bool apply(MutationContext&) override; bool applicable(const Genome&, const Config&) const override; };
class DeleteNode       : public Operator { public: std::string name() const override { return "del_node"; }        bool apply(MutationContext&) override; bool applicable(const Genome&, const Config&) const override; };
class ToggleEnable     : public Operator { public: std::string name() const override { return "toggle"; }          bool apply(MutationContext&) override; bool applicable(const Genome& g, const Config&) const override { return !g.connections.empty(); } };
class PerturbWeights   : public Operator { public: std::string name() const override { return "perturb_w"; }       bool apply(MutationContext&) override; bool applicable(const Genome& g, const Config&) const override { return !g.connections.empty(); } };
// Ajuste fino: mueve 1 peso (o 2, con prob. 0.5) con σ = cfg.fine_sigma. Complementa a perturb_w, que sacude el 90 % con σ 2.
class PerturbWeightsFine : public Operator { public: std::string name() const override { return "perturb_w_fine"; } bool apply(MutationContext&) override; bool applicable(const Genome& g, const Config&) const override { return !g.connections.empty(); } };
class ReassignWeight   : public Operator { public: std::string name() const override { return "reassign_w"; }      bool apply(MutationContext&) override; bool applicable(const Genome& g, const Config&) const override { return !g.connections.empty(); } };
class FlipPolarity     : public Operator { public: std::string name() const override { return "flip_polarity"; }   bool apply(MutationContext&) override; bool applicable(const Genome& g, const Config&) const override { return !g.connections.empty(); } };
class ChangeNeuronType : public Operator { public: std::string name() const override { return "neuron_type"; }     bool apply(MutationContext&) override; };
class PerturbIOffset   : public Operator { public: std::string name() const override { return "i_offset"; }        bool apply(MutationContext&) override; };
class PerturbTau       : public Operator { public: std::string name() const override { return "tau"; }             bool apply(MutationContext&) override; };

} // namespace neat
