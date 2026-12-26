# Neural causal compression

## Research plan v2.0 · From detailed neurons to adaptable systems

**Status** — Prospective design after Phases 1–26. The old results remain exploratory evidence. E01–E30 identify proposed experiments, with E01 serving as the first continuation after Phase 26. All new thresholds, resource limits and run counts below are design choices. No new simulations are claimed.

**The question** — How much of a neuron's internal history can we discard before we change what a circuit can learn tomorrow?

Imagine two neurons that fire the same spikes today. Yesterday one experienced a dendritic plateau and the other a train of weak inputs. Tomorrow an identical reward arrives. If their synapses change in opposite directions, their apparent equivalence concealed a memory. The experiment should locate that memory, measure what it buys the circuit, and discover the cheapest way to retain it.

**First decision** — Freeze the existing reductions. Verify the extra spike from Phase 26 and establish a small task on which the detailed circuit learns. Then test whether the spike changes acquisition, retention or sensitivity to intervention. A new sodium population requires evidence that it resolves a repeatable failure worth the cost.

### Execution in brief

| Stage | Main decision | Stop condition |
|---|---|---|
| E01–E05 | Is the disputed event real at the chosen numerical resolution? | Unstable timing blocks an exact spike claim. |
| E06–E10 | Can the teacher learn, and which reductions lose that ability? | A failed control blocks task comparisons. |
| E11–E15 | Does removing a particular distinction cause the loss? | A precise negligible result removes it from this task's priorities. |
| E16–E20 | What state restores the distinction? | No improvement on fresh histories ends this repair attempt. |
| E21–E25 | Can another architecture reproduce the capability more cheaply? | Unmatched exposure or cost blocks an efficiency claim. |
| E26–E30 | Does the result transfer across scale and experience? | Stop at the last affordable validated scale and label extensions separately. |

The stages can overlap. Start E06 while E02 runs. Bring E14 forward once the event and task are verified. Keep E16–E25 contingent on a failure or a credible cheaper alternative.

### Reading guide

| Need | Where to start |
|---|---|
| Resume immediately | Sections 1 and 3, then the checklist in §12 |
| Build the adaptive benchmark | Sections 4–5 |
| Diagnose a failure | Sections 6–7 |
| Compare alternative architectures | Sections 8–9 |
| Decide what counts as success | Sections 2 and 10 |
| Implement the harness or reproduce a result | Sections 11–13 |

## 1. Inherited evidence and what would change the direction

The teacher is the Hay layer 5b pyramidal cell model with the project's synaptic and learning code. The three original reconstructions contain 642, 715 and 887 electrical segments. Artificial plasticity and reward mechanisms are part of the experiment. A successful result is conditional on this teacher, task, intervention set and timescale. It cannot by itself establish biological sufficiency for intelligence.

| Existing evidence | What remains open | Decisive comparison |
|---|---|---|
| P1. Without an NMDA-like current, acquisition fell from 68.6% to 61.9% in the synthetic fixture. Removing every tested mechanism could improve task performance while reducing fidelity. | Is a mechanism needed under several learning rules? | Cross the mechanism with local and externally supplied learning rules in E24. |
| P2. Acquisition was 97.2% for the reference and 96.6% for a surrogate. The compound block changed counts by −1.58 and +0.40 respectively. | Did task saturation conceal the wrong causal sign? | Use an unsaturated acquisition curve and perturb the circuit while it learns. |
| P11–12. Replaying reference inputs failed to remove all excess firing. Intrinsic calibration helped. | Which differences originate inside a neuron and which are amplified by recurrence? | Replace one cell at a time, then the whole excitatory population. Compare replay with autonomous recurrence. |
| P14. Final edge log-weight error fell from 0.02135 to 0.00609 with joint chemistry. Readout-only reached 0.00511 while missing the SK feedback pathway. | Does the apparently better readout hide a later cost? | Compare readout, feedback and their interaction under interference and recovery. |
| P23–26. For the matched plateau, Blend75 reduced cross-current error from Pop19's 0.007191 to 0.000633 nA. All three late candidates missed the additional free-running spike in two cases. | Is that transition reproducible, and does it modify subsequent learning? | E02 verifies the transition. E14 tests its contribution to a circuit. |

### Four questions with independent verdicts

1. **Mechanism.** Can the candidate preserve named physical effects at new doses, locations and times?
2. **Function.** Does the candidate learn, retain and adapt under the same experience distribution? Can it reproduce the *change in learning* caused by an intervention?
3. **Discovery.** Can a cheaper set of state variables or a different learning rule supply the same capability? An improvement over the teacher earns a separate utility claim.
4. **Scaling.** Does the advantage survive a larger circuit, longer history or harder tasks under a fixed resource budget?

The first paper-sized result is a map from a few controlled losses of information to changes in adaptive behavior. A well-bounded negative result can remove a costly mechanism from the next search.

## 2. Experimental contract

### 2.1 Claims and rival explanations

| ID | Testable prediction | Evidence against it |
|---|---|---|
| H1 | The proximal g1 intervention shifts a reproducible spike boundary in the teacher. | The effect moves with the solver or disappears under tiny changes in drive outside the numerical floor. |
| H2 | The missed event changes learning through outgoing synaptic transmission. | Verified removal and restoration have effects contained within the prespecified negligible range on sensitive tasks. |
| H3 | Separate calcium signals for plasticity and SK feedback preserve different adaptive functions. | A single equal-cost signal meets both sets of margins across new histories. |
| H4 | A projected state loses history needed for a future transition. | A flexible predictor using only that state succeeds, or an omitted statistic fails to resolve matched-state divergences. |
| H5 | Richer cellular dynamics reduce the memory or complexity required in the learning rule. | The advantage vanishes when rule state, tuning budget and synaptic cost are matched. |
| H6 | A circuit-level reduction offers a cheaper representation than independent neuron reductions. | At equal total cost the circuit representation loses intervention access, generalization or retention required by its claim. |

### 2.2 Model registry

Pin source, fitted arrays, initial state recipe, supported ports, intervention map, calibration exposure and learning adapter for each entry. Keep historical labels unchanged. Count actual state independently.

| Cohort | Entries | Use |
|---|---|---|
| Reference | Hay L5PCbiophys3 plus versioned circuit and learning wrapper | Anchor and positive control |
| Cheap controls | LIF, adaptive exponential integrate-and-fire (AdEx), P2 surrogate | Separate simple dynamics, adaptation and behavioral imitation |
| Small physical | Compact6, Adaptive9 | Aggressive compression |
| Chemical controls | P14 readout-only, P14 joint | Local memory versus feedback |
| Electrical controls | Fixed13, R21, Passive19 | Compensated soma, relocation, allocation |
| Late candidates | Pop19, Joint19, Blend75 | Baseline, internal loading and active response |

The **first tournament** uses the teacher, AdEx, Compact6, P14 joint, Fixed13, Pop19 and Blend75. The **transition test** uses the teacher, Pop19, Joint19 and Blend75. The remaining entries answer targeted questions. Keep P14 readout-only paired with P14 joint whenever evaluating H3.

A point model lacking a g1 population receives “unsupported” on that physical test. A calibrated substitute is a distinct model with an explicit intervention map. Unsupported tests cannot count toward mechanistic equivalence. A newly attached reward rule, current-to-conductance adapter or chemical estimator gets its own version and cost. If an old executable is unavailable, document it and run the supported contrasts. Do not impersonate a historical model with a new approximation.

