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

} // namespace neat
