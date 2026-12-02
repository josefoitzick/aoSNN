# DAC, offline / batch RL and across-run learning for configuring optimizers (relevance: stateful AOS for NEAT on SNN, MuJoCo)

Scope note: primary papers were opened where possible (abstract pages, arXiv HTML, or PDFs converted to text). Items marked UNVERIFIED were not read in full in this session. Numbers are copied as written in the sources.

## 1. The core DAC papers: bibliographic facts and what each one configured

### Takeaway
DAC is formalized as a contextual MDP over instances (Biedenkapp et al., ECAI 2020). Most published "successes" are on cheap benchmarks: CMA-ES step size, the radius of (1+1)-RLS on LeadingOnes, and λ of the (1+(λ,λ))-GA on OneMax. Training budgets there run from hundreds to tens of thousands of full algorithm runs, or up to 10^5–10^6 RL time steps. In almost every case the comparison is against a static configuration, a hand-made heuristic, or a theory-derived policy, not against tuned online adaptive (bandit) AOS.

### Cited Findings
- **Biedenkapp, Bozkurt, Eimer, Hutter, Lindauer (2020), "Dynamic Algorithm Configuration: Foundation of a New Meta-Algorithmic Framework", ECAI 2020, Frontiers in AI and Applications, DOI 10.3233/FAIA200122.** The paper formalizes learning dynamic configuration policies across instance sets as a contextual MDP. On white-box benchmarks it reports that RL outperforms classical (static) algorithm configuration, that it generalizes to new instance types through function approximation, and that self-paced learning helps. Code is at github.com/automl/DAC. — [IOS Press PDF](https://ebooks.iospress.nl/pdf/doi/10.3233/FAIA200122); [GitHub](https://github.com/automl/DAC)
- A later paper by the same group says of value-based DAC: "Biedenkapp et al. [10] needed more than 10 000 algorithm runs to learn a simple sigmoid function." This is evidence of poor sample efficiency even on a toy benchmark. — [Shala et al. 2020 PDF](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf)
- **Eimer, Biedenkapp, Reimer, Adriaensen, Hutter, Lindauer (2021), "DACBench: A Benchmark Library for Dynamic Algorithm Configuration", IJCAI 2021, pp. 1668–1674, DOI 10.24963/ijcai.2021/230.** It is a library that standardizes DAC benchmarks (flexibility, reproducibility, extensibility, documentation). It ships as the PyPI package `dacbench`, with small surrogate benchmarks in the base install. — [IJCAI](https://ijcai.org/proceedings/2021/230); [arXiv 2105.08541](https://arxiv.org/abs/2105.08541v1)
- **Adriaensen, Biedenkapp, Shala, Awad, Eimer, Lindauer, Hutter (2022), "Automated Dynamic Algorithm Configuration", JAIR (arXiv 2205.13881).** A survey and formalization with case studies in evolutionary optimization, AI planning and ML. It subsumes four earlier conference papers. — [arXiv](https://arxiv.org/abs/2205.13881); [JAIR download](https://www.jair.org/index.php/jair/article/download/13922/26882/32892). The JAIR volume and page numbers (I believe vol. 75, 2022) are UNVERIFIED.
- **Shala, Biedenkapp, Awad, Adriaensen, Lindauer, Hutter (2020), "Learning Step-Size Adaptation in CMA-ES", PPSN XVI, DOI 10.1007/978-3-030-58112-1_48.**
  - Configured: the CMA-ES step size σ.
  - Method: Guided Policy Search with CSA as teacher. A sampling rate of 0.3 means 30 % of the sample trajectories come from CMA-ES+CSA (0.0 = vanilla GPS, 1.0 = pure imitation).
  - State: the information CSA uses plus histories of objective values and step sizes. Reward: negative function value per generation.
  - Policy network: 2 hidden layers of 50 units. Training lasted 15 GPS iterations.
  - Budget: "In each training iteration of GPS, we evaluated CMA-ES 5 times on all starting conditions [18] … a well performing policy after 10 training iterations, which amounts only to 18×5×10 = 900 runs of CMA-ES." Training runs were capped at 50 generations (500 function evaluations).
  - Baseline: CSA with its initial step size tuned by SMAC per function. Results are reported as the probability of outperforming CSA (≥ 0.64 is significant at α = 0.05).
  - Horizon transfer degrades sharply. Average probability of beating CSA: 0.91 at the training length of 50; 0.65 at 100; 0.63 at 150; 0.61 at 200; 0.55 at 250; 0.43 at 500; 0.40 at 1000. Sphere goes from 0.89 to 0.00 at length 100 and beyond, and BentCigar from 0.89 to 0.00. The footnote says the learned policies win on anytime performance, but CSA is better on final objective values for longer runs.
  - Dimension transfer (trained on 5–30D, tested on 35–60D) holds: averages of 0.84–0.92.
  - [PDF](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf)
- **Biedenkapp, Dang, Krejca, Hutter, Doerr (2022), "Theory-inspired Parameter Control Benchmarks for Dynamic Algorithm Configuration", GECCO '22 (arXiv 2202.03259).** Correction to the task brief: this paper is about (1+1)-RLS on LeadingOnes, not the (1+(λ,λ))-GA.
  - Configured: the radius r (number of bits flipped) from a portfolio K. State: the current fitness. Reward: f(x_t) − f(x_{t−1}) − 1.
  - DDQN budgets: n = 50 used 1 M time steps in 24 h. n = 100 used 1.4 M. n = 150/200 had a 1.4 M budget but only reached about 400 k / 250 k steps in 48 h.
  - At n = 50 DDQN reached optimal performance within 100 000 steps.
  - At n = 100 the hitting ratio was near zero for k ≥ 7, and the optimum was hit only twice in 750 evaluations for k = 7. At least one of 3 runs learned nothing for k ≥ 10. At n = 200 with k = 5 none of the 3 runs got close to the optimum.
  - The authors cite hyperparameter sensitivity and suggest AutoRL.
  - An automl.org page claims a best-paper award (GECH track); this is UNVERIFIED.
  - [arXiv abs](https://arxiv.org/abs/2202.03259); [HTML](https://arxiv.org/html/2202.03259v2)
- **Chen, Buzdalov, Doerr, Dang (2023), "Using Automated Algorithm Configuration for Parameter Control", FOGA 2023, pp. 38–49, DOI 10.1145/3594805.3607127.** This is the paper that introduced λ-control of the (1+(λ,λ))-GA on OneMax as a DAC benchmark. It learns a control policy with a static configurator (irace). A naive application of the configurator performs poorly; with their techniques the approach "is able to consistently outperform the default parameter control policy … derived from previous theoretical work on sufficiently large problem sizes." — [arXiv 2302.12334](https://arxiv.org/abs/2302.12334v2); [Aberystwyth record](https://research.aber.ac.uk/en/publications/using-automated-algorithm-configuration-for-parameter-control/)
- **Nguyen, Le, Biedenkapp, Doerr, Dang (arXiv 2512.03805, v1 3 Dec 2025, v2 2 Apr 2026), "Deep Reinforcement Learning for Dynamic Algorithm Configuration: A Case Study on Optimizing OneMax with the (1+(λ,λ))-GA".** No venue is listed.
  - DDQN and PPO suffer "scalability degradation and learning instability", attributed to under-exploration and limited planning-horizon coverage.
  - Fixes: adaptive reward shifting plus undiscounted learning for DDQN. PPO's stability improves with hyperparameter optimization, but it still does not reliably find good policies.
  - DDQN with reward shifting is "comparable to theoretically derived policies with vastly improved sample efficiency" and outperforms prior DAC approaches "by several orders of magnitude". The exact episode counts were not read (UNVERIFIED).
  - [arXiv](https://arxiv.org/abs/2512.03805v1)
- Earlier stages of the same line:
  - arXiv 2502.20265 (Feb 2025): reward design and reward shifting for DDQN controlling λ. — [arXiv HTML](https://arxiv.org/html/2502.20265)
  - arXiv 2505.12982 (May 2025): controls four parameters of the (1+(λ,λ))-GA. The key choices are action-space representation, reward shifting and a higher discount factor. — [arXiv](https://arxiv.org/html/2505.12982v3)
- **Covini, Antipov, Doerr (arXiv 2507.08368; "to appear in FOGA 2025"), "Enhancing Parameter Control Policies with State Information".** For RLS_k on LeadingOnes, giving the controller extra state (the OneMax value) enables much better choices "especially in marginal states", which are rarely visited but still yield a notable speed-up. No numbers were in the abstract. — [arXiv](https://arxiv.org/abs/2507.08368)

### Inferences
- The DAC benchmarks that "work" have cheap episodes: CMA-ES runs of 500 evaluations, or OneMax/LeadingOnes with n ≤ 100–200. Even there, learning gets hard as the action portfolio grows (k ≥ 7 failed at n = 100) and as the horizon grows. The thesis setting has 11 actions and horizons of 1000–7500 generations × 20–150 children. That is far outside the regime where DDQN was shown to work from scratch.
- The strongest positive evidence for few-run learning (900 CMA-ES runs) relies on a strong teacher (CSA) and still transferred badly to horizons beyond about 2–5× the training length.

### Gaps
- The exact training budgets (episodes) of Nguyen et al. 2025 were not read in this session.
- The JAIR volume and pages were not confirmed on the JAIR page itself.
- I did not find a primary paper on "imitation learning from multiple teachers for DAC" (2023). Only GPS-with-teacher (Shala 2020) was confirmed.

## 2. DAC / RL for operator selection specifically (closest to the thesis), and whether it beats online bandit AOS

### Takeaway
Two primary studies control operator choice with offline-trained deep RL and compare against tuned online AOS.
- DE-DDQN (Sharma et al., GECCO 2019) needed about 60 000 training runs and was **not significantly better** than irace-tuned PM-AdapSS, F-AUC or RecPM-AOS.
- MA-DAC (Xue et al., NeurIPS 2022) beat MOEA/D-FRRMAB on 15/15 test problems, but its controller learns 4 hyperparameter types jointly, it uses 400 000 training steps on cheap MOPs, and its state includes 22 features such as hypervolume.

### Cited Findings
- **Sharma, Komninos, López-Ibáñez, Kazakov (2019), "Deep Reinforcement Learning Based Parameter Control in Differential Evolution", GECCO 2019, pp. 709–717, DOI 10.1145/3321707.3321813 (arXiv 1905.08006).**
  - Setup:
    - Actions: 4 DE mutation strategies, chosen **per parent, per generation** (structurally similar to "one operator per child").
    - State: 99 features, including the parent's relative fitness, remaining budget, stagnation counter, distances to the random indices and the best solution, and windowed per-operator success and improvement statistics.
    - Rewards: R1 = parent improvement; R2 = a fixed reward that is 10× larger when the child beats the best-so-far; R3 = improvement scaled by the distance to the optimum.
  - Training:
    - The memory is first warmed up with random operator selection (90 % of the warm-up from random actions), followed by ε-greedy with ε = 0.1, γ = 0.99, and a target network synchronized every 10^3 steps.
    - Training cycled over 32 training problems (16 CEC2005 functions × 2 dimensions). The mean reward stopped improving after **1890 cycles (60 480 problems, 6048×10^5 FEs)**.
    - Each DE run used NP = 100 and FEmax = 10^4.
  - Test: 10 problems, 25 runs each. Mean Friedman ranks: IPOP-CMAES 2.3, DE-DDQN2 3.3, DE-DDQN3 4.1, RecPM 4.4, LR-CMAES 4.4, PM-AdapSS 4.9, DE-DDQN1 5.4, F-AUC 7.2, Random 10.5, fixed strategies 10.8–11.5.
  - Post-hoc tests: DE-DDQN2 differs significantly only from Random and the fixed-strategy DEs. **Differences with the AOS methods (whose parameters were tuned by irace) were not significant.**
  - The reward definition mattered (R2 ranked best). Higher-dimensional multimodal functions "often confuse the NN".
  - [arXiv PDF](https://arxiv.org/pdf/1905.08006); [White Rose](https://eprints.whiterose.ac.uk/147745/)
- **Xue, Xu, Yuan, Li, Qian, Zhang, Yu (2022), "Multi-agent Dynamic Algorithm Configuration", NeurIPS 2022 (arXiv 2210.06835).**
  - Configured: MOEA/D with 4 agents (weight adjustment yes/no; neighborhood size in {15, 20, 25, 30}; one of 4 DE reproduction operators; F in {0.4, 0.5, 0.6, 0.7}).
  - State: 22 features covering the problem (1/m, 1/D), progress (t/T, stagnation ratio), and population indicators (hypervolume, ratio of non-dominated solutions, average distance, plus their changes and windowed means and standard deviations).
  - Reward: a "triangle" reward that is non-zero only when IGD improves on the best so far, with later improvements worth more.
  - Training: VDN with 400 000 training steps and a replay buffer of 5 000 episodes. MOEA/D ran with population 210 and T = 100×m iterations on 6 desktop PCs (Ryzen 9 3950X + RTX 3090). Training time was not reported in the text I read.
  - Results (IGD, 30 runs, Wilcoxon 0.05):
    - vs MOEA/D: better on 9/9 training problems and 13/15 test problems (2 ties). Examples: WFG5 (5 objectives) 0.3350 → 0.1811 (about −46 %); DTLZ2 (5 objectives) 0.3006 → 0.2442 (about −19 %).
    - vs a single-agent DQN and vs MA-UCB (bandit): better on all 9 training and all 15 test problems.
    - vs MOEA/D-FRRMAB (appendix, test problems): 15/0/0 in MA-DAC's favor; e.g. DTLZ4 (5 objectives) 0.3373 vs 0.2995.
    - vs MOEA/D-AWA: MA-DAC better on 12, worse on 2, tie on 1.
  - [arXiv HTML](https://arxiv.org/html/2210.06835v1); [NeurIPS proceedings](https://proceedings.neurips.cc/paper_files/paper/2022/hash/7f02b39c0424cc4a422994289ca03e46-Abstract.html); code at lamda-bbo/madac (per the authors' slides, [NeurIPS slides](https://NeurIPS.cc/media/neurips-2022/Slides/53210.pdf))

### Inferences
- The operator-selection evidence is lukewarm. When the comparison is against *tuned* online AOS (Sharma 2019), a deep-RL controller trained on about 6×10^4 runs only ties them. That is the same outcome the thesis observed (its best stateless AOS ties Optuna-tuned fixed rates).
- MA-DAC's win over FRRMAB may come from controlling several knobs jointly (weights, neighborhood, F) and from rich population indicators. It does not isolate operator selection.
- Both studies trained on 10^4–10^5 cheap runs. The thesis can afford "a few hundred" expensive runs, i.e. 2–3 orders of magnitude fewer episodes.

### Gaps
- I did not find a published DAC/offline-RL study that controls operator choice in *neuroevolution* (NEAT) and compares it to bandit AOS.
- MA-DAC's wall-clock training time is not stated in the parts read.

## 3. Offline / batch RL from logged data for algorithm configuration

### Takeaway
Offline DAC exists (Q-Mamba, ICML 2025, trained from about 10 000 logged trajectories). It reached accuracy similar to or slightly above online RL at about half the training time. In its ablation, a dataset made **only of random-policy trajectories** was almost as good as mixed or expert data (0.9832 vs 0.9889). All of this is on cheap BBOB runs, however, and the gains over baselines are small.

### Cited Findings
- **Ma, Cao, Jiang, Guo, Gong (2025), "Meta-Black-Box-Optimization through Offline Q-function Learning" (Q-Mamba), ICML 2025 poster (arXiv 2505.02010).**
  - Setup:
    - DAC is cast as a long-sequence decision process, with the Q-function decomposed per action dimension and a conservative (CQL-style) Q-loss.
    - Low-level algorithms come from the ConfigX space, with 3, 10 and 16 action dimensions.
    - State: 9 features. Reward: relative improvement normalized by the initial gap (the sum is at most 1).
    - Problems: 16 BBOB training and 8 test instances, 5–50 dimensions, T = 500 steps.
  - Dataset: about 10 K trajectories, half (μ = 0.5) from pre-trained MetaBBO policies (RLPSO, LDE, GLEET) and half from a random policy.
  - Ablation on μ: 0 (random only) gives 0.9832; 0.5 gives 0.9889; 1 (expert only) gives 0.9834. The differences are small relative to the error bars.
  - Training time: online RLPSO 28 h, LDE 28 h, GLEET 25 h; offline Q-Mamba 13 h (DT 13 h, Q-Transformer 16 h, QDT/QT 20 h).
  - In-distribution scores: Alg0 0.9889 vs RLPSO 0.9855; Alg1 0.9973 vs 0.9953; Alg2 0.9950 vs QT 0.9926.
  - Removing the conservative term (λ = 0) degrades performance. Decision Transformer (pure imitation of returns) was unstable on Alg2 (0.8706).
  - Zero-shot transfer to neuroevolution on MuJoCo (population 10, 50 steps) was "comparable" to the online baselines.
  - [arXiv HTML](https://arxiv.org/html/2505.02010); [abs](https://arxiv.org/abs/2505.02010)
- **Sharma et al. 2019** state that a main reason for choosing DDQN is "the possibility of training DDQN offline on large amounts of data". In practice it is trained off-policy from a replay memory collected by running DE: first random selection, then ε-greedy. — [arXiv 1905.08006](https://arxiv.org/pdf/1905.08006)
- Foundational batch RL methods:
  - **Fitted Q Iteration.** Ernst, Geurts, Wehenkel (2005), "Tree-Based Batch Mode Reinforcement Learning", JMLR 6:503–556. It approximates Q from a fixed set of (s, a, r, s') tuples using tree ensembles. Extra-trees give the best accuracy, and totally randomized trees guarantee convergence. — [JMLR](https://jmlr.org/papers/v6/ernst05a.html)
  - **CQL** (Kumar, Zhou, Tucker, Levine, NeurIPS 2020, arXiv 2006.04779) and **IQL** (Kostrikov, Nair, Levine, ICLR 2022, arXiv 2110.06169) are standard conservative and in-sample offline RL methods. I did not fetch them this session (bibliographic details from memory: UNVERIFIED). — [CQL arXiv](https://arxiv.org/abs/2006.04779); [IQL arXiv](https://arxiv.org/abs/2110.06169)
  - The Levine et al. offline-RL tutorial notes that any off-policy algorithm can in principle run offline, and that distribution shift is the central problem. — [arXiv 2005.01643](https://arxiv.org/pdf/2005.01643)
- Biedenkapp's dissertation and the JAIR survey stress that most DAC prior art is already "offline" in the sense that the policy is learned on a training instance set before deployment. This is distinct from offline RL in the fixed-dataset sense. — [Dissertation](https://ml.informatik.uni-freiburg.de/wp-content/uploads/2022/11/2022_Dissertation_Andre_Biedenkapp.pdf); [JAIR survey](https://arxiv.org/abs/2205.13881)
- Search results mention a Freiburg project on offline RL for SGD learning-rate control and a proposal for offline TD3 to set DE mutation rates. I could not open either as a primary paper (UNVERIFIED). — [Freiburg RL focus group](https://ml.informatik.uni-freiburg.de/focus-groups/reinforcement-learning/)

### Inferences
- The thesis's logs of 90 uniform runs are the analogue of Q-Mamba's μ = 0 dataset (random behavior policy). That dataset was nearly as good as mixed data in Q-Mamba, but Q-Mamba had about 10 K trajectories, not 90.
- At the **child level**, the 90 runs hold millions of (state, operator, outcome) tuples: pop 20 × 7500 gens ≈ 1.5×10^5 children per run. At the **run level** there are only 90 episodes. Whether offline RL is feasible therefore depends entirely on whether the reward can be made local: per child or per short window. If the target is the final fitness of the run, the effective sample size is about 90.

### Gaps
- I found no offline-RL-for-DAC study that trains with fewer than a few thousand episodes, or on expensive episodes (hours each).
- I found no study that measures how an offline DAC policy degrades when deployed on a longer horizon than the logged runs.

## 4. Contextual-bandit off-policy learning from logged randomized data (IPS / DR / CRM)

### Takeaway
The textbook tools for learning from logs with known propensities (here 1/11) are doubly robust estimation (Dudík et al., ICML 2011) and counterfactual risk minimization / POEM (Swaminathan & Joachims, ICML 2015). Uniform logging is the best case for these estimators because the importance weights are bounded at 11. I found **no published application** of them to operator selection or to configuring evolutionary algorithms.

### Cited Findings
- **Dudík, Langford, Li (2011), "Doubly Robust Policy Evaluation and Learning", ICML 2011, pp. 1097–1104 (arXiv 1103.4601).** The DR estimator is unbiased if either the propensity model or the reward regression is correct. The authors report lower variance and better policies than the alternatives. Extended version: Statistical Science 29(4), 2014, with Erhan. — [arXiv](https://www.arxiv.org/abs/1103.4601); [ICML PDF](https://icml.cc/imls/conferences/2011/papers/554_icmlpaper.pdf); [Stat. Sci.](https://projecteuclid.org/journals/statistical-science/volume-29/issue-4/Doubly-Robust-Policy-Evaluation-and-Optimization/10.1214/14-STS500.pdf)
- **Swaminathan & Joachims (2015), "Counterfactual Risk Minimization: Learning from Logged Bandit Feedback", ICML 2015 (arXiv 1502.02362).** An unbiased off-policy estimator is "not sufficient" for robust learning; the paper adds variance regularization and introduces the POEM algorithm. — [arXiv](https://arxiv.org/pdf/1502.02362); [ICML PDF](https://www.cs.cornell.edu/%7Eadith/docs/CRM_ICML.pdf)
- The Criteo test-bed (Lefortier et al., arXiv 1612.00367) found that off-policy methods (DR, POEM) can beat supervised reductions on real logged-propensity data. — [arXiv](https://arxiv.org/pdf/1612.00367)

### Inferences
- With per-child logs (context = parent features plus run-phase features; action = operator; propensity = 1/11; reward = some function of child fitness vs parent), a DR- or CRM-trained contextual policy can be learned and evaluated off-policy **before any new run**. That is cheap and statistically sound for the *immediate* reward.
- The thesis's own diagnostics already flag the catch. The immediate credit ("child beats parent") rewards operators that change little, because parents were selected with lucky evaluations. The genealogy analysis showed that ancestry-based utility differs from immediate credit and drifts over generations. Off-policy bandit learning would faithfully optimize the wrong (myopic) objective unless the reward is redefined, e.g. as descendant success (lineage-based) or top-quartile improvement over a window. Defining a delayed reward breaks the clean one-step propensity structure, and IPS variance grows with the product of propensities along the path.

### Gaps
- No primary source found on off-policy contextual bandits (IPS/DR/CRM) applied to AOS, hyper-heuristics or EA parameter control.

## 5. Feasibility for the thesis: (a) logged data only, (b) a few hundred expensive runs, (c) cheap surrogate runs with transfer

### Takeaway
- (a) Logged randomized data supports off-policy *contextual-bandit* learning and evaluation with a myopic or short-window reward, and possibly fitted-Q at the child or window level. It cannot reliably support run-level RL.
- (b) A few hundred runs is about 100× less than any published deep-RL DAC success, and 2–3 orders of magnitude less than DE-DDQN or MA-DAC. Only low-dimensional policy search (irace or Optuna over a parameterized schedule or policy, as in Chen et al. 2023) or teacher-guided methods have budgets in that range.
- (c) Training on short runs transferred to 5× longer runs at best in CMA-ES and failed at 10–20×. The thesis would need 1000–7500 gens from short surrogates, so horizon transfer is the main risk.

### Cited Findings
- **Budget scale in the literature:**
  - GPS-CMA-ES: 900 runs of 500 FEs each. — [Shala 2020](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf)
  - Value-based DAC on a sigmoid toy: >10 000 runs. — same source
  - DE-DDQN: 60 480 runs. — [Sharma 2019](https://arxiv.org/pdf/1905.08006)
  - MA-DAC: 4×10^5 steps. — [Xue 2022](https://arxiv.org/html/2210.06835v1)
  - LeadingOnes DDQN: 10^5–1.4×10^6 steps, 24–48 h per training run. — [Biedenkapp 2022](https://arxiv.org/html/2202.03259v2)
  - Q-Mamba: about 10^4 trajectories. — [Ma 2025](https://arxiv.org/html/2505.02010)
- **Horizon transfer:** a CMA-ES policy trained on 50 generations beat CSA with average probability 0.91 at 50, 0.55 at 250, and 0.40 at 1000 generations. — [Shala 2020](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf)
- **Dimension and instance transfer** is better: 0.84–0.92 when going from 5–30D to 35–60D (Shala 2020). DE-DDQN generalized from 32 training to 10 test problems but was confused on high-dimensional multimodal ones (Sharma 2019). MA-DAC generalized from 9 training to 15 test MOPs (Xue 2022).
- **Static AC used to learn control policies** (fitness-binned policies tuned by irace) beats theory-derived control on large enough sizes. This is a cheap DAC alternative that needs no RL. — [Chen et al. FOGA 2023](https://arxiv.org/abs/2302.12334v2)

### Inferences
- **(a) Logged data only (90 uniform runs + fixed-mix runs):**
  - Feasible:
    - DR or CRM contextual-bandit policies over child-level context.
    - Fitted Q Iteration with tree ensembles over a short-horizon reward (e.g. the k-generation descendant outcome of a child), which is robust and cheap with millions of tuples.
    - Off-policy evaluation of candidate stateful policies before spending runs on them.
  - Not feasible: learning a value for run-level return from 90 episodes.
  - Distribution shift: uniform logging covers every action in every logged state. But a policy that changes the mix changes the *population* states it visits (network sizes, fitness levels). The pop-20 runs showed that the operator mix drives network-size inflation (e.g. 346 neurons with 1/11 vs 22 with the "weights" mix on the pendulum), so the logged state distribution will not cover the states a learned policy induces. Conservative methods (CQL/IQL-style, or restricting the policy to stay near 1/11) are the standard mitigation.
- **(b) A few hundred expensive runs:**
  - Plausible: (i) low-dimensional policy search, i.e. Optuna/irace over a parametric state→mix mapping with 2–6 parameters (like Chen et al. 2023). (ii) Warm-starting from the offline policy in (a) and doing a small number of on-policy refinement rounds, as with GPS and its teacher.
  - Not plausible: DDQN or PPO from scratch with 11 actions. The LeadingOnes study already failed at k ≥ 7 actions with 10^6 cheap steps.
- **(c) Cheap surrogates:** shorter runs (e.g. 300 gens) or smaller tasks are the only way to reach 10^3–10^4 episodes. The published horizon-transfer evidence is negative beyond about 5×. State features normalized by the remaining budget (as in DE-DDQN feature 4 and MA-DAC's t/T) are the usual device, but no study shows that this fixes long-horizon transfer.
- **Overall:** the published record suggests stateful or learned controllers mostly match tuned adaptive or static baselines when the comparison is fair. Sharma 2019 ties irace-tuned AOS. Q-Mamba's gains are about 0.3 % of normalized improvement. MA-DAC is the exception, and it controls more than operators.

### Gaps
- No evidence was found on transferring a DAC policy across *population sizes* (e.g. from pop 20 to pop 150).
- No study found on DAC for neuroevolution or NEAT with expensive (hours-long) episodes.

## 6. Pitfalls documented in the literature

### Takeaway
The recurring failure modes are reward design, exploration and scalability, horizon and generalization, and hyperparameter sensitivity of the RL learner. Each is documented in primary DAC papers.

### Cited Findings
- **Reward design.** In DE-DDQN the choice among R1/R2/R3 changed the ranking; a range-invariant reward (R2) worked best, and raw fitness differences mislead across functions. — [Sharma 2019](https://arxiv.org/pdf/1905.08006). In (1+(λ,λ))-GA DAC, reward shifting was needed to fix under-exploration, scalability and divergence. — [Nguyen et al. 2502.20265](https://arxiv.org/html/2502.20265); [2512.03805](https://arxiv.org/abs/2512.03805v1)
- **Instability.** DDQN and PPO show "scalability degradation and learning instability". PPO tuned by hyperparameter optimization still does not reliably find good policies. — [Nguyen et al. 2025](https://arxiv.org/abs/2512.03805v1)
- **Action-space size and problem size.** DDQN failed for k ≥ 7 actions at n = 100 and for k = 5 at n = 200. — [Biedenkapp 2022](https://arxiv.org/html/2202.03259v2)
- **Horizon transfer.** Performance drops beyond about 5× the training length. — [Shala 2020](https://ml.informatik.uni-freiburg.de/wp-content/uploads/papers/20-PPSN-LTO-CMA.pdf)
- **Offline instability without conservatism.** Removing the CQL term (λ = 0) degraded Q-Mamba; pure return-conditioned imitation (Decision Transformer) was unstable. — [Ma 2025](https://arxiv.org/html/2505.02010)
- **An unbiased estimator is not enough.** Off-policy learning needs variance control. — [Swaminathan & Joachims 2015](https://arxiv.org/pdf/1502.02362)

### Inferences
- For the thesis, the most relevant pitfall is credit: immediate parent-vs-child credit is biased toward low-change operators (the thesis's own finding). Any offline or online learner inherits that bias unless the reward is changed to a lineage- or window-based signal. The Q-learning (`qmix`) attempt already uses window top-quartile improvement, which is very noisy at pop 20 (about 19 children per generation).
- Fair comparison: published wins are mostly against static or default settings. A thesis claim should compare against `mw_ranklin_e2` and Optuna-tuned rates, as was done in Sharma 2019.

### Gaps
- No primary source quantifies off-policy distribution shift specifically for EA controllers (how far the state distribution moves when the operator policy changes).