### 2.3 Keep evidence separate

- **Historical development.** All eight geometries have influenced hypotheses. Group original cell 1 with 5, cell 2 with 6 and 8, cell 3 with 4 and 7. Use synthetic variants to assess sensitivity to geometry. They contribute no independent biological replicates.
- **Pilot.** Open inputs for debugging, estimating variance, choosing teacher operating ranges and defining margins. Keep every failed teacher task in the ledger.
- **Selection.** New input histories, graph seeds and combinations. Choose at most two challengers per family, freeze parameters and lock the inference procedure.
- **Confirmation.** One evaluation on independently generated histories, unseen stimulus combinations and sequestered reward schedules. Reserve entire generator families for transfer, since a fresh seed alone tests only resampling. Save a signed-off configuration digest before generating outcomes.
- **External test.** A previously unused reconstruction or separately parameterized teacher family is required for claims of morphological or model-family transfer. Report same-family transfer separately. A new solver, diameter perturbation or seed cannot substitute for a new reconstruction.

Each root history and every derived sham, branch, collision pair, ablation and replay belong to one split. If a confirmation result inspires a fix, archive it as a regression case and open a new confirmation set for the revised claim.

### 2.4 Common outcomes

Let T denote teacher, M a candidate, 0 sham and a a mapped intervention. On a common history h compute the following quantities for each endpoint Y.

```text
baseline_gap(h) = Y(M,0,h) - Y(T,0,h)
effect(X,h)     = Y(X,a,h) - Y(X,0,h)
causal_gap(h)   = effect(M,h) - effect(T,h)
```

Store all four raw observations. Report the signed mean, mean absolute paired gap, disagreement direction and an uncertainty interval. A low signed mean can hide cancellation. For traces, compute within-history RMS first. For tiny teacher effects, retain absolute error and mark direction unresolved. Distinguish a stable near-zero effect from an imprecise estimate.

Score validity, output, dynamics, interventions, plasticity, learning, development and scaling separately. An excellent task score with reversed physical effects is eligible for the utility track. A mechanically faithful model that cannot learn remains useful as a simulator.

## 3. Epoch I · Verify the transition and freeze the comparison

### E01 · Historical replay

1. Preserve the three Phase 26 ZIPs and all fitted arrays read-only. Work in a separate tree. Start with the full reference archive and compact code index in §13. Add both raw companions for archive-wide comparison.
2. Reproduce the pinned environment using the historical setup instructions. Record the NEURON build, compiler, native and local mechanism hashes, Python and package versions, machine and thread counts. Use one numerical library thread per worker initially.
3. Read the archived records first. The old validator reports 303 cases per model, 1,212 total, zero missing or invalid. This is a coverage check. A rerun must create fresh outputs. The old script skips existing paths.
4. Recompute the key sham and perturbation records below with a clean results directory that still exposes the fitted inputs. Compare unrounded spikes, dose, actual pulse edges, grouped currents, somatic voltage and pre-pulse differences. Replay twice after unrelated trials to catch residual cell or cache state. Classify departures before any model edits.
5. Reconstruct one P14 readout/joint comparison and one P25 circuit case in their original environments where available. Use these as compatibility tests when bringing the models under one runner. Record missing inputs rather than silently refitting.

#### Timing evidence recovered from the archived traces

Direct inspection of the reference NPZ `spikes` arrays in the full Phase 26 archive gives these times in milliseconds at the original 0.05 ms step. “Own” injects a waveform computed from that model's sham current. g1 is the proximal apical transient sodium source population used in the historical test.

| Cell | 134 ms onset, 30 ms pulse | Recorded somatic spike times (ms) |
|---|---|---|
| 1 | Sham | 135.45, 140.50, 145.15, 149.10 |
| 1 | 50% g1 block | 135.45, 140.65, 145.50, 150.10, 153.85 |
| 1 | 50% own | 135.50, 140.65, 145.55, 150.15 |
| 1 | 100% g1 block | 135.50, 141.40, 146.70, 151.80, 157.60 |
| 1 | 100% own | 135.50, 142.15, 147.45, 152.65, 158.60 |
| 3 | Sham, 50% g1 or 50% own | 141.80 |
| 3 | 100% g1 block | 141.85, 145.85 |
| 3 | 100% own | 141.85, 146.20 |

Both additional spikes occur during the initial stimulus. The pulse begins **before the first recorded spike** and spans firing. The apparent 1,134 ms spike age in the summary encodes the absence of a prior event. Replace the sentinel with a nullable age and a prior-spike flag. Use 159 ms as the late control. Preserve the 210–212 ms second drive and measure it separately.

Cell 1's fourth spike shifted by 2.70 ms under full block. Cell 3's first spike shifted by 0.05 ms. This makes cell 3 a useful first test of event count, and cell 1 a test of count interacting with timing. A fifth spike is an ordinal description. It does not establish that all earlier events retained their identity.

### E02 · Numerical convergence and transition mapping

**Primary endpoint** — Within [132, 180) ms, the paired count change under 100% g1 blockade starting at 134 ms. Secondary endpoints are first-spike latency, ordinal spike times, individual intervals, terminal spike, integrated calcium response where available and count in [180, 248] ms. Keep the full record. Use identical spike detector conventions within each comparison.

#### A1. Fixed historical inputs

| Factor | Levels |
|---|---|
| Cell | 1 and 3, archive indices 0 and 2 |
| Model | Reference, Pop19, Joint19, Blend75 |
| Solver step | 0.05, 0.025, 0.0125 ms |
| Onset | 134 and 159 ms |
| Removal fraction | 0.5 and 1.0 |
| Intervention | Physical conductance, own-current substitution |
| Sham | One shared per cell, model and step after confirming drive identity |

This is **216 trajectories** = 2 × 4 × 3 × (1 + 2 × 2 × 2). The first 72 at 0.05 ms are the E01 reproduction subset. Use the original 248 ms duration, initialization and drive interpolation. Regenerate the own-current waveform at every solver step. Do not reuse a coarse waveform on a fine grid. Keep the historical 1 ms chemical update for this pass.

Provisionally, a resolved anchor requires identical per-window sham and intervention counts at both finest steps, same direction of the contrast, and at most 0.2 ms change for each corresponding spike. Inspect both the delayed and the initial window. For unstable cases, add 0.00625 ms and test event alignment with the input, recorder and solver clocks. If unresolved, label the case numerically ambiguous and retain it for diagnosis. Report the stable subset and full denominator.

#### A2. Independent chemical feedback test

At the settled electrical step, run the three reduced models at 1, 0.5 and 0.25 ms chemical updates. Initially use both cells, sham and 134 ms full block. That is 36 total traces, 24 extra if the 1 ms traces are reusable. The teacher's native integration is the reference.

The historical `SharedReservoir15` uses `exp(-1/tau)` per update. Change it to `exp(-interval_ms/tau_ms)` in the experimental adapter. Pass the interval through `chem14.Features`, including the calcium derivative and all exponential filters. Preserve units of impulse counts and continuous drive, assign each arrival once, and retain causal update order. Verify an isolated exponential, a spike on a bin edge, a constant drive and a one-pulse response. Require the 1 ms adapter to reproduce legacy output before making any comparison.

The fitted reservoir may encode a particular sampling convention. Treat the changed cadence as a sensitivity test until its continuous-time interpretation is justified. If necessary, compare a separate recalibrated version with the same teacher budget. Never label a cadence-dependent change a newly discovered biological effect.

