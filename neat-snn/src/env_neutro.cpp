// Entorno «sin robot»: neutro_<observaciones>_<salidas>[_e<k>]. El puntaje no depende de lo que hace la red: es un número al azar sorteado con la semilla del episodio y el contenido de la red
// (la misma red en el mismo episodio saca siempre lo mismo). Sirve para medir cómo cambia la forma de la red cuando la selección no favorece nada (deriva neutral) y cuánto de lo que se ve
// en los robots lo decide sólo la mezcla de operadores. Con _e<k>, dos redes cualquiera empatan con probabilidad k % (en el péndulo los empates son frecuentes y el cruce entre empatados junta genes);
// vale con --episodes 1, porque la media de varios episodios casi nunca empata.
#include "neat/environment.hpp"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <stdexcept>

namespace neat {

namespace {
uint64_t mezcla(uint64_t h, uint64_t x) { h ^= x + 0x9E3779B97F4A7C15ull + (h << 6) + (h >> 2); h *= 0xBF58476D1CE4E5B9ull; return h ^ (h >> 31); }
uint64_t bits(double v) { uint64_t u; std::memcpy(&u, &v, sizeof u); return u; }

class NeutroEnv : public Environment {
    std::string nm; int obs, sal, niveles;   // niveles = 0: puntaje continuo; > 0: puntaje en ese número de escalones iguales
public:
    NeutroEnv(std::string n, int o, int s, int q) : nm(std::move(n)), obs(o), sal(s), niveles(q) {}
    std::string name() const override { return nm; }
    int obsDim() const override { return obs; }
    int numOutputs() const override { return sal; }
    double maxFitness() const override { return 100.0; }
    double solvedThreshold() const override { return 1e9; }
    double evaluate(Network& net, const Config&, uint64_t seed, EvalStats* stats) override {
        uint64_t h = mezcla(0x6E657574726Full, seed);
        h = mezcla(h, net.getNeuronCount());
        for (size_t i = 0; i < net.getSynapseCount(); i++) h = mezcla(h, bits(net.getSynapseWeight(static_cast<int>(i))));
        double u = static_cast<double>(h >> 11) / 9007199254740992.0;
        if (niveles > 0) u = std::floor(u * niveles) / niveles;
        if (stats) *stats = EvalStats{};
        return 100.0 * u;
    }
};
} // namespace

std::unique_ptr<Environment> makeNeutro(const std::string& name) {
    int o = 0, s = 0, k = 0; const int n = std::sscanf(name.c_str(), "neutro_%d_%d_e%d", &o, &s, &k);
    if (n < 2 || o <= 0 || s <= 0) throw std::runtime_error("neutro_<observaciones>_<salidas>[_e<k>]: " + name);
    return std::make_unique<NeutroEnv>(name, o, s, n == 3 && k > 0 ? static_cast<int>(std::lround(100.0 / k)) : 0);
}

} // namespace neat
