#include "neat/genome.hpp"
#include <algorithm>
#include <cmath>
#include <functional>
#include <sstream>
#include <unordered_map>
#include <unordered_set>

namespace neat {

// ---------------------------------------------------------------- Innovation

int InnovationTracker::connection(int pre, int post) {
    auto key = std::make_pair(pre, post);
    auto it = conn_innov.find(key);
    if (it != conn_innov.end()) return it->second;
    int innov = next_innov++;
    conn_innov[key] = innov;
    return innov;
}

int InnovationTracker::splitNode(int innov) {
    auto it = split_node.find(innov);
    if (it != split_node.end()) return it->second;
    int nid = next_node++;
    split_node[innov] = nid;
    return nid;
}

// ---------------------------------------------------------------- Genome

const NeuronGene* Genome::findNeuron(int nid) const {
    auto it = std::lower_bound(neurons.begin(), neurons.end(), nid,
        [](const NeuronGene& n, int v) { return n.id < v; });
    return (it != neurons.end() && it->id == nid) ? &*it : nullptr;
}

NeuronGene* Genome::findNeuron(int nid) {
    return const_cast<NeuronGene*>(static_cast<const Genome*>(this)->findNeuron(nid));
}

const ConnectionGene* Genome::findConnection(int innov) const {
    auto it = std::lower_bound(connections.begin(), connections.end(), innov,
        [](const ConnectionGene& c, int v) { return c.innov < v; });
    return (it != connections.end() && it->innov == innov) ? &*it : nullptr;
}

bool Genome::hasConnection(int pre, int post) const {
    for (const auto& c : connections)
        if (c.pre == pre && c.post == post) return true;
    return false;
}

// ¿Agregar pre->post crea un ciclo? Equivale a: ¿post alcanza a pre?
bool Genome::createsCycle(int pre, int post) const {
    if (pre == post) return true;
    std::unordered_map<int, std::vector<int>> adj;
    for (const auto& c : connections)
        if (c.enabled) adj[c.pre].push_back(c.post);
    std::unordered_set<int> visited;
    std::vector<int> stack = {post};
    while (!stack.empty()) {
        int cur = stack.back(); stack.pop_back();
        if (cur == pre) return true;
        if (!visited.insert(cur).second) continue;
        for (int nxt : adj[cur]) stack.push_back(nxt);
    }
    return false;
}

bool Genome::directa(const ConnectionGene& c) const {
    const NeuronGene *a = findNeuron(c.pre), *b = findNeuron(c.post);
    return a && b && a->role == Role::Input && b->role == Role::Output;
}

std::vector<char> Genome::atadas() const {
    std::vector<char> r(connections.size(), 0);
    std::unordered_map<int, int> cuantas;                 // sensor -> conexiones directas encendidas
    for (size_t i = 0; i < r.size(); i++)
        if (connections[i].enabled && directa(connections[i])) { r[i] = 1; cuantas[connections[i].pre]++; }
    for (size_t i = 0; i < r.size(); i++)
        if (r[i] && cuantas[connections[i].pre] > 1) r[i] = 0;
    return r;
}

int Genome::sensoresSueltos(bool camino) const {
    const int n = static_cast<int>(neurons.size()), m = static_cast<int>(connections.size());
    auto lugar = [&](int nid) { const NeuronGene* u = findNeuron(nid); return u ? static_cast<int>(u - neurons.data()) : -1; };
    std::vector<char> llega(n, 0);
    std::vector<int> ultima(camino ? n : 0, -1), previa(camino ? m : 0, -1), desde(camino ? m : 0, -1), pila;   // conexiones que entran a cada neurona, en cadena
    for (int i = 0; i < m; i++) {
        const ConnectionGene& c = connections[i];
        if (!c.enabled || c.magnitude == 0.0) continue;
        const int a = lugar(c.pre), b = lugar(c.post);
        if (a < 0 || b < 0) continue;
        if (camino) { desde[i] = a; previa[i] = ultima[b]; ultima[b] = i; }
        else if (neurons[a].role == Role::Input && neurons[b].role == Role::Output) llega[a] = 1;
    }
    if (camino) {                                         // desde las salidas hacia atrás
        for (int i = 0; i < n; i++) if (neurons[i].role == Role::Output) { llega[i] = 1; pila.push_back(i); }
        while (!pila.empty()) {
            const int b = pila.back(); pila.pop_back();
            for (int i = ultima[b]; i >= 0; i = previa[i]) if (!llega[desde[i]]) { llega[desde[i]] = 1; pila.push_back(desde[i]); }
        }
    }
    int s = 0;
    for (int i = 0; i < n; i++) if (neurons[i].role == Role::Input && !llega[i]) s++;
    return s;
}

void Genome::atarSensores() {
    std::unordered_set<int> bien;                         // sensores con alguna directa encendida
    std::unordered_map<int, size_t> apagada;              // sensor -> su primera directa apagada: la de menor innovación, porque las conexiones van en ese orden
    for (size_t i = 0; i < connections.size(); i++) {
        if (!directa(connections[i])) continue;
        if (connections[i].enabled) bien.insert(connections[i].pre); else apagada.emplace(connections[i].pre, i);
    }
    for (const auto& [sensor, i] : apagada) if (!bien.count(sensor)) connections[i].enabled = true;
}

int Genome::numInputs() const {
    int n = 0; for (const auto& g : neurons) if (g.role == Role::Input) n++; return n;
}
int Genome::numOutputs() const {
    int n = 0; for (const auto& g : neurons) if (g.role == Role::Output) n++; return n;
}
int Genome::numHidden() const {
    int n = 0; for (const auto& g : neurons) if (g.role == Role::Hidden) n++; return n;
}
int Genome::numEnabled() const {
    int n = 0; for (const auto& c : connections) if (c.enabled) n++; return n;
}

void Genome::sortGenes() {
    std::sort(neurons.begin(), neurons.end(),
              [](const NeuronGene& a, const NeuronGene& b) { return a.id < b.id; });
    std::sort(connections.begin(), connections.end(),
              [](const ConnectionGene& a, const ConnectionGene& b) { return a.innov < b.innov; });
}

std::string Genome::summary() const {
    std::ostringstream os;
    os << "genome#" << id << " n=" << neurons.size() << " (h=" << numHidden()
       << ") c=" << connections.size() << " (on=" << numEnabled() << ") fit=" << fitness;
    return os.str();
}

// ---------------------------------------------------------------- Minimal

static NeuronGene makeNeuron(int id, Role role, NeuronType type, const Config& /*cfg*/) {
    return NeuronGene{id, role, type, 0.0, 5.0, 10.0};
}

Genome makeMinimalGenome(int n_inputs, int n_outputs, InnovationTracker& tracker,
                         Rng& rng, const Config& cfg) {
    Genome g;
    std::uniform_real_distribution<double> wdist(0.0, cfg.w_init_max);
    std::bernoulli_distribution exc(cfg.p_excitatory);

    // Los ids 0..n_in-1 son entradas y n_in..n_in+n_out-1 salidas, iguales en
    // toda la población; el tracker reparte ids de ocultas a partir de ahí.
    for (int i = 0; i < n_inputs; i++)
        g.neurons.push_back(makeNeuron(i, Role::Input, cfg.default_type, cfg));
    for (int o = 0; o < n_outputs; o++)
        g.neurons.push_back(makeNeuron(n_inputs + o, Role::Output, cfg.default_type, cfg));
    if (tracker.next_node < n_inputs + n_outputs) tracker.next_node = n_inputs + n_outputs;

    // --init-conn: 1 = todas las entradas con todas las salidas (histórico); entre 0 y 1 = cada par con esa probabilidad
    // (partial_direct de neat-python); 0 = una sola entrada al azar conectada a todas las salidas (fs_neat). Los números de innovación
    // de todos los pares se reparten igual en los tres casos.
    const bool full = cfg.init_conn >= 1.0;
    const int only = cfg.init_conn <= 0.0 ? std::uniform_int_distribution<int>(0, n_inputs - 1)(rng) : -1;
    // --init-exacta: los pares que faltan elegir sobre los que quedan por mirar (muestreo secuencial sin reemplazo): sale siempre la cantidad justa.
    const bool exact = cfg.init_exacta && !full && only < 0;
    int left = n_inputs * n_outputs, need = exact ? std::max(1, static_cast<int>(std::lround(cfg.init_conn * left))) : 0;
    for (int i = 0; i < n_inputs; i++)
        for (int o = 0; o < n_outputs; o++) {
            int post = n_inputs + o;
            const int innov = tracker.connection(i, post);
            if (exact) { const bool in = std::uniform_int_distribution<int>(1, left--)(rng) <= need; if (!in) continue; need--; }
            else if (!full && !(only >= 0 ? i == only : std::bernoulli_distribution(cfg.init_conn)(rng))) continue;
            g.connections.push_back(ConnectionGene{ innov, i, post, wdist(rng), exc(rng), true });
        }
    if (g.connections.empty()) g.connections.push_back(ConnectionGene{ tracker.connection(0, n_inputs), 0, n_inputs, wdist(rng), exc(rng), true });
    g.sortGenes();
    return g;
}

// ---------------------------------------------------------------- Phenotype

Network buildNetwork(const Genome& g, const Config& cfg) {
    Network net(cfg.dt, cfg.recurrent);
    std::unordered_map<int, int> gene2net;

    // Orden: entradas, salidas, ocultas (la Network registra cada rol aparte).
    for (const auto& n : g.neurons)
        if (n.role == Role::Input) gene2net[n.id] = net.addInputNeuron(n.type);
    for (const auto& n : g.neurons)
        if (n.role == Role::Output) gene2net[n.id] = net.addOutputNeuron(n.type);
    for (const auto& n : g.neurons)
        if (n.role == Role::Hidden) gene2net[n.id] = net.addHiddenNeuron(n.type);

    for (const auto& n : g.neurons) {
        IzhikevichNeuron& nn = net.getNeuronMut(gene2net[n.id]);
        nn.setIOffset(n.i_offset);
        nn.setTauExc(n.tau_exc);
        nn.setTauInh(n.tau_inh);
        nn.setNoise(0.0);
    }

    for (const auto& c : g.connections) {
        if (!c.enabled) continue;
        int sid = net.addSynapse(gene2net[c.pre], gene2net[c.post], c.excitatory);
        if (sid >= 0) net.setSynapseWeight(sid, c.magnitude);
    }
    return net;
}

// ---------------------------------------------------------------- Compatibility

double compatibility(const Genome& a, const Genome& b, const Config& cfg) {
    size_t i = 0, j = 0;
    int matching = 0, disjoint = 0, excess = 0;
    double wdiff = 0.0;
    int max_a = a.connections.empty() ? -1 : a.connections.back().innov;
    int max_b = b.connections.empty() ? -1 : b.connections.back().innov;
    while (i < a.connections.size() || j < b.connections.size()) {
        if (i >= a.connections.size()) { (b.connections[j].innov > max_a ? excess : disjoint)++; j++; continue; }
        if (j >= b.connections.size()) { (a.connections[i].innov > max_b ? excess : disjoint)++; i++; continue; }
        const auto& ca = a.connections[i]; const auto& cb = b.connections[j];
        if (ca.innov == cb.innov) {
            matching++; wdiff += std::fabs(ca.signedWeight() - cb.signedWeight()); i++; j++;
        } else if (ca.innov < cb.innov) { disjoint++; i++; }
        else { disjoint++; j++; }
    }
    double N = std::max(a.connections.size(), b.connections.size());
    if (N < 20) N = 1.0;  // convención NEAT para genomas pequeños
    double d = cfg.compat_excess * excess / N + cfg.compat_disjoint * disjoint / N;
    if (matching > 0) d += cfg.compat_weight * (wdiff / matching) / cfg.w_max * 4.0;  // normalizado: diff de 1/4 de w_max cuenta como 1

    // Término SNN: neuronas comunes con tipo de Izhikevich distinto
    int common = 0, difftype = 0;
    for (const auto& na : a.neurons) {
        const NeuronGene* nb = b.findNeuron(na.id);
        if (!nb) continue;
        common++;
        if (nb->type != na.type) difftype++;
    }
    if (common > 0) d += cfg.compat_neuron * difftype / common;
    return d;
}

// ---------------------------------------------------------------- Crossover

Genome crossover(const Genome& fit, const Genome& other, bool equal_fitness,
                 Rng& rng, const Config& cfg) {
    std::bernoulli_distribution coin(0.5);
    std::bernoulli_distribution keep_disabled(0.75);
    Genome child;

    // Conexiones: comunes al azar; disjuntas/excedentes del más apto (o de ambos si empatan)
    size_t i = 0, j = 0;
    while (i < fit.connections.size() || j < other.connections.size()) {
        if (i >= fit.connections.size()) {
            if (equal_fitness) child.connections.push_back(other.connections[j]);
            j++; continue;
        }
        if (j >= other.connections.size()) { child.connections.push_back(fit.connections[i]); i++; continue; }
        const auto& cf = fit.connections[i]; const auto& co = other.connections[j];
        if (cf.innov == co.innov) {
            ConnectionGene c = coin(rng) ? cf : co;
            if (!cf.enabled || !co.enabled) c.enabled = !keep_disabled(rng);
            child.connections.push_back(c); i++; j++;
        } else if (cf.innov < co.innov) { child.connections.push_back(cf); i++; }
        else { if (equal_fitness) child.connections.push_back(co); j++; }
    }

    // Neuronas: todas las del más apto (al azar entre padres si es común) +
    // las que necesiten las conexiones heredadas del otro.
    for (const auto& nf : fit.neurons) {
        const NeuronGene* no = other.findNeuron(nf.id);
        child.neurons.push_back((no && coin(rng)) ? *no : nf);
    }
    for (const auto& c : child.connections) {
        for (int nid : {c.pre, c.post}) {
            bool present = false;
            for (const auto& n : child.neurons) if (n.id == nid) { present = true; break; }
            if (!present) {
                const NeuronGene* no = other.findNeuron(nid);
                if (no) child.neurons.push_back(*no);
            }
        }
    }
    child.sortGenes();
    if (cfg.sensor_atado) child.atarSensores();
    return child;
}

} // namespace neat
