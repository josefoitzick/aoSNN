// Corre un episodio de un campeón y escribe todo lo que pasa dentro de su controlador: lo que siente, la corriente que entra, cada disparo y lo que
// lee el lector. Usa el código de la tesis sin cambiarlo (neat-snn/src). Lo compila y lo llama extrae_metodo.py; no hace falta correrlo a mano.
//   senales <robot: idp> <genoma> <calibración> <ventana ms> <ganancia> <desde: decisión> <cuántas>     → JSON por la salida
#include "neat/environment.hpp"
#include "neat/genome.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>

int main(int argc, char** argv) {
    if (argc != 8) return 1;
    neat::Config cfg;
    cfg.window_ms = std::atof(argv[4]); cfg.i_max = std::atof(argv[5]); cfg.encoder = "current"; cfg.decode = "trace"; cfg.decode_tau = 50;
    cfg.obs_norm_file = argv[3]; cfg.obs_norm_k = 2; cfg.max_hidden = 512; neat::loadObsNorm(cfg);
    const size_t desde = std::strtoul(argv[6], nullptr, 10), n = std::strtoul(argv[7], nullptr, 10);
    const neat::Genome g = neat::readGenomeText(argv[2]);
    auto env = neat::makeMjIdp(neat::MjIdpSpec{});
    Network net = neat::buildNetwork(g, cfg);
    neat::Telemetry t; neat::g_telemetry = &t;
    const double f = env->evaluate(net, cfg, 0x5EED0000ull + 999 * 1000003ull, nullptr);      // el mismo episodio que «neat_snn --eval-genome --eval-seed 999»
    neat::g_telemetry = nullptr;
    auto filas = [&](const char* nombre, const std::vector<std::vector<float>>& M) {
        std::printf(",\"%s\":[", nombre);
        for (size_t i = desde; i < desde + n && i < M.size(); i++) { std::printf("%s[", i > desde ? "," : ""); for (size_t j = 0; j < M[i].size(); j++) std::printf("%s%.4g", j ? "," : "", M[i][j]); std::printf("]"); }
        std::printf("]");
    };
    std::printf("{\"puntaje\":%.6f,\"decisiones\":%zu,\"ventana\":%d,\"neuronas\":%d,\"entradas\":%d", f, t.z.size(), t.window_steps, t.n_neurons, t.n_inputs);
    filas("z", t.z); filas("corriente", t.cur); filas("tasa", t.rates);
    std::printf(",\"disparos\":["); bool primero = true;
    for (auto& [ms, id] : t.events) if (ms >= desde * t.window_steps && ms < (desde + n) * t.window_steps) { std::printf("%s[%u,%u]", primero ? "" : ",", ms - static_cast<uint32_t>(desde) * t.window_steps, id); primero = false; }
    std::printf("],\"red\":{\"neuronas\":[");
    for (size_t i = 0; i < g.neurons.size(); i++) std::printf("%s[%d,\"%s\"]", i ? "," : "", g.neurons[i].id, g.neurons[i].role == neat::Role::Input ? "entrada" : g.neurons[i].role == neat::Role::Output ? "salida" : "oculta");
    std::printf("],\"conexiones\":["); primero = true;
    for (auto& c : g.connections) if (c.enabled) { std::printf("%s[%d,%d,%.3g]", primero ? "" : ",", c.pre, c.post, c.excitatory ? c.magnitude : -c.magnitude); primero = false; }
    std::printf("]}}\n");
}
