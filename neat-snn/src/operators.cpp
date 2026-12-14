#include "neat/operators.hpp"
#include <algorithm>
#include <cmath>

namespace neat {

namespace {

template <class T>
T& pick(std::vector<T>& v, Rng& rng) {
    std::uniform_int_distribution<size_t> d(0, v.size() - 1);
    return v[d(rng)];
}

double clampd(double x, double lo, double hi) { return std::max(lo, std::min(hi, x)); }

// Índices de neuronas mutables (ocultas y de salida: las de entrada no integran nada útil)
std::vector<size_t> mutableNeurons(const Genome& g) {
    std::vector<size_t> idx;
    for (size_t i = 0; i < g.neurons.size(); i++)
        if (g.neurons[i].role != Role::Input) idx.push_back(i);
    return idx;
}

} // namespace

// ---------------------------------------------------------------- AddNode

bool AddNode::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.numHidden() >= ctx.cfg.max_hidden) return false;
    std::vector<size_t> enabled;
    for (size_t i = 0; i < g.connections.size(); i++)
        if (g.connections[i].enabled) enabled.push_back(i);
    if (enabled.empty()) return false;

    size_t ci = pick(enabled, ctx.rng);
    ConnectionGene old = g.connections[ci];
    g.connections[ci].enabled = false;

    // Id histórico de la neurona que divide esta innovación. Si este genoma ya
    // la tiene (la heredó por cruce), se crea una fresca.
    int nid = ctx.tracker.splitNode(old.innov);
    if (g.findNeuron(nid)) nid = ctx.tracker.freshNode();

    NeuronType type = ctx.cfg.default_type;
    if (ctx.cfg.new_node_random_type) {
        std::uniform_int_distribution<size_t> d(0, ctx.cfg.neuron_types.size() - 1);
        type = ctx.cfg.neuron_types[d(ctx.rng)];
    }
    g.neurons.push_back(NeuronGene{nid, Role::Hidden, type, 0.0, 5.0, 10.0});

    // pre -> nuevo: excitatorio y fuerte (transmite); nuevo -> post: hereda peso y signo
    g.connections.push_back(ConnectionGene{ctx.tracker.connection(old.pre, nid),
                                           old.pre, nid, ctx.cfg.add_node_in_weight, true, true});
    g.connections.push_back(ConnectionGene{ctx.tracker.connection(nid, old.post),
                                           nid, old.post, old.magnitude, old.excitatory, true});
    g.sortGenes();
    return true;
}

// ---------------------------------------------------------------- AddConnection

bool AddConnection::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    // Candidatos: pre cualquiera, post no-entrada, sin conexión previa, sin ciclo si feed-forward
    std::vector<std::pair<int,int>> cands;
    for (const auto& a : g.neurons)
        for (const auto& b : g.neurons) {
            if (b.role == Role::Input || a.id == b.id) continue;
            if (g.hasConnection(a.id, b.id)) continue;
            if (!ctx.cfg.recurrent && g.createsCycle(a.id, b.id)) continue;
            cands.emplace_back(a.id, b.id);
        }
    if (cands.empty()) return false;
    auto [pre, post] = pick(cands, ctx.rng);
    std::uniform_real_distribution<double> w(0.0, ctx.cfg.w_init_max);
    std::bernoulli_distribution exc(ctx.cfg.p_excitatory);
    g.connections.push_back(ConnectionGene{ctx.tracker.connection(pre, post),
                                           pre, post, w(ctx.rng), exc(ctx.rng), true});
    g.sortGenes();
    return true;
}

// ---------------------------------------------------------------- DeleteConnection

bool DeleteConnection::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.size() <= 1) return false;
    std::uniform_int_distribution<size_t> d(0, g.connections.size() - 1);
    g.connections.erase(g.connections.begin() + d(ctx.rng));
    return true;
}

// ---------------------------------------------------------------- DeleteNode

bool DeleteNode::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    std::vector<size_t> hidden;
    for (size_t i = 0; i < g.neurons.size(); i++)
        if (g.neurons[i].role == Role::Hidden) hidden.push_back(i);
    if (hidden.empty()) return false;
    size_t ni = pick(hidden, ctx.rng);
    int nid = g.neurons[ni].id;
    g.neurons.erase(g.neurons.begin() + ni);
    g.connections.erase(std::remove_if(g.connections.begin(), g.connections.end(),
        [nid](const ConnectionGene& c) { return c.pre == nid || c.post == nid; }),
        g.connections.end());
    return true;
}

// ---------------------------------------------------------------- ToggleEnable

bool ToggleEnable::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.empty()) return false;
    ConnectionGene& c = pick(g.connections, ctx.rng);
    c.enabled = !c.enabled;
    return true;
}

// ---------------------------------------------------------------- PerturbWeights

