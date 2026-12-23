// ¿El motor rápido (FastNet) da los mismos números que Network::step(), bit a bit? Redes al azar de 10 a 600 neuronas, todos los tipos de
// neurona, corrientes que cambian cada 50 pasos y reinicios. Correr en cada máquina: ./build/test_fast_net   (termina con IGUALES o con la primera diferencia)
#include <chrono>
#include <cstdio>
#include <cstring>
#include <random>
#include "neat/fast_net.hpp"

static bool same(double x, double y) { return std::memcmp(&x, &y, sizeof x) == 0; }
static bool gsame(double x, double y) { return same(x, y) || (y == 0.0 && x < 1e-250); }   // FastNet pone en 0 las conductancias ínfimas

int main() {
    std::mt19937_64 r(12345); std::uniform_real_distribution<double> U(0.0, 1.0); long steps = 0, spikes = 0; double t_old = 0, t_new = 0;
    using clk = std::chrono::steady_clock; auto seg = [](clk::duration x) { return std::chrono::duration<double>(x).count(); };
    for (int k = 0; k < 300; k++) {
        const int n = 10 + static_cast<int>(U(r) * (k % 3 == 0 ? 590 : 60)), in = 2 + static_cast<int>(U(r) * 8), conns = static_cast<int>(n * (1 + 4 * U(r)));
        Network net(1.0, true); std::vector<int> ids; std::vector<double> cur(in, 0.0);
        for (int i = 0; i < n; i++) { auto t = static_cast<NeuronType>(static_cast<int>(U(r) * (k % 2 ? 25 : 6))); if (i < in) ids.push_back(net.addInputNeuron(t)); else net.addNeuron(t); }
        for (int i = 0; i < n; i++) { auto& q = net.getNeuronMut(i); q.setIOffset(10.0 * (U(r) - 0.3)); q.setTauExc(1.0 + 30.0 * U(r)); q.setTauInh(1.0 + 30.0 * U(r)); q.setNoise(0.0); }
        for (int j = 0; j < conns; j++) { int p = static_cast<int>(U(r) * n), q = static_cast<int>(U(r) * n); if (p == q) continue; int s = net.addSynapse(p, q, U(r) < 0.6); if (s >= 0) net.setSynapseWeight(s, 20.0 * U(r)); }
        neat::FastNet f; f.build(net); net.fastReset();
        for (int ep = 0; ep < 2; ep++) {
            net.fastReset(); f.reset();
            for (int t = 0; t < 1500; t++) {
                if (t % 50 == 0) for (double& x : cur) x = U(r) < 0.3 ? 0.0 : 20.0 * U(r);
                auto t0 = clk::now(); net.setInputCurrents(cur); net.step(); auto t1 = clk::now(); f.addInput(ids.data(), cur.data(), ids.size()); spikes += f.step(); auto t2 = clk::now();
                t_old += seg(t1 - t0); t_new += seg(t2 - t1); steps++;
                for (int i = 0; i < n; i++) {
                    const auto& q = net.getNeuron(i);
                    if (!same(q.getVoltage(), f.voltage(i)) || !same(q.getRecovery(), f.recovery(i)) || !gsame(q.getGExc(), f.gExc(i)) || !gsame(q.getGInh(), f.gInh(i)) || q.hasSpiked() != f.spiked(i)) {
                        std::printf("DISTINTOS: red %d (%d neuronas), paso %d, neurona %d: v %.17g / %.17g, u %.17g / %.17g, ge %.17g / %.17g\n", k, n, t, i, q.getVoltage(), f.voltage(i), q.getRecovery(), f.recovery(i), q.getGExc(), f.gExc(i));
                        return 1;
                    }
                }
            }
        }
    }
    std::printf("IGUALES: 300 redes, %ld pasos, %ld disparos; %.0f veces más rápido (%.2f contra %.2f us por paso)\n", steps, spikes, t_old / t_new, 1e6 * t_old / steps, 1e6 * t_new / steps);
    return 0;
}
