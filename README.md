# Neural causal compression

Which parts of a neuron's history must a cheaper model retain to preserve
future learning? [Research plan](PLAN.md) · [Reproduction](REPRODUCE.md)

Latest milestone · [E06-D11 previous cue exchange](results/e06/d11.md) · [E06-D10 matched port pairs](results/e06/d10.md) · [E06-P03 teacher learning](results/e06/p03.md) · [E06-D09 stress panel](results/e06/d09.md) · [E06-D08 autonomous calcium](results/e06/d08.md) · [E06-D07 SK timing](results/e06/d07.md) · [E06-D06 somatic SK](results/e06/d06.md) · [E06-D05 spatial calcium](results/e06/d05.md) · [E06-D04 calcium transfer](results/e06/d04.md)

Earlier results · [E06-D03 matched arrivals](results/e06/d03.md) · [E06-D02 recurrence timing](results/e06/d02.md) · [E06-D01 matched responses](results/e06/d01.md) · [E06-P02 recruitment](results/e06/p02.md) · [E06 teacher pilot](#e06--teacher-pilot) · [E05 mechanical panel](#e05--mechanical-panel)

[E04 CPU costs](#e04--matched-cpu-costs) · [E03 adapter verification](#e03--adapter-verification) · [A3 transition map](#e02-a3--transition-map)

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

## E02 A3 · Transition map

**The extra spike occupies several neighboring settings in both reference
cells.** Pop19 missed every gain on the Phase 26 grid. Its response changed
on a different drive, which limits how broadly this finding applies.

![Sampled onset and dose settings for reference and Pop19 in each cell](results/a3/transition.png)

Circles show the 36 scheduled settings per cell and model. Diamonds show
a single refinement of adjacent settings with different counts. The
denominators exclude those selected midpoints. The axes show actual
onset times and the fraction of the targeted g1 conductance removed.

| Historical input | Reference gains | Pop19 gains | Last gain → next unchanged onset at 75% and 100% |
|---|---:|---:|---|
| Cell 1 | 6/36 | 0/36 | 135 → 136 ms |
| Cell 3 | 10/36 | 0/36 | 142 → 144 ms |

At 134 ms, both reference cells gained one spike at 62.5% removal and
neither gained at 50%. All 12 reference midpoint probes gained one spike.
All corresponding Pop19 midpoints kept their sham count. These brackets
describe adjacent samples. They do not establish a unique threshold or
exclude changes between unchanged endpoints. Only the A1 subset underwent
electrical refinement. Near-boundary settings may move with timestep.

### What the controls changed

* At 134 ms, shortening full g1 removal to 3 ms still changed cell 1
  from 4 to 5. Full 30 ms removal of neighboring g0 did too. Neither
  control added a spike in cell 3. Neither model changed counts for
  either control at 144 or 159 ms. A cell 1 gain alone cannot identify
  a specific requirement for sustained g1 removal.
* With release fixed at 164 ms, the reference gained a spike in both
  cells at 130 and 134 ms and neither at 144 or 159 ms. Pop19 never
  gained. The onset pattern persisted when release time was held fixed.
* Under the Phase 25 free drive with a 148 ms pulse, cell 1 gained one
  spike in both models (reference 4 → 5, Pop19 3 → 4). Their terminal
  intervention spikes were 172.5 and 164.575 ms respectively. Equal
  count effects coexist with different spike trains. In cell 3 only
  the reference gained (1 → 2). The 171 ms pulse changed no counts.
  This used Phase 25 drive knots through 248 ms and the A3 intervention.

### New paired inputs

We independently varied soma and dendrite amplitudes within ±5% and
shifted the whole stimulus by an integer −2 to +2 ms. The pulse stayed
at 134 ms. Each cell had eight independent inputs shared across models
and doses. [Screen data](results/a3/screen.csv) · [Dose brackets](results/a3/brackets.csv)

| Cell and model | Gains at 50% | Gains at 75% | Gains at 100% | Median last spike at 100% |
|---|---:|---:|---:|---:|
| Cell 1 reference | 0/8 | 8/8 | 8/8 | 157.14 ms |
| Cell 1 Pop19 | 0/8 | 0/8 | 0/8 | 151.48 ms |
| Cell 3 reference | 0/8 | 8/8 | 8/8 | 145.59 ms |
| Cell 3 Pop19 | 0/8 | 0/8 | 0/8 | 141.14 ms |

Each gain was one spike. Each reference input changed between the sampled
50% and 75% doses. No Pop19 input changed. The paired count-effect gap
(Pop19 minus reference) was −1 on each input at both high doses and zero
at 50%. The descriptive 95% Wilson intervals are 67.6–100% for 8/8 and
0–32.4% for 0/8. The screen supports local repeatability under these
small perturbations. The same eight inputs recur across doses, and this
distribution does not represent a learning task.

### First-spike triggers

All 12 event-triggered trials fired their trigger, with zero unmatched
pairs. At +0.5 ms, cell 3's reference pulse began at 142.2125 ms after
a first spike at 141.7125 ms. A second spike appeared at 145.575 ms.
Pop19 stayed at one spike. Neither +2 nor +5 ms changed counts. Cell 1
showed no gain for any post-spike trigger in either model. The 134 ms
fixed-clock controls under the direct scheduler reproduced all four grid
spike arrays exactly. The density recorder's last active sample was one
tick earlier (163.9875 versus 164 ms). Keep the two schedulers distinct.

### Audit and decision

[Protocol](A3.md) · [Four-arm contrasts](results/a3/effects.csv) ·
[Spike trains and trace hashes](results/a3/records.json) ·
[Drive records](results/a3/drives.json) · [Reproduction](REPRODUCE.md#a3)

All 364 scheduled trajectories completed once (148 grid, 24 refinement,
48 controls and stress, 128 new-input, 16 trigger and clock). They yield
162 paired contrasts using 40 shams. No failures, retries, spike losses
or delayed-window spikes occurred. Summed simulation loops took 656.19 s.
The audit checked 971 spike times against soma crossings. Clamp current
error was below 3.78e−10 nA against half-step interpolation, and maximum
sampled removal error was below 8.89e−16 µS. The eight initial anchors
passed the A1 spike and voltage checks. All 20 overlapping A1 spike
arrays matched. The raw traces remain local.

**Carry cell 3 forward for E14 once a teacher task and event relay are
validated.** Its +0.5 ms case preserves the first spike while changing
the second. Use +2 ms as a nearby no-count-change control. Cell 1 is
useful for testing timing and count together. A3 supports neither a new
sodium population nor a conclusion about learning.

## E03 · Adapter verification

**All 16 sham cases passed.** Each native run matched its stepped and
fresh-process replay runs exactly on the declared outputs. The 48
executions covered 12 single-cell and four legacy 3E/1I circuit cases.
No executions failed or required retries. The eight overlapping E01
shams also matched. These are engineering checks against each model's
own native behavior.

| Model | Single-cell spikes (cells 1, 2, 3) | Circuit spikes (cells 1, 2, 3) | Logged E→E arrivals | Replay boundary (ms) |
|---|---|---|---:|---:|
| Reference | 4, 3, 1 | 5, 5, 2 | 24 | 235 |
| Pop19 | 4, 4, 1 | 6, 5, 1 | 24 | 235 |
| Joint19 | 3, 3, 1 | 6, 4, 1 | 22 | 236 |
| Blend75 | 3, 3, 1 | 5, 5, 1 | 22 | 235 |

Each circuit checkpoint had two pending excitatory arrivals. Replaying
the prefix recovered those arrivals and the complete sequence of 36
weight updates, including subsequent bouts. The separate raw-output
audit checked delivery times from source spikes plus delays and verified
weight continuity. The legacy circuit uses its original local rule.
This does not establish reward learning or transmission-level control.

One metadata test initially assumed a common reservoir shape across
morphologies. Inspection of the pinned fits corrected that assumption.
The three reductions each use 19 electrical nodes per cell. Their
reservoir arrays have 195, 429 and 140 scalar entries for cells 1, 2 and
3 respectively. Cell 3 uses two time constants and seven features,
compared with three and thirteen for cells 1 and 2. These counts cover
only the reservoir array. E04 must also account for filters, solver
state and circuit bookkeeping.

[Protocol, support matrix and units](E03.md) · [Run receipts](results/e03/receipts.json) ·
[Delivery and weight records](results/e03/events.json) · [Reproduction](REPRODUCE.md#e03)

## E04 · Matched CPU costs

**All three reductions exceeded the provisional 2× speed target on the
legacy 3E/1I circuit. None reached it on the 248 ms single-cell episode.**
These are fresh-process, end-to-end medians on an M1 Pro. The reference
and each candidate emitted the same fields within a fixture and mode.
Every worker matched its own E03 baseline on the requested fields.

| Model | Cell 1 lean | Cell 1 diagnostic | Circuit lean | Circuit diagnostic |
|---|---:|---:|---:|---:|
| Reference | 7.58 | 7.60 | 12.33 | 12.37 |
| Pop19 | 4.61 | 4.70 | 2.24 | 2.26 |
| Joint19 | 4.67 | 4.67 | 2.27 | 2.27 |
| Blend75 | 4.64 | 4.71 | 2.27 | 2.26 |

Units are wall seconds per simulated second. Lower is faster.

![End-to-end costs by fixture and output](results/e04/cost.png)

* **Latency.** Process overhead, including imports, cost about 1.04 s
  per trial. The reduced cell loops took about 0.07 s. For the circuit,
  NEURON advance fell from roughly 7.8 s to 0.43 s per episode while other
  loop work rose from about 0.09 s to 0.24 s. Test process reuse with
  state-isolation checks before optimizing short runs. Lean circuit output
  retained internal history buffers, so smaller payloads saved little time.
* **Throughput.** Two workers delivered 1.92–1.97× and four delivered
  3.67–3.86× the one-worker rate. Use four workers for independent jobs
  of these sizes on this machine. At the observed medians, 100 episodes
  of each of the 16 configurations would take about 70 minutes serially
  or 19 minutes at four workers. These are projections for a fixed mix.
* **State.** The three excitatory cells had 18,417 listed voltage,
  gate and chemical scalars in the reference and 1,356 in each reduction.
  The reduced circuit retained 683,072 additional bytes of recorder
  vectors for reservoir inputs. A smaller dynamical state did not produce
  a proportional reduction in observed process memory.
* **Resources.** The 16 GiB host stayed on AC power with low power mode
  off. The largest individual worker RSS was 187.7 MiB. This does not
  establish a 50% memory saving at matched throughput. Historical fitting
  overhead is unknown. Circuit savings of 8.25–8.29 s per run alone
  cannot establish how many repetitions repay fitting costs.
* **Coverage.** 288 batches took 781.7 s including system checks and
  orchestration. All 112 warmup and 560 timed executions passed with
  no retries. The separate inventory initially mishandled the shared
  calcium concentration and the absent reference reservoir recorder.
  The corrected inventory counts intracellular calcium once per
  CaDynamics_E2 site and zero bytes for absent recorder vectors.
  No timed runs were replaced.

[Protocol](E04.md) · [Full cost, state and throughput report](results/e04/report.md) ·
[Batch receipts](results/e04/batches.jsonl) · [Reproduction](REPRODUCE.md#e04)

The models are close in cost here. These timings do not resolve E02's
causal discrepancies or establish reward learning.

## E05 · Mechanical panel

**None of the three existing reductions qualifies for mechanical confirmation.**
On the historical 134 ms full g1 block, the reference spike count rose
from 4 to 5 in cell 1 and from 1 to 2 in cell 3. Each reduction predicted
zero change in both cells. This leaves learning utility open.

E05-M01 reserves 120 fresh input histories across the two cells. Each
cell has 4 pilot, 8 selection, 40 confirmation and 8 exploratory transfer
histories. Transfer varies relative timing across input ports. No fresh
simulations have run. The 1,920 scheduled and 960 conditional slots need
a validated intervention adapter and a separate execution lock.

For confirmation, each cell needs at least 29 nonzero teacher responses
with zero count-change errors under the 40-history budget. A false change
on any teacher-null history fails the gate. Late g1 and apical SK effects
are secondary checks.

## E06 · Teacher pilot

**The legacy plasticity check passed. The choice task failed before
learning could begin.** All 256 decisions across four paired blocks and
four arms had zero spikes in both outputs. No eligible updates occurred.
The teacher's probability of the correct action stayed at 0.50 in both
acquisition and reversal. E07 and learning sign-off remain blocked.

The short delivery diagnostic confirmed conductance peaks at all four
cue synapses in block zero. A separate warmup check also failed. P02 tested a common background drive and moved the cue sites closer to the soma.

[Design](E06.md) · [Results and limitations](results/e06/report.md) ·
[Reproduction](REPRODUCE.md#e06)

### E06-P02 · Activity screen

The 2.4 nA setting recruited both outputs in all four blocks. Doubling
warmup erased the only observed change in the difference between action
counts. Lower amplitudes left cell 3 silent in at least one action block.
No setting qualified. The 16 learning histories remain unstarted.

[Protocol](E06-P02.md) · [Results](results/e06/p02.md) · [Counts](results/e06/p02.json)

### E06-D01 · Matched cue responses

After a common background trial, only isolated cell 2 distinguished
the cue sites by stable spike count, at 1.8 nA. All three intact circuits
had a qualifying setting, but the two driving cell 3 needed 2.4 nA and
the third qualified only at 1.2 nA. No shared amplitude passed.
E07 remains blocked.

[Protocol](E06-D01.md) · [Matched contrasts](results/e06/d01.md) ·
[Evidence](results/e06/d01.json)

### E06-D02 · Timing of recurrent excitation

Decision-only recurrence reproduced all three intact-positive cell 3
cue counts. Conditioning alone produced none. A fourth cue case
produced warmup-sensitive spikes when conditioning excitation was
removed. E07 remains blocked.

[Protocol](E06-D02.md) · [Results](results/e06/d02.md) · [Evidence](results/e06/d02.json)

### E06-D03 · Matched incoming events

In the relay 1 nexus case, cell 3 stayed silent after conditioning with
recurrence and fired after conditioning without it, even with identical
new excitatory and inhibitory arrivals. This identifies a retained state
effect in one teacher case. Its physical source remains open. No learning
or candidate comparisons were run. E07 remains blocked.

[Protocol](E06-D03.md) · [Results](results/e06/d03.md) · [Evidence](results/e06/d03.json)

### E06-D04 · Reciprocal calcium transfer

Copying cell 3's calcium field across histories reversed firing and
matched the opposite spike count in all eight technical comparisons
of the relay 1 nexus case. No voltage or gate transfer without calcium
reversed firing. The required spatial detail remains open. No reduced
model or learning task was tested. E07 remains blocked.

[Protocol and archive failure](E06-D04.md) · [D04-B results](results/e06/d04.md) ·
[Evidence](results/e06/d04.json)

### E06-D05 · Spatial calcium

Keeping cell 3's soma calcium and apical mean separate reproduced all
16 matched counts for one history pair. The global mean made both
states fire. Copying only the soma reversed firing in 8/8 comparisons,
while copying the apical sites alone reversed 0/8. The teacher still
evolved all 574 calcium sites after reconstruction. E07 remains blocked.

[Protocol](E06-D05.md) · [Results](results/e06/d05.md) · [Evidence](results/e06/d05.json)

### E06-D06 · Somatic SK readout

Changing only the starting calcium signal seen by somatic SK reproduced
all eight firing reversals in the D05 case. Compensating the SK signal
during calcium transfer preserved all eight original firing outcomes.
Counts and first spike times matched, but the second spike shifted by
up to 1.30 ms. No autonomous reduction or learning task was tested.

[Protocol](E06-D06.md) · [Results](results/e06/d06.md) · [Evidence](results/e06/d06.json)

### E06-D07 · Timing of the SK signal

Swapping the somatic SK input for the first 42 ms reproduced the firing
decision in 8/8 cases and missed all three expected second spikes. The
first 60 ms matched all events of the full swap in this one history pair.

[Protocol](E06-D07.md) · [Results](results/e06/d07.md) · [Evidence](results/e06/d07.json)

### E06-D08 · Autonomous calcium

The live two-state calcium model matched cell 3 spike trains on the
anchor and all four fresh pairs. The soma-only variant passed the fresh
pairs but missed the anchor's second spike by 0.30 ms. This compresses
one subsystem. The measured circuit showed no speedup.

[Protocol](E06-D08.md) · [Results](results/e06/d08.md) · [Evidence](results/e06/d08.json)

### E06-D09 · Frozen calcium stress panel

Both variants matched 24/24 live teacher trains across two new graphs
and all 13 later spikes. Only two pairs changed firing versus silence.
The D08 soma-only anchor failure remains. E07 is still blocked.

[Protocol](E06-D09.md) · [Results](results/e06/d09.md) · [Evidence](results/e06/d09.json)

### E06-P03 · Teacher learning with cell-specific drive

Both outputs fired and were sampled in every block and arm. Adaptive
scores were 0.529 in acquisition and 0.505 after reversal. Only one
sampled action changed from frozen across 64 trials. E07 remains blocked.

[Protocol](E06-P03.md) · [Results](results/e06/p03.md) · [Evidence](results/e06/p03.json)

### E06-D10 · Matched port pairs

The preceding cue changed second-trial silence in 2/8 comparisons,
both on graph 60301. The current cue changed silence in 0/8.
The preceding cue changed the decision margin in 3/8 comparisons.
The longer P03 sequence effect remains unresolved.

[Protocol](E06-D10.md) · [Results](results/e06/d10.md) · [Evidence](results/e06/d10.json)

### E06-D11 · Previous cue exchange in full histories

Exchanging the previous port restored firing in 13 of 14 silent
2 → 3 cases. All 18 silence changes across 60 paired comparisons
favored firing after port 3. Ten occurred despite identical previous
decision margins. The mechanism remains open and E07 stays blocked.

[Protocol](E06-D11.md) · [Results](results/e06/d11.md) · [Evidence](results/e06/d11.json)
