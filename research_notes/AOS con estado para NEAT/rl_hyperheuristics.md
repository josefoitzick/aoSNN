# RL-based (stateful) adaptive operator selection and hyper-heuristics with a search state

Scope note: about 20 tool calls. Several publisher pages (ResearchGate, PeerJ, Bielefeld) blocked automated fetches, so for some papers only abstract-level facts are verified. Anything not checked against a primary page in this session is marked **[UNVERIFIED]**. The full text was read (via arXiv HTML) only for Pei, Liu & Mei 2024 (hybrid AOS), and that paper gives the only head-to-head numbers of stateful vs stateless AOS found here.

## Q1. Core references: taxonomy, unified framework, and the main stateful AOS methods

### Takeaway
The standard taxonomy (Pei et al., IEEE TAI 2025) splits AOS into stateless methods (credit assignment + selection rule over the run's history) and state-based methods (the current search state enters the decision, usually as an MDP solved by RL). Most state-based methods with deep RL (DE-DDQN, DQN-AOS for MOEAs, RL-DAS, RLDE-AFL) are **trained offline on many benchmark functions** and then applied. Purely online, within-run stateful methods are mostly tabular Q-learning (QHH, qlDE).

### Cited Findings
**Taxonomy and frameworks**
- Pei, Mei, Liu, Zhang, Yao, "Adaptive Operator Selection for Meta-Heuristics: A Survey", *IEEE Transactions on Artificial Intelligence* 6(8):1991–2012, 2025. It groups AOS into (1) stateless and (2) state-based methods by the information the selection needs. — [Lingnan scholars record](https://scholars.ln.edu.hk/en/publications/adaptive-operator-selection-for-meta-heuristics-a-survey/); [catalog record](https://ersearch2.cvtisr.sk/vufind/SummonRecord/FETCH-LOGICAL-c2212-3349c5603d08b31d4f486ee30b776f139235e1a1e8a704595d64fb95882c15583)
- Definitions used by the same group: stateless AOS decides from operators' historical performance in the current run. State-based AOS adds the current search state and is usually trained with RL, with operator selection framed as an MDP. — [Pei, Liu, Mei 2024, arXiv 2404.10252](https://arxiv.org/pdf/2404.10252)
- Sharma, López-Ibáñez, Kazakov, "Unified Framework for the Adaptive Operator Selection of Discrete Parameters", arXiv 2005.05613 (2020). It decomposes AOS into credit assignment and operator selection, adds components that generalise existing methods, and tests literature methods on BBOB with DE, first with default hyperparameters and then tuned with irace. — [arXiv 2005.05613](https://arxiv.org/pdf/2005.05613). Journal version not verified **[UNVERIFIED]**. Companion: Sharma's York PhD thesis — [White Rose](https://etheses.whiterose.ac.uk/id/eprint/26582/1/Sharma_203024651_York_PhD_Thesis.pdf)

**Deep RL AOS**
- Sharma, Komninos, López-Ibáñez, Kazakov, "Deep Reinforcement Learning Based Parameter Control in Differential Evolution" (DE-DDQN), *GECCO '19*, pp. 709–717, doi 10.1145/3321707.3321813.
  - Double DQN picks the DE mutation strategy **for each parent**.
  - State = **99 features** of the DE run. Three reward functions are analysed.
  - **Trained offline** on CEC2005 functions (D 10, 30), then deployed.
  - Result: it beats the non-adaptive DE variants on all test functions and is "comparable" to the two CEC2005 winners. — [arXiv 1905.08006](https://arxiv.org/pdf/1905.08006); [York eprint](https://eprints.whiterose.ac.uk/147745)
- Tian, Li, Ma, Zhang, Tan, Jin, "Deep Reinforcement Learning Based Adaptive Operator Selection for Evolutionary Multi-Objective Optimization", *IEEE TETCI* 7(4):1051–1064, 2023 (online 2022), doi 10.1109/TETCI.2022.3146882.
  - State is tied to the decision variables (of the parent). Actions are the candidate operators.
  - A deep Q-network estimates each operator's value for that state, and the operator with the largest expected cumulative improvement is picked **per parent**.
  - The networks are updated iteratively during the run. It is embedded in MOEA/D with dynamic resource allocation and reported to beat state-of-the-art methods on hard MOPs. — [catalog record](https://ersearch2.cvtisr.sk/vufind/SummonRecord/FETCH-LOGICAL-c295t-cd015328b3954d81781144623ad34f5f7a5d974c6064c0fbc282a608ef19ed723); [bohrium summary](https://bohrium.dp.tech/paper/arxiv/627e24195aee126c0f74d9a0)
  - Exact reward, network size and win counts vs MOEA/D-FRRMAB are **[UNVERIFIED]** (PDF blocked). A related DQN-for-CMOP work uses state = convergence, diversity and feasibility of the population, and reward = improvement of that state. — [arXiv 2402.12381](https://arxiv.org/pdf/2402.12381v1.pdf)
- Shao, Tian et al. (2026) note that most operator-selection works "can only recommend a single operator for the current population" and propose a DRL operator *portfolio* for constrained MOO. — [arXiv 2603.16401](https://arxiv.org/html/2603.16401v1)

**Landscape-feature states (MetaBBO line)**
- Guo, Ma, Ma, Cao, Zhang, Gong, "Deep Reinforcement Learning for Dynamic Algorithm Selection: A Proof-of-Principle Study on Differential Evolution" (RL-DAS), *IEEE Trans. SMC: Systems* 54(7):4247–4259, 2024.
  - Policy-gradient agent, **per-interval** switching among whole DE algorithms.
  - State = simple landscape + algorithm-behaviour features.
  - Trained offline on augmented CEC2021. It beat every algorithm in its pool and showed zero-shot generalisation. — [arXiv 2403.02131](https://arxiv.org/abs/2403.02131)
- Guo et al., "Reinforcement Learning-based Self-adaptive Differential Evolution through Automated Landscape Feature Learning" (RLDE-AFL), *GECCO 2025*.
  - Landscape features are **learned** by an attention network over population and objective values, co-trained with the configuration policy.
  - Reported superior to advanced DE and MetaBBO baselines (no numbers on the abstract page). — [arXiv 2503.18061](https://arxiv.org/abs/2503.18061)
- I found no paper by Kerschke using ELA features as an AOS state. The ELA-as-state idea appears in the MetaBBO line above. **[No source found]**

**Online tabular Q-learning**
- Huynh, Do, Lee, "Q-Learning-based parameter control in differential evolution for structural optimization" (qlDE), *Applied Soft Computing* 107:107464, 2021, doi 10.1016/j.asoc.2021.107464. Q-learning adjusts DE control parameters at each iteration, for truss optimisation. — [catalog](https://vufind-test.katalog.k.utb.cz/SummonRecord/FETCH-LOGICAL-c300t-93fc1c1493b955d746a5050de9c282b4aaf547cf4b9d46bf60cd9138bcdce14f3). State, reward and baselines are **[UNVERIFIED]** (full text not reached).

**RL hyper-heuristics**
- Choong, Wong, Lim, "Automatic design of hyper-heuristic based on reinforcement learning" (QHH), *Information Sciences* 436–437:89–107, 2018, doi 10.1016/j.ins.2018.01.005.
  - Q-learning chooses at each stage an action = (low-level heuristic, move-acceptance) pair.
  - "Comparable to most of the top-performing hyper-heuristics" (HyFlex-type comparison). — [Deakin](https://dro.deakin.edu.au/articles/journal_contribution/Automatic_design_of_hyper-heuristic_based_on_reinforcement_learning/20813452)
- Kallestad, Hasibi, Hemmati, Sörensen, "A general deep reinforcement learning hyperheuristic framework for solving combinatorial optimization problems" (DRLH), *European Journal of Operational Research* 309(1):446–468, 2023, doi 10.1016/j.ejor.2023.01.017.
  - Replaces the adaptive (score-based, i.e. stateless roulette) layer of ALNS with a deep RL agent that sees search information such as the objective change between iterations.
  - It picks heuristics better than ALNS and uniform random, and **keeps working with a large heuristic pool where ALNS degrades**. — [IDEAS/RePEc](https://ideas.repec.org/a/eee/ejores/v309y2023i1p446-468.html); [BORA](https://bora.uib.no:443/bora-xmlui/handle/11250/3068956)
  - Follow-ups DRLH+ / D²RLH (UiB thesis 2024) use a new reward. — [BORA](https://bora.uib.no/bora-xmlui/handle/11250/3148401)
  - Training is per problem class (offline) **[UNVERIFIED detail]**.
- Review: "A review of reinforcement learning based hyper-heuristics", *PeerJ Computer Science* 2024 (article cs-2141). — [PeerJ](https://peerj.com/articles/cs-2141); [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11232579/). The page was blocked, so its contents are **[UNVERIFIED]**.
- Burke et al. hyper-heuristic surveys were not checked in this session **[UNVERIFIED]**.
- "Dantas" deep RL hyper-heuristic: not found **[UNVERIFIED]**.

**Other**
- Aydin, Durgut, Rakib, "Adaptive operator selection utilising generalised experience", arXiv 2401.05350 (2023, under review). RL framework that reuses experience across problems. The abstract claims only success "to a certain level". — [arXiv](https://arxiv.org/abs/2401.05350)

### Inferences
- Almost every deep-RL AOS that reports wins relies on **offline training over many problem instances** (hundreds of short runs). With one run costing 3–25 CPU-hours per task, that recipe does not transfer cheaply to NEAT+SNN on MuJoCo. Within-run online learning is limited to tabular or very small models.
- Decision granularity splits cleanly. Per-parent (DE-DDQN, Tian DRL-AOS) uses parent or solution features. Per-generation or per-interval (RL-DAS, qlDE, QHH, DRLH) uses global search features. The user's qmix attempt (group tilt every ~500 children) belongs to the second family.

### Gaps
- Tian et al.: the exact reward, the training budget, and whether MOEA/D-FRRMAB or DYTS were baselines, with win/tie/loss counts. PDF blocked; need IEEE Xplore or the ResearchGate PDF by hand.
- qlDE and QHH state definitions and baselines: full text not reached.

## Q2. Did stateful methods beat strong stateless AOS (not just fixed parameters)? Negative results

### Takeaway
Head-to-head evidence is thin and mixed. The one controlled comparison found (Pei, Liu & Mei 2024) shows offline-trained DQN AOS is **mostly tied with a stateless adaptive-pursuit AOS on unseen problems, and clearly worse on a combinatorial set** (even worse than random on some instances). Most positive claims compare against fixed or random operators or non-adaptive variants, not against PM/AP/FRRMAB.

### Cited Findings
- Pei, Liu, Mei, "Learning from Offline and Online Experiences: A Hybrid Adaptive Operator Selection Framework", arXiv 2404.10252 (2024).
  - Stateless baseline "SL" = adaptive pursuit + fitness-improvement-rate credit, plus Random.
  - State-based baselines = DE-DDQN (real-valued) and DQN-GSF (CVRPTW).
  - **Real-valued test set, 138 problems: DE-DDQN vs SL = 32 better / 84 comparable / 22 worse.**
  - **CVRPTW test set, 33 instances: DQN-GSF vs SL = 1 better / 10 comparable / 22 worse**, and "On RC106 and C107, DQN-GSF is even inferior to Random."
  - On its own training set (CEC2005) DE-DDQN beat SL on 16 / tied 15 / lost 1. The authors attribute the test drop to offline experience misleading the policy on problems that differ from training.
  - Their remedy is a hybrid: an offline module plus an online stateless module, mixed by an online-adapted policy. Tested on 170 real-valued problems and 34 combinatorial instances. — [arXiv HTML](https://arxiv.org/html/2404.10252); [abstract](https://arxiv.org/abs/2404.10252)
- The same paper describes state features in the literature in three categories: solution features (objective values, diversity), search-process statistics (remaining budget, iterations without improvement), and problem information. — [arXiv HTML](https://arxiv.org/html/2404.10252)
- DE-DDQN's own paper reports beating non-adaptive DE and being only "comparable" to the CEC2005 winners. — [arXiv 1905.08006](https://arxiv.org/pdf/1905.08006)
- DRLH was compared with ALNS's adaptive roulette (a stateless score-based scheme) and random, and won. Its clearest advantage was robustness to a large operator pool. — [IDEAS](https://ideas.repec.org/a/eee/ejores/v309y2023i1p446-468.html)
- QHH is only "comparable" to top hyper-heuristics. — [Deakin](https://dro.deakin.edu.au/articles/journal_contribution/Automatic_design_of_hyper-heuristic_based_on_reinforcement_learning/20813452)
- RL for mutation-operator selection in program repair (Hanna, Blot, Petke, arXiv 2306.05792, 2023/2024): 30,080 repair attempts on 353 Defects4J bugs. RL produced more test-passing variants but showed "no noticeable improvement in the number of bugs patched" vs random selection. This is a negative result in a noisy, expensive-evaluation, program-like genome domain. — [arXiv](https://arxiv.org/abs/2306.05792)

### Inferences
- The literature does not support expecting a stateful AOS to beat a well-tuned stateless bandit by default. When it wins, it is usually against fixed or random operators, after heavy offline training, on benchmark families that resemble training. That matches the user's negative qmix result.
- DRLH's advantage with large heuristic pools is the most relevant positive signal. With 11 operators and only ~19 children per generation at population 20, credit is sparse. A model that generalises across operators or states could share evidence where independent per-operator bandits cannot. This is a hypothesis, not tested in the sources.

### Gaps
- No paper found that compares a purely online stateful AOS with FRRMAB or DYTS under an equal budget in a neuroevolution or RL-control setting.
- No stateful AOS for NEAT or neuroevolution was found in this session's searches.

## Q3. Per-individual (parent) state vs global state; delayed / long-term credit

### Takeaway
Per-parent state is used by the deep-RL AOS that act per child (DE-DDQN, Tian DRL-AOS), but no source isolates per-parent vs global state in an ablation. Long-term credit has a long history: ancestry-tree credit (Whitacre et al. 2006), offspring-survival measures, and recursive PM (RecPM). The evidence that rewarding ancestors helps is mixed.

### Cited Findings
- Whitacre, Pham, Sarker, "Credit Assignment in Adaptive Evolutionary Algorithms", GECCO 2006 (arXiv 0907.0592).
  - Operators are credited for producing solutions "historically linked to future generations": each individual stores an operator tree of its ancestors, and credit flows back with decay by path length.
  - It outperforms "a variety of adaptive and non-adaptive competitors". — [arXiv 0907.0592](https://arxiv.org/pdf/0907.0592); [cogprints record](https://web-archive.southampton.ac.uk/cogprints.org/6580/index.html)
- A companion paper from the same group (arXiv 0907.0595) defines survival-based measures: a binary "offspring survives to the next generation" and the number of generations a solution survives. Exact author list not verified. — [arXiv 0907.0595](https://arxiv.org/pdf/0907.0595.pdf)
- Counterpoint quoted in Hanna et al. 2023: usually only the operator that created the offspring is rewarded, and "later work suggested that rewarding older individual's operators ... is less effective". The original "later work" is not identified **[UNVERIFIED]**. — [arXiv 2306.05792](https://arxiv.org/pdf/2306.05792)
- Tian DRL-AOS optimises the expected cumulative (discounted) improvement from the parent's state, so its credit is delayed via Q-learning bootstrapping rather than via genealogy. — [bohrium summary](https://bohrium.dp.tech/paper/arxiv/627e24195aee126c0f74d9a0)
- Pei et al. (GECCO '23), "Local Optima Correlation Assisted Adaptive Operator Selection", is cited as another AOS by this group. Content not checked **[UNVERIFIED]**. — [arXiv 2305.02805](https://arxiv.org/pdf/2305.02805)
- Not verified in this session: RecPM (Sharma, López-Ibáñez, Kazakov, PPSN 2018, recursive probability matching with discounted future credit) and Fialho et al. extreme-value credit (PPSN 2008). Both are known from training-data memory **[UNVERIFIED]**.

### Inferences (for the user's case)
- **Genealogy-based offline credit is cheap for the user.** The ~90 runs at uniform 1/11 with full genealogy are effectively an off-policy, uniform-behaviour dataset, which is the ideal case for estimating per-operator or per-state value without bias from the behaviour policy.
  - It could fit a light state→operator-preference model, for example a logistic or contextual model over parent features (size, phase, stagnation, fitness rank) with Whitacre-style ancestry or survival credit, then run that model online with a small online correction. That would be the "hybrid offline + online" recipe of Pei, Liu & Mei 2024.
  - Their result warns that the offline part alone can mislead when the target task differs. So train per robot, or always pair it with a stateless online module.
- The user's own diagnostic (immediate credit barely varies with parent size or phase at population 20) matches the absence of ablations showing that per-parent state helps. A global search-phase state with ancestry credit is the more defensible next attempt, and it must be compared against mw_rank_lin, not against static.
- Heavy deep-RL AOS (DE-DDQN, DRL-AOS, RL-DAS) is ill-suited to the user's budget: hundreds of training runs at 3–25 h each is infeasible. Tabular or linear online methods are what fits.

### Gaps
- No ablation found that compares per-parent vs global state in the same AOS.
- No quantitative comparison found of ancestry credit vs immediate credit against FRRMAB or PM in modern benchmarks.
- Neuroevolution-specific (NEAT) stateful AOS: none found.
