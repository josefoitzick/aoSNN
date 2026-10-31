#include <catch2/catch_test_macros.hpp>
#include <iostream>
#include <vector>
#include "../../include/core/network.hpp"

TEST_CASE("Neural network creation") {
    double dt = 1.0;
    Network net(dt);

    int in1 = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
    int in2 = net.addInputNeuron(NeuronType::REGULAR_SPIKING);

    int h1 = net.addHiddenNeuron(NeuronType::REGULAR_SPIKING);
    int h2 = net.addHiddenNeuron(NeuronType::REGULAR_SPIKING);

    int out = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);

    net.addSynapse(in1, h1, /*excitatory=*/true);
    net.addSynapse(in1, h2, /*excitatory=*/true);
    net.addSynapse(in2, h1, /*excitatory=*/true);
    net.addSynapse(in2, h2, /*excitatory=*/true);
    net.addSynapse(h1, out, /*excitatory=*/true);
    net.addSynapse(h2, out, /*excitatory=*/true);

    REQUIRE(net.getNeuronCount() == 5);
    REQUIRE(net.getSynapseCount() == 6);
    REQUIRE(net.getInputCount() == 2);
    REQUIRE(net.getOutputCount() == 1);
}

TEST_CASE("Synapse g_type is stored correctly") {
    Network net(1.0);
    int a = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
    int b = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);

    int exc_id = net.addSynapse(a, b, /*excitatory=*/true);
    int inh_id = net.addSynapse(b, a, /*excitatory=*/false);

    REQUIRE(net.getSynapse(exc_id).isExcitatory() == true);
    REQUIRE(net.getSynapse(inh_id).isExcitatory() == false);
}

TEST_CASE("Excitatory synapse propagates spikes to output") {
    double dt = 1.0;
    double I = 10.0;
    double w = 20.0;
    double simulationTime = 100.0;
    int spikeCount = 0;

    Network net(dt);
    int input = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
    int output = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);
    net.addSynapse(input, output, /*excitatory=*/true);

    for (double t = 0; t < simulationTime; t += dt) {
        net.setInputCurrent(input, I);
        net.step(w);
        if (net.getOutputSpikes()[0]) spikeCount++;
    }

    std::cout << "Exc synapse spikes: " << spikeCount << std::endl;
    REQUIRE(spikeCount > 0);
}

TEST_CASE("Inhibitory synapse reduces output spiking") {
    double dt = 1.0;
    double w = 20.0;
    double simulationTime = 100.0;

    // Red con sinapsis excitatoria
    int excSpikes = 0;
    {
        Network net(dt);
        int input = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
        int output = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);
        net.addSynapse(input, output, /*excitatory=*/true);

        for (double t = 0; t < simulationTime; t += dt) {
            net.setInputCurrent(input, 10.0);
            net.step(w);
            if (net.getOutputSpikes()[0]) excSpikes++;
        }
    }

    // Red con sinapsis excitatoria + inhibitoria fuerte
    int inhSpikes = 0;
    {
        Network net(dt);
        int input = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
        int inh   = net.addHiddenNeuron(NeuronType::REGULAR_SPIKING);
        int output = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);
        net.addSynapse(input, output, /*excitatory=*/true);
        net.addSynapse(inh, output,   /*excitatory=*/false);

        for (double t = 0; t < simulationTime; t += dt) {
            net.setInputCurrent(input, 10.0);
            net.setInputCurrent(inh, 10.0);
            net.step(w);
            if (net.getOutputSpikes()[0]) inhSpikes++;
        }
    }

    std::cout << "Exc-only spikes: " << excSpikes
              << "  With inh spikes: " << inhSpikes << std::endl;
    REQUIRE(inhSpikes < excSpikes);
}
// Regresión: el peso per-sinapsis debe sobrevivir a mutaciones de topología
// (removeSynapse hace swap-and-pop; antes el peso vivía en un vector paralelo
// que no se re-sincronizaba).
TEST_CASE("Per-synapse weight survives removeSynapse and insertNeuron") {
    Network net(1.0);
    int in  = net.addInputNeuron(NeuronType::REGULAR_SPIKING);
    int h   = net.addHiddenNeuron(NeuronType::REGULAR_SPIKING);
    int out = net.addOutputNeuron(NeuronType::REGULAR_SPIKING);

    int s0 = net.addSynapse(in, h);    // id 0
    int s1 = net.addSynapse(in, out);  // id 1
    int s2 = net.addSynapse(h, out);   // id 2
    net.setSynapseWeight(s0, 1.0);
    net.setSynapseWeight(s1, 2.0);
    net.setSynapseWeight(s2, 3.0);

    // Borrar la sinapsis 0: la última (id 2, peso 3.0) se mueve al slot 0
    net.removeSynapse(s0);
    REQUIRE(net.getSynapseCount() == 2);
    const Synapse& moved = net.getSynapse(0);
    REQUIRE(moved.getPreNeuronId() == h);
    REQUIRE(moved.getPostNeuronId() == out);
    REQUIRE(net.getSynapseWeight(0) == 3.0);
    REQUIRE(net.getSynapseWeight(1) == 2.0);

    // insertNeuron agrega sinapsis nuevas con peso 0 y no toca las existentes
    auto r = net.insertNeuron(1, NeuronType::FAST_SPIKING);
    REQUIRE(r.neuron_id >= 0);
    REQUIRE(net.getSynapseWeight(1) == 2.0);
    REQUIRE(net.getSynapseWeight(r.syn_in) == 0.0);
    REQUIRE(net.getSynapseWeight(r.syn_out) == 0.0);
}
