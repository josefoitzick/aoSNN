---
name: feedback-effect-size-bar
description: "User's bar for counting an environment as an AOS win: the gain must be LARGE in environment score units, not merely statistically significant; as of 2026-10-29 only dpole_nv counts (popgym_rp4 +0.8 cards is too small). After 3 envs -> move to state-based (contextual) AOS."
metadata:
  type: feedback
---

User (2026-10-29): "siendo honesto diría que todavía solo tenemos 1 [entorno], dado que la diferencia del otro era demasiado baja; la idea es encontrar esa gran diferencia que le dé valor al AOS ... cuando tengamos los 3 entornos definidos, ahí pasaríamos a AOS con estado."

**Why:** The thesis contribution must be visible to a reader in task terms (e.g. dpole_nv +114 steps / +58 %), not just p<0.05 with A12~0.67 and <1 card difference (popgym_rp4). Significance alone does not "give value" to AOS.
**How to apply:** When screening or confirming an environment, report and judge the gap in environment units (steps, cards, return) and relative %, alongside p/A12. Only count an env as "ready" when the gap is large (order of dpole_nv's). popgym_rp4 stays as a secondary/supporting result unless a longer run widens it. Phase plan: (1) 3 envs with large gains -> (2) state-based AOS (contextual selector using lineage.csv features). Related: [[env-screening]], [[screening-round3]], [[exp3-findings]].