#### A3. Shape of the transition

- Run a development map on the teacher and Pop19 first. Use onsets 130, 132, 134, 136, 140, 144, 148, 152 and 159 ms with fixed 30 ms duration and removal fractions 0.25, 0.50, 0.75 and 1.00. With two cells and one shared sham per cell/model this is 148 trajectories before cache reuse. Retain all count values, including losses. Refine only neighboring grid cells with different outcomes. Do not assume monotonicity.
- Repeat a small prespecified subset with 3 ms pulses and a neighboring g0 control. In a separate arm, hold release fixed to separate onset from duration. Add the contrasting Phase 25 drive family as a historical stress test.
- On new histories, sample somatic and dendritic amplitudes independently within ±5% and onset jitter within ±2 ms. Record the actual delivered current and effective removal. Use an initial eight paired drives per cell for screening. Estimate event probability, timing and boundary location conditionally on each cell.
- Compare a common external clock with a separate experiment that triggers after each model's own first spike (e.g. +0.5, +2 or +5 ms). Report trigger frequency and unmatched triggers. An intervention defined relative to a future sham spike is an offline diagnostic. Keep it separate from autonomous event triggering.
- Keep own-current, equal-total reference-current and native conductance effects distinct. Report signed contributions and cross terms if using the old four-part decomposition. Its components can cancel.

**Decision.** If the effect survives refinement only at an isolated stimulus, report a narrow boundary and sample its prevalence under the task distribution. If it is robust, send representative cases to E14. If a solver or scheduler change accounts for it, fix that layer and replay the anchors before proposing new neural states. E06 can proceed regardless of the event's fate.

### E03–E05 · Common runner, cost and lock

- **E03.** Implement the smallest adapters in §11. Verify sham equivalence to native runners. Record the six ports, ion maps, initialization, units, event access and unavailable features.
- **E04.** Benchmark one cell and the 3-excitatory/1-inhibitory circuit with matched outputs. Publish the cost table in §10, including the subdivision between solver and Python work.
- **E05.** Lock the mechanical test panel and split generator. Sign off the learning protocol separately after the teacher-only pilot. Reserve the confirmation manifests before evaluating candidate scores. A revision to a retired protocol has its own identifier.

**Deliverable** — A single reproduction report with archived versus regenerated times, the onset–dose map, numerical sensitivity, model support matrix and measured cost per simulated second. No global model ranking yet.

## 4. Epoch II · Establish what the teacher can learn

### E06 · Two fixtures with different jobs

**Legacy circuit.** Preserve the existing three pyramidal cells, one point inhibitor, six recurrent excitatory edges, delays, actual conductance updates and six-bout protocol. Report its spike trains, local calcium, SK feedback, realized synaptic arrivals and log weights. This is an online plasticity checkpoint. The legacy local update alone does not implement the new choice and reward task.

**Choice circuit.** Fork the legacy circuit under a new ID. Keep one excitatory cell as a relay and the other two as action populations A and B. Both action cells receive the same two cue afferent populations X and Y on matched target classes, with four separately plastic cue-to-action conductances. Hold recurrent weights fixed initially. Keep the inhibitory loop. Counterbalance the two action assignments, X/Y mapping, anatomical port mapping and starting label across independent histories. Preserve the physical cell assignment within a pair. Because the teacher's third cell has been relatively quiet, rotate the relay role in development and log per-action firing. A permanently silent action invalidates the task.

Generate paired cue templates before running a model. Start with three events spaced 8 ms apart on the active afferent, small timing jitter and equal-rate background on both channels. Use historical afferent weights as an initial scale, calibrating a common drive only on teacher development runs. Prevent direct injection of the correct action through somatic stimulation. For a rate-matched temporal task, use the same number of X and Y events and reverse their order. Confirm that total count and total injected external conductance cannot identify the answer.

#### Trial mechanics

1. Warm up once, initially 120 ms, and verify by extending it. Record resting calcium before the first cue. Preserve membrane, gate, synaptic and chemical histories over a sequence. Reset only at the start of a new independent history.
2. Use a 100 ms decision interval starting with cue onset. Start reward delivery 20 ms after the decision, then allow a 100 ms recovery interval. Delay tests move reward within a fixed longer trial. Pad short delays with post-reward time so the next cue arrives at the same time in every arm.
3. Compute a fixed two-action policy from causal spike counts in the decision interval. Begin with `p(A) = sigmoid((count_A - count_B)/temperature)`, temperature 1 spike. Equal counts give 0.5. Log ties, double silence and domination by one output. A single temperature is frozen across candidates. Sample the action with a common per-trial uniform variate.
4. Return +1 for a correct choice and −1 for an incorrect choice. The learner receives the sampled action and scalar reward. Keep the target, future cue schedule and evaluation bins outside its interface. Log probability assigned to the correct action before updating. The probability is an evaluation measure. Only the sampled action earns reward.
5. Use the following deliberately simple three-factor rule for the common-access track. Let x be the cue arrival trace and y the postsynaptic count on each local timestep. Start with 20 ms presynaptic decay and 150 ms eligibility decay. Use the same event ordering in every model.

```text
x_i <- exp(-dt/20 ms) * x_i + arrivals_i
e_ij <- exp(-dt/150 ms) * e_ij + x_i * postsynaptic_spikes_j
at reward:
    credit_j = indicator(chosen == j) - p(j)
    delta_log_w_ij = eta * reward * credit_j * e_ij
    w_ij <- clip(w_ij * exp(clip(delta_log_w_ij, -0.35, 0.35)), w_min, w_max)
```

Use time in milliseconds consistently. Start eta at 0.008 and bounds at 0.001–0.040 µS (1–40 nS), then check the actual afferent scale. Store the chosen action and decision probabilities until reward. Debit that memory to the learning wrapper. In the initial single-outstanding-reward task, clear the consumed eligibility after reward, keep presynaptic traces decaying, and apply the same trace bookkeeping in frozen controls. Avoid overlapping decisions until reward routing is specified. The rule is a proposed engineering fixture. It uses a global action signal and external memory. Its success cannot establish where biological credit assignment resides.

6. In a separate **local chemistry track**, replace the postsynaptic spike factor with a prespecified function of excess local calcium, integrated with the correct time units. Start with the positive part above the resting value divided by a teacher-development scale and integrated in units of 20 ms. Reuse identical reward and action gates. Also retain the original unmodified local rule in the legacy circuit. Explicitly price any missing calcium estimator. Repeat delayed tests after shortening or removing the external eligibility trace to expose memory supplied by the cell.
7. For scoring probes without learning, branch from a saved checkpoint and discard the probe branch, or deterministically replay the prefix. Freeze reward updates and randomize probe order. A probe must never change the continued training trajectory.

### Teacher-only pilot and validity checks

Start with four balanced history blocks using the detailed teacher. Within each block run adaptive, frozen and reward-independent controls. For the last control draw an independent balanced signed sequence, verify zero designed cue information and record realized reward frequencies. Add a reward-rate-matched yoked control from a different training history if the baseline is sensitive to reward frequency. A cue-blind control checks label leakage and positional shortcuts.

Try at most six teacher configurations in development, for example three common cue gain multipliers (0.8, 1.0, 1.2) by two learning rates (0.002, 0.008). Use the first stable configuration meeting the preregistered ordering. Do not tune model-specific drive or temperature in the fidelity comparison. If none works, check activity, eligibility and reward sign with a scripted positive-control learner. A redesign consumes a new pilot version.

