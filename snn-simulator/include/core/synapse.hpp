#ifndef SYNAPSE_HPP
#define SYNAPSE_HPP

class Synapse {
private:
    int pre_neuron_id;
    int post_neuron_id;
    bool g_type;   // true = excitatoria, false = inhibitoria
    bool enabled;  // false = deshabilitada (WANN: no participa en simulación)
    double weight; // Magnitud propia (modo "per-sinapsis", NEAT). El signo lo
                   // decide g_type. Vive dentro de la sinapsis para que
                   // sobreviva a removeSynapse/insertNeuron (swap-and-pop).

public:
    Synapse(int pre_id, int post_id, bool excitatory, double weight = 0.0)
        : pre_neuron_id(pre_id),
          post_neuron_id(post_id),
          g_type(excitatory),
          enabled(true),
          weight(weight) {}

    // El peso se pasa como parámetro en tiempo de evaluación (modo compartido)
    double getCurrent(double weight) const {
        return weight;
    }

    // Peso propio (modo per-sinapsis)
    double getWeight() const { return weight; }
    void setWeight(double w) { weight = w; }

    // Getters
    int getPreNeuronId() const { return pre_neuron_id; }
    int getPostNeuronId() const { return post_neuron_id; }
    bool isExcitatory() const { return g_type; }

    void setPreNeuronId(int id) { pre_neuron_id = id; }
    void setPostNeuronId(int id) { post_neuron_id = id; }
    void setExcitatory(bool excitatory) { g_type = excitatory; }

    bool isEnabled() const { return enabled; }
    void enable()          { enabled = true; }
    void disable()         { enabled = false; }
};

#endif