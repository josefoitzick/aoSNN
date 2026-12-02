# LLM-driven automatic design of evolutionary operators, operator-selection rules and heuristics (for a stateful AOS in NEAT on Izhikevich SNNs)

Scope note: notes compiled 2026-11-27. "Verified" means checked on the primary page (arXiv abstract/HTML, Nature/PMC) during this session. Items marked **[unverified]** come from search snippets, secondary pages or prior knowledge and must be checked before citing in the thesis.

## Q1. Core methods: what is designed, how candidates are evaluated, budget, and results vs hand-designed adaptive methods

### Takeaway
The LLM-for-algorithm-design family (FunSearch, EoH, ReEvo, LLaMEA, AlphaEvolve, ELM, Eureka) runs a loop: an LLM writes or edits a small program, a fast evaluator scores it, and an evolutionary loop keeps the best ones. Budgets run from about 100 evaluations (ReEvo) through about 80 full RL trainings per run (Eureka: 16 samples × 5 iterations; the page text said "55", to be checked) to about 10^6 samples (FunSearch). In every case one evaluation takes seconds to minutes, or one GPU-parallel PPO training. None of these papers designed an operator-selection or parameter-control rule for an expensive, noisy evolutionary run. Comparisons are mostly against fixed hand-made heuristics; head-to-head comparisons with hand-designed *adaptive* controllers are rare.

### Cited Findings

**FunSearch (verified)**
- "Mathematical discoveries from program search with large language models", Romera-Paredes, Barekatain, Novikov, Balog, Kumar, Dupont, Ruiz, Ellenberg, Wang, Fawzi, Kohli, Fawzi. *Nature* 625(7995):468–475. Published online 14 Dec 2023 (issue Jan 2024). DOI 10.1038/s41586-023-06924-6 — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)
- Designed object: a single Python function (a priority function) inside a fixed skeleton. The results used about 10^6 LLM samples in total. A typical setup had 15 samplers and 150 CPU evaluators. Programs that broke time or memory limits were discarded. The paper notes that evaluation "can take minutes" and is run in parallel on cheap CPUs. The LLM was pretrained Codey, with no fine-tuning — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)
- Online bin packing (excess bins over the L2 bound, FunSearch vs best fit): OR1 5.30 vs 5.81 %, OR2 4.19 vs 6.06 %, OR3 3.11 vs 5.37 %, OR4 2.47 vs 4.94 %, Weibull 5k 0.68 vs 3.98 %, Weibull 10k 0.32 vs 3.90 %, Weibull 100k 0.03 vs 3.79 %. The baseline is a fixed hand-made heuristic — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)
- Cap set: size 512 in dimension 8. Only 4 of 140 experiments reached it, so outcomes have high variance across repeats — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)
- Code: https://github.com/google-deepmind/funsearch — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)