Proposed pilot gates on balanced two-action acquisition and reversal:

- Final mean correct-action probability ≥0.65, ≤0.90 on the main challenge, and ≥0.10 above both frozen and reward-independent controls. Report easy ceiling tasks separately.
- Frozen and cue-blind scores within 0.05 of 0.50 after counterbalancing. Both actions occur, and fewer than 20% of decisions are doubly silent.
- Less than 1% of eligible weight updates hit physical bounds. Also report internal update clipping, time spent at bounds and zero-eligibility trials. A model failing these gates remains visible.
- A useful perturbation changes a declared endpoint above its numerical floor without simply silencing the circuit. Select the intervention using teacher development alone.
- Verify the teacher advantage again on fresh histories with uncertainty before claiming equivalent learning. A failed reference gate makes that task inconclusive for compression.

These are provisional sensitivity criteria. If the teacher cannot pass, first test a longer training horizon or a change in the cue interface, document the failure, and relock. Never select tasks on which a favored reduction happens to look good.

### E07–E09 · Five tasks, built in three passes

| Experiment | Development schedule | Primary quantity | Challenge kept out of tuning |
|---|---|---|---|
| E07 association | 32 balanced trials X→A, Y→B or reversed labels | Mean pre-update correct-action probability over all acquisition trials | New event jitter and input templates |
| E07 reversal | Continue from the learned state for 32 trials with swapped labels | Mean correct-action probability during the first 16 reversal trials | Unannounced switch time and opposite initial mapping |
| E08 temporal order | 32 trials, X then Y versus Y then X, 20 ms separation | Balanced correct-action probability under unseen order templates | 10 and 30 ms gaps, new jitter, identical total counts |
| E08 delayed reward | 32 trials per delay, start at 20 and 150 ms, fixed trial length | Loss of acquisition score relative to short delay | 300 ms delay, then a distractor with a matched wait-only control |
| E09 retention and interference | Learn set A, branch for equal-time new set B versus rest or neutral stimulation, probe A without reward | Retained A performance after B minus matched rest, with B acquisition reported | New afferent overlap and context cue |

These are starting lengths for the pilot. Freeze trial counts before comparison. Use disjoint cues for the first A/B retention test, then partial overlap. A conflicting mapping on the same cue without a context signal measures reversal. It cannot establish simultaneous retention. Report learning curves, first sustained criterion (e.g. two successive eight-trial blocks ≥0.70), censored failures, weight trajectories, final scores and no-reward probe performance.

For every task distinguish **identical exogenous experience** from **identical realized training**. In autonomous choice runs the same random variates can yield different actions and rewards. That divergence is part of the result. Use forced-action, common-reward and synaptic arrival replay only in marked diagnostic runs.

## 5. First tournament and relevance analysis

### E10 · Which discrepancies survive contact with learning?

1. Run E07 before committing to all five tasks. Screen the seven entries on eight common development histories, using one continuous acquisition/reversal trajectory per history and entry. The adaptive arm costs 56 sequences. With frozen and independent-reward arms for all entries it costs **168 sequences**, or 10,752 training trials at 64 trials per sequence. A four-history feasibility pass is a subset of this budget. At 220 ms per trial the full screen is about 2,365 simulated circuit-seconds plus warmups and discarded probes. Profile one complete teacher sequence before scheduling it.
2. For the supported physical models compare sham against a transient g1 block and an independent chemistry perturbation, one at a time. Use a fixed intervention schedule during early learning and a separate late-expression probe. For example, perturb trials 5–8, then continue unperturbed. Align the pulse with a pilot-confirmed active window. Re-establish the intervention effect in the circuit. A single-cell time of 134 ms has no privileged meaning on a new trial clock.
3. Separate effects on performance during exposure, first recovery block and later no-reward probes. Freeze weights in a parallel arm to identify effects that survive without learning. Record chemistry and short-term dynamics after release before attributing a persistent difference to weights.
4. Replace one excitatory cell in the detailed circuit, rotate position, then replace all three. Use an open-loop common arrival replay, a circuit with excitatory recurrence disabled, and the full recurrent circuit on a diagnostic subset. Keep the point inhibitor fixed. A failure limited to full replacement motivates a recurrence experiment.
5. If the teacher passes and models differ, expand to temporal order, reward delay and retention. If all pass, challenge cheaper candidates and longer histories. If all fail, run the positive-control diagnostics in §6 before fitting anything.

For each model and history build a row of pre-training mechanistic errors and a separate row of subsequent learning gaps. Candidate predictors include spike-count change, timing, threshold shift, plateau duration, local calcium integral, SK recovery, native sodium effect, and replay versus closed-loop excess firing. Use a simple regularized predictor with grouped cross-validation by model family and history. Compare against activity-only and cost-only predictors. Omit model identity and any variable measured after the predicted endpoint. With too few independent families, show paired plots and case studies only. A predictive relationship nominates an intervention. It does not establish causation.

**Deliverable** — A table with each candidate's baseline score, adaptive gain over frozen, causal gap, error interval, unsupported endpoints and measured cost. Include at least one failure trace. Select one transition and one chemistry contrast for controlled damage and rescue, or document why neither warrants more work.

## 6. Epoch III · Controlled damage and rescue

Begin E14 as soon as E02 and a sensitive E06 task are available. It can answer the immediate spike question before completing the other ablations.

### E11–E13 · Remove information in measured amounts

For each test choose one sensitive task and one expected negative control. Apply the same input histories at every dose. Use a zero-dose identity path, verify the realized dose and record unintended changes in rate, scale and delay. The following are proposed pilot levels. Start at zero, middle and maximum. Refine only a consequential range and verify on fresh samples.

| ID | Operation | Pilot doses | Key control |
|---|---|---|---|
| E11 | Jitter outgoing spike deliveries | RMS 0, 0.1, 0.5, 1, 2, 5 ms | Compare common delay with independent jitter. Preserve causal order and count. Use added common latency if needed for signed jitter. |
| E11 | Quantize a voltage signal at an explicit consumer | 0, 0.1, 0.5, 1, 2 mV steps | First isolate the readout. A change to the integration state is a distinct manipulation requiring solver checks. |
| E12 | Mix local and pooled calcium at plasticity input only, SK input only, or both | Pooled fractions 0, 0.25, 0.5, 1 | Keep pooling weights fixed, preserve area-weighted mean, record local baselines and change in gain. |
| E12 | Shorten the history available to one consumer | Filter time multiplier 1, 0.5, 0.25, memoryless control | Match DC gain, verify impulse response, separate external eligibility from internal memory. |
| E13 | Aggregate nearby spatial inputs before a chosen consumer | Native, within-branch, anatomical region, whole cell | Equal total source strength, shuffled grouping of equal size, matched point of observation. |
| E13 | Suppress selected feedback during acquisition or recall | 0%, 50%, 100% attenuation, then release | Test the same attenuation at an unrelated time and an output-only perturbation. |

A local readout intervention supports a claim about that interface. Moving the same information loss inside native feedback can have additional consequences. Measure both when it matters. Quantify a dose's cost as well as its effect. Do not generalize a tolerance measured at one interface to the entire cell.

### E14 · Does one extra spike change what the circuit learns?

**First isolate transmission.** Replay the exact archived source train into a standardized recipient circuit. Use outgoing delays and weights from the chosen graph and silence the duplicate native source route. Record every realized delivery at excitatory and inhibitory targets. Preserve the source train and its event times in the metadata. This test measures the recipient's sensitivity to a known train.

