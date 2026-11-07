// Prueba sin pantalla: lee un punto de control y resume la población (se compila en cualquier máquina).
#include "neat/genome.hpp"
#include <cstdio>
int main(int argc, char** argv) {
    if (argc < 2) { std::printf("uso: read_ckpt <checkpoint.txt>\n"); return 1; }
    auto cp = neat::readCheckpointPopulation(argv[1]);
    double best = -1e300, mean = 0; for (auto& g : cp.genomes) { best = std::max(best, g.fitness); mean += g.fitness; }
    std::printf("gen %d, %zu genomas, fitness mejor %.2f media %.2f, best_ever %.2f (%s)\n", cp.generation, cp.genomes.size(),
                best, mean / cp.genomes.size(), cp.best_ever.fitness, cp.best_ever.summary().c_str());
    return 0;
}
