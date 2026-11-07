// Lectura del formato de best_genome.txt (Population::writeBestGenome) para reevaluar un genoma guardado
// (`neat_snn --eval-genome <archivo> --eval-episodes N`): generalización a episodios no vistos en la evolución.
#include "neat/genome.hpp"
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>

namespace neat {

NeuronType typeFromName(const std::string& name) {
    for (int t = 0; t <= static_cast<int>(NeuronType::INHIBITION_INDUCED_BURSTING); t++)
        if (name == typeName(static_cast<NeuronType>(t))) return static_cast<NeuronType>(t);
    throw std::runtime_error("tipo de neurona desconocido: " + name);
}

Genome readGenomeText(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("no se puede abrir " + path);
    Genome g;
    std::string line;
    enum { None, Neurons, Conns } section = None;
    while (std::getline(f, line)) {
        if (line.rfind("neurons", 0) == 0) { section = Neurons; continue; }
        if (line.rfind("connections", 0) == 0) { section = Conns; continue; }
        std::istringstream ss(line);
        if (section == Neurons) {
            NeuronGene n; std::string role, type;
            if (!(ss >> n.id >> role >> type >> n.i_offset >> n.tau_exc >> n.tau_inh)) continue;
            n.role = role == "in" ? Role::Input : role == "out" ? Role::Output : Role::Hidden;
            n.type = typeFromName(type);
            g.neurons.push_back(n);
        } else if (section == Conns) {
            ConnectionGene c; std::string arrow, pol, en;
            if (!(ss >> c.innov >> arrow >> c.magnitude >> pol >> en)) continue;
            size_t p = arrow.find("->");
            if (p == std::string::npos) continue;
            c.pre = std::stoi(arrow.substr(0, p)); c.post = std::stoi(arrow.substr(p + 2));
            c.excitatory = pol == "exc"; c.enabled = en == "on";
            g.connections.push_back(c);
        }
    }
    if (g.neurons.empty()) throw std::runtime_error("genoma vacío en " + path);
    g.sortGenes();
    return g;
}

// ---------------------------------------------------------------- puntos de control

void writeGenomeRaw(std::ostream& os, const Genome& g) {
    os.precision(17);
    os << "genome " << g.id << " " << g.fitness << " " << g.adjusted_fitness << " " << g.species << " " << g.parent_a << " "
       << g.parent_b << " " << g.op << " " << g.ctx << " " << (g.from_crossover ? 1 : 0) << " " << g.parent_fitness << " "
       << g.parent_hidden << " " << g.parent_conns << " " << g.total_spikes << " " << g.silent_fraction << " "
       << g.neurons.size() << " " << g.connections.size() << "\n";
    for (const auto& n : g.neurons)
        os << n.id << " " << static_cast<int>(n.role) << " " << static_cast<int>(n.type) << " " << n.i_offset << " "
           << n.tau_exc << " " << n.tau_inh << "\n";
    for (const auto& c : g.connections)
        os << c.innov << " " << c.pre << " " << c.post << " " << c.magnitude << " " << (c.excitatory ? 1 : 0) << " "
           << (c.enabled ? 1 : 0) << "\n";
}

Genome readGenomeRaw(std::istream& is) {
    std::string tag; Genome g; size_t nn, nc; int xo;
    is >> tag;
    if (tag != "genome") throw std::runtime_error("checkpoint: se esperaba 'genome', hay '" + tag + "'");
    is >> g.id >> g.fitness >> g.adjusted_fitness >> g.species >> g.parent_a >> g.parent_b >> g.op >> g.ctx >> xo
       >> g.parent_fitness >> g.parent_hidden >> g.parent_conns >> g.total_spikes >> g.silent_fraction >> nn >> nc;
    g.from_crossover = xo != 0;
    g.neurons.resize(nn); g.connections.resize(nc);
    for (auto& n : g.neurons) { int role, type; is >> n.id >> role >> type >> n.i_offset >> n.tau_exc >> n.tau_inh;
        n.role = static_cast<Role>(role); n.type = static_cast<NeuronType>(type); }
    for (auto& c : g.connections) { int ex, en; is >> c.innov >> c.pre >> c.post >> c.magnitude >> ex >> en;
        c.excitatory = ex != 0; c.enabled = en != 0; }
    if (!is) throw std::runtime_error("checkpoint: genoma truncado");
    return g;
}

CheckpointPopulation readCheckpointPopulation(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("no se puede abrir " + path);
    std::string tag; int ver; CheckpointPopulation cp;
    f >> tag >> ver;
    if (tag != "neat_ckpt" || ver != 1) throw std::runtime_error("formato de checkpoint desconocido en " + path);
    int a, b, c, d; double e;
    f >> cp.generation >> cp.evaluations >> a >> b >> c >> d >> e;
    std::string line;
    std::getline(f, line);                      // resto de la línea de cabecera
    std::getline(f, line);                      // rng ...
    size_t nconn, nsplit; int ni, nn;
    f >> tag >> ni >> nn >> nconn >> nsplit;
    for (size_t i = 0; i < nconn; i++) { int x, y, z; f >> x >> y >> z; }
    for (size_t i = 0; i < nsplit; i++) { int x, y; f >> x >> y; }
    size_t n; f >> tag >> n;
    cp.genomes.reserve(n);
    for (size_t i = 0; i < n; i++) cp.genomes.push_back(readGenomeRaw(f));
    f >> tag >> n;                              // species: saltar
    for (size_t i = 0; i < n; i++) {
        int id, li, age; double bf; size_t nm; f >> id >> bf >> li >> age >> nm;
        for (size_t m = 0; m < nm; m++) { size_t x; f >> x; }
        readGenomeRaw(f);
    }
    f >> tag; cp.best_ever = readGenomeRaw(f);
    if (!f) throw std::runtime_error("checkpoint truncado: " + path);
    return cp;
}

} // namespace neat