For each anchor let S be the sham train, B the blocked train, t* the last blocked spike and B− the blocked train with that terminal event removed. Cross the timing of the shared ordinal events with presence of the terminal event.

| Arm | Earlier event times | Terminal event | Interpretation |
|---|---|---|---|
| S | Sham | Absent | Baseline |
| S+ | Sham | Present at t* | Extra transmission with earlier history fixed |
| B− | Blocked | Absent | Earlier timing shift alone |
| B | Blocked | Present at t* | Observed blocked pattern |

Estimate `Y(S+) − Y(S)`, `Y(B) − Y(B−)`, `Y(B−) − Y(S)` and the interaction `[Y(B) − Y(B−)] − [Y(S+) − Y(S)]`. For cell 1 full block use t* = 157.60 ms. For cell 3 use 145.85 ms. Add the cell 1 half-dose conductance versus own-current pair as a close timing control. Verify event spacing and use a shifted event of equal count to test temporal specificity. A difference confined to cell 1 could depend on its earlier intervals.

**Then test closed-loop relevance.**

1. Show that a similar pattern occurs under the actual circuit's drive. Log its frequency before conditioning on success. If it never occurs, retain the replay result as a sensitivity bound and choose a naturally occurring discrepancy for the adaptive study.
2. In matched teacher branches under actual block, suppress only the chosen outgoing event versus pass-through. In candidate branches under the mapped block, insert the corresponding transmission versus pass-through. Use a fixed prespecified event window and report trigger coverage. A teacher-derived insertion time is diagnostic. An unmatched naturally occurring candidate event must not be duplicated.
3. Route changed events through both excitatory and inhibitory deliveries, any presynaptic learning traces and event-dependent chemical features. Keep the source's own spike detector and intracellular consequences intact for the transmission-only experiment. Record source and transmitted streams individually. Verify identity when the gate passes everything.
4. Measure immediate recipient calcium, downstream spike probabilities, next edge update, score after eight trials and retention on the frozen probe. Compare single exposure with a fixed repeated schedule. Include a same-count temporal shift and frozen-learning control.
5. In a separate branch alter a source-side consumer, such as the backpropagating spike feature or local calcium readout, while holding transmitted spikes fixed. A restored delivery cannot recover the source's intracellular history. Compare one consumer at a time before combining them.
6. Require the rescue to move the candidate toward the teacher in the predicted direction on new histories. Report signed change and residual gap, including overshoot. A ratio of gap recovered is meaningful only for a reliably nonzero original gap.

| Result | Decision |
|---|---|
| Damage impairs and rescue recovers | Prioritize an autonomous mechanism and test the implied timing tolerance. |
| Damage impairs, rescue fails | Inspect downstream state mismatch, saturation, event routing or concurrent missing pathways. |
| Damage negligible, rescue improves | Investigate compensation or nonspecific extra excitation using time-shifted controls. |
| Both effects tightly negligible | Retire this event as a functional target for the measured tasks. Preserve the physical failure in the registry. |
| Wide interval, weak exposure or failed routing | Inconclusive. Improve power or intervention delivery before making a biological claim. |

### E15 · Redundancy and interaction

Run a small factorial on two implicated mechanisms first. Let Y00 be intact, Y10 and Y01 individual degradations, Y11 joint degradation. Report `Y11 − Y10 − Y01 + Y00` on the same histories. Start with calcium readout × SK feedback and spike timing × eligibility duration. Add a third factor only after a replicable interaction. For larger menus, use a balanced fractional screen with an explicit list of confounded interactions, then run the full confirmation subset. A harmless single ablation does not establish dispensability under joint compression.

## 7. Epoch IV · Find the missing state

### E16 · Search for collisions between histories

A useful reduction should retain the distinctions that shape future responses. Test that proposition directly. For a teacher state x, define the projected vector z = R(x) before looking at the future.

1. Specify R for every coordinate. Include the candidate's membrane state, gates, chemical memory, plasticity traces, delays, pending events, clock phase and relevant external state. If a latent state has no unique projection, distinguish a history encoder driven by common past inputs from a projection of native state. Report the two tests separately.
2. Build the first bank from 32 development histories per original morphology with four prespecified checkpoint opportunities each. Use weak versus strong preconditioning, clustered versus dispersed equal-count synaptic input, plateau versus no plateau, and equal recent rates with different recovery histories. Store full-precision states or validated prefix replay recipes. Checkpoints from one history remain a single statistical cluster.
3. Standardize coordinates on development data using robust scales bounded below by numerical resolution. Match discrete events and delays exactly where possible. Find nearest neighbors from different root histories within the same morphology, clock phase and intervention eligibility. Include hard matches on gross excitability and last-spike status. Report pair distances, coverage and unmatched cases.
4. Select pairs using only the past. Branch both members into the exact same future stimulus and random stream under sham and intervention. Test a short stimulus near threshold, a benign control and a delayed learning probe. Compare immediate responses at 1, 10 and 100 ms, then chemical recovery and the next rewarded update.
5. Use exact duplicated states as the numerical floor and randomly paired histories as the loose reference. Recheck at tighter distance cutoffs and smaller timesteps. If proximity is poor, generate matching histories by optimizing only the conditioning prefix. Never choose pairs by inspecting confirmation outcomes.

Close states can diverge near a threshold even under exact equations. Plot future disagreement against initial distance. A persistent excess as distances shrink motivates a missing-state hypothesis. It does not prove mathematical nonclosure from finite data.

### E17–E19 · Separate missing information from bad evolution equations

Compare predictors using identical futures and training budgets. Predict the next threshold event, its latency conditional on occurrence, calcium integral and next synaptic change. Use Brier score for event probability, conditional latency error and signed update error. Fit normalization and predictors only on development prefixes. Split by root history before building pairs.

| Predictor | Allowed information | Question |
|---|---|---|
| P0 | Existing autonomous equations | What fails in practice? |
| P1 | Flexible predictor of z, known future drive and imposed intervention | Is the information in z accessible to another update law? |
| P2 | P1 plus recent local history available to the reduced model | Can a short autonomous memory recover it? |
| P3 | P1 plus one omitted teacher statistic at the branch point | Which additional measurement would help? |
| P4 | P1 plus an equally sized shuffled statistic or irrelevant state | Is the apparent gain due to capacity or leakage? |

Test source-weighted voltage spread, two fixed anatomical subgroup means, covariance of voltage and activation, local inactivation history, axial current, calcium/SK recovery and time since last spike. If using source-weighted moments, compute them from actual source samples. The saved zero spread of a collapsed group cannot serve as evidence of zero biological spread.

- **P1 succeeds.** Repair the autonomous dynamics or intervention mapping before enlarging z.
- **P2 succeeds.** Test a short delay or an exponential trace against extra electrical coordinates.
- **Only P3 succeeds.** Build a local autonomous estimator and test whether its error remains controlled in a feedback loop.
- **No predictor succeeds.** Check sensitivity, labels, conditioning and predictor capacity. Keep the representational claim unresolved.

At E19 compare state budgets 2, 4, 8, 16, 32, 64, 128, 256 and 512 dynamic scalars where feasible. Start at three widely spaced budgets and refine around changes in capability. Report the smallest successful model **found** with that search budget. An unsuccessful search provides no theoretical lower bound.

### E20 · Realize one candidate autonomously

