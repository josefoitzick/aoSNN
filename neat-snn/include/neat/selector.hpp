#pragma once
#include <deque>
#include <iosfwd>
#include <memory>
#include <string>
#include <vector>
#include "neat/genome.hpp"

namespace neat {

// Interfaz de selección adaptativa de operadores (AOS).
//   select()  -> índice del operador a aplicar al próximo hijo
//   reward()  -> crédito observado tras evaluar al hijo creado con `op`
//   endGeneration() -> gancho para actualizar probabilidades por generación
// Los baselines (static, uniform) ignoran el crédito.
class OperatorSelector {
public:
    virtual ~OperatorSelector() = default;
    virtual std::string name() const = 0;
    virtual int  select(Rng& rng) = 0;
    virtual void reward(int /*op*/, double /*credit*/) {}
    // Información cruda para los métodos publicados que definen su propio crédito (FRRMAB, F-AUC-MAB, DYTS):
    //   observe() -> fitness del hijo y de su padre tras evaluar al hijo creado con `op`
    //   failed()  -> el operador elegido no se pudo aplicar al hijo (se reintenta con otro)
    virtual void observe(int /*op*/, double /*child_fit*/, double /*parent_fit*/) {}
    virtual void failed(int /*op*/) {}
    // El operador de este hijo lo eligió la población (primera generación sorteada con las tasas del caso), no select().
    virtual void forced(int /*op*/) {}
    virtual void endGeneration() {}
    virtual std::vector<double> probabilities() const = 0;
    // Versión con contexto (AOS con estado). Por defecto ignora el contexto.
    virtual int  select(Rng& rng, int /*ctx*/) { return select(rng); }
    virtual void reward(int op, double credit, int /*ctx*/) { reward(op, credit); }
    virtual int  numContexts() const { return 1; }
    virtual std::vector<double> probabilities(int /*ctx*/) const { return probabilities(); }
    // Estado dinámico para los puntos de control (los parámetros fijos se reconstruyen desde la Config).
    virtual void save(std::ostream& /*os*/) const {}
    virtual void load(std::istream& /*is*/) {}
};

// Distribución fija: equivale a NEAT con tasas estáticas.
class StaticSelector : public OperatorSelector {
    std::vector<double> probs;
public:
    explicit StaticSelector(std::vector<double> p);
    std::string name() const override { return "static"; }
    int select(Rng& rng) override;
    std::vector<double> probabilities() const override { return probs; }
};

// Uniforme: ablación "sin información".
class UniformSelector : public OperatorSelector {
    int n;
public:
    explicit UniformSelector(int n_ops) : n(n_ops) {}
    std::string name() const override { return "uniform"; }
    int select(Rng& rng) override;
    std::vector<double> probabilities() const override { return std::vector<double>(n, 1.0 / n); }
};

// ---- AOS ----------------------------------------------------------------

// Parámetros comunes de los selectores adaptativos.
struct AosParams {
    int    window   = 50;     // recompensas recientes por operador que se recuerdan
    double p_min    = 0.05;   // probabilidad mínima (exploración; garantiza "piso" >= baseline aleatorio)
    double beta     = 0.3;    // tasa de persecución (AP)
    double ucb_c    = 1.0;    // exploración UCB
    bool   extreme  = false;  // crédito: false = media de la ventana, true = máximo (Fialho)
    bool   init_static = true;// PM/AP arrancan en la distribución estática del baseline
    double decay    = 1.0;    // D: decaimiento por rango (FRRMAB, F-AUC-MAB)
    double ts_cap   = 100.0;  // C de DYTS: tope de alfa + beta (memoria del muestreo de Thompson)
};

// Base con ventana deslizante de recompensas por operador y estimador de calidad.
class WindowedSelector : public OperatorSelector {
protected:
    int n;
    AosParams prm;
    std::vector<std::deque<double>> rewards;   // por operador
    std::vector<double> probs;
    std::vector<double> quality() const;       // media o máximo de la ventana (>= 0)
public:
    WindowedSelector(int n_ops, AosParams p, const std::vector<double>& init);
    void reward(int op, double credit) override;
    int select(Rng& rng) override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// Probability Matching: p_i = p_min + (1 - K p_min) q_i / sum q
class PMSelector : public WindowedSelector {
public:
    using WindowedSelector::WindowedSelector;
    std::string name() const override { return prm.extreme ? "pm_ext" : "pm"; }
    void endGeneration() override;
};

// Adaptive Pursuit (Thierens 2005): el mejor persigue p_max, el resto p_min
class APSelector : public WindowedSelector {
public:
    using WindowedSelector::WindowedSelector;
    std::string name() const override { return prm.extreme ? "ap_ext" : "ap"; }
    void endGeneration() override;
};

// Pesos multiplicativos sobre el prior estático: p_i ∝ static_i · exp(eta · z_i),
// con z_i la calidad estandarizada entre operadores. Sin información (z = 0)
// es EXACTAMENTE el baseline; sólo se aparta de él con evidencia relativa.
class MWSelector : public WindowedSelector {
    std::vector<double> prior;
    double eta;
public:
    MWSelector(int n_ops, AosParams p, const std::vector<double>& init, double eta_);
    std::string name() const override { return prm.extreme ? "mw_ext" : "mw"; }
    void endGeneration() override;
};

// UCB con ventana deslizante (no estacionario): argmax q_i + c sqrt(2 ln N / n_i)
class UCBSelector : public WindowedSelector {
    std::vector<int> pulls;      // selecciones desde la última generación (para el log)
public:
    UCBSelector(int n_ops, AosParams p, const std::vector<double>& init);
    std::string name() const override { return prm.extreme ? "ucb_ext" : "ucb"; }
    int select(Rng& rng) override;
    void endGeneration() override;
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// ---- Métodos publicados con crédito propio --------------------------------
// Adaptación común al esquema generacional (los originales son de estado estable: un hijo se evalúa antes de elegir el
// operador del siguiente): las selecciones de la generación en curso aún sin evaluar cuentan como jugadas en el término
// de exploración, y un operador que no se pudo aplicar entra a la ventana como una aplicación de valor 0.

// Bandido UCB sobre una ventana deslizante GLOBAL de las últimas W aplicaciones (op, valor).
class SlidingBanditSelector : public OperatorSelector {
protected:
    int n;
    AosParams prm;
    std::deque<std::pair<int, double>> win;    // últimas W aplicaciones evaluadas
    std::vector<int> pending;                  // selecciones de esta generación aún sin evaluar
    std::vector<int> gen_pulls;                // selecciones de esta generación (para el log)
    std::vector<double> probs;                 // frecuencia de selección de la última generación
    double scale = 0.0;                        // mayor |fitness| visto (piso del denominador de FIR)
    bool random_when_unplayed = true;          // FRRMAB (Alg. 2): si algún operador no está en la ventana, se elige uno al azar
                                               // de todo el portafolio; false = UCB clásico (se juega primero un operador sin jugadas)
    void push(int op, double v);
    virtual double value(double child_fit, double parent_fit) = 0;   // lo que se guarda en la ventana
    virtual double nullValue() const { return 0.0; }                 // valor de una aplicación sin recompensa
    virtual std::vector<double> credit() const = 0;                  // crédito por operador, en [0, 1]
public:
    SlidingBanditSelector(int n_ops, AosParams p);
    int select(Rng& rng) override;
    void observe(int op, double child_fit, double parent_fit) override;
    void failed(int op) override;
    void forced(int op) override { pending[op]++; gen_pulls[op]++; }
    void endGeneration() override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// FRRMAB (Li, Fialho, Kwong, Zhang, IEEE TEVC 2014): valor = tasa de mejora de fitness (FIR); crédito = suma de FIR por
// operador en la ventana, ordenada por rango, con decaimiento D^rango y normalizada (fitness-rate-rank).
class FRRMABSelector : public SlidingBanditSelector {
    double value(double child_fit, double parent_fit) override;
    std::vector<double> credit() const override;
public:
    using SlidingBanditSelector::SlidingBanditSelector;
    std::string name() const override { return "frrmab"; }
};

// AUC-Bandit y F-AUC-Bandit (Fialho, Schoenauer, Sebag, GECCO 2010): la ventana se ordena y la posición r recibe el peso
// D^r (W - r); el crédito de un operador es el área bajo su curva tipo ROC (vertical si la posición es suya, horizontal si
// es de otro, diagonal en los empates), normalizada para que los créditos sumen 1. AUC-B ordena por la mejora de fitness;
// F-AUC-B ordena por el fitness del hijo si superó al padre y da recompensa nula si no (sólo comparaciones).
class AUCMABSelector : public SlidingBanditSelector {
    bool by_fitness;
    double value(double child_fit, double parent_fit) override;
    double nullValue() const override { return -1e300; }
    std::vector<double> credit() const override;
public:
    AUCMABSelector(int n_ops, AosParams p, bool fitness_based) : SlidingBanditSelector(n_ops, p), by_fitness(fitness_based) { random_when_unplayed = false; }
    std::string name() const override { return by_fitness ? "faucmab" : "aucmab"; }
};

// RecPM-AOS (Sharma, López-Ibáñez, Kazakov, PPSN 2018): recompensa inmediata = fracción de la población que son hijos del
// operador que superaron a su padre; recompensa acumulada r <- r' + 0.5 r; calidad por la ecuación de Bellman
// Q = (I - gamma P)^-1 R con P_kj = p_k + p_j, normalizada con softmax; probabilidades por Probability Matching con p_min.
class RecPMSelector : public OperatorSelector {
    int n;
    AosParams prm;
    double gamma;
    std::vector<double> probs, acc;       // probabilidades y recompensa acumulada
    std::vector<int> surv;                // hijos de la generación que superaron a su padre, por operador
    int born = 0;                         // hijos evaluados en la generación
public:
    RecPMSelector(int n_ops, AosParams p, const std::vector<double>& init, double gamma_);
    std::string name() const override { return "recpm"; }
    int select(Rng& rng) override;
    void observe(int op, double child_fit, double parent_fit) override { born++; if (child_fit > parent_fit) surv[op]++; }
    void endGeneration() override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// DYTS (Sun y Li, PPSN 2020): muestreo de Thompson dinámico. Recompensa binaria (el hijo supera al padre); Beta(alfa, beta)
// por operador, con tope C: al llegar a alfa + beta >= C las cuentas se reescalan por C/(C+1) (olvido geométrico).
class DYTSSelector : public OperatorSelector {
    int n;
    AosParams prm;
    std::vector<double> alpha, beta;
    std::vector<int> gen_pulls;
    std::vector<double> probs;
    void update(int op, double r);
public:
    DYTSSelector(int n_ops, AosParams p);
    std::string name() const override { return "dyts"; }
    int select(Rng& rng) override;
    void observe(int op, double child_fit, double parent_fit) override { update(op, child_fit > parent_fit ? 1.0 : 0.0); }
    void failed(int op) override { update(op, 0.0); }
    void forced(int op) override { gen_pulls[op]++; }
    void endGeneration() override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// AOS con estado (bandido contextual): un selector `mw` independiente por contexto
// (p.ej. cubeta de rango del padre). Cada contexto arranca en el prior estático y
// sólo se aparta de él con evidencia propia. probabilities() = media ponderada por
// la frecuencia de uso de cada contexto en la última generación.
class ContextualSelector : public OperatorSelector {
    std::vector<std::unique_ptr<OperatorSelector>> subs;
    std::vector<long> uses, uses_last;
    int n;
public:
    ContextualSelector(int n_ops, int n_ctx, AosParams p, const std::vector<double>& init, double eta);
    std::string name() const override { return "mwctx" + std::to_string(subs.size()); }
    int  select(Rng& rng) override { return select(rng, 0); }
    int  select(Rng& rng, int ctx) override;
    void reward(int op, double credit) override { reward(op, credit, 0); }
    void reward(int op, double credit, int ctx) override;
    void endGeneration() override;
    int  numContexts() const override { return static_cast<int>(subs.size()); }
    std::vector<double> probabilities() const override;
    std::vector<double> probabilities(int ctx) const override { return subs[ctx]->probabilities(); }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

std::unique_ptr<OperatorSelector> makeSelector(const std::string& kind,
                                               const std::vector<double>& static_probs,
                                               const AosParams& prm, double eta = 1.0, int n_ctx = 1, double gamma = 0.46);

} // namespace neat
