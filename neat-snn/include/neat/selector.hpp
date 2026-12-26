#pragma once
#include <deque>
#include <iosfwd>
#include <memory>
#include <string>
#include <vector>
#include "neat/genome.hpp"

namespace neat {

// Resumen de la generación recién evaluada, para los AOS con estado que deciden con información de la búsqueda (fase 2).
struct GenStats {
    int    gen = 0, total_gens = 1;
    double best_fit = 0, mean_fit = 0, top_mean = 0;   // top_mean = media del cuartil superior de la generación
    double best_ever = 0, mean_neurons = 0;
    int    n_species = 1;
    int    pop_size = 1;
};

// Casilla de una red según su daño (metodología, sección 62): 0 = sana, 1 = le sobran neuronas, 2 = tiene algún sensor suelto, 3 = las dos cosas.
inline int casillaSana(int sueltos, int sobran) { return 2 * (sueltos > 0) + (sobran > 0); }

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
    // Resumen de la generación recién evaluada (antes de endGeneration). Por defecto se ignora: no consume números aleatorios,
    // así que los selectores existentes se comportan bit a bit igual.
    virtual void observeGeneration(const GenStats& /*s*/) {}
    // sa (fase 2): la población fija la mezcla media aplicada en la generación, sólo para el registro (ops.csv).
    virtual void setLoggedProbs(const std::vector<double>& /*p*/) {}
    // --op-mask: cuántos hijos de la generación podían recibir cada operador (antes de endGeneration). AP no persigue uno que nadie
    // podía recibir. Sin --op-mask no se llama.
    virtual void observeApplicable(const std::vector<int>& /*count*/) {}
    // --op-mask: probabilidades para un hijo que sólo puede recibir los operadores con can[i] != 0. Vacío = usar probabilities() y descartar los que no puede.
    virtual std::vector<double> probabilitiesFor(const std::vector<char>& /*can*/) const { return {}; }
    // forma: forma media de la población (neuronas y conexiones por red) justo antes de reproducirse, y lo que el operador recién aplicado
    // le hizo al tamaño del hijo. No usan números aleatorios: los demás selectores se comportan bit a bit igual.
    virtual void observeShape(double /*neurons*/, double /*conns*/) {}
    virtual void applied(int /*op*/, double /*n_before*/, double /*c_before*/, double /*n_after*/, double /*c_after*/) {}
    // forma, modo sharpneat: mientras poda, los hijos nacen sin cruce. Los demás siempre permiten el cruce.
    virtual bool crossoverAllowed() const { return true; }
    // forma, modo sharpneat: una neurona oculta que se queda sin conexiones desaparece del hijo (en SharpNEAT existe sólo a través de ellas).
    virtual bool dropsOrphans() const { return false; }
    // forma, modo individuo: tamaño del hijo que está por recibir un operador. No usa números aleatorios.
    virtual void observeChild(double /*neurons*/, double /*conns*/) {}
    // q y sarsa: casilla del hijo que está por recibir un operador (-1 = el selector no usa casillas), y el paso completo ya evaluado:
    // casilla de partida, operador, premio, tamaño del hijo resultante y la casilla de casillaSana() en que quedó.
    virtual int  stateOfChild() const { return -1; }
    virtual void transition(int /*state*/, int /*op*/, double /*reward*/, double /*neurons*/, double /*conns*/, int /*sana*/) {}
    // Señal de la red sana (sección 62), sólo si está encendida: sensores sueltos y neuronas que sobran en el hijo que está por recibir un operador (después de observeChild).
    virtual void observeHealth(int /*sueltos*/, int /*sobran*/) {}
    // q y sarsa: parte de los hijos que le toca a cada operador en cada casilla, si pudieran recibirlos todos (sana.csv). Vacío = sin tabla.
    virtual std::vector<std::vector<double>> policyTable() const { return {}; }
    // Calidad estandarizada por operador (z, acotada a ±2) para quien arma su propia mezcla (islas en modo lambda). Vacío si no aplica.
    virtual std::vector<double> zscores() const { return {}; }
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
    double ppm_k    = 10.0;   // ppm: encogimiento hacia la tasa de éxito media
    double ppm_temp = 0.0;    // ppm: 0 = reparto proporcional; >0 = pesos exp((tasa/media − 1)/temp) (diferencias relativas)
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
// Fase 1 rehecha (§26): emparejamiento de probabilidades sobre la TASA DE ÉXITO de cada operador (recompensas 0/1 del crédito
// pareado), encogida hacia la tasa media (ppm_k aplicaciones equivalentes) para que un operador con pocas muestras no salte, y
// relajada desde la mezcla VIGENTE con paso beta: la mezcla de partida se olvida geométricamente (no hay ancla) y varios
// operadores pueden quedar altos a la vez (a diferencia de AP).
class PPMSelector : public WindowedSelector {
public:
    using WindowedSelector::WindowedSelector;
    std::string name() const override { return "ppm"; }
    void endGeneration() override;
};

class APSelector : public WindowedSelector {
    std::vector<int> avail;                    // --op-mask: hijos que podían recibir cada operador (vacío = sin máscara)
public:
    using WindowedSelector::WindowedSelector;
    std::string name() const override { return prm.extreme ? "ap_ext" : "ap"; }
    void observeApplicable(const std::vector<int>& count) override { avail = count; }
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
    std::vector<double> zscores() const override;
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

// ---- AOS con estado, fase 2 (docs/metodologia-aos.md §18) ---------------------------------------------------------------
// qmix: los operadores se agrupan en ajuste de parámetros, crecimiento (add_*) y poda (del_*). La mezcla es
//   p_i ∝ base_i · exp(t_grupo(i)), con piso p_min/2,
// donde base = tasas del caso (1/11, Optuna o aleatoria) y t = inclinación por grupo (log). Cada K generaciones el agente
// observa el estado de la búsqueda s (fase de la corrida × estancamiento × tendencia del tamaño medio de red; o un solo estado),
// elige una acción a ∈ {mantener, +parámetros, +crecimiento, +poda} (sube en delta la inclinación de ese grupo; t se recentra y se
// acota a ±t_max) y recibe como premio la mejora de la media del cuartil superior de la población entre la ventana de K
// generaciones siguiente y la anterior, escalada por la media móvil de |mejora| (independiente del robot). Q-learning tabular
// con epsilon-greedy; gamma = 0 es un bandido contextual. Crédito por generaciones, no por hijo: no usa reward()/observe().
struct QMixParams {
    int    period = 25;        // K: generaciones por decisión
    double alpha = 0.2, gamma = 0.5, eps = 0.1;
    double delta = 0.405, t_max = 2.0;   // ln 1.5 por acción; e^2 ≈ 7.4 como máximo entre grupos
    bool   use_state = true;   // false = un solo estado
    double p_min = 0.05;
    unsigned long long seed = 1;
};
class QMixSelector : public OperatorSelector {
    int n;
    QMixParams q;
    std::vector<double> base, probs;
    std::vector<int> group;            // 0 parámetros, 1 crecimiento, 2 poda
    double t[3] = {0, 0, 0};
    int    n_states, n_actions = 4;
    std::vector<double> Q;             // n_states × n_actions
    int    prev_s = -1, prev_a = -1, decisions = 0;
    double win_sum = 0, prev_win = 0, scale = 0;  // suma del top_mean en la ventana en curso y media de la anterior
    int    win_n = 0;
    bool   have_prev = false;
    double best_ever_at_win = -1e300, neurons_prev = 0;
    int    stall_wins = 0;
    unsigned long long rs;             // RNG propio (splitmix64), guardado en el punto de control
    double urand();
    int    state(const GenStats& g) const;
    void   recompute();
public:
    QMixSelector(const std::vector<double>& base_probs, const std::vector<int>& groups, QMixParams p);
    std::string name() const override { return std::string("qmix_") + (q.use_state ? "s" : "n") + "_g" + std::to_string(q.gamma).substr(0, 4); }
    int  select(Rng& rng) override;
    void observeGeneration(const GenStats& g) override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// freno / timon (fase 2, segunda vuelta; docs/metodologia-aos.md §19): controlador por REGLAS sobre el estado de la búsqueda.
// La mezcla es p_i ∝ base_i · exp(t) para los operadores de crecimiento (add_*) y base_i para el resto, con piso `floor`.
// Cada ventana de W generaciones (~1000 hijos) se mira el estado: F = media del cuartil superior en la ventana, S = tamaño
// medio de red en la ventana.
//   - récord (F supera al mejor F de las ventanas anteriores): se anota S como tamaño de referencia; la mezcla no cambia.
//   - sin récord y S > referencia · (1 + grow): la red crece sin rendir → freno: t baja en delta (hasta -t_max); referencia = S.
//   - sin récord durante `release` ventanas seguidas y sin crecimiento: se suelta un paso (t sube en delta), hasta 0 en `freno`
//     y hasta +t_up (ln 2: el doble) en `timon` (bidireccional: si la búsqueda está estancada con la red estable, se le da más estructura).
// No usa crédito por hijo ni números aleatorios propios: con la regla sin dispararse es exactamente la mezcla base.
struct BrakeParams {
    int    period = 50;          // W generaciones por ventana
    double delta = 0.693, t_max = 2.773, t_up = 0.693;   // ln 2 por paso; e^-2.77 = 1/16; timon sube a lo más al doble
    double grow = 0.10;          // crecimiento relativo del tamaño medio desde la referencia que dispara el freno
    int    release = 5;          // ventanas sin récord antes de soltar un paso
    bool   two_way = false;      // timon
    double floor = 0.01;
};
class BrakeSelector : public OperatorSelector {
    int n;
    BrakeParams b;
    std::vector<double> base, probs;
    std::vector<int> group;
    double t = 0, f_sum = 0, s_sum = 0, f_best = -1e300, s_ref = 0;
    int    win_n = 0, stall = 0, windows = 0, brakes = 0, releases = 0;
    void recompute();
public:
    BrakeSelector(const std::vector<double>& base_probs, const std::vector<int>& groups, BrakeParams p);
    std::string name() const override { return b.two_way ? "timon" : "freno"; }
    int  select(Rng& rng) override;
    void observeGeneration(const GenStats& g) override;
    std::vector<double> probabilities() const override { return probs; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// mwg (fase 2, segunda vuelta): pesos multiplicativos con COMPUERTA por estado. Igual que `mw`, pero la mezcla es
//   p_i ∝ prior_i · exp(eta · d · z_i),   d ∈ [0, 1] = desconfianza en la mezcla base,
// y d depende del estado de la búsqueda: cada ventana de W generaciones (~1000 hijos) con récord de la media del cuartil superior
// baja d en `step`; cada ventana sin récord la sube en `step`. Mientras la búsqueda progresa con la mezcla del caso no se toca
// (d = 0 es exactamente la mezcla base); el AOS sólo actúa cuando se estanca.
class GatedMWSelector : public WindowedSelector {
    std::vector<double> prior;
    double eta, step, d = 0, f_sum = 0, f_best = -1e300;
    int    period, win_n = 0;
public:
    GatedMWSelector(int n_ops, AosParams p, const std::vector<double>& init, double eta_, int period_, double step_);
    std::string name() const override { return "mwg"; }
    void observeGeneration(const GenStats& g) override;
    void endGeneration() override;
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// sa (fase 2, segunda vuelta): la política de mutación viaja en el genoma y la elige la población (population.cpp); este
// selector sólo guarda la mezcla media aplicada para el registro.
class LoggedSelector : public OperatorSelector {
    std::string nm; std::vector<double> probs;
public:
    LoggedSelector(std::string name_, std::vector<double> p) : nm(std::move(name_)), probs(std::move(p)) {}
    std::string name() const override { return nm; }
    int select(Rng& rng) override { std::discrete_distribution<int> d(probs.begin(), probs.end()); return d(rng); }
    void setLoggedProbs(const std::vector<double>& p) override { probs = p; }
    std::vector<double> probabilities() const override { return probs; }
};

// forma (docs/notes/autoresearch-aos.md, 23 dic 2026): AOS con estado que cuida lo que la selección no puede ver, la forma de la red.
//   Estado: neuronas y conexiones de la red media de la población, en veces la red inicial completa (todas las entradas con todas las salidas).
//   Aprende en la misma corrida y sin evaluaciones extra: apenas nace un hijo se sabe qué le hizo el operador a su tamaño. No usa el fitness; de eso se encarga la selección.
//     modo efectos: una tabla operador → cuántas neuronas y conexiones pone o quita (promedio). La ganancia de un operador es cuánto acercaría a la red media a la zona buena.
//     modo q: Q-learning tabular de un paso (Sutton y Barto, 2.9): 6 estados (neuronas {en su tamaño, de más} × conexiones {pocas, normales, muchas}) × operadores;
//             premio = cuánto acercó el operador al hijo a la zona buena. Q <- Q + paso (premio − Q). 1 de cada 100 hijos prueba un operador al azar.
//   Elección: dentro de la zona buena, la mezcla de partida. Fuera: la mitad de los hijos (1 − eps) recibe el operador que más la acerca (los que faltan por probar van
//             primero) y la otra mitad la mezcla de partida sin los operadores que la alejan.
//     modo mantiene (segunda versión, 23 dic 2026, 05:00): en vez de una zona, un tamaño pedido (n_obj, c_obj). Cada hijo recibe un operador de la mezcla más parecida a la de partida, entre los
//             operadores que ese hijo puede recibir, cuyo cambio medio de neuronas y conexiones lleva a la red media al tamaño pedido. «Más parecida» = mínima divergencia KL, que tiene solución
//             p_i ∝ base_i · exp(x·dn_i + y·dc_i): la fórmula de los pesos multiplicativos (MW), con el efecto sobre la red en el lugar del fitness. A lo más 1 − eps de los hijos cambia de operador.
// Rivales publicados, no son nuestros (docs/metodologia-aos.md, sección 49):
//     modo sharpneat: la regla que trae hoy SharpNEAT (AbsoluteComplexityRegulationStrategy y NeatReproductionAsexualSettings), heredera de la búsqueda por fases de Green (2004), con las piezas de su
//             código. El tamaño son las conexiones. Crece con la mezcla de partida intacta hasta que la red media pasa el techo, c_obj veces las iniciales; entonces 0.4 de los hijos pierde una
//             conexión, 0.6 recibe un operador que no cambia la estructura, y no hay cruce. Vuelve a crecer cuando pasaron más de 10 generaciones, la red media está bajo el techo y el promedio de
//             las últimas 100 generaciones dejó de bajar. No mira el fitness.
//     modo individuo: la regla de Kennedy y Giraud-Carrier (1999, programación genética), red por red y con los operadores puestos a mano: si a este hijo le sobran neuronas o conexiones recibe el
//             operador que las borra, si le faltan conexiones el que las agrega, y si está en la zona buena la mezcla de partida.
// Ablación: tabla a mano (hand). Lo que le hace cada operador al tamaño no se aprende: agregar conexión +1, agregar neurona +1 y +2 conexiones, y borrar, lo contrario.
struct FormaParams {
    double n0 = 1, c0 = 1;                                   // red inicial completa
    double n_hi = 1.1, c_lo = 0.8, c_hi = 1.5;               // zona buena, en veces la inicial
    double n_lo = 0.0;                                       // > 0: además se le pide un mínimo de neuronas (tamaño a pedido); 0 = sin mínimo
    double eps = 0.5, alpha = 0.05, explore = 0.01;          // explore sólo en el modo q
    bool   q_mode = false, hold = false;                     // hold: modo mantiene
    double n_obj = 1.1, c_obj = 1.0, gain = 0.2;             // modo mantiene: tamaño pedido, en veces la inicial, y fracción de lo que falta que se corrige por generación
    bool   per_child = false;                                // elige el que más acerca entre los que ese hijo puede recibir (pide --op-mask)
    bool   sharp = false;                                    // modo sharpneat: el techo es c_obj
    bool   single = false, hand = false;                     // modo individuo; tabla a mano
    std::vector<double> en, ec;                              // la tabla a mano: neuronas y conexiones que pone cada operador (sharpneat e individuo sólo miran el signo)
};
class FormaSelector : public OperatorSelector {
    int n;
    FormaParams f;
    std::vector<double> base, probs;
    std::vector<double> dn, dc;  std::vector<long> times;    // efectos: neuronas y conexiones que pone cada operador, y veces que se vio
    std::vector<double> Q;       std::vector<long> N;        // modo q: 6 × n (12 × n si se pide un mínimo de neuronas)
    double nn = 1, cc = 1; int s = 0;                        // estado: red media, y su casilla
    bool pruning = false; int since = 0; double avg = 0;     // modo sharpneat: ¿poda?, generaciones desde el último cambio y promedio anterior
    std::deque<double> hist;                                 // modo sharpneat: conexiones medias de las últimas 100 generaciones
    double kn = 1, kc = 1;                                   // modo individuo: tamaño de este hijo, en veces la inicial
    double distance(double nr, double cr) const;             // cuánto le sobra o le falta para entrar en la zona buena, en veces la red inicial
    std::vector<double> compose(const std::vector<char>* can) const;
    std::vector<double> keep(const std::vector<char>* can) const;   // modo mantiene
    std::vector<double> pruneMix() const;                    // modo sharpneat, mientras poda
    std::vector<double> single(const std::vector<char>& can) const;   // modo individuo
    void recompute() { probs = compose(nullptr); }
public:
    FormaSelector(const std::vector<double>& base_probs, FormaParams p);
    std::string name() const override { return f.sharp ? "forma_sharpneat" : f.single ? "forma_individuo" : f.hold ? (f.hand ? "forma_mantiene_mano" : "forma_mantiene") : f.q_mode ? "forma_q" : "forma"; }
    bool crossoverAllowed() const override { return !pruning; }
    bool dropsOrphans() const override { return f.sharp; }
    int  select(Rng& rng) override;
    void observeShape(double neurons, double conns) override;
    void observeChild(double neurons, double conns) override { kn = neurons / f.n0; kc = conns / f.c0; }
    void applied(int op, double nb, double cb, double na, double ca) override;
    std::vector<double> probabilities() const override { return probs; }
    std::vector<double> probabilitiesFor(const std::vector<char>& can) const override { return f.single ? single(can) : f.per_child || f.hold ? compose(&can) : std::vector<double>{}; }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

// Q-learning y SARSA de libro, aprendiendo dentro de la corrida (metodología, sección 56, contraste). Cada hijo es un paso: el estado es el
// tamaño de su red antes del operador (neuronas hasta 1.25 y 3 veces las iniciales, conexiones hasta 0.4 y 1.5; 9 casillas), la acción es el
// operador, el premio es el crédito de siempre y el estado siguiente es el tamaño con que nació. Elección epsilon-codiciosa.
// Versiones de la sección 62: estado = sana (4 casillas, casillaSana) o nada (una sola); con temp > 0, reparto por softmax en vez de epsilon-codicioso.
struct QParams { double n0 = 1, c0 = 1, alpha = 0.1, gamma = 0.9, eps = 0.1; bool sarsa = false; std::string estado = "tamano"; double temp = 0.0; };
class QSelector : public OperatorSelector {
    int n; QParams p; int cas; std::vector<double> Q; int here = 0;      // cas casillas x n operadores
    int cell(double neurons, double conns) const;
    std::vector<double> policy(int s, const std::vector<char>* can) const;
public:
    QSelector(int n_ops, QParams prm) : n(n_ops), p(prm), cas(p.estado == "tamano" ? 9 : p.estado == "sana" ? 4 : 1), Q(cas * n_ops, 0.0) {}
    std::string name() const override { return p.sarsa ? "sarsa" : "q"; }
    int  select(Rng& rng) override;
    void observeChild(double neurons, double conns) override { here = p.estado == "tamano" ? cell(neurons, conns) : 0; }
    void observeHealth(int sueltos, int sobran) override { if (p.estado == "sana") here = casillaSana(sueltos, sobran); }
    int  stateOfChild() const override { return here; }
    void transition(int s, int op, double r, double neurons, double conns, int sana) override;
    std::vector<std::vector<double>> policyTable() const override { std::vector<std::vector<double>> t; for (int s = 0; s < cas; s++) t.push_back(policy(s, nullptr)); return t; }
    std::vector<double> probabilities() const override { return policy(here, nullptr); }
    std::vector<double> probabilitiesFor(const std::vector<char>& can) const override { return policy(here, &can); }
    void save(std::ostream& os) const override;
    void load(std::istream& is) override;
};

std::unique_ptr<OperatorSelector> makeSelector(const std::string& kind,
                                               const std::vector<double>& static_probs,
                                               const AosParams& prm, double eta = 1.0, int n_ctx = 1, double gamma = 0.46);

} // namespace neat
