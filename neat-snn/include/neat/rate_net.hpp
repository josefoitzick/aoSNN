#pragma once
// La misma red con neuronas de tasa en vez de neuronas de pulsos (--neuronas tasa). Sirve para una sola pregunta: ¿lo que se ve en la tesis es cosa de las
// neuronas de Izhikevich? Se lee del mismo genoma y no cambia ningún operador. Cada neurona entrega un número entre 0 y 1:
//   entrada excitatoria e e inhibitoria i: promedios con olvido de peso x tasa de origen, con las constantes tau_exc y tau_inh de la neurona
//   tasa = max(0, tanh(ganancia * (e - i + i_offset) / 10))
// Las de entrada valen lo que mide el sensor (0 a 1). Todas se actualizan a la vez, cada 10 ms (o cada ventana, si es más corta): pasar por una neurona oculta
// tarda un paso, igual que en la red de pulsos tarda unos milisegundos.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include "core/network.hpp"

namespace neat {

class RateNet {
    int n = 0, n_in = 0; double gan = 1.0;
    std::vector<double> x, e, i, E, I, off, ae, ai, w;
    std::vector<int> first, dest; std::vector<uint8_t> es_entrada, exc;
public:
    void build(const Network& net, double ganancia, double dt) {
        n = static_cast<int>(net.getNeuronCount()); gan = ganancia / 10.0;
        for (auto* v : {&x, &e, &i, &E, &I, &off, &ae, &ai}) v->assign(n, 0.0);
        es_entrada.assign(n, 0); for (int id : net.getInputNeuronIds()) es_entrada[id] = 1;
        first.assign(n + 1, 0); dest.clear(); w.clear(); exc.clear();
        for (int k = 0; k < n; k++) {
            const IzhikevichNeuron& q = net.getNeuron(k);
            off[k] = q.getIOffset(); ae[k] = 1.0 - std::exp(-dt / q.getTauExc()); ai[k] = 1.0 - std::exp(-dt / q.getTauInh());
            for (int id : net.getOutgoing(k)) {
                const Synapse& s = net.getSynapse(id);
                if (!s.isEnabled()) continue;
                dest.push_back(s.getPostNeuronId()); w.push_back(s.getWeight()); exc.push_back(s.isExcitatory());
            }
            first[k + 1] = static_cast<int>(dest.size());
        }
    }
    void reset() { for (auto* v : {&x, &e, &i}) std::fill(v->begin(), v->end(), 0.0); }
    void input(int k, double v) { x[k] = v; }
    void step() {
        std::fill(E.begin(), E.end(), 0.0); std::fill(I.begin(), I.end(), 0.0);
        for (int k = 0; k < n; k++) {
            if (x[k] == 0.0) continue;
            for (int j = first[k]; j < first[k + 1]; j++) (exc[j] ? E : I)[dest[j]] += w[j] * x[k];
        }
        for (int k = 0; k < n; k++) {
            if (es_entrada[k]) continue;
            e[k] += ae[k] * (E[k] - e[k]); i[k] += ai[k] * (I[k] - i[k]);
            x[k] = std::max(0.0, std::tanh(gan * (e[k] - i[k] + off[k])));
        }
    }
    double rate(int k) const { return x[k]; }
};

} // namespace neat