Hold Pop19 fixed as the primary comparator. Compare the best supported statistic with an equally priced generic memory trace and an extra passive electrical mode. Consider a native positive population split if distributional evidence warrants it. Preserve total conductance, physical sign, area accounting and source mapping. Check a neighboring source, the P25 contrasting case, the matched P26 plateau and the free-running transition, then the affected learning task. Retire candidates that require hidden teacher samples at runtime. Publish the smallest decisive counterexample for each rejected claim.

## 8. Epoch V · Discover alternatives under matched budgets

Start only when a teacher task and at least one informative failure are reproducible. Limit the initial search to the mechanism implicated by E11–E20.

| Experiment | Implementation | Required comparison |
|---|---|---|
| E21 · Learned dynamics | Fit a small recurrent state-space model to input histories and paired outcomes. Compare prediction with autonomous multi-step rollout. Include realistic initialization and an indicator of physically available interventions only. | P2 surrogate, AdEx and the strongest affordable physical model on held timing, dose, tasks and long rollouts. |
| E22 · Interpretable equations | Fit a sparse update to the relevant local subsystem. Start with leak, saturation, multiplicative gate, filtered drive and pair interactions. Compare integrated rollouts, stability under sustained input and error after release. | A linear filter bank and the same subsystem with its native equations. Charge every hidden filter and parameter. |
| E23 · Constructive search | Permit addition, deletion and rewiring of a small set of bounded local states. Retain a parent graph, descriptions and exact evaluation budgets. Screen cheaply and rescore finalists on autonomous circuits. | Random search and parameter-only mutation with equal simulations, plus E22 at equal runtime. |
| E24 · Rule × cell | Cross cheap, adaptive, compact physical and teacher cells with fixed rules in §4. Add a timing-based rule and then a metaplastic threshold if the earlier comparison is informative. | Frozen control, matched rule-only memory and a simple cell given the same total state as the richer cell. |
| E25 · Cost frontier | Re-evaluate locked finalists in a common runner. Plot causal error against cost and utility against cost separately, with memory and uncertainty shown. | Cheapest model meeting each claim, and which simpler model fails which test. |

### E24 in detail

Start with AdEx, P14 joint, Pop19 and the teacher, crossed with frozen, spike eligibility and calcium eligibility. The AdEx calcium bridge is a distinct charged variant. Keep both common-input and native-signal tracks. In the common track every rule can access only presynaptic arrival, postsynaptic output, action and reward. In the native track a rule may also consume documented internal signals. Report the difference between the tracks.

For each rule compare the gain from replacing a cheap cell with a richer cell. Compare those gains across rules as a paired interaction. Then give the cheap cell an equal number of additional trace variables or a comparable runtime allowance. Match training examples, search trials and teacher access. If a result disappears under resource matching, describe the trade between synaptic and cellular memory. A stronger claim requires the advantage to persist under new tasks and a second rule family.

## 9. Epoch VI · Circuits, transfer and adaptive scaling

| Experiment | Scale and contrast | Advance when |
|---|---|---|
| E26 · Recurrent scale | 3E/1I → 6E/2I → 12E/4I → 48E/16I. Preserve expected input per cell under a fixed indegree rule where possible. Repeat with one alternative density. Log recurrent gain, rate distributions, silence, runaway synchrony and learning. | The next size is affordable and there is a stable teacher or an explicit utility-only comparison. |
| E27 · Cross-cell reduction | Compress a three-cell motif jointly at the same memory and runtime as three independent reductions. Expose fixed incoming ports, outgoing events and a map of internal intervention targets. | The motif survives changes to surrounding cells and unseen input correlations. If individual targets disappear, narrow the causal claim. |
| E28 · External transfer | Prepare independent reconstructions early, keep them sealed. Evaluate donor-only, target-passive knowledge, three locked active probes and personalized fit as separate budgets. Test an independently parameterized family in a second report. | Quantify transfer losses and required calibration. Without fresh models the result remains conditional on the original teachers. |
| E29 · Continual learning | Vary number of tasks, overlap, reversals and history length one axis at a time. Track old-task retention, forward transfer, examples to criterion, recovery and state growth. | An architecture gains on harder or longer sequences under a fixed per-step or total compute comparison. |
| E30 · Embodied learning | Start with a small partially observed two-choice environment. A transient cue predicts which resource is rewarding after a delay. Vary travel time, cue noise, distractors and reward reversals. | Performance generalizes beyond training layouts and exceeds reactive, memoryless and externally supplied-memory baselines. |

At each scale run both equal experience and equal wall-time comparisons. A faster model can acquire more experience in the second comparison. Record the source of any advantage. If detailed circuits become impractical, validate overlapping sizes and continue larger runs as a new utility study. Treat a successful experiment as evidence about finite adaptive scaling under declared conditions.

## 10. Analysis, promotion and resources

### 10.1 Define the sampling unit

An independent history block includes a graph draw, initial weights, training sequence, random streams and assignment of cue, action and morphology. Pair all compatible models and interventions inside a block. Resample whole blocks, preserving all nested trials, cells and branches. When graph seeds are reused across training seeds, resample graphs first. For single-cell tests, stratify by original morphology and show each result. For a three-cell graph containing all originals, report uncertainty over graph and experience draws conditional on that fixed set of cells.

The 1,212 historical cases establish coverage of a protocol. They are not 1,212 biological samples. Report simulated histories, independent graph draws, source morphologies and synthetic variants in separate columns. No population-level confidence claim follows from three source cells.

### 10.2 Provisional margins and a confirmation lock

The following starting values make decisions executable. They express engineering priorities. Use teacher reproducibility, controlled damage and the smallest consequential learning loss to revise them **before** locking a validation round. If numerical uncertainty exceeds a useful margin, improve measurement or leave the endpoint unresolved. Do not widen the margin to accommodate noise.

| Endpoint | Proposed requirement | Meaning |
|---|---|---|
| Numerical anchors | Counts stable, corresponding spike shifts ≤0.2 ms at two finest steps | A prerequisite for an exact-event claim |
| Acquisition | Mean pre-update correct-action probability gap within ±0.03 | Three percentage points of the full curve |
| Reversal and retention | Each declared score gap within ±0.05 | Analyze adaptation and interference separately |
| Adaptive intervention | Difference of paired learning effects within ±0.03 | Both baseline learning and change under perturbation must pass |
| Physical transition | Match event direction for both stable historical anchors and estimate disagreement on fresh drives | A separate mechanistic gate. For a strong new-drive claim, target an upper confidence bound below 10% disagreement on informative cases and report false positives on no-effect cases. |
| Task utility | At most 0.03 worse on primary learning score or a credible improvement | One-sided noninferiority with explicit cost accounting |
| Cost | First useful target ≥2× end-to-end speed at matched observations, or ≥50% lower memory at matched throughput | A starting deployment objective. Show slower scientific controls too. |

Choose one primary claim for the first confirmation, for example **Pop19 preserves E07 acquisition and the g1-induced change in acquisition on these circuits**. Require both baseline and effect to pass. If the teacher's g1 effect is negligible, test equivalence to a negligible effect separately. Do not claim preservation of a meaningful response. Lock one additional, informative chemistry test before inspecting candidate confirmation scores.

