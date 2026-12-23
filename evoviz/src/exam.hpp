// evoviz: los 100 episodios del examen de una corrida, repetidos con su red real, y cuál de ellos se muestra. Lo usan los dos simuladores
// (evoviz_historia y evoviz_tabla) y la app, que necesita la semilla del episodio mostrado para volver a leer los disparos de la red.
#pragma once
#include <algorithm>
#include <cmath>
#include <numeric>
#include <vector>
#include "replay.hpp"

namespace evoviz {

const size_t EXAM_EPISODES = 100;

// Semilla del episodio e del examen de una corrida: la misma cuenta que mixSeed(seed, 777777, 1000 + e) de neat-snn/src/population.cpp
inline uint64_t examSeed(uint64_t seed, uint64_t e) {
    uint64_t h = seed * 0x9E3779B97F4A7C15ull ^ (777777ull + 0x7F4A7C15ull) * 0xBF58476D1CE4E5B9ull ^ (1000 + e + 1) * 0x94D049BB133111EBull;
    h ^= h >> 31; h *= 0xBF58476D1CE4E5B9ull; h ^= h >> 29;
    return h;
}

// Qué episodio se muestra: el más parecido al promedio de los 100, para que lo que se ve calce con los números. En el péndulo, el del medio:
// casi ningún episodio se parece al promedio (o aguanta los 50 s o cae mucho antes).
inline size_t typicalEpisode(const std::vector<double>& v, bool pendulum) {
    std::vector<size_t> o(v.size()); std::iota(o.begin(), o.end(), 0);
    if (pendulum) { std::stable_sort(o.begin(), o.end(), [&](size_t a, size_t b) { return v[a] < v[b]; }); return o[o.size() / 2]; }
    const double m = std::accumulate(v.begin(), v.end(), 0.0) / v.size();
    return *std::min_element(o.begin(), o.end(), [&](size_t a, size_t b) { return std::abs(v[a] - m) < std::abs(v[b] - m); });
}

// `known` = los 100 valores si ya se conocen (entonces sólo repite el episodio elegido); `cand` queda con los 100
inline Trajectory replayExam(const Run& run, const neat::Genome& g, const std::string& root, std::vector<double> known, bool pendulum) {
    if (known.size() != EXAM_EPISODES) { known.clear(); for (size_t e = 0; e < EXAM_EPISODES; e++) { const Trajectory t = replay(run, g, root, examSeed(run.seed, e)); if (!t.ok) return t; known.push_back(t.fitness); } }
    const size_t e = typicalEpisode(known, pendulum); Trajectory tr = replay(run, g, root, examSeed(run.seed, e));
    if (tr.ok && std::abs(tr.fitness - known[e]) > 1e-3 * std::max(1.0, std::abs(known[e]))) { tr.ok = false; tr.error = "el episodio repetido no dio lo mismo que antes (usar --todo)"; }
    tr.cand = known;
    return tr;
}

} // namespace evoviz