**EoH, Evolution of Heuristics (verified metadata; venue from prior knowledge)**
- "Evolution of Heuristics: Towards Efficient Automatic Algorithm Design Using Large Language Model", Fei Liu, Xialiang Tong, Mingxuan Yuan, Xi Lin, Fu Luo, Zhenkun Wang, Zhichao Lu, Qingfu Zhang. arXiv:2401.02051 (v1 Jan 2024, v3 Jun 2024). The arXiv page lists no venue. The ICML 2024 (PMLR 235) venue is **[unverified on page; prior knowledge]** — [arXiv](https://arxiv.org/abs/2401.02051)
- Designed object: heuristics for combinatorial optimization. The method evolves natural-language "thoughts" together with code. The abstract claims it beats handcrafted heuristics and FunSearch on three problems, and on online bin packing it beats human baselines "with a low computational budget (in terms of the number of queries to LLMs)". Exact budget numbers were not on the abstract page **[gap]** — [arXiv](https://arxiv.org/abs/2401.02051)

**ReEvo (verified)**
- "ReEvo: Large Language Models as Hyper-Heuristics with Reflective Evolution", Haoran Ye, Jiarui Wang, Zhiguang Cao, Federico Berto, Chuanbo Hua, Haeyeon Kim, Jinkyoo Park, Guojie Song. NeurIPS 2024, arXiv:2402.01145 — [arXiv](https://arxiv.org/abs/2402.01145)
- Budget: "Our experiments limit the number of heuristic evaluations to 100 shots". The paper states that language hyper-heuristics need "less than 100 heuristic evaluations". With GPT-3.5-turbo it costs about $0.0003 per LLM call and about 5 minutes to evolve a strong heuristic — [arXiv HTML](https://arxiv.org/html/2402.01145)
- Versus EoH on GLS for TSP: optimality gap 0.025 % (EoH) vs 0.000 % (KGLS-ReEvo) on TSP100, and 0.338 % vs 0.216 % on TSP200 — [arXiv HTML](https://arxiv.org/html/2402.01145)
- Stated limitations: tested only up to 100 evaluations, and results "do not necessarily scale up". Reflection needs capable LLMs; many open-source LLMs give no significant gain from it. The authors argue methods should be benchmarked by number of heuristic evaluations, not by LLM queries — [arXiv HTML](https://arxiv.org/html/2402.01145)
- Project page: https://ai4co.github.io/reevo — [arXiv HTML](https://arxiv.org/html/2402.01145)

**LLaMEA and follow-ups (verified metadata)**
- "LLaMEA: A Large Language Model Evolutionary Algorithm for Automatically Generating Metaheuristics", Niki van Stein and Thomas Bäck. arXiv:2405.20132 (v1 May 2024, v4 Jan 2025), accepted at IEEE TEVC — [arXiv](https://arxiv.org/abs/2405.20132)
- Designed object: a complete black-box optimizer (a Python class) generated and mutated by a GPT model inside an evolutionary loop, using runtime feedback. The generated algorithms beat CMA-ES and DE on 5-D BBOB and are "competitive" on 10-D and 20-D instances that were not used during generation. This is a small but real piece of evidence that results transfer to settings not seen during search. The number of LLM-generated candidates was not on the abstract page. I recall about 100 LLM iterations with a (1+1) elitist strategy **[unverified]** — [arXiv](https://arxiv.org/abs/2405.20132)
- LLaMEA-HPO (arXiv:2410.16309) adds SMAC hyper-parameter tuning in the loop, so the LLM designs structure and SMAC tunes numbers. The authors note that "using an LLM to only perform hyper-parameter tuning is very costly". Tested on online bin packing, black-box optimization and TSP — [arXiv](https://arxiv.org/html/2410.16309v1)
- BLADE (arXiv:2504.20183): a benchmark suite for LLM-driven automated algorithm design in continuous black-box optimization (MA-BBOB, SBOX-COST, …) — [arXiv](https://arxiv.org/pdf/2504.20183)
- LLaMEA-BO (arXiv:2505.21034): generates Bayesian optimization algorithms, evaluated on Bayesmark and synthetic tasks — [arXiv](https://arxiv.org/pdf/2505.21034)

**AlphaEvolve (verified metadata)**
- "AlphaEvolve: A coding agent for scientific and algorithmic discovery", Alexander Novikov, Ngân Vũ, Marvin Eisenberger, Emilien Dupont, … Matej Balog (18 authors). arXiv:2506.13131, 16 Jun 2025 — [arXiv](https://arxiv.org/abs/2506.13131)
- An evolutionary coding agent that edits code directly using feedback from one or more evaluators. Results include multiplying two 4×4 complex matrices with 48 scalar multiplications (the first improvement in this setting in 56 years over Strassen), a better data-center scheduling algorithm deployed at Google, a circuit simplification, and faster training of its own LLM. No official open code was linked. I could not confirm on the abstract page the "evaluation cascade" (cheap tests first) or the 0.7 % recovered-compute figure for scheduling **[unverified]** — [arXiv](https://arxiv.org/abs/2506.13131)

**ELM, Evolution through Large Models (verified)**
- "Evolution through Large Models", Joel Lehman, Jonathan Gordon, Shawn Jain, Kamal Ndousse, Cathy Yeh, Kenneth O. Stanley. arXiv:2206.08896, June 2022 — [arXiv](https://arxiv.org/abs/2206.08896)
- A code LLM trained on code diffs serves as the mutation operator in genetic programming, combined with MAP-Elites, in Sodarace (programs that output walking robots). It generated "hundreds of thousands of functional examples of Python programs" — [arXiv](https://arxiv.org/abs/2206.08896)
- Relevance: this is the ancestor of "LLM as mutation operator". It concerns *what* a mutation does, not *which* operator to pick.

**Eureka, the RL analogue (verified)**
- "Eureka: Human-Level Reward Design via Coding Large Language Models", Yecheng Jason Ma, William Liang, Guanzhi Wang, De-An Huang, Osbert Bastani, Dinesh Jayaraman, Yuke Zhu, Linxi Fan, Anima Anandkumar. ICLR 2024, arXiv:2310.12931 — [arXiv](https://arxiv.org/abs/2310.12931)
- Search: K = 16 reward samples per iteration, 5 iterations, and 5 independent restarts per environment. That is about 80 reward candidates per run and about 400 per environment. The page text read "55 iterations", which looks like a typo or extraction error for 5 × 5; check against the PDF before citing — [arXiv HTML](https://arxiv.org/html/2310.12931)
- Each candidate is scored by a *full* PPO training in IsaacGym (GPU-parallel); no shortened proxy run is described. "Reward reflection" feeds intermediate training statistics back to the LLM. Each final reward gets 5 independent PPO runs — [arXiv HTML](https://arxiv.org/html/2310.12931)
- Result: beats human-expert rewards on 83 % of 29 environments, with an average normalized improvement of 52 %. Code: https://eureka-research.github.io/ — [arXiv](https://arxiv.org/abs/2310.12931)
- Caveat: selection and reporting use the same fitness F. Performance drops with GPT-3.5. Reward quality is tied to RL hyperparameters that were tuned for the human rewards — [arXiv HTML](https://arxiv.org/html/2310.12931)

**LLaMoCo (verified metadata)**
- "LLaMoCo: Instruction Tuning of Large Language Models for Optimization Code Generation", Zeyuan Ma, Hongshu Guo, Jiacheng Chen, Guojun Peng, Zhiguang Cao, Yining Ma, Yue-Jiao Gong. arXiv:2403.01131 (Mar 2024); no venue on the page. It fine-tunes an LLM (CodeGen 350M) to write optimizer code from a problem description, and reports beating GPT-4 Turbo. This is a one-shot generator of optimizers, not a run-time control policy — [arXiv](https://arxiv.org/abs/2403.01131)

### Inferences
- Even the low end of the field (ReEvo's 100 evaluations, Eureka's about 80 RL trainings per run plus restarts) assumes each evaluation takes minutes or one GPU-parallel training. Here one evaluation is 3–25 CPU-h per seed.
- Comparisons are almost always against fixed hand-made heuristics (best fit, GLS, handcrafted ACO) or against other LLM methods. LLaMEA's baselines (CMA-ES, DE) are hand-designed adaptive algorithms in the general sense, but no paper read here compares an LLM-written *operator-selection rule* with PM, AP, MAB or Q-learning AOS.

### Gaps
- Exact EoH budgets (population size, generations, evaluations). The paper's experimental section was not read.
- LLaMEA's exact budget and its dollar cost per run.
- AlphaEvolve compute scale and evaluation cascade: not on the abstract page. Read the white paper.

## Q2. LLM-designed AOS, parameter control or MetaBBO policies specifically (2024–2026)

### Takeaway
Two kinds of work exist and are worth separating. (a) **LLM-in-the-loop AOS**: the LLM is queried online during each run to choose operators or parameters (LAOS, LLM-guided DE, LLMDE, LLM-SAEA). (b) **LLM-designed rules or operators found offline**: the LLM writes code that is then frozen (LLM-Meta-SR selection operators, LLM-generated DE mutation strategies, the LLM step-size study for the (1+1)-ES, READY's reward discovery for MetaBBO). Both are mostly preprints on cheap benchmarks such as BBOB, TSP or FJSP. I found **no** published work where an LLM designs a stateful operator-selection policy and tests it against strong adaptive baselines in an expensive neuroevolution or RL setting.

### Cited Findings
- **LAOS** (Zhang & Yi, 2025): "Large Language Model-Driven Adaptive Operator Selection for Evolutionary Algorithms". The LLM makes the AOS decisions, prompted with search state (progress, best fitness, diversity) and operator credit. There is a ResearchGate entry and a Harbin Institute of Technology page. The GECCO 2025 venue and all result numbers are **[unverified]** — [ResearchGate](https://www.researchgate.net/publication/393651522_LAOS_Large_Language_Model-Driven_Adaptive_Operator_Selection_for_Evolutionary_Algorithms); [HIT](https://scholar.hit.edu.cn/en/publications/laos-large-language-model-driven-adaptive-operator-selection-for-/)
- TIDE (arXiv:2601.21239) cites [Zhang and Yi, 2025] as an early adaptive mechanism for LLM-based optimization, "where inference incurs substantial cost". It lists PM and AP as the classical roots — [arXiv](https://arxiv.org/pdf/2601.21239)
- **DEAL** (dual-pool EA with LLM-driven AOS, TSP) argues that a single population asks the LLM to resolve conflicting exploration and exploitation goals. Only a secondary aggregator was found **[unverified]** — [ScholarBro](https://mail.scholarbro.com/p/22827-deal-dual-pool-evolutionary-algorithm-with-llm-driven-adaptive-operat)
- **LLM4EO** (Liao, Qiu, Chen, Li; arXiv:2511.16485): LLM-driven online operator *design* and refinement during evolution for flexible job-shop scheduling — [arXiv](https://arxiv.org/abs/2511.16485)
- **LLM-Meta-SR** (arXiv:2505.18602): an LLM evolves *selection* operators for symbolic-regression GP, scoring each candidate by running the GP on several meta-training datasets. The authors report the discovered operators beat human-designed ones on unseen datasets — [arXiv](https://arxiv.org/html/2505.18602)
- LLM-generated DE mutation strategies with a performance-feedback loop beat classical DE operators on BBOB 30-D/40-D (30 runs). Only an aggregator was found **[unverified]** — [ScholarBro](https://mail.scholarbro.com/p/23008-learning-differential-evolution-mutation-strategies-via-performance-dr)
- LLM-guided DE in which the LLM chooses the next mutation and crossover combination from the search stage and past performance. This is a GitHub repository (BBOB + PV diode), not a peer-reviewed paper — [GitHub](https://github.com/javiergalvisML-LLM/llm-guided-de-diode-optimization-ssci2027)
- LLMDE (arXiv:2609.16846): an LLM periodically reads population metrics and assigns mutation strategies and control parameters (portfolio optimization) — [arXiv](https://arxiv.org/pdf/2609.16846)
- LLM-SAEA (arXiv:2507.02892): LLMs do online configuration of surrogate-assisted EAs, with one LLM acting as a scoring expert — [arXiv](https://arxiv.org/pdf/2507.02892)
- An LLM-designed step-size adaptation for the (1+1)-ES was "competitive with established methods ... such as the One-Fifth rule", roughly a tie and not a win — [arXiv 2408.02451](https://arxiv.org/html/2408.02451)
- READY (arXiv:2601.21847): uses an LLM to discover the *reward* for MetaBBO meta-policies (RL-learned controllers), not the policy itself — [arXiv](https://arxiv.org/html/2601.21847)
- Background on non-LLM stateful controllers that an LLM-designed rule would have to beat: MetaBBO AOS with Q-tables over 3 operators, and MLP Q-networks over mutation operators — [MetaBBO survey arXiv:2411.00625](https://arxiv.org/html/2411.00625v2). DDQN mutation-strategy selection per parent in DE, trained offline on benchmark functions (Sharma, Komninos, López-Ibáñez, Kazakov, GECCO 2019) — [PDF](https://lopez-ibanez.eu/doc/ShaKomLopKaz2019gecco.pdf). State information in parameter control gives much better policies in rarely visited states on LeadingOnes (Covini, Antipov, Doerr, FOGA 2025, non-LLM) — [arXiv](https://arxiv.org/abs/2507.08368)
- A hybrid LLM plus gradient-free control-policy synthesis lets the LLM propose structure while an optimizer tunes numeric gains. The motivation given is that LLMs struggle to set numeric constants — [arXiv 2510.00373](https://arxiv.org/html/2510.00373)
- A 2025 survey of LLM-driven meta-optimizers covers algorithm generation, dynamic selection, parameter configuration and mutation control — [Springer AI Review](https://link.springer.com/article/10.1007/s10462-025-11470-w)

### Inferences
- **LLM-in-the-loop AOS** (one LLM call per decision or per generation) does not fit this thesis. 1000–7500 generations per run × about 10 seeds × arms × robots means 10^5–10^6 LLM calls. It is also non-deterministic, which breaks the bit-exact checkpoint and resume guarantees the project relies on, and hard to reproduce.
- **Offline LLM-designed rules** (FunSearch/EoH style: the LLM writes `select(state) -> probs`, the rule is frozen and compiled into the C++ selector) are compatible with the project's reproducibility. The bottleneck is the cost of evaluating each candidate rule (see Q3).
- The LLaMEA-HPO and 2510.00373 findings suggest splitting the work: the LLM writes the rule's structure, and Optuna or SMAC tunes its constants. The project already has Optuna tooling.

### Gaps
- No primary source verified for LAOS, DEAL or the LLM-generated DE-strategy paper (numbers and venues unknown).
- No study found comparing an LLM-designed AOS rule with PM, AP, FRRMAB or DDQN AOS under matched budgets.

## Q3. Feasibility under expensive evaluation: proxies used, and evidence of proxy-to-full transfer

### Takeaway
Published LLM-design work handles cost by keeping evaluations cheap (minutes on CPU, or GPU-parallel simulators). Methods aimed at expensive evaluation appeared in 2026: racing or successive halving over instances (AdaEva), bi-fidelity filtering (BiFE), LLM-generated proxy evaluators (Janus), surrogate-guided search (DGS), and an LLM-as-judge ranking with no execution at all (AutoSG). Evidence that proxies transfer is thin. The strongest numeric claim found is Janus: 99 % of the baseline's final improvement with 59.1 % fewer real evaluations. For this thesis, even a ReEvo-sized budget of 100 candidate rules is very costly at full fidelity.

### Cited Findings
- **AdaEva** (Tai Nguyen, Fei Liu, Phong Le, Carola Doerr, Nguyen Dang; arXiv:2610.03896, Oct 2026): evaluates candidates on growing subsets of instances and drops weak ones, either by successive halving (AdaEva-S) or statistical racing (AdaEva-R). It is a drop-in for three LLM4AD frameworks. The abstract claims better search efficiency, anytime performance and held-out generalization than fixed partial evaluation. No numbers were on the abstract page — [arXiv](https://arxiv.org/abs/2610.03896)
- **Janus** (Ximeng Liu et al.; arXiv:2608.08189, Aug 2026): the LLM co-evolves proxy evaluator programs, calibrated against real outcomes. Proxies only *prioritize* candidates, and every candidate is validated by real evaluation before entering the population. On five design tasks it reaches 99 % of the baseline's final improvement with 59.1 % fewer real evaluations on average — [arXiv](https://arxiv.org/abs/2608.08189)
- **BiFE** (arXiv:2609.36735): a cheap surrogate filters candidates, and the expensive MILP solver checks only the surviving elite. The authors note "a perfect surrogate is usually unattainable" — [arXiv](https://arxiv.org/pdf/2609.36735)
- **DGS** (arXiv:2607.13911): a transition surrogate and a utility surrogate with uncertainty-aware acquisition decide where to spend LLM queries and evaluations — [arXiv](https://arxiv.org/html/2607.13911v1)
- **AutoSG** (arXiv:2605.25658): an Elo-style LLM-as-judge ranks solvers without running them, aimed at expensive optimization — [arXiv](https://arxiv.org/pdf/2605.25658)
- **LLM-based evaluation planning** (arXiv:2610.24855): an LLM chooses which candidate–objective pairs get high-fidelity evaluation — [arXiv](https://arxiv.org/html/2610.24855)
- Transfer evidence in the classic papers: LLaMEA designed on 5-D BBOB stays competitive on unseen 10-D and 20-D — [arXiv](https://arxiv.org/abs/2405.20132). LLM-Meta-SR operators beat human ones on unseen datasets — [arXiv](https://arxiv.org/html/2505.18602). ReEvo warns its 100-evaluation results "do not necessarily scale up" — [arXiv HTML](https://arxiv.org/html/2402.01145)
- Eureka used *full* RL trainings as evaluations (GPU-parallel IsaacGym) and no shortened proxy — [arXiv HTML](https://arxiv.org/html/2310.12931)

### Inferences
- **Cost at full fidelity**: runs take 3–25 CPU-h. One candidate rule scored on 3 robots × 3 seeds is about 9 runs, or 30–200 CPU-h. 100 candidates (ReEvo scale) would cost 3,000–20,000 CPU-h before confirmation. At pop 20 × 7500 gens, Walker runs take about 9–11 h each. That is feasible on mullo/xi only with heavy proxies; Eureka- or FunSearch-scale budgets are not.
- **Possible proxies** (all need a transfer check written before launching):
  - shorter runs (e.g. g300 instead of g1000/7500);
  - fewer seeds plus racing (AdaEva-R);
  - the cheapest robot (the pendulum, about 0.5–5 h) as a filter, then Hopper and Walker for survivors (BiFE-style);
  - "replay" proxies that score a rule offline on logged `ops.csv` credit traces from existing runs (a near-zero-cost filter, but it cannot capture the rule's feedback on the search).
- **Warning from the project's own data**: CLAUDE.md records that the held-out probe curve correlated about 0.10 with the final exam at g1000. The earlier Optuna, chosen with 3 seeds, did not hold up with 40 seeds (winner's curse). Short-run proxies are therefore known to be unreliable here, and any LLM search that selects on them faces the same winner's curse as Optuna, made worse by hundreds of candidates.
- A realistic design: the LLM writes about 20–50 candidate rules (structure only). Each is filtered on the pendulum at reduced budget, with constants tuned by Optuna. The top 3–5 are raced on the robots with more seeds, and the winner is confirmed on fresh seeds against `mw_ranklin_e2` and against Optuna-tuned fixed rates. The cost is still in the thousands of CPU-h; its main appeal is interpretability (a readable rule), not cheapness.

### Gaps
- No quantitative study of proxy-to-full rank correlation for LLM-designed rules in neuroevolution or RL.
- The AdaEva, BiFE and DGS numeric results were not read (only abstracts/snippets).

## Q4. Reproducibility and criticisms

### Takeaway
Code is available for FunSearch, ReEvo (project page) and Eureka. LLaMEA, EoH and BLADE have public code according to the community, but this was not verified on their pages. AlphaEvolve has no official code. The main criticisms: very high variance across repeats (FunSearch cap set 4/140), heavy dependence on the LLM used (ReEvo, Eureka degrade with weaker models), selection on the same metric that is reported (Eureka), benchmarks that are cheap and saturate, and few comparisons against strong adaptive baselines. Ablations suggest much of the gain comes from the evolutionary search wrapped around the LLM.

### Cited Findings
- FunSearch code: https://github.com/google-deepmind/funsearch. The 8-D cap set result was reached in 4 of 140 experiments — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC10794145/)
- ReEvo: reflection needs strong LLMs, open-source LLMs often show no significant gain, and results are validated only up to 100 evaluations — [arXiv HTML](https://arxiv.org/html/2402.01145)
- Eureka: weaker with GPT-3.5; RL hyperparameters were tuned for human rewards; the baseline comparison (L2R) involves human-built templates — [arXiv HTML](https://arxiv.org/html/2310.12931); code at https://eureka-research.github.io/ — [arXiv](https://arxiv.org/abs/2310.12931)
- "Understanding the Importance of Evolutionary Search in Automated Heuristic Design with Large Language Models", Rui Zhang, Fei Liu, Xi Lin, Zhenkun Wang, Zhichao Lu, Qingfu Zhang; PPSN 2024, arXiv:2407.10873. It reports experiments supporting the role of the evolutionary search framework and open-sources the benchmark. Specific numbers were not read — [arXiv](https://arxiv.org/abs/2407.10873)
- AlphaEvolve: CC BY-NC-ND paper, no official repository linked — [arXiv](https://arxiv.org/abs/2506.13131)
- LLaMEA-HPO: using an LLM only for numeric tuning is costly, so SMAC is added — [arXiv](https://arxiv.org/html/2410.16309v1)
- The (1+1)-ES LLM step-size rules only matched the one-fifth rule — [arXiv](https://arxiv.org/html/2408.02451)

### Inferences
- For a thesis, an LLM-designed rule is defensible only if it is frozen as code, versioned, and evaluated with the same protocol as the bandits (paired seeds, fresh confirmation seeds, CI on ratios). It must be compared against the best stateless AOS (`mw_ranklin_e2`) and against Optuna-tuned fixed rates, not only against 1/11.
- Given the project's experience (pop 20 × 11 operators gives about 19 children per generation, so credit is very noisy), the bottleneck may be the signal, not the rule's form. An LLM can write many forms but cannot create information that is not in the state features. This supports a low, capped budget for an LLM search, run as one candidate family next to the standard stateful methods (DDQN/PPO between runs, tabular RL), not as the main bet.

### Gaps
- Not verified: the LLaMEA GitHub repository, the EoH/LLM4AD platform repository, the BLADE code, and any published critique paper specific to LLM-designed AOS.
- No independent reproduction of LAOS or the DE-strategy work was found.
