// Entorno NEAT para Gymnasium LunarLander-v3 discreto (física en lunar_sim.cpp).
// Fitness = retorno del episodio de la librería (shaping + aterrizaje +100 / choque −100 − combustible),
// promediado con --episodes (terreno, fuerza inicial y dispersión de motores salen de la semilla del episodio).
// Tope de pasos = TimeLimit de la librería (1000). Acción = argmax de las 4 tasas de salida (empate -> índice menor,
// de modo que una red silenciosa no hace nada). Observación de la librería reescalada a [-1, 1] para el controlador:
//   x (ya en [-1,1]), y/1.5, vx/2, vy/2, ángulo/(π/2), vel. angular (ya ~[-1,1]), contactos de patas (0/1).
#include "neat/environment.hpp"
#include "neat/lunar_sim.hpp"
#include <algorithm>
#include <cmath>
#include <random>

namespace neat {

namespace {

class LunarLanderEnv : public Environment {
    LunarSpec spec;

    std::vector<double> normalize(const std::array<double, 8>& s) const {
        auto clip = [](double v) { return std::max(-1.0, std::min(1.0, v)); };
        std::vector<double> full = { clip(s[0]), clip(s[1] / 1.5), clip(s[2] / 2.0), clip(s[3] / 2.0),
                                     clip(s[4] / (M_PI / 2)), clip(s[5]), s[6], s[7] };
        if (spec.mask == 1) return { full[0], full[1], full[4], full[6], full[7] };   // -P: posiciones, ángulo, patas
        if (spec.mask == 2) return { full[2], full[3], full[5], full[6], full[7] };   // -V: velocidades, patas
        return full;
    }

public:
    explicit LunarLanderEnv(const LunarSpec& sp) : spec(sp) {}
    std::string name() const override {
        std::string n = spec.mask == 1 ? "lunar_p" : spec.mask == 2 ? "lunar_v" : "lunar";
        return spec.wind ? n + "_wind" : n;
    }
    int obsDim() const override { return spec.mask ? 5 : 8; }
    int numOutputs() const override { return 4; }
    double maxFitness() const override { return 300.0; }        // aterrizaje óptimo ≈ 200–300
    double solvedThreshold() const override { return 200.0; }   // criterio "resuelto" de Gymnasium

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> uh(0.0, LunarSim::H / 2);
        std::uniform_real_distribution<double> uf(-LunarSim::INITIAL_RANDOM, LunarSim::INITIAL_RANDOM);
        std::uniform_real_distribution<double> ud(-1.0, 1.0);
        std::vector<double> heights(LunarSim::CHUNKS + 1);
        for (auto& h : heights) h = uh(rng);
        double fx = uf(rng), fy = uf(rng);
        int wi = 0, ti = 0;
        if (spec.wind) { std::uniform_int_distribution<int> ui(-9999, 9998); wi = ui(rng); ti = ui(rng); }   // np_random.integers(-9999, 9999)

        LunarSim sim(spec.gravity, spec.wind);
        LunarObs o = sim.reset(heights, fx, fy, wi, ti);
        SnnController ctrl(net, cfg);
        ctrl.reset();
        double total = 0.0;
        int steps = 0;
        for (; steps < spec.max_steps && !o.terminated; steps++) {
            auto rates = ctrl.act(normalize(o.s));
            int action = static_cast<int>(std::max_element(rates.begin(), rates.end()) - rates.begin());
            double d0 = ud(rng), d1 = ud(rng);
            o = sim.step(action, d0, d1);
            total += o.reward;
        }
        ctrl.finalizeStats();
        if (stats) { *stats = ctrl.getStats(); stats->steps = steps; }
        return total;
    }
};

} // namespace

std::unique_ptr<Environment> makeLunarLander(const LunarSpec& spec) {
    return std::make_unique<LunarLanderEnv>(spec);
}

} // namespace neat