bool PerturbWeights::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.empty()) return false;
    std::normal_distribution<double> n(0.0, ctx.cfg.w_sigma);
    std::bernoulli_distribution touch(ctx.cfg.perturb_fraction);
    bool any = false;
    for (auto& c : g.connections) {
        if (!touch(ctx.rng)) continue;
        c.magnitude = clampd(c.magnitude + n(ctx.rng), 0.0, ctx.cfg.w_max);
        any = true;
    }
    if (!any) {  // garantizar al menos una
        ConnectionGene& c = pick(g.connections, ctx.rng);
        c.magnitude = clampd(c.magnitude + n(ctx.rng), 0.0, ctx.cfg.w_max);
    }
    return true;
}

// ---------------------------------------------------------------- PerturbWeightsFine

bool PerturbWeightsFine::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.empty()) return false;
    std::normal_distribution<double> n(0.0, ctx.cfg.fine_sigma);
    int k = std::bernoulli_distribution(0.5)(ctx.rng) ? 2 : 1;
    for (int i = 0; i < k; i++) { ConnectionGene& c = pick(g.connections, ctx.rng); c.magnitude = clampd(c.magnitude + n(ctx.rng), 0.0, ctx.cfg.w_max); }
    return true;
}

// ---------------------------------------------------------------- ReassignWeight

bool ReassignWeight::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.empty()) return false;
    std::uniform_real_distribution<double> w(0.0, ctx.cfg.w_max);
    pick(g.connections, ctx.rng).magnitude = w(ctx.rng);
    return true;
}

// ---------------------------------------------------------------- FlipPolarity

bool FlipPolarity::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.connections.empty()) return false;
    ConnectionGene& c = pick(g.connections, ctx.rng);
    c.excitatory = !c.excitatory;
    return true;
}

// ---------------------------------------------------------------- ChangeNeuronType

bool ChangeNeuronType::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (ctx.cfg.neuron_types.size() < 2) return false;
    auto idx = mutableNeurons(g);
    if (idx.empty()) return false;
    NeuronGene& n = g.neurons[pick(idx, ctx.rng)];
    std::uniform_int_distribution<size_t> d(0, ctx.cfg.neuron_types.size() - 2);
    // elegir uno distinto del actual
    size_t k = d(ctx.rng);
    NeuronType t = ctx.cfg.neuron_types[k];
    if (t == n.type) t = ctx.cfg.neuron_types.back();
    n.type = t;
    return true;
}

// ---------------------------------------------------------------- PerturbIOffset

bool PerturbIOffset::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    auto idx = mutableNeurons(g);
    if (idx.empty()) return false;
    NeuronGene& n = g.neurons[pick(idx, ctx.rng)];
    std::normal_distribution<double> d(0.0, ctx.cfg.i_offset_sigma);
    n.i_offset = clampd(n.i_offset + d(ctx.rng), ctx.cfg.i_offset_min, ctx.cfg.i_offset_max);
    return true;
}

// ---------------------------------------------------------------- PerturbTau

bool PerturbTau::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    auto idx = mutableNeurons(g);
    if (idx.empty()) return false;
    NeuronGene& n = g.neurons[pick(idx, ctx.rng)];
    std::normal_distribution<double> d(0.0, ctx.cfg.tau_log_sigma);
    std::bernoulli_distribution which(0.5);
    double& tau = which(ctx.rng) ? n.tau_exc : n.tau_inh;
    tau = clampd(tau * std::exp(d(ctx.rng)), ctx.cfg.tau_min, ctx.cfg.tau_max);
    return true;
}

// ---------------------------------------------------------------- Portafolio v2 (docs/metodologia-aos.md, seccion 30)
// Seis operadores-estrategia, iguales para todos los robots. Agrupan a los clásicos que hacen lo mismo y agregan los extremos
// que faltaban (afinar y podar en bloque): cada brazo es una decisión distinta de la búsqueda.

