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
};

// Portafolio completo, en orden fijo (el índice es el id del operador en los logs).
struct OperatorEntry {
    std::unique_ptr<Operator> op;
    double static_prob;   // tasa del baseline "NEAT estático"
};
std::vector<OperatorEntry> makeOperatorPortfolio(double fine_rate = 0.0);
// Portafolio v2: 6 operadores-estrategia (afinar, sacudir, recablear, crecer, podar, neuronas), todos a 1/6.
std::vector<OperatorEntry> makeOperatorPortfolioV2();

// Operadores individuales
class AddNode          : public Operator { public: std::string name() const override { return "add_node"; }        bool apply(MutationContext&) override; };
class AddConnection    : public Operator { public: std::string name() const override { return "add_conn"; }        bool apply(MutationContext&) override; };
class DeleteConnection : public Operator { public: std::string name() const override { return "del_conn"; }        bool apply(MutationContext&) override; };
class DeleteNode       : public Operator { public: std::string name() const override { return "del_node"; }        bool apply(MutationContext&) override; };
class ToggleEnable     : public Operator { public: std::string name() const override { return "toggle"; }          bool apply(MutationContext&) override; };
class PerturbWeights   : public Operator { public: std::string name() const override { return "perturb_w"; }       bool apply(MutationContext&) override; };
// Ajuste fino: mueve 1 peso (o 2, con prob. 0.5) con σ = cfg.fine_sigma. Complementa a perturb_w, que sacude el 90 % con σ 2.
class PerturbWeightsFine : public Operator { public: std::string name() const override { return "perturb_w_fine"; } bool apply(MutationContext&) override; };
class ReassignWeight   : public Operator { public: std::string name() const override { return "reassign_w"; }      bool apply(MutationContext&) override; };
class FlipPolarity     : public Operator { public: std::string name() const override { return "flip_polarity"; }   bool apply(MutationContext&) override; };
class ChangeNeuronType : public Operator { public: std::string name() const override { return "neuron_type"; }     bool apply(MutationContext&) override; };
class PerturbIOffset   : public Operator { public: std::string name() const override { return "i_offset"; }        bool apply(MutationContext&) override; };
class PerturbTau       : public Operator { public: std::string name() const override { return "tau"; }             bool apply(MutationContext&) override; };

} // namespace neat
