---
name: hidden-cap
description: "Finding 2026-11-01 evening: the config cap max_hidden = 64 binds in long runs (AOS populations reach it ~gen 1100-1300 in dpole_nv/npcp, both methods by gen 1300-2400 in mjidp); what it does to the search, which results are affected, the new --max-hidden flag and the relaunch decision for Campaigns E/F"
metadata:
  type: project
---

**What:** `Config::max_hidden = 64` (config.hpp). `AddNode::apply` returns false once a genome has 64 hidden neurons; the
reproduction loop then draws another operator (`max_operator_tries`), so no child is wasted and no credit is mis-assigned,
but topology growth stops and the search becomes weight/connection tuning on a fixed-size net. `config.txt` did not record
the value (added 2026-11-01); `--max-hidden` CLI flag added the same evening.

**Where it binds (checked on gen.csv, population mean within 1 neuron of the cap):**
- dpole_nv, 1500 gens (Campaign C): AOS champions at the cap in 25/40 runs (population at cap from median gen ~1130);
  static 8/40 (gen ~1240). Fixed neurons 8 (3 inputs x 2 + 2 outputs) -> cap 72.
- npcp1_l1000, 1500 gens (Campaign A): AOS 21/40 (gen ~1110), static 4/40. Cap 70.
- mjidp_p, 5000 gens (Campaign E, interim 26 runs/arm): both arms at the cap in nearly all runs, AOS reaches it at median gen
  ~1300, static ~2370. Cap 76 (mjidp: 84).

**Consequences:** (1) results up to ~gen 1000 in dpole_nv/npcp are clean; the g1500 gap (+165 / +70) was produced while most
AOS populations were already capped, i.e. the AOS reaches the size limit sooner AND keeps improving the weights afterwards:
that is still a legitimate advantage, but the magnitude at 1500+ gens is "with a 64-hidden ceiling" and must be stated.
(2) Campaign F (5000 gens, cap 10 000 steps) and Campaign E (5000 gens) run 3000+ gens inside the capped regime: a long run
with the cap is a different experiment from the one intended ("where does the gap go when nothing stops it"). (3) AOS
champions being systematically larger (round4-survival.md, pomdp-family.md) is consistent: the AOS spends its credit on
add_node/add_conn earlier.

**Decision proposed to the user (2026-11-01 19:00):** relaunch Campaign F on xi with `--max-hidden 512` (needs push, pull,
`cmake --build build` on xi, `scancel`, relaunch with `EXTRA="--max-steps 10000 --max-hidden 512"` / `EXTRA="--max-hidden 512"`),
let Campaign E finish as the "cap 64" record and rerun it with `--max-hidden 512` afterwards. Keep 64 as the default so the
historical campaigns stay reproducible; campaigns pass the flag explicitly.

**Why:** a hard size ceiling confounds any claim about the asymptotic gap. **How to apply:** report the cap with every result
beyond ~1000 gens; for new long campaigns pass `--max-hidden 512`; check `mean_neurons` vs `fixed + max_hidden` in gen.csv
before interpreting late-generation gaps. Related: [[campaign-c-long-runs]], [[campaign-a-npcp-long]], [[mjidp-port]],
[[round4-survival]].
