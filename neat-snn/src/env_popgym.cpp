// POPGym RepeatPrevious (Morad et al., ICLR 2023), port verificado: los episodios (secuencias de cartas) se
// generan con la librería original (tools_popgym_dump.py) y se leen de data/popgym/repeat_previous_k*.txt.
// Cada paso se observa el palo de la carta actual (one-hot de 4) y hay que responder el palo de la carta de
// hace k pasos. Recompensa ±1/(52-k) desde que hay >= k cartas en mano; retorno máximo 1.0, azar ≈ -0.5.
// Acción = argmax de las 4 tasas de salida. Fitness = retorno del episodio (promediar con --episodes).
#include <random>
#include <cstdio>
#include <algorithm>
#include <cmath>
#include "neat/environment.hpp"
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace neat {

namespace {

class RepeatPreviousEnv : public Environment {
    int k = 0, n_eps = 0, len = 0, n_suits = 4;
    double scale = 0.0;
    std::vector<std::vector<int>> eps;
    std::string nm;
public:
    RepeatPreviousEnv(const std::string& name, const std::string& path) : nm(name) {
        std::ifstream in(path);
        if (!in) throw std::runtime_error("no se puede abrir el banco POPGym: " + path);
        in >> k >> n_eps >> len >> n_suits >> scale;
        eps.assign(n_eps, std::vector<int>(len + 1));
        for (auto& e : eps) for (auto& c : e) in >> c;
        if (!in) throw std::runtime_error("banco POPGym truncado: " + path);
    }
    std::string name() const override { return nm; }
    int obsDim() const override { return n_suits; }
    int numOutputs() const override { return n_suits; }
    double maxFitness() const override { return 1.0; }
    double solvedThreshold() const override { return 0.9; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        const auto& cards = eps[seed % n_eps];
        SnnController ctrl(net, cfg);
        ctrl.reset();
        double total = 0.0;
        std::vector<double> obs(n_suits, 0.0);
        // popgym: reset reparte la carta 0; cada step() evalúa la acción contra la carta de hace k
        // (si hay >= k cartas en mano) y luego reparte la siguiente.
        for (int t = 0; t < len; t++) {
            std::fill(obs.begin(), obs.end(), 0.0);
            obs[cards[t]] = 1.0;
            auto rates = ctrl.act(obs);
            int a = 0;
            for (int i = 1; i < n_suits; i++) if (rates[i] > rates[a]) a = i;
            int hand = t + 1;                          // cartas repartidas hasta ahora
            if (hand >= k) total += (a == cards[hand - k]) ? scale : -scale;
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return total;
    }
};

// ---------------------------------------------------------------------------------------------
// POPGym (Noisy)PositionOnlyCartPole: reimplementación del CartPole de Gymnasium (Euler, dt 0.02,
// fuerza ±10, fallo en |x|>2.4 o |θ|>12°, estado inicial U(-0.05,0.05)^4) con observación [x, θ]
// (sin velocidades) más ruido gaussiano N(0, σ) recortado a los límites del espacio de observación
// ([-4.8,4.8] y [-0.4189,0.4189]), como popgym.envs.noisy_position_only_cartpole. Recompensa de
// popgym = 1/max_len por paso -> fitness = pasos sobrevividos (misma ordenación). Acción discreta:
// derecha si r0 > r1.
// Variante vel_only = popgym.envs.velocity_only_cartpole.VelocityOnlyCartPole: observación [ẋ, θ̇] (sin
// posición ni ángulo; hay que integrarlas), misma física y recompensa; normalización ẋ/2, θ̇/3 recortada a [-1,1].
class PopGymCartPoleEnv : public Environment {
    std::string nm; double sigma; int max_len; bool vel_only;
    static constexpr double GRAV = 9.8, MCART = 1.0, MPOLE = 0.1, LEN = 0.5, FORCE = 10.0, TAU = 0.02;
    static constexpr double X_TH = 2.4, TH_TH = 12.0 * 2.0 * M_PI / 360.0;
public:
    PopGymCartPoleEnv(std::string n, double s, int ml, bool vo = false) : nm(std::move(n)), sigma(s), max_len(ml), vel_only(vo) {}
    std::string name() const override { return nm; }
    int obsDim() const override { return 2; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return max_len; }
    double solvedThreshold() const override { return max_len; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::uniform_real_distribution<double> u(-0.05, 0.05);
        std::normal_distribution<double> gauss(0.0, 1.0);
        double x = u(rng), xd = u(rng), th = u(rng), thd = u(rng);
        SnnController ctrl(net, cfg);
        ctrl.reset();
        auto observe = [&]() {
            if (vel_only) return std::vector<double>{ std::clamp(xd / 2.0, -1.0, 1.0), std::clamp(thd / 3.0, -1.0, 1.0) };
            double ox = x, oth = th;
            if (sigma > 0) { ox += sigma * gauss(rng); oth += sigma * gauss(rng); }
            ox  = std::clamp(ox,  -2 * X_TH,  2 * X_TH);
            oth = std::clamp(oth, -2 * TH_TH, 2 * TH_TH);
            return std::vector<double>{ ox / (2 * X_TH), oth / (2 * TH_TH) };   // a [-1,1]
        };
        int steps = 0;
        for (; steps < max_len; steps++) {
            auto rates = ctrl.act(observe());
            double force = rates[0] > rates[1] ? FORCE : -FORCE;
            double c = std::cos(th), s = std::sin(th);
            double total_mass = MCART + MPOLE, pml = MPOLE * LEN;
            double temp = (force + pml * thd * thd * s) / total_mass;
            double thacc = (GRAV * s - c * temp) / (LEN * (4.0 / 3.0 - MPOLE * c * c / total_mass));
            double xacc = temp - pml * thacc * c / total_mass;
            x += TAU * xd; xd += TAU * xacc; th += TAU * thd; thd += TAU * thacc;   // Euler explícito (Gymnasium)
            if (x < -X_TH || x > X_TH || th < -TH_TH || th > TH_TH) { steps++; break; }   // el paso de caída también puntúa
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return static_cast<double>(steps);
    }
};

// ---------------------------------------------------------------------------------------------
// POPGym MultiarmedBandit (popgym.envs.multiarmed_bandit, Easy: 10 brazos, 200 pasos). En cada episodio las
// probabilidades de pago p_i ~ U(0,1) se toman del banco volcado de la librería (tools_popgym_dump_bandit.py ->
// data/popgym/bandit10.txt, 64 episodios); el pago de cada tirada se sortea aquí con la semilla del episodio.
// Observación (como la librería con PreviousAction): bit de pago de la última tirada + one-hot de la acción previa.
// Recompensa ±1/max_len por pago/no pago; retorno en [-1, 1]; óptimo esperado 2·max_i p_i − 1. Acción = argmax.
// Dos habilidades en serie: explorar brazos (memoria de pagos) y luego explotar el mejor.
class BanditEnv : public Environment {
    std::string nm; int K = 0, n_eps = 0, len = 0;
    std::vector<std::vector<double>> banks;
public:
    BanditEnv(const std::string& name, const std::string& path, int episode_len) : nm(name), len(episode_len) {
        std::ifstream in(path);
        if (!in) throw std::runtime_error("no se puede abrir el banco POPGym: " + path);
        in >> K >> n_eps;
        banks.assign(n_eps, std::vector<double>(K));
        for (auto& b : banks) for (auto& p : b) in >> p;
        if (!in) throw std::runtime_error("banco POPGym truncado: " + path);
    }
    std::string name() const override { return nm; }
    int obsDim() const override { return 1 + K; }
    int numOutputs() const override { return K; }
    double maxFitness() const override { return 1.0; }
    double solvedThreshold() const override { return 0.9; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        const auto& p = banks[seed % n_eps];
        std::mt19937_64 rng(seed ^ 0x9E3779B97F4A7C15ULL);
        std::uniform_real_distribution<double> u01(0.0, 1.0);
        SnnController ctrl(net, cfg);
        ctrl.reset();
        std::vector<double> obs(1 + K, 0.0);
        double total = 0.0;
        for (int t = 0; t < len; t++) {
            auto rates = ctrl.act(obs);
            int a = 0; for (int i = 1; i < K; i++) if (rates[i] > rates[a]) a = i;
            int pay = u01(rng) < p[a] ? 1 : 0;
            total += (pay ? 1.0 : -1.0) / len;
            std::fill(obs.begin(), obs.end(), 0.0);
            obs[0] = pay; obs[1 + a] = 1.0;
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return total;
    }
};

// ---------------------------------------------------------------------------------------------
// bsuite MemoryChain (Osband et al., 2020; experimento memory_len / memory_size), port de
// bsuite/environments/memory_chain.py: en t=0 se muestran num_bits bits de contexto (±1); en cada paso
// se observa el tiempo restante 1 - t/L; en el último paso se muestra la consulta (índice del bit) y la
// acción debe igualar ese bit: recompensa +1/-1 sólo al final. Fitness = recompensa media de los
// episodios (azar 0, óptimo 1). Contexto y consulta se sortean de la semilla del episodio.
class BsuiteMemoryChainEnv : public Environment {
    std::string nm; int L, B;
public:
    BsuiteMemoryChainEnv(std::string n, int len, int bits) : nm(std::move(n)), L(len), B(bits) {}
    std::string name() const override { return nm; }
    int obsDim() const override { return B + 2; }
    int numOutputs() const override { return 2; }
    double maxFitness() const override { return 1.0; }
    double solvedThreshold() const override { return 0.95; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        std::vector<int> ctx(B);
        for (auto& c : ctx) c = static_cast<int>(rng() & 1);
        int query = static_cast<int>(rng() % static_cast<uint64_t>(B));
        SnnController ctrl(net, cfg);
        ctrl.reset();
        std::vector<double> obs(B + 2, 0.0);
        double r = 0.0;
        for (int t = 0; t <= L; t++) {
            std::fill(obs.begin(), obs.end(), 0.0);
            obs[0] = 1.0 - static_cast<double>(t) / L;
            if (t == L - 1) obs[1] = B > 1 ? 2.0 * query / (B - 1) - 1.0 : 1.0;   // consulta en el penúltimo paso (como bsuite)
            if (t == 0) for (int i = 0; i < B; i++) obs[2 + i] = 2.0 * ctx[i] - 1.0;
            auto rates = ctrl.act(obs);
            if (t == L) { int a = rates[1] > rates[0] ? 1 : 0; r = (a == ctx[query]) ? 1.0 : -1.0; }
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return r;
    }
};

// ---------------------------------------------------------------------------------------------
// T-maze no markoviano (Bakker, NIPS 2002; Blynel & Floreano 2003): pasillo de N celdas y una
// bifurcación. En la celda inicial se observa la pista (011 = norte, 110 = sur); en el pasillo 101;
// en la bifurcación 010. Acciones N/E/S/W (argmax de 4 salidas); sólo E avanza por el pasillo (lo
// demás deja al agente donde está); en la bifurcación N o S terminan el episodio: +4 si coincide con
// la pista, -0.1 si no (como Bakker). Límite de N+10 pasos (0 si no llega). Dos habilidades en serie:
// recorrer el pasillo y recordar la pista. Fitness = recompensa media de los episodios (óptimo 4).
class TMazeEnv : public Environment {
    std::string nm; int N;
public:
    TMazeEnv(std::string n, int len) : nm(std::move(n)), N(len) {}
    std::string name() const override { return nm; }
    int obsDim() const override { return 3; }
    int numOutputs() const override { return 4; }
    double maxFitness() const override { return 4.0; }
    double solvedThreshold() const override { return 3.9; }

    double evaluate(Network& net, const Config& cfg, uint64_t seed, EvalStats* stats) override {
        std::mt19937_64 rng(seed);
        int cue = static_cast<int>(rng() & 1);           // 0 = norte, 1 = sur
        SnnController ctrl(net, cfg);
        ctrl.reset();
        int x = 0; double r = 0.0;
        for (int t = 0; t < N + 10; t++) {
            std::vector<double> obs(3, 0.0);
            if (x == 0)      { obs[0] = cue ? 1 : 0; obs[1] = 1; obs[2] = cue ? 0 : 1; }
            else if (x < N)  { obs[0] = 1; obs[2] = 1; }
            else             { obs[1] = 1; }
            auto rates = ctrl.act(obs);
            int a = 0; for (int i = 1; i < 4; i++) if (rates[i] > rates[a]) a = i;   // 0 N, 1 E, 2 S, 3 W
            if (x < N) { if (a == 1) x++; else if (a == 3 && x > 0) x--; }
            else if (a == 0 || a == 2) { r = ((a == 0 && cue == 0) || (a == 2 && cue == 1)) ? 4.0 : -0.1; break; }
        }
        ctrl.finalizeStats();
        if (stats) *stats = ctrl.getStats();
        return r;
    }
};

} // namespace

std::unique_ptr<Environment> makeBsuite(const std::string& name) {
    // bsuite_mem<L>[b<B>]: memory_len con L pasos y B bits (1 por defecto)
    int L = 10, B = 1;
    if (std::sscanf(name.c_str(), "bsuite_mem%db%d", &L, &B) < 1) throw std::runtime_error("entorno bsuite desconocido: " + name);
    return std::make_unique<BsuiteMemoryChainEnv>(name, L, B);
}

std::unique_ptr<Environment> makeTMaze(const std::string& name) {
    int N = 10;
    if (std::sscanf(name.c_str(), "tmaze%d", &N) < 1) throw std::runtime_error("entorno tmaze desconocido: " + name);
    return std::make_unique<TMazeEnv>(name, N);
}

std::unique_ptr<Environment> makePopGym(const std::string& name) {
    if (name == "popgym_rp4") return std::make_unique<RepeatPreviousEnv>(name, "data/popgym/repeat_previous_k4.txt");
    if (name == "popgym_rp5") return std::make_unique<RepeatPreviousEnv>(name, "data/popgym/repeat_previous_k5.txt");
    if (name == "popgym_rp6") return std::make_unique<RepeatPreviousEnv>(name, "data/popgym/repeat_previous_k6.txt");
    if (name == "popgym_rp8") return std::make_unique<RepeatPreviousEnv>(name, "data/popgym/repeat_previous_k8.txt");
    if (name == "popgym_bandit")    return std::make_unique<BanditEnv>(name, "data/popgym/bandit10.txt", 200);   // MultiarmedBanditEasy
    if (name == "popgym_vocp")      return std::make_unique<PopGymCartPoleEnv>(name, 0.0, 200, true);   // VelocityOnlyCartPoleEasy
    {   // popgym_vocp_l<max_len>: VelocityOnlyCartPole(max_episode_length) con episodio largo
        int L;
        if (std::sscanf(name.c_str(), "popgym_vocp_l%d", &L) == 1 && L > 0)
            return std::make_unique<PopGymCartPoleEnv>(name, 0.0, L, true);
    }
    if (name == "popgym_pcp")       return std::make_unique<PopGymCartPoleEnv>(name, 0.0, 200);   // PositionOnlyCartPoleEasy
    if (name == "popgym_npcp")      return std::make_unique<PopGymCartPoleEnv>(name, 0.1, 200);   // NoisyPositionOnlyCartPoleEasy
    if (name == "popgym_npcp_med")  return std::make_unique<PopGymCartPoleEnv>(name, 0.2, 200);   // ...Medium
    if (name == "popgym_npcp_hard") return std::make_unique<PopGymCartPoleEnv>(name, 0.3, 200);   // ...Hard
    {   // popgym_npcp<sigma*10>_l<max_len>: NoisyPositionOnlyCartPole(noise_sigma, max_episode_length) con episodio largo
        int s10 = 0, L = 0;
        if (std::sscanf(name.c_str(), "popgym_npcp%d_l%d", &s10, &L) == 2 && L > 0)
            return std::make_unique<PopGymCartPoleEnv>(name, s10 / 10.0, L);
    }
    throw std::runtime_error("entorno popgym desconocido: " + name);
}

} // namespace neat
