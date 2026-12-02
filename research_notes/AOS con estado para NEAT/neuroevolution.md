# Stateful mutation / operator control in NEAT, topology-evolving neuroevolution and spiking neuroevolution

Scope note: primary sources were read in full text where marked "(read)". Items marked "(UNVERIFIED)" come from search snippets or prior knowledge and were not checked against the original in this session. Search date: 2026-11-27.

## Q1. What adaptive / stateful mutation-control methods exist in NEAT-family and topology-evolving neuroevolution?

### Takeaway
There is very little true *stateful* (state-conditioned policy) operator control in NEAT. What exists: (a) SNAP-NEAT, an Adaptive Pursuit bandit over structural operators that explicitly replaces immediate credit with a delayed "continuous update" credit, which is the closest precedent for this thesis; (b) AGENT, a feedback controller (population-level state: diversity and average-vs-best improvement rate) that scales all mutation rates; (c) phase switching between complexify and simplify driven by population complexity and stagnation (Green's phased search). Original NEAT uses fixed rates.

### Cited Findings

**Original NEAT (fixed rates, baseline reference)** (read)
- Stanley & Miikkulainen, "Evolving Neural Networks through Augmenting Topologies", Evolutionary Computation 10(2), 2002. Settings: population 150 (1000 for double pole without velocities, DPNV); 80% chance a genome's weights are mutated, and then each weight has a 90% chance of a uniform perturbation and a 10% chance of a new random value; add-node 0.03 and add-link 0.05 in small populations; add-link 0.3 in the large population "because a larger population can tolerate a larger number of prospective species and greater topological diversity"; the champion of each species with more than five networks is copied unchanged; interspecies mating 0.001. Rates are fixed and never adapted. There are no deletion operators. — [Stanley & Miikkulainen 2002 PDF](https://nn.cs.utexas.edu/downloads/papers/stanley.ec02.pdf)
- Relevance: NEAT itself scales the structural rate with population size (0.05 vs 0.3 add-link). That is a precedent for "the right mix depends on the resource regime" (pop 20 vs 150). Note the direction: NEAT *raises* structural rates for *large* populations.

**SNAP-NEAT (Kohl & Miikkulainen): bandit over structural operators with delayed credit** (read, dissertation chapter 7)
- Source: Nate Kohl, "Learning in Fractured Problems with Constructive Neural Network Algorithms", PhD dissertation, UT Austin, 2009. A journal version is cited by search results as IEEE Trans. Computational Intelligence and AI in Games 4(4), 2012 (UNVERIFIED title/venue). The related paper "Evolving neural networks for strategic decision-making problems" is in Neural Networks 22 (2009) 326–337. — [Kohl dissertation](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf); [Kohl & Miikkulainen 2009 entry](https://www.cs.utexas.edu/~shivaram/readings/b2hd-KohlMiikkulainen2009.html)
- What is adapted: the probability of choosing among 3 *topological* operators: NEAT (add-node and add-link grouped as one arm, then a coin flip between them), RBF-node, and cascade-node. It uses Adaptive Pursuit (Thierens 2005), with P_max = 1 − (K−1)·P_min. — [Kohl 2009](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)
- **Key argument on delayed payoff (direct quote of the idea):** "Previous approaches to adaptive operator selection, including Adaptive Pursuit, estimate operator value immediately after application… not necessarily appropriate for algorithms based on NEAT. One of the tenets of NEAT is that new structural mutations may require some time to be optimized before they become competitive." — [Kohl 2009, sec. 7.1.2](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)
- **"Continuous updates" credit:** the method tracks "which operator most recently affected each member of the population. As a given member of the population improves, the estimate of the value of the operator that most recently contributed to it will also be updated… every time an individual is updated (regardless of whether or not it was just modified by a structural mutation operator) an updated reward signal will be generated for the operator that most recently contributed to that individual." This is lineage-tagged, delayed credit: later weight tuning on descendants pays back to the structural operator. — [Kohl 2009](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)
- **Initial estimation:** the first N = 10,000 evaluations (about one fifth of the run) cycle uniformly through the operators. After that, Q is initialized to the mean plus one standard deviation of the values collected per operator ("similar to interval estimation", Kaelbling 1993). — [Kohl 2009](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)
- Evidence vs stateless or immediate-credit AP (ablation AP, AP+Init, AP+Cont, SNAP-NEAT):
  - Double pole balancing: plain AP fell well below NEAT. SNAP-NEAT de-emphasizes add-cascade-node, "allows it to almost double the performance of Adaptive Pursuit", and reaches "a level of performance near that of NEAT" (not above it).
  - Most fractured multiplexer: AP already beats NEAT; each modification alone gives "a small increase"; both together give "a significantly larger increase". With continuous updates, AP "makes much better use of the cascade mutation".
  - Exact numbers are only in the figures (not extracted). — [Kohl 2009, figs 7.19–7.22](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)
- Background cited there: early AOS (Davis 1989; Julstrom 1995) gave credit for improvement over the parents or a new population best, and "the estimated value of operators was propagated backwards from an individual to its parents". Tuson & Ross 1998 recomputed operator value from the current population only. — [Kohl 2009, sec. 7.1](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf)

**AGENT (Behjat, Maurer, Chidambaran, Chowdhury): population-state feedback control of mutation and selection, with growth and pruning** (read, author version)
- "Adaptive Neuroevolution With Genetic Operator Control and Two-Way Complexity Variation", IEEE Transactions on Artificial Intelligence, DOI 10.1109/TAI.2022.3214181 (accepted 2022; sources disagree on 2022 vs 2023 as the issue year). Earlier arXiv version: 1903.07107. — [NSF PAR full text](https://par.nsf.gov/servlets/purl/10427422); [SUNY record](https://researchconnect.suny.edu/en/publications/adaptive-neuroevolution-with-genetic-operator-control-and-two-way/); [arXiv 1903.07107](https://arxiv.org/pdf/1903.07107)
- State used (population level):
  - (1) Diversity D_t = total length of the minimum spanning tree over genome distances. Distances count node types and type-to-type edges only, not weights.
  - (2) An improvement metric I_t = Σ_i α_I (f_t − f_i)·(i/t), computed separately for the population average and for the best. More recent improvements weigh more. — [AGENT](https://par.nsf.gov/servlets/purl/10427422)
- Controllers:
  - Selection pressure (tournament ratio) is scaled by exp(−K_D (D_t − D_desired)), K_D = 0.1.
  - Mutation rates are scaled by a controller with gain K_I = 0.1 that "decreases the mutation rates when the average fitness improvement lags behind the best fitness improvement, and vice versa".
  - The controller is applied to all mutation types. — [AGENT](https://par.nsf.gov/servlets/purl/10427422)
- Two-way complexity: add and remove edges and nodes. "The mutation rate for removing an edge is kept at 80% of the mutation rate for adding an edge", giving a slight bias toward complexification. Removing a node reconnects all its upstream nodes to all its downstream nodes. — [AGENT](https://par.nsf.gov/servlets/purl/10427422)
- Ablation (Acrobot, 5 runs, 30 generations, best-genome reward):
  - (K_D, K_I) = (0, 0): mean −127.0, median −124.5, sd 49.5
  - (0.1, 0): mean −105.8, median −92.2, sd 44.3
  - (0, 0.1): mean −97.2, median −75.0, sd 47.6
  - (0.1, 0.1): mean −83.7, median −67.5, sd 24.4
  - Benchmarks: MountainCar, Acrobot, LunarLander, BipedalWalker. Reported as better than NEAT, and competitive with RL and adaptive HyperNEAT. — [AGENT Table II](https://par.nsf.gov/servlets/purl/10427422)
- Caveat: n = 5 runs and 30 generations; the evidence is weak by this thesis's standard (at least 40 seeds).

**Self-adaptive step size in mutation-based TWEANN on MuJoCo (SA-MBEANN)** (read)
- Hiraga, Komura, Miyamoto, Morimoto, Ohkura, "Improving the performance of mutation-based evolving artificial neural networks with self-adaptive mutations", PLoS ONE 19(7): e0307084, 2024, doi 10.1371/journal.pone.0307084. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11249216/)
- What is adapted: only the weight-perturbation step size, per individual (ES-style log-normal, τ = 1/n, clamped to [0.001, 0.1]). Structural rates are not adapted. Instead "SANP" normalizes them by operon count M: p̂ = 1 − (1 − p̄)^(1/M), with p̄ = 0.03 for add-node and 0.3 for add-connection. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11249216/)
- Tasks: HalfCheetah-v4 and Ant-v4; populations 200 and 500; 100 and 200 generations; 15 trials. In Ant the SA variants significantly beat MBEANN and NEAT (p < 0.05). In HalfCheetah there was no difference in final fitness, but there were differences on re-evaluation. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11249216/)
- **Bloat finding:** standard MBEANN and SA-MBEANN "grow exponentially" in Ant; NEAT grows slowly; normalizing structural rates by network size (SANP) gives closer to linear growth and significantly smaller networks in Ant (p < 0.05). The authors note the limitation that structure keeps growing. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11249216/)

**Tensor-based mutation operator for NEAT (TMO-NEAT)** (UNVERIFIED beyond the search snippet)
- Marzullo et al. 2017 (IEEE CEC, per Xplore listing) adapt per-locus mutation from a tensor factorization of good candidates; tested on single pole balancing against NEAT. — [IEEE Xplore 7969376](https://ieeexplore.ieee.org/document/7969376/)

**Other NEAT-family and neuroevolution methods checked: no operator adaptation found**
- NEAT+Q (Whiteson & Stone, JMLR 2006) combines NEAT with Q-learning for value estimation. RL does *not* select mutations. — [Whiteson & Stone 2006](https://www.jmlr.org/papers/volume7/whiteson06a/whiteson06a.pdf)
- A targeted search for "RL / Q-learning selecting NEAT mutation operators" found no primary paper. Q-learning operator selection exists in plain GAs (for example RL-GA for satellite scheduling, arXiv 2206.05694). — [RL-GA](https://arxiv.org/pdf/2206.05694)
- From prior knowledge, not checked in this session:
  - SANE, ESP and CoSyNE (Moriarty & Miikkulainen 1996; Gomez & Miikkulainen 1997/1999; Gomez, Schmidhuber & Miikkulainen JMLR 2008) are fixed-topology cooperative coevolution with fixed mutation schemes. (UNVERIFIED)
  - ES-HyperNEAT (Risi & Stanley, Artificial Life 2012) and rtNEAT (Stanley, Bryant & Miikkulainen, IEEE TEC 2005) do not adapt operator rates. (UNVERIFIED)
  - Deep Neuroevolution (Such et al. 2017, arXiv 1712.06567) uses a simple GA with a fixed Gaussian σ and only a weight-perturbation operator. (UNVERIFIED)
  - TensorNEAT (Wang et al., GECCO 2024) is a speed-only reimplementation; the project already reviewed it as having no AOS.

**Safe mutations (Lehman et al. 2018): a state-dependent mutation *magnitude*, not operator selection** (abstract-level)
- Lehman, Chen, Clune & Stanley, "Safe Mutations for Deep and Recurrent Neural Networks through Output Gradients", GECCO 2018, DOI 10.1145/3205455.3205473, arXiv 1712.06563.
- SM-G scales each weight's perturbation by the sensitivity of the network outputs to that weight, measured with output gradients on a batch of past experiences.
- SM-R does the same with a line search over forward passes and needs no gradients.
- SM-G "dramatically increases" the ability of a simple GA to evolve deep and recurrent nets, and beats SM-R when gradients are available. — [arXiv 1712.06563](https://arxiv.org/abs/1712.06563v3); [Uber blog](https://www.uber.com/blog/research/safe-mutations-for-deep-and-recurrent-neural-networks-through-output-gradients)
- The state here is per individual: the network itself plus a stored set of inputs. It controls *how big* a weight mutation is, not *which* operator.

### Inferences
- SNAP-NEAT's "continuous updates" credit is an almost exact answer to the thesis's observed problem. Immediate child-beats-parent credit rewards safe operators (deletions) and is blind to delayed payoff of add_node and add_conn. Kohl's fix is to keep, per individual, the tag of the last structural operator and keep crediting it as the individual or its descendants improve. In the thesis code this would be a lineage-tag variant, and `--lineage 3` already exists. One difference is that Kohl credits only the *most recent structural* operator, not the most recent operator of any kind.
- Kohl's design choices map to the thesis: group operators into arms (he grouped add-node and add-link, which resembles the qmix groups parameters / add_* / del_*); add a uniform warm-up period; and use optimistic initialization (mean + 1 sd).
- AGENT is the clearest precedent for "population-state controller" (diversity plus average-vs-best improvement). Its evidence is weak (5 runs). Its rule (lower mutation when the average lags the best) is a hand-designed policy that could be a baseline against tabular Q-learning.
- The SA-MBEANN result gives independent evidence (MuJoCo Ant) that structural rates *per child* that are not normalized by network size produce exponential growth, and that size normalization tames it. This is relevant to the pop 20 × 7500 inflation.

### Gaps
- SNAP-NEAT numeric results (figures only) and the exact IEEE TCIAIG 2012 citation were not verified.
- The full AGENT mutation-controller equation (Eq. 11) was not captured; only its described behavior was.
- No NEAT paper was found that uses RL (Q-learning, PPO) to choose among NEAT mutation operators per child or per generation.

## Q2. Delayed / lineage / descendant-based credit for operators

### Takeaway
Credit through ancestry is old (Davis 1989; Julstrom 1995) and was formalized by Whitacre et al. (GECCO 2006), who found historical-linkage credit was the most important design factor. In NEAT, Kohl's continuous updates are the only known application.

### Cited Findings
- Whitacre, Pham & Sarker, "Credit Assignment in Adaptive Evolutionary Algorithms", GECCO 2006, pp. 1353–1360, DOI 10.1145/1143997.1144206; arXiv 0907.0592 (read). — [arXiv 0907.0592](https://arxiv.org/abs/0907.0592); [DOI](https://doi.org/10.1145/1143997.1144206)
  - Idea: operators are selected "based on an ability to create solutions that are historically linked to future generations". Credit for a current solution goes to the operators (called "Events") that created its ancestors.
  - Decay: the proportion of credit is β^x, where x is the number of search steps separating the solution from the event, with β = 0.5. Only the last six historical events are kept.
  - If all credit to an event came through a single offspring, that event's credit is set to 0.
  - They also argue for *outlier-based* interpretation: "we should promote those search operators that are capable of occasionally making greater leaps forward" rather than those with the best mean.
  - Results: on 10 test functions, with stopping points every 100 generations up to 2000, "the most important effect on performance was the use of credit assignment by Historical Linkage".
  - Limit noted by the authors: "very little credit is assigned from solutions to Events separated by more than a few search steps", because of the decay. — [arXiv 0907.0592](https://arxiv.org/pdf/0907.0592)
- Davis (1989/1991) introduced back-propagating credit to ancestors' operators; Julstrom (1995) used credit relative to the median fitness. These details come from secondary descriptions; the originals were not read. — [Kohl 2009](https://nn.cs.utexas.edu/downloads/papers/kohl.dissertation09.pdf); [Whitacre refs](https://arxiv.org/pdf/0907.0592)

### Inferences
- With β = 0.5 and 6 steps, Whitacre's credit is short-horizon. For NEAT structural additions, which in this thesis may need many generations of weight tuning, β should be closer to 1, or credit should be tied to the descendant's survival among the elite, as in Kohl.
- The outlier-credit argument matches the earlier finding in this project that perturb_w gives the biggest jumps despite a low mean, and it supports the `--extreme` credit already implemented.

### Gaps
- No study was found comparing lineage credit with immediate credit specifically for *structural* operators on control tasks with statistical power.

## Q3. RL-controlled / learned parameter control (state-conditioned policies) outside NEAT

### Takeaway
Learned, state-conditioned control works on cheap benchmarks when trained over *many* runs (PPO across instances). Results have high variance across trained agents. That cost model does not fit 3–25 h runs with about 10 seeds.

### Cited Findings
- Schuchardt, Golkov & Cremers, "Learning to Evolve", arXiv 1905.03389, 2019 (read). — [arXiv 1905.03389](https://arxiv.org/pdf/1905.03389)
  - Controls mutation rate and ES strategy parameters at population, individual and component level; crossover operator choice (TSP); and parent and survivor selection.
  - PPO; the state is the population.
  - Reward = α_r·log10(f_max(s_{t+1}) / f_max(s_t)), so the sum over a run equals the log ratio of final to initial best fitness. This is a delayed, run-level objective, not per-child credit.
  - Problems: 0-1 knapsack, TSP, and 2-D continuous functions.
  - Operator selection on TSP: "All trained agents performed better than baseline from generation 55 onward" (21 agents).
  - Population-level strategy-parameter control: "Most trained agents performed worse than the baseline algorithm", although one agent was about 10^5 times better on Ackley.
  - Component-level step size: about one third of agents beat the baseline. — [arXiv 1905.03389](https://arxiv.org/pdf/1905.03389)
- Sharma, Komninos, López-Ibáñez & Kazakov, "Deep Reinforcement Learning Based Parameter Control in Differential Evolution", GECCO 2019, arXiv 1905.08006: DDQN-based operator selection with a 99-feature state. Features include landscape and fitness-spread features, parent-to-solution distances, and run-history features (per-operator success rates and improvement sums, added "because RL requires the state to be Markov"). Three reward definitions were compared. — [arXiv 1905.08006](https://arxiv.org/pdf/1905.08006); [GECCO version](https://eprints.whiterose.ac.uk/147745/1/Gecco19.pdf)
- Shala, Biedenkapp, Awad, Adriaensen, Lindauer & Hutter, "Learning Step-Size Adaptation in CMA-ES", PPSN 2020, DOI 10.1007/978-3-030-58112-1_48. Guided policy search imitates CSA as a teacher (sampling rate 0.3). The learned policies beat CSA and transfer to other functions and dimensions. — [PDF](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf); [automl.org](https://www.automl.org/learning-step-size-adaptation-in-cma-es/)
- CMA-ES CSA itself is a stateful, hand-designed controller: it uses the evolution path as state. Not re-read here.

### Inferences
- The successful learned controllers either (a) are trained offline across many instances (Schuchardt, Sharma), or (b) imitate a strong hand-made controller (Shala). The thesis's planned "step 3" (DDQN or PPO across runs) would need many runs of training. Shala's approach suggests a cheaper alternative: warm-start from or regularize toward the stateless MW policy.
- Schuchardt's reward (log ratio of best fitness between consecutive steps) is close to the qmix reward (top-quartile improvement between windows).

### Gaps
- None of these was tested on neuroevolution with variable topology.

## Q4. Quality-diversity with operator / emitter selection

### Takeaway
Multi-emitter MAP-Elites uses a non-stationary UCB1 bandit over emitters, with credit = archive additions in a 50-generation window. It is stateless apart from the window. It is good evidence that a sliding-window bandit with a population-level success signal is competitive.

### Cited Findings
- Cully, "Multi-Emitter MAP-Elites: Improving quality, diversity and data efficiency with heterogeneous sets of emitters", GECCO 2021 (arXiv 2007.05352; the arXiv title says "convergence speed").
  - UCB1 restricted to the last 50 generations, selecting the top several emitters per generation.
  - Reward = proportion of successful additions to the archive.
  - Non-stationary Exp3 variants were also reported to work.
  - Beat CMA-ME and MAP-Elites on six tasks, including robotic locomotion. In the hardest cases it matched the best competitor. — [arXiv 2007.05352](https://arxiv.org/pdf/2007.05352); [ar5iv](https://ar5iv.labs.arxiv.org/html/2007.05352)
- Sfikas, Liapis & Yannakakis, "Monte Carlo Elites", GECCO 2021: UCB applied to *parent* selection (search snippet only). — [arXiv 2104.08781](https://arxiv.org/pdf/2104.08781v1.pdf)
- Multiple parallel ES emitters in MAP-Elites: arXiv 2303.06137 (not read). — [arXiv 2303.06137](https://arxiv.org/html/2303.06137v2)

### Inferences
- Credit in QD is "contributes to the archive", not "beats the parent". This is a population-level, novelty-aware signal that does not systematically favor safe deletions. An analogue for NEAT would be "child enters the top quartile" or "child founds a surviving species".

### Gaps
- No QD work found that selects topology-changing operators for NEAT-like genomes.

## Q5. Anti-bloat and phase-dependent structural mutation (complexify then simplify)

### Takeaway
The phase-dependent idea exists and has positive but weak evidence. Green's phased search (2004) switches between pure additive and pure subtractive phases, using a complexity ceiling plus a fitness-stagnation trigger. James & Tucker (GECCO 2004 LBP) report that mixing both dynamics gives more efficient search and more compact nets. Neither has statistically powered evidence; Green reports 3 runs. Nothing was found showing phased schedules beating *adaptive* (bandit) rates.

### Cited Findings
- Colin D. Green, "Phased Searching with NEAT" (SharpNEAT), August 2004 (read). — [SharpNEAT phased search](https://sharpneat.sourceforge.io/phasedsearch.html)
  - Starts in the complexify phase (standard NEAT).
  - A prune phase starts when the mean population complexity (MPC) exceeds a threshold, defined as the previous MPC floor plus an offset of 30–100, *and* population fitness has not risen for a set number of generations. If fitness is still rising, pruning waits.
  - Pruning continues while MPC keeps falling. When MPC has not fallen for 10–50 generations, the floor becomes the new baseline and the search switches back.
  - In the prune phase, additive mutations are off and there is no crossover (asexual only), "since crossover could spread genes and raise complexity".
  - Complexify-phase rates: weight 0.0979, add neuron 0.001, add connection 0.02, delete 0.
  - Result (Simple-OCR, max fitness 260, 3 runs of 1.5 h each): phased reached about 220; complexify-only about 120; blended about 140. Phased also ran about 112k generations vs 18k and 22k, because its networks were smaller and therefore faster. MPC oscillated around 30–50. — [SharpNEAT](https://sharpneat.sourceforge.io/phasedsearch.html)
- James & Tucker, "A Comparative Analysis of Simplification and Complexification in the Evolution of Neural Network Topologies", GECCO 2004 Late Breaking Papers (abstract only). On XOR and Tic-Tac-Toe, methods using both dynamics "search more efficiently and produce more compact networks". — [GECCO 2004 listing](https://gpbib.cs.ucl.ac.uk/gecco2004/prof171.html)
- A Swarthmore student paper (Dolson & Park 2012) tested pruning in NEAT on tic-tac-toe with "encouraging" results; this is not peer reviewed. — [Swarthmore PDF](https://www.cs.swarthmore.edu/~meeden/cs81/s12/papers/DasolEmilyPaper.pdf)
- AGENT keeps deletion at 80% of the addition rate *and* scales both with the improvement controller. — [AGENT](https://par.nsf.gov/servlets/purl/10427422)
- SA-MBEANN: normalizing per-child structural rates by network size gives roughly linear instead of exponential growth in MuJoCo Ant. — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC11249216/)

### Inferences
- Green's trigger uses exactly the state dimensions of the thesis's qmix (complexity trend × stagnation). A hand-coded phased schedule is therefore a natural, cheap *baseline* for any stateful AOS: if tabular Q-learning cannot beat "prune when MPC > floor + Δ and stagnating", the learned state adds little.
- Green's no-crossover-during-prune rule matters for the thesis: with crossover at 0.75, deletion operators applied to one child can be undone by crossover with larger parents. The thesis already found that crossover is what "equalizes" operator mixes.
- The speedup in Green's result partly comes from smaller nets being cheaper to evaluate. In SNN simulation the cost likewise scales with network size, so an equal-*time* comparison would favor pruning even more than an equal-*generation* comparison.

### Gaps
- No controlled comparison (many seeds) of phased vs fixed vs bandit-adaptive structural rates was found.
- The full text of James & Tucker was not obtained.

## Q6. Spiking-network neuroevolution with operator adaptation

### Takeaway
No spiking neuroevolution work with adaptive operator selection was found. EONS (ORNL/UTK) uses fixed, user-set mutation rates (tuned as hyperparameters).

### Cited Findings
- EONS (Schuman et al., ORNL/UTK). First introduced in 2016 and extended in "Evolutionary Optimization for Neuromorphic Systems", NICE 2020. Offspring are produced by duplication, crossover and mutation of a parent network. Case studies cover classification and control, hardware constraints, reservoir evolution, and multi-objective search for smaller networks. — [OSTI 1649325](https://www.osti.gov/servlets/purl/1649325); [UTK page](https://neuromorphic.eecs.utk.edu/publications/2020-03-17-evolutionary-optimization-for-neuromorphic-systems)
- Mutation and crossover rates in EONS-style training are treated as tunable hyperparameters, not adapted online (search snippet). — [OSTI 1606790](https://www.osti.gov/servlets/purl/1606790)
- Recent use: EONS evolving sparse, stateful SNNs for EEG seizure detection (arXiv 2510.20997) evolves architecture and parameters together (not read). — [arXiv 2510.20997](https://arxiv.org/pdf/2510.20997v1)
- Note: EONS's multi-objective "smaller networks" case is its anti-bloat mechanism, size as an objective rather than operator control. Details were not verified.

### Inferences
- A stateful or delayed-credit AOS for NEAT on Izhikevich SNNs appears to be novel. The closest precedents are SNAP-NEAT (non-spiking, three structural arms) and AGENT (non-spiking, controller).

### Gaps
- EONS default mutation rates and its multi-objective size results were not verified.
- No literature combining SNN + NEAT + AOS was found.