For each scalar equivalence claim use paired two one-sided tests at 5% per side, equivalently a 90% interval entirely inside the prespecified margins for a single claim. Report 95% estimation intervals too. For a joint claim require every necessary component to pass. For selection among several candidates or many independent claims, preselect a single finalist on validation or adjust for multiplicity, for example with Holm on the larger of each pair of one-sided p-values. Use appropriate paired or cluster methods, and exact binomial bounds only when the Bernoulli units are independent. For a mean gap, also show the individual failure rate and worst lineage. No interval fit to the eight screening histories constitutes confirmation.

**Sample-size planning.** Use an independent pilot to estimate the paired standard deviation s for each co-primary endpoint. Under an approximately normal paired mean with true gap near zero, a starting approximation for 80% equivalence power and unadjusted 5% one-sided tests is `ceil(((1.645 + 1.282) × s / margin)^2)`. At s = 0.06 and margin = 0.03 this gives 35 independent pairs. Simulate the actual clustered design, plausible bias, joint pass probability and adjustment before committing. For an independent binary failure endpoint, even zero failures in 29 informative independent cases gives a one-sided 95% upper bound of about 9.8%. Reused histories do not supply those cases. If the budget is insufficient, return a precision estimate and an inconclusive verdict.

### 10.3 Promotion procedure

1. Reject invalid runs before examining efficacy. Detect nonfinite states, malformed or missing trials, unintended clipping, incorrect dose, replay mismatch and pre-pulse differences. A numerical instability under valid input is a model failure and remains in the denominator. A scheduler failure may be retried under the same ID with a logged reason.
2. Check the teacher and negative controls. Keep all scheduled histories in the analysis. Mark a nondiscriminating task at the cohort level. Avoid deleting difficult individual histories after observing scores.
3. Require autonomous execution for promotion. Keep replay, teacher-derived traces, state substitutions and oracle predictors in a diagnostic table. Exclude teacher data from the candidate runtime process.
4. Publish three distinct outcomes per model. **Mechanistic** requires declared baseline and physical causal gates. **Adaptive fidelity** requires baseline, plasticity or learning endpoints and adaptive contrasts for the declared intervention set. **Utility** requires verified task competence under the budget. Record pass, fail, inconclusive or unsupported for each.
5. Replace an incumbent for a specific use only if the challenger meets all required margins and either reduces cost materially or repairs a declared deficit within budget. Retain nondominated alternatives. Freeze the decision table before inspecting the sealed run.
6. If two successive candidate rounds fail on the same locked adaptive endpoint, pause that family. Require a new discriminating test or representation result before further search.

### 10.4 Compute on an M1 Pro

Keep NEURON as the initial CPU reference, Python for orchestration and analysis, and the existing implementations for the first comparisons. Time setup, simulation, recording and evaluation separately. Do not port a candidate until the profiler identifies the dominant work. C++ and batched Metal are later options for large uniform workloads, with CPU agreement tests on events, doses and learning effects.

- Run one warmup and at least five timed repetitions of the same stimulus on one worker. Then profile 2 and 4 independent processes with one numerical thread each. Record median, dispersion, peak resident memory, platform, precision, trace volume and power mode. Keep the worker count below memory pressure. Avoid parallel speed comparisons against a serial baseline unless labeled as throughput.
- Count voltage, gate, chemical and learned hidden scalars separately from per-edge memory, event queues, delay buffers, static fitted arrays and recorder buffers. Expose dependencies on cell count and fan-in. Benchmark both lean task output and a matched diagnostic trace.
- Estimate serial hours as the sum over configurations of scheduled simulated seconds times measured wall seconds per simulated second, plus setup and analysis. Estimate batch wall time using measured throughput at the chosen concurrency. Report actual time alongside forecasts.
- For fitting overhead F and per-run costs T and M, the break-even reuse count is `ceil(F / (T − M))` when T > M. Include teacher generation, passive identification, target-specific calibration and failed search costs in F, separating shared and per-target costs. If T ≤ M, no runtime break-even occurs under that benchmark.
- Suggested first limits are 30 minutes for a profiling job and 4 wall-hours for a screening batch. Save progress between batches. If a run exceeds the estimate, reduce exploratory combinations or checkpoint more often. Never shorten a locked confirmation or omit failed cases to stay under budget.

An initial allocation is 30% learning, 20% damage and rescue, 15% state sufficiency, 15% physical reduction, 10% alternative architectures and 10% replication. Move funds away from an uninformative branch at each decision review. The first numerical verification takes precedence over this steady-state allocation.

## 11. Implementation plan

Keep the first release small enough to run E01, E02 and E06. Build the research code as an independent package with a later adapter for Biosphere. The historical scripts and saved arrays remain a read-only source of reference behavior.

| Component | First responsibility | Acceptance test |
|---|---|---|
| `registry` | Load model ID, parent, physical ports, calibration provenance, fitted-array digests and capability flags | Refuse a missing array, unknown intervention or mismatched morphology |
| `adapters` | Construct, initialize, step, observe, snapshot, restore and export state/cost metadata | Native versus wrapped sham and repeated run equality |
| `protocols` | Emit event lists, continuous input segments, reward schedules, split IDs and paired intervention plans | Exact replay independent of worker count and model order |
| `runner` | Expand factor tables, build dependencies, execute isolated processes, resume completed trials | Stop mid-batch and reproduce the uninterrupted manifest and metrics |
| `events` | Split somatic spikes, transmissions, arrivals and plasticity features | Identity relay, one deleted event, one inserted event, inhibitory and excitatory recipients, no duplicate delivery |
| `tasks` | Own cue generators, decision rule, reward queue, probes and learning state | Correct action never present in sensory input except through the cue relationship |
| `analysis` | Compute raw endpoints, paired effects, numerical flags, eligibility and uncertainty | Hand-computed four-arm contrasts including reversed sign, null and missing arm |
| `state_tests` | Prefix replay, matching, omitted-state diagnostics and rescue | Synthetic hidden-memory fixture fails with omitted state and passes once restored |
| `reports` | Emit a consolidated Markdown report and machine-readable tables | Every table cell resolves to run IDs and evaluator version |

### Historical integration points

- Start from `src/conduct26.py` for the exact Phase 26 drive, source fractions, sign convention and event timing. Its historical job list fixes the free runs to 0.05 ms. Wrap the trial path with a new factor table. Include timing, dose and feedback cadence in cache keys. Share a sham only if the actual unperturbed input arrays and initialization agree.
- Follow `src/analyze26.py` for physical versus own-current interpretation. Separate the whole-episode spike count from the post-pulse waveform window. Preserve the exact detector and add a second crossing-based diagnostic where useful.
- Use `src/network15.py` with `src/circuit25.py` as a guide to the existing recurrent runner. Audit inherited global settings and caches. The cell cache keyed only by name and dt is insufficient if morphology assignment or installation flags change within a worker. Start with one isolated configuration per process. Require an explicit job manifest because a list of named conditions in a script does not guarantee that the scheduler actually runs all of them.
- The network code uses native event connections for physical transmission and additional event bookkeeping for learning. Editing the recorded spike vector or the pending plasticity list alone cannot implement E14. Place an explicit relay in each targeted route. Log threshold definitions for both somatic counting and network delivery. Verify passive relay against native timing before manipulating events.
- In the historical call path, `chem14.Features` and `shared15.SharedReservoir15` both carry time-dependent state. A restart must include their filter states and previous calcium, the spike cursors, native solver state, delay queues, intervention status, eligibility traces, decoder and random streams. Validate a branch that has in-flight events. If restoration differs, use deterministic prefix replay until fixed.

### Proposed configuration example