namespace {
struct Compuesto : Operator {   // elige al azar uno de sus operadores; si no aplica, prueba los otros
    std::string nm; std::vector<std::unique_ptr<Operator>> parts;
    explicit Compuesto(std::string n) : nm(std::move(n)) {}
    std::string name() const override { return nm; }
    bool apply(MutationContext& ctx) override {
        std::uniform_int_distribution<size_t> d(0, parts.size() - 1);
        size_t k0 = d(ctx.rng);
        for (size_t i = 0; i < parts.size(); i++) if (parts[(k0 + i) % parts.size()]->apply(ctx)) return true;
        return false;
    }
};
struct Renombrado : Operator {
    std::string nm; std::unique_ptr<Operator> op;
    Renombrado(std::string n, std::unique_ptr<Operator> o) : nm(std::move(n)), op(std::move(o)) {}
    std::string name() const override { return nm; }
    bool apply(MutationContext& ctx) override { return op->apply(ctx); }
};
// Poda en bloque: borra las conexiones apagadas y las débiles (magnitud < prune_frac · w_max) y después las neuronas ocultas que
// quedan sin entrada o sin salida (con sus conexiones). Si nada de eso existe, borra la conexión más débil. Deja al menos una conexión.
struct Podar : Operator {
    std::string name() const override { return "podar"; }
    bool apply(MutationContext& ctx) override {
        Genome& g = ctx.g;
        if (g.connections.size() <= 1) return false;
        const double thr = ctx.cfg.prune_frac * ctx.cfg.w_max;
        const size_t n0 = g.connections.size(), h0 = g.neurons.size();
        std::vector<ConnectionGene> keep;
        for (const auto& c : g.connections) if (c.enabled && c.magnitude >= thr) keep.push_back(c);
        if (keep.empty()) {   // no dejar la red sin conexiones: conserva la más fuerte
            keep.push_back(*std::max_element(g.connections.begin(), g.connections.end(),
                [](const ConnectionGene& a, const ConnectionGene& b) { return a.magnitude < b.magnitude; }));
        }
        g.connections = std::move(keep);
        for (bool changed = true; changed;) {
            changed = false;
            for (size_t i = 0; i < g.neurons.size(); i++) {
                if (g.neurons[i].role != Role::Hidden) continue;
                int id = g.neurons[i].id; bool in = false, out = false;
                for (const auto& c : g.connections) { if (c.post == id && c.pre != id) in = true; if (c.pre == id && c.post != id) out = true; }
                if (in && out) continue;
                g.neurons.erase(g.neurons.begin() + i);
                g.connections.erase(std::remove_if(g.connections.begin(), g.connections.end(),
                    [id](const ConnectionGene& c) { return c.pre == id || c.post == id; }), g.connections.end());
                changed = true; break;
            }
        }
        if (g.connections.empty()) return false;   // no debería ocurrir; el llamador prueba otro operador con una copia intacta
        if (g.connections.size() == n0 && g.neurons.size() == h0) {   // nada que podar: borra la conexión más débil
            if (!ctx.cfg.prune_fallback) return false;   // v2b: sin peso muerto no se aplica (el llamador sortea otro operador)
            auto it = std::min_element(g.connections.begin(), g.connections.end(),
                [](const ConnectionGene& a, const ConnectionGene& b) { return a.magnitude < b.magnitude; });
            g.connections.erase(it);
        }
        return true;
    }
};
}

std::vector<OperatorEntry> makeOperatorPortfolioV2() {
    std::vector<OperatorEntry> p; const double u = 1.0 / 6.0;
    p.push_back({std::make_unique<Renombrado>("afinar", std::make_unique<PerturbWeightsFine>()), u});
    p.push_back({std::make_unique<Renombrado>("sacudir", std::make_unique<PerturbWeights>()), u});
    { auto c = std::make_unique<Compuesto>("recablear"); c->parts.push_back(std::make_unique<FlipPolarity>());
      c->parts.push_back(std::make_unique<ToggleEnable>()); c->parts.push_back(std::make_unique<ReassignWeight>()); p.push_back({std::move(c), u}); }
    { auto c = std::make_unique<Compuesto>("crecer"); c->parts.push_back(std::make_unique<AddNode>());
      c->parts.push_back(std::make_unique<AddConnection>()); p.push_back({std::move(c), u}); }
    p.push_back({std::make_unique<Podar>(), u});
    { auto c = std::make_unique<Compuesto>("neuronas"); c->parts.push_back(std::make_unique<ChangeNeuronType>());
      c->parts.push_back(std::make_unique<PerturbIOffset>()); c->parts.push_back(std::make_unique<PerturbTau>()); p.push_back({std::move(c), u}); }
    return p;
}

// ---------------------------------------------------------------- Portfolio

std::vector<OperatorEntry> makeOperatorPortfolio(double fine_rate) {
    std::vector<OperatorEntry> p;
    // Las tasas estáticas son una traducción aproximada de NEAT clásico más
    // valores arbitrarios para los operadores SNN: NO están afinadas (a propósito).
    p.push_back({std::make_unique<PerturbWeights>(),   0.50 - fine_rate});
    p.push_back({std::make_unique<ReassignWeight>(),   0.10});
    p.push_back({std::make_unique<AddConnection>(),    0.12});
    p.push_back({std::make_unique<AddNode>(),          0.05});
    p.push_back({std::make_unique<ToggleEnable>(),     0.03});
    p.push_back({std::make_unique<FlipPolarity>(),     0.04});
    p.push_back({std::make_unique<ChangeNeuronType>(), 0.05});
    p.push_back({std::make_unique<PerturbIOffset>(),   0.05});
    p.push_back({std::make_unique<PerturbTau>(),       0.03});
    p.push_back({std::make_unique<DeleteConnection>(), 0.02});
    p.push_back({std::make_unique<DeleteNode>(),       0.01});
    if (fine_rate > 0) p.push_back({std::make_unique<PerturbWeightsFine>(), fine_rate});   // índice 11, al final: logs antiguos intactos
    return p;
}

} // namespace neat
