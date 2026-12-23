#pragma once
// Motor rápido de la red. Hace lo mismo que Network::step() del simulador, bit a bit, con los datos en arreglos contiguos: integra 8 neuronas
// por instrucción con AVX-512 (4 con AVX2) y calcula exp(-dt/tau) una sola vez por episodio (el simulador lo recalcula dos veces por neurona
// en cada milisegundo). SnnController lo usa siempre, salvo con telemetría (evoviz) o con el codificador poisson, que siguen por el camino de
// siempre. La igualdad se comprueba en cada máquina con build/test_fast_net y con scripts_probar_binario.sh.
#include <cstdint>
#include <cstdlib>
#include <memory>
#include <vector>
#include "core/network.hpp"

namespace neat {

class FastNet {
    struct Free { void operator()(double* p) const { std::free(p); } };
    std::unique_ptr<double[], Free> mem;
    int n = 0, m = 0, fired = 0, since_flush = 0;      // neuronas; redondeadas a múltiplo de 8; disparos del último paso; pasos desde la última limpieza
    double h = 0.5;                                    // medio paso de Euler
    double *v = nullptr, *u = nullptr, *ge = nullptr, *gi = nullptr, *a = nullptr, *b = nullptr, *c = nullptr, *d = nullptr, *off = nullptr, *de = nullptr, *di = nullptr;
    std::vector<uint8_t> mask;                         // un bit por neurona: ¿disparó en el último paso?
    std::vector<int> first, dest, list;                // sinapsis por neurona de origen; dest: destino, + m si es inhibitoria (gi sigue a ge)
    std::vector<double> w;
public:
    void build(const Network& net);
    void reset();
    void addInput(const int* ids, const double* cur, size_t k) { for (size_t i = 0; i < k; i++) ge[ids[i]] += cur[i]; }
    int  step();                                       // propaga los disparos del paso anterior e integra; devuelve cuántas dispararon
    const int* spikes() const { return list.data(); }  // las que dispararon en el último paso, en orden
    bool spiked(int i) const { return mask[i >> 3] >> (i & 7) & 1; }
    double voltage(int i) const { return v[i]; }
    double recovery(int i) const { return u[i]; }
    double gExc(int i) const { return ge[i]; }
    double gInh(int i) const { return gi[i]; }
};

} // namespace neat
