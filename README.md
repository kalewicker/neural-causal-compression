# Neural causal compression

Which parts of a neuron's history must a cheaper model retain to preserve
future learning? [Research plan](PLAN.md) · [Reproduction](REPRODUCE.md)

## E01 and E02 A1 · Historical development evidence

**Full blockade still produced one extra spike in each reference cell
after electrical refinement. All three reductions missed both changes.**
This establishes a discrepancy on two fixed histories. Its prevalence and
consequence for learning remain unknown.

Somatic spike counts in [132,180) ms, sham → 100% g1 conductance removal
at 134 ms for 30 ms. These counts held at 0.05, 0.025 and 0.0125 ms.

| Model | Cell 1 | Cell 3 |
|---|---:|---:|
| Hay reference | 4 → 5 | 1 → 2 |
| Pop19 | 4 → 4 | 1 → 1 |
| Joint19 | 3 → 3 | 1 → 1 |
| Blend75 | 3 → 3 | 1 → 1 |

Full own-current substitution gave the same count changes. The strongest
counterexample to generalizing the finding is cell 1 at 50% conductance
removal. Its fifth spike at 153.85 ms appeared only at 0.05 ms. The last
spike at 0.0125 ms was the fourth at 149.4625 ms. No 159 ms control changed
counts. No scheduled trial spiked in [180,248] ms despite the second drive.
The 134 ms onset preceded firing. The detector was somatic APCount at
−10 mV. Cell indices 0 and 2 selected morphologies 1 and 3.

### Checks and decision

* [Archive coverage](coverage.json) passed the historical validator for
  1,212 records. The ten archived initial windows matched the plan within
  0.005 ms. [Environment](environment.json) records the four ZIP hashes,
  inherited inputs, compiler, model revision and build. This coverage
  check uses the archived decomposition table.
* [Fresh original-step replay](coarse.json) reproduced all 72 spike arrays
  exactly. Maximum absolute differences were 3.41e−9 mV for somatic voltage
  and 2.56e−11 nA for grouped current. Two repeats after unrelated clamped
  trials in fresh workers matched all non-runtime fields for the selected
  [cell 3](compat-3.json) and [cell 1](compat-1.json) records.
* All [216 planned trials](manifest.csv) completed. The [medium](medium.json)
  and [fine](fine.json) runs regenerated own-current waveforms at each step.
  Pre-onset soma and grouped current differences were zero. Physical dose
  error was at most 2.23e−16 µS. Active times describe first and last
  nonzero samples. Summed trial-loop time was 230.54 s.
* [61 of 64 contrasts](convergence.json) passed at 0.025 versus 0.0125 ms.
  Require unchanged counts in each arm and window and ordinal shifts ≤0.2 ms.
  Each time list gives coarser sham, coarser intervention, finer sham, finer
  intervention. Three cell 1 contrasts needed [extra refinement](extra-reference-c1-dt0.0125-sham.json).
  Full conductance, full own and half own shifted by 0.225, 0.200000000068
  and 0.2125 ms respectively. We retained the borderline clock discrepancy.
  At 0.00625 versus 0.0125 ms they passed with shifts of 0.125, 0.100 and
  0.100 ms. Four extra trajectories took 38.92 summed loop seconds. Recorded
  crossings agreed with APCount within one step and active samples ran from
  134.00625 through 164 ms. All 64 contrasts now meet the provisional rule.
* **Interrupted analysis.** After saving the extra sham and full conductance
  trace, validation rejected an invalid in-memory sham spike vector. The
  historical runner exposes a NumPy view of a reusable NEURON vector.
  Analysis resumed from the saved files with owned arrays and simulated
  only the two outstanding arms. No trajectory was replaced. The base
  batches saved each trial before advancing and scored from disk.
* The inherited P14 [readout](p14_read.json) and [joint](p14_joint.json)
  adaptive sham runs at seed 81100 both gave 6, 5, 0 spikes with different
  final weights. The [P25 reference sham](compat-circuit.json) at seed
  105610 gave 5, 5, 2 spikes in six bouts. These are compatibility checks
  under the Phase 26 environment. Original P14/P25 environments and raw
  comparators were unavailable.

The 64 contrasts share shams and two historical inputs. They cannot supply
a population uncertainty interval. Chemical feedback remained at 1 ms in
the reductions. The free-run records lack a direct calcium endpoint.

## E02 A2 · Chemical feedback sensitivity

**Faster feedback did not restore the missing spike.** All 36 fresh traces
completed under the [fixed protocol](A2.md). The 12 baseline trajectories
reproduced every non-runtime field of A1 exactly before faster updates ran.
The adapter tests passed, including edge ownership and the calcium derivative.
No trials failed or were retried. Total measured trial-loop time was 11.14 s.

Initial counts below are sham → full 134 ms block at a fixed 0.0125 ms
electrical step. The native A1 reference changed from 4 → 5 in cell 1
and 1 → 2 in cell 3. All 18 reduced-model contrasts therefore missed the
reference effect by one spike. The delayed window was silent throughout.

| Reduction | Cell | 1 ms | 0.5 ms | 0.25 ms |
|---|---:|---:|---:|---:|
| Pop19 | 1 | 4 → 4 | 4 → 4 | 4 → 4 |
| Joint19 | 1 | 3 → 3 | 3 → 3 | 3 → 3 |
| Blend75 | 1 | 3 → 3 | 3 → 3 | 3 → 3 |
| Pop19 | 3 | 1 → 1 | 1 → 1 | 1 → 1 |
| Joint19 | 3 | 1 → 1 | 1 → 1 | 1 → 1 |
| Blend75 | 3 | 1 → 1 | 1 → 1 | 1 → 1 |

Only the fourth Pop19 cell 1 sham spike moved, from 150.7125 to
150.725 ms. Both faster cadences agreed on every spike time in all six
pairs. A second detector recovered all 78 events from the stored −10 mV
upward crossings. Predicted SK calcium and somatic voltage changed in all
12 arms at each refinement. From 0.5 to 0.25 ms the largest within-trace
RMS differences were 3.72e−7 mM across common SK node samples and
0.00223 mV across soma samples. These are changes between cadences,
not errors against the teacher. [Per-pair data and trace digests](results/a2/pairs.json)

The result weakens the explanation that updating the frozen reservoir too
slowly accounts for the discrepancy on these two inputs. It leaves open
errors in the fitted chemistry, other electrical dynamics and their
interaction. The protocol retains the historical one-tick offset between
nominal boundaries and node sampling. There is no independent evidence
here about learning, prevalence or a continuous-time limit.

### Next decision

E02 A3 starts with the 148-trajectory reference and Pop19 onset × dose
grid. Estimate about 502 summed loop seconds at 0.0125 ms before overhead
and refinement. Check whether the extra spike spans neighboring settings
and preserve count losses. Refine only neighboring settings with different
outcomes. No A3 trials, model fitting or learning tournament have started.