This is a target schema for the new runner, not an existing executable configuration. Expand the shared sham outside the intervention product.

```yaml
experiment: E02_A1
protocol_version: 1
split: historical_development
teacher: hay_l5pcbiophys3
models: [reference, pop19, joint19, blend75]
cell_ids_one_based: [1, 3]
drive: phase26_free
duration_ms: 248
dt_ms: [0.05, 0.025, 0.0125]
compact_feedback_ms: 1.0
shared_sham: true
intervention:
  group: g1
  onset_ms: [134, 159]
  duration_ms: 30
  removal_fraction: [0.5, 1.0]
  modes: [cond, own]
record:
  windows_ms: [[132, 180], [180, 248]]
  raw: [spikes, soma, ports, I, mass, actual_delta_mass, pulse_time]
  sham_extra: [source_i, source_frac, source_area, source_bar]
expected_trajectories: 216
```

Translate positive removal fractions to negative density changes exactly once. For the historical protocol verify the physical intervention magnitude and timing from the sampled conductance, with the old edge convention documented. Preserve native input interpolation. A half block of a projected population can remove less than half of an entire segment's conductance.

### Run identity and storage

Give each immutable trial a digest of the resolved configuration, exact input schedule, seed streams, parent state, adapter and solver versions, model code and fitted inputs. Include compiler flags and platform for numerical comparisons. Use separate named streams for graph, input, action, reward control and perturbation. Index random draws by trial and purpose so a skipped event cannot shift all future randomness.

| Artifact | Minimum contents |
|---|---|
| `protocol.yaml` and `lock.json` | Hypothesis, rivals, claim, factors, primary endpoints, margins, split ownership, analysis and cost limit |
| `manifest.csv` | Run and pair IDs, family, cell, history, branch, task, intervention, seed IDs, inputs, timing, status and attempts |
| `events.csv` | Source detector, spike time, emitted flag, recipient, delay, arrival, actual weight and intervention provenance |
| `trials.csv` | Choice probabilities, action, reward, pre/post weights, eligibility, bounds, curriculum step, activity and cost |
| `effects.csv` | Four parent observations, baseline gap, paired effects, uncertainty unit, numerical flags and supported claim |
| `traces/` | Matched diagnostic windows, checkpoint recipes, all failures and fixed random sample of successes |
| `report.md` | Decision, evidence, unsupported comparisons, cost, interpretation and next authorized experimental branch |

Use atomic completion records. Validate output cardinality, finite values, paired histories and digests before marking a run complete. Preserve all original historical traces. For new large runs retain primitive event records and metrics for every history, plus a prespecified diagnostic sample of raw traces. Keep a counterexample index with replay instructions. No confirmation trajectory becomes a selection target under the same lock.

## 12. Execution checklist and stopping decisions

### First working session

- [ ] Create an immutable archive inventory. Verify the two original cell indices, detector, complete set of fitted arrays and the reference spike table.
- [ ] Reconstruct one cell 3 sham and full-block pair, then one cell 1 half-block conductance and own-current pair. Test a repeat in a fresh process.
- [ ] Expand the A1 manifest and assert 24 sham plus 192 perturbed trajectories. Run the original-step 72 first. Pause comparison if the historical counts disagree.
- [ ] Run the two finer steps. Only refine unresolved cases further. Create a per-case numerical verdict with actual event times.
- [ ] Validate the interval-aware reservoir adapter before A2. Estimate the cost of A3. Keep the original-parameter Pop19 unchanged.
- [ ] Profile one legacy 3E/1I circuit, then one complete new acquisition/reversal sequence. Verify frozen, reward and event-routing controls before launching the tournament.

### First research review

| Finding | Next work | Work to defer |
|---|---|---|
| Extra spike changes with timestep or event scheduler | Resolve numerical conventions and rerun E02 | New sodium states |
| Reproducible transition, negligible adaptive consequence | Investigate the chemistry and retention contrast | Further tuning to this event for the AI track |
| Extra transmission matters but earlier timing dominates | Model history and interspike structure in E16–E20 | Correcting count alone |
| Simple candidate meets learning and adaptive intervention margins | Lower its resource budget and broaden transfer tests | Further biological detail for that purpose |
| All candidates fail, teacher learns | Separate replay, dynamics and state sufficiency with E14–E18 | Large architecture search |
| Teacher fails a task | Audit learning wrapper, exposure and available signals | Ranking compressions on that task |
| No effect can be bounded within budget | Publish the precision limit and redesign the discriminating test | Equivalence claims |

### Report template for every experiment

1. **Question and decision.** Which result would change the plan?
2. **Evidence class.** Historical reproduction, pilot, selection, independent confirmation or diagnostic oracle.
3. **Coverage.** Scheduled, completed, invalid, unsupported and retried, with independent root counts.
4. **Results.** Teacher, sham, perturbation, candidate, paired contrast, uncertainty, comparison margin and actual cost.
5. **Failure analysis.** Strongest counterexample, smallest reproducible case and at least one competing explanation.
6. **Verdict.** What capability survived, over what range, how cheaply, and what remains unresolved?
7. **Next run.** One discriminating comparison, maximum cost, and an explicit reason to stop.

**Minimum successful first release** — One verified transition map, one task on which learning exceeds controls, one frozen model comparison, one transmission or chemical intervention with negative controls, and an honest cost frontier. If the only robust discovery is that a particular missing spike can be ignored for a specified class of learning, the experiment has earned a concrete simplification.

## 13. Provenance and starting materials

The retrospective supplies the historical interpretation and the index to individual phase reports. The Phase 26 compact package supplies the scripts and summaries. The full package supplies the reference spike arrays examined for §3. The two raw companions are needed to inspect the corresponding complete reduced trajectories. No source archive is modified by this plan.


The project used ModelDB 139653, revision `50a4aab3ce5c295ad16a134c5d9261b7cc3fbe58`, Figure 4 template, Python 3.12 and NEURON 9.0.2 in Phase 26. In the full ZIP, inspect `phase26/results/conduct26_reference_{i}_{case}_0.05_*.npz` with i = 0 or 2. The shared sham for `freeburst` is stored under `freelong`. The archive's `RESULTS.md` contains the original reproduction commands.

### Offline check of the first anchors

Run this from a directory containing the full ZIP with NumPy installed. It reads only the ten reference arrays needed for the 134 ms timing table. It does not execute archived project code or require the NEURON environment.

```python
from io import BytesIO
from zipfile import ZipFile
import numpy as np

with ZipFile("neural_causal_compression_phase26_full.zip") as archive:
    for index in (0, 2):
        prefix = f"phase26/results/conduct26_reference_{index}_"
        cases = ["freelong_0.05_-1_1_+0.000_sham"]
        cases += [
            f"freeburst_0.05_1_1_{dose}_{mode}"
            for dose in ("-0.500", "-1.000")
            for mode in ("cond", "own")
        ]
        for case in cases:
            with np.load(BytesIO(archive.read(prefix + case + ".npz")),
                         allow_pickle=False) as data:
                t = data["spikes"]
                first = t[(t >= 132) & (t < 180)]
                later = t[(t >= 180) & (t <= 248)]
                print(index + 1, case, first.round(3), later.round(3))
```

The ultimate deliverable is a **map of which distinctions in neural history matter for which future abilities**. For each retained state, identify a case where losing it changed subsequent learning, the cheapest autonomous replacement tested, and the conditions under which that conclusion ceased to hold.
