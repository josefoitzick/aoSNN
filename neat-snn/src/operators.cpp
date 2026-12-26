#include "neat/operators.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <unordered_map>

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

// Índices de las conexiones que se pueden apagar, partir o borrar: todas, salvo con --sensor-atado la última directa y encendida de cada sensor.
std::vector<size_t> sueltas(const Genome& g, const Config& cfg) {
    const std::vector<char> atada = cfg.sensor_atado ? g.atadas() : std::vector<char>(g.connections.size(), 0);
    std::vector<size_t> idx;
    for (size_t i = 0; i < atada.size(); i++)
        if (!atada[i]) idx.push_back(i);
    return idx;
}

} // namespace

// ---------------------------------------------------------------- AddNode

bool AddNode::apply(MutationContext& ctx) {
    Genome& g = ctx.g;
    if (g.numHidden() >= ctx.cfg.max_hidden) return false;
    std::vector<size_t> enabled;
    for (size_t i : sueltas(g, ctx.cfg))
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
    // Se marca a qué neuronas llega ya cada una: la misma lista, en el mismo orden, sin recorrer todas las conexiones por cada pareja
    // (con 540 neuronas y 1450 conexiones, de 0.3 s a menos de 1 ms por aplicación).
    std::vector<std::pair<int,int>> cands;
    const size_t n = g.neurons.size();
    std::unordered_map<int, size_t> pos; pos.reserve(2 * n);
    for (size_t i = 0; i < n; i++) pos.emplace(g.neurons[i].id, i);
    std::vector<std::vector<size_t>> llega(n);
    for (const auto& c : g.connections) {
        const auto a = pos.find(c.pre), b = pos.find(c.post);
        if (a != pos.end() && b != pos.end()) llega[a->second].push_back(b->second);
    }
    std::vector<size_t> marca(n, n);                          // marca[j] == i: la neurona i ya tiene conexión con la j
    for (size_t i = 0; i < n; i++) {
        for (size_t j : llega[i]) marca[j] = i;
        for (size_t j = 0; j < n; j++) {
            const auto& a = g.neurons[i]; const auto& b = g.neurons[j];
            if (b.role == Role::Input || a.id == b.id || marca[j] == i) continue;
            if (!ctx.cfg.recurrent && g.createsCycle(a.id, b.id)) continue;
            cands.emplace_back(a.id, b.id);
        }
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
    std::vector<size_t> idx = sueltas(g, ctx.cfg);
    if (idx.empty()) return false;
    g.connections.erase(g.connections.begin() + pick(idx, ctx.rng));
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
    std::vector<size_t> idx = sueltas(g, ctx.cfg);
    if (idx.empty()) return false;
    ConnectionGene& c = g.connections[pick(idx, ctx.rng)];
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
        std::unordered_map<int, const ConnectionGene*> fuerte;   // --sensor-atado: cada sensor conserva al menos su conexión directa encendida más fuerte
        if (ctx.cfg.sensor_atado) for (const auto& c : g.connections)
            if (c.enabled && g.directa(c)) { auto& f = fuerte[c.pre]; if (!f || c.magnitude > f->magnitude) f = &c; }
        for (const auto& c : g.connections) {
            const auto f = fuerte.find(c.pre);
            if (c.enabled && (c.magnitude >= thr || (f != fuerte.end() && f->second == &c))) keep.push_back(c);
        }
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
            const std::vector<size_t> idx = sueltas(g, ctx.cfg);
            if (idx.empty()) return false;
            const size_t i = *std::min_element(idx.begin(), idx.end(),
                [&](size_t a, size_t b) { return g.connections[a].magnitude < g.connections[b].magnitude; });
            g.connections.erase(g.connections.begin() + i);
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

// ---------------------------------------------------------------- aplicabilidad (--op-mask)

bool AddNode::applicable(const Genome& g, const Config& cfg) const {
    const std::vector<size_t> idx = sueltas(g, cfg);
    return g.numHidden() < cfg.max_hidden && std::any_of(idx.begin(), idx.end(), [&](size_t i) { return g.connections[i].enabled; });
}
bool AddConnection::applicable(const Genome& g, const Config& cfg) const {
    if (!cfg.recurrent) return true;                                        // el control de ciclos lo hace apply()
    const size_t post = g.neurons.size() - g.numInputs();
    return g.connections.size() < g.neurons.size() * post - post;           // pares pre -> post posibles, sin autoconexiones
}
bool DeleteConnection::applicable(const Genome& g, const Config& cfg) const { return g.connections.size() > 1 && !sueltas(g, cfg).empty(); }
bool ToggleEnable::applicable(const Genome& g, const Config& cfg) const { return !sueltas(g, cfg).empty(); }
bool DeleteNode::applicable(const Genome& g, const Config&) const { return g.numHidden() > 0; }

// ---------------------------------------------------------------- Portafolio de archivo

namespace {
struct ParamOp : Operator {
    std::string nm, kind; int n = 1, k = 2; double frac = 0.0, sigma = 1.0;
    std::vector<std::unique_ptr<Operator>> base;                            // varios: portafolio clásico; estructura: el operador clásico
    std::string name() const override { return nm; }
    bool wantsMate() const override { return kind == "cruce"; }
    bool applicable(const Genome& g, const Config& cfg) const override {
        if (kind == "mas_neurona" || kind == "mas_conex" || kind == "menos_conex" || kind == "menos_neurona") return base[0]->applicable(g, cfg);
        if (kind == "toggle") return !sueltas(g, cfg).empty();
        if (kind == "pesos" || kind == "reasignar" || kind == "signo") return !g.connections.empty();
        return true;
    }
    // Índices elegidos entre `size`: cada uno con probabilidad frac (al menos uno) o n distintos al azar.
    std::vector<size_t> choose(size_t size, Rng& rng) const {
        std::vector<size_t> r;
        if (size == 0) return r;
        if (frac > 0) { std::bernoulli_distribution b(std::min(1.0, frac)); for (size_t i = 0; i < size; i++) if (b(rng)) r.push_back(i); }
        else {
            std::vector<size_t> all(size); for (size_t i = 0; i < size; i++) all[i] = i;
            for (size_t i = 0; i < std::min<size_t>(n, size); i++) { std::uniform_int_distribution<size_t> d(i, size - 1); std::swap(all[i], all[d(rng)]); r.push_back(all[i]); }
        }
        if (r.empty()) { std::uniform_int_distribution<size_t> d(0, size - 1); r.push_back(d(rng)); }
        return r;
    }
    bool apply(MutationContext& ctx) override {
        Genome& g = ctx.g; Rng& rng = ctx.rng; const Config& c = ctx.cfg;
        if (kind == "cruce") return true;
        if (kind == "varios") {
            bool any = false; std::uniform_int_distribution<size_t> d(0, base.size() - 1);
            for (int i = 0; i < k; i++) for (int t = 0; t < c.max_operator_tries; t++) if (base[d(rng)]->apply(ctx)) { any = true; break; }
            return any;
        }
        if (kind == "mas_neurona" || kind == "mas_conex" || kind == "menos_conex" || kind == "menos_neurona") {
            const size_t size = kind == "menos_neurona" || kind == "mas_neurona" ? g.numHidden() : g.connections.size();
            const int reps = frac > 0 ? std::max<int>(1, static_cast<int>(std::lround(frac * size))) : n;
            bool any = false; for (int i = 0; i < reps; i++) { if (!base[0]->apply(ctx)) break; any = true; }
            return any;
        }
        if (kind == "tipo" || kind == "corriente" || kind == "tau") {
            const auto idx = mutableNeurons(g);
            for (size_t j : choose(idx.size(), rng)) {
                NeuronGene& nn = g.neurons[idx[j]];
                if (kind == "corriente") nn.i_offset = clampd(nn.i_offset + std::normal_distribution<double>(0.0, sigma)(rng), c.i_offset_min, c.i_offset_max);
                else if (kind == "tau") { double& tau = std::bernoulli_distribution(0.5)(rng) ? nn.tau_exc : nn.tau_inh;
                    tau = clampd(tau * std::exp(std::normal_distribution<double>(0.0, sigma)(rng)), c.tau_min, c.tau_max); }
                else { std::uniform_int_distribution<size_t> d(0, c.neuron_types.size() - 2); NeuronType t = c.neuron_types[d(rng)]; nn.type = t == nn.type ? c.neuron_types.back() : t; }
            }
            return !idx.empty();
        }
        if (kind == "toggle") {   // con --sensor-atado: si apagar una deja a otra de las elegidas como la última de su sensor, esa otra se salta
            const std::vector<size_t> idx = sueltas(g, c);
            for (size_t j : choose(idx.size(), rng)) if (!c.sensor_atado || !g.atadas()[idx[j]]) g.connections[idx[j]].enabled = !g.connections[idx[j]].enabled;
            return !idx.empty();
        }
        for (size_t j : choose(g.connections.size(), rng)) {
            ConnectionGene& w = g.connections[j];
            if (kind == "pesos") w.magnitude = clampd(w.magnitude + std::normal_distribution<double>(0.0, sigma)(rng), 0.0, c.w_max);
            else if (kind == "reasignar") w.magnitude = std::uniform_real_distribution<double>(0.0, c.w_max)(rng);
            else w.excitatory = !w.excitatory;   // signo
        }
        return !g.connections.empty();
    }
};
} // namespace

std::vector<OperatorEntry> makeOperatorPortfolioFile(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("--portfolio: no se pudo abrir " + path);
    std::vector<OperatorEntry> p; std::string line;
    while (std::getline(f, line)) {
        line = line.substr(0, line.find('#'));
        std::istringstream is(line); auto op = std::make_unique<ParamOp>(); double rate; std::string kv;
        if (!(is >> op->nm)) continue;
        if (!(is >> rate >> op->kind)) throw std::runtime_error("portafolio: línea incompleta: " + line);
        static const std::vector<std::string> kinds = {"pesos", "reasignar", "signo", "toggle", "mas_conex", "mas_neurona", "menos_conex", "menos_neurona", "tipo", "corriente", "tau", "varios", "cruce"};
        if (std::find(kinds.begin(), kinds.end(), op->kind) == kinds.end()) throw std::runtime_error("portafolio: tipo desconocido: " + op->kind);
        while (is >> kv) {
            const size_t e = kv.find('='); const std::string key = kv.substr(0, e); const double v = e == std::string::npos ? 0.0 : std::stod(kv.substr(e + 1));
            if (key == "n") op->n = static_cast<int>(v); else if (key == "k") op->k = static_cast<int>(v); else if (key == "frac") op->frac = v; else if (key == "sigma") op->sigma = v;
            else throw std::runtime_error("portafolio: clave desconocida: " + kv);
        }
        if (op->kind == "mas_neurona") op->base.push_back(std::make_unique<AddNode>());
        if (op->kind == "mas_conex") op->base.push_back(std::make_unique<AddConnection>());
        if (op->kind == "menos_conex") op->base.push_back(std::make_unique<DeleteConnection>());
        if (op->kind == "menos_neurona") op->base.push_back(std::make_unique<DeleteNode>());
        if (op->kind == "varios") for (auto& o : makeOperatorPortfolio(0.0)) op->base.push_back(std::move(o.op));
        p.push_back({std::move(op), rate});
    }
    if (p.size() < 2) throw std::runtime_error("portafolio: hacen falta al menos dos operadores en " + path);
    double s = 0; for (const auto& o : p) s += o.static_prob;
    if (s <= 0) throw std::runtime_error("portafolio: las tasas suman 0 en " + path);
    for (auto& o : p) o.static_prob /= s;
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
