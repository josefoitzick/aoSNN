// ¿Cuánto trabaja una red de pulsos ya evolucionada? Cuenta, en episodios nuevos, los impulsos y los eventos de sinapsis (cada impulso llega a todas las conexiones activas que salen de su neurona).
// Es la medida con que se compara el costo de una red en un chip neuromórfico. No evoluciona ni cambia nada: repite al campeón con la telemetría de evoviz.
//   Entrada: un archivo con una carpeta de corrida por línea (config.txt y campeon.txt o best_genome.txt). Salida: un CSV.
//   Compilar (desde neat-snn, con build/ ya compilado): g++ -O3 -march=native -std=gnu++17 -fopenmp $(sed -n 's/^CXX_INCLUDES = //p' build/CMakeFiles/neat_snn.dir/flags.make) analysis/costo_red.cpp \
//             build/libneat.a build/libsnn_core.a build/libbox2d.a external/mujoco/lib/libmujoco.so.3.17.0 -Wl,-rpath,$PWD/external/mujoco/lib -lpthread -o build/costo_red
//   Usar:     ./build/costo_red lista.txt salida.csv [episodios 5] [hebras 4]
#include <cstdio>
#include <fstream>
#include <map>
#include <string>
#include <vector>
#include "neat/config.hpp"
#include "neat/environment.hpp"
#include "neat/genome.hpp"

static std::string dir_of(const std::string& d) { return !d.empty() && d.back() == '/' ? d.substr(0, d.size() - 1) : d; }

int main(int argc, char** argv) {
    if (argc < 3) { std::fprintf(stderr, "uso: costo_red lista.txt salida.csv [episodios] [hebras]\n"); return 1; }
    const int K = argc > 3 ? std::atoi(argv[3]) : 5, H = argc > 4 ? std::atoi(argv[4]) : 4;
    std::vector<std::string> L; { std::ifstream f(argv[1]); std::string l; while (std::getline(f, l)) if (!l.empty()) L.push_back(dir_of(l)); }
    std::vector<std::string> R(L.size());
    #pragma omp parallel for schedule(dynamic, 1) num_threads(H)
    for (int i = 0; i < static_cast<int>(L.size()); i++) {
        try {
            std::map<std::string, std::string> c; { std::ifstream f(L[i] + "/config.txt"); std::string l; while (std::getline(f, l)) if (auto p = l.find('='); p != std::string::npos) c[l.substr(0, p)] = l.substr(p + 1); }
            auto num = [&](const char* k, double d) { auto it = c.find(k); return it == c.end() ? d : std::atof(it->second.c_str()); };
            neat::Config cfg; cfg.verbose = false;
            cfg.window_ms = num("window_ms", 50); cfg.i_max = num("i_max", 20); cfg.max_spikes = static_cast<int>(num("max_spikes", 10)); cfg.decode = c.count("decode") ? c["decode"] : "count"; cfg.decode_tau = num("decode_tau", 0);
            cfg.encoder = c.count("encoder") ? c["encoder"] : "current"; cfg.pop_n = static_cast<int>(num("pop_n", 5)); cfg.split_inputs = num("split_inputs", 1) != 0; cfg.recurrent = num("recurrent", 1) != 0; cfg.obs_norm_k = num("obs_norm_k", 2);
            if (c.count("obs_norm") && c["obs_norm"] != "none" && !c["obs_norm"].empty()) { cfg.obs_norm_file = c["obs_norm"]; neat::loadObsNorm(cfg); }
            std::ifstream camp(L[i] + "/campeon.txt"); const neat::Genome g = camp.good() && camp.peek() == 'g' ? neat::readGenomeRaw(camp) : neat::readGenomeText(L[i] + "/best_genome.txt");   // campeon.txt: con todos los decimales
            auto env = neat::makeEnvironmentByName(c["env"]);
            double fit = 0, dec = 0, sp = 0, ev = 0; size_t nn = 0, act = 0;
            for (int k = 0; k < K; k++) {
                Network net = neat::buildNetwork(g, cfg); neat::Telemetry tel; nn = net.getNeuronCount();
                std::vector<double> out(nn, 0.0); act = 0;
                for (size_t q = 0; q < nn; q++) for (int id : net.getOutgoing(static_cast<int>(q))) if (net.getSynapse(id).isEnabled()) { out[q] += 1; act++; }
                neat::g_telemetry = &tel; fit += env->evaluate(net, cfg, 0x5EED0000ull + 777ull * 1000003ull + k, nullptr) / K; neat::g_telemetry = nullptr;
                dec += static_cast<double>(tel.counts.size());
                for (auto& f : tel.counts) for (size_t q = 0; q < nn; q++) { sp += f[q]; ev += f[q] * out[q]; }
            }
            const double seg = dec * cfg.window_ms / 1000.0; char b[256];
            std::snprintf(b, sizeof b, ",%zu,%zu,%.2f,%.1f,%.1f,%.1f", nn, act, fit, dec / K, sp / seg, ev / seg); R[i] = L[i] + b;
        } catch (const std::exception& e) { neat::g_telemetry = nullptr; std::fprintf(stderr, "%s: %s\n", L[i].c_str(), e.what()); }
    }
    std::ofstream o(argv[2]); o << "carpeta,neuronas,conexiones_activas,puntaje,decisiones,impulsos_por_s,eventos_por_s\n"; for (auto& r : R) if (!r.empty()) o << r << "\n";
}
