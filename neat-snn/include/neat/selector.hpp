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
                                               const AosParams& prm, double eta = 1.0, int n_ctx = 1);

} // namespace neat
