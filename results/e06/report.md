# E06-P01 · Failed teacher feasibility pilot

## Legacy plasticity reproduced

The original six bouts produced 5, 5 and 2 pyramidal spikes and two
inhibitor spikes. The replay matched the private Phase 25 event ledger,
including spike times and 24 recurrent arrivals, and all four stored
trace arrays exactly. All 36 weight records matched within 1e-12.
Final weights increased by 1.27–22.10% across edges. Native SK current
was recorded separately during replay. The [edge summary](legacy.json)
gives peak local calcium and absolute SK current, delays, arrival counts,
weights and per-bout natural log ratios. Peaks are sampled at 1 ms.
This checkpoint exercises the original calcium-dependent rule only.

## Choice task

All 16 histories completed. Each arm has four blocks of eight acquisition
and eight reversal trials. Scores average the final four trials per phase
within each block and refer to pre-update probabilities.

| Arm | Acquisition | Reversal | Double silence | Sampled A | Positive rewards |
|---|---:|---:|---:|---:|---:|
| Adaptive | 0.50 | 0.50 | 64/64 | 31 | 27 |
| Frozen | 0.50 | 0.50 | 64/64 | 31 | 27 |
| Independent reward | 0.50 | 0.50 | 64/64 | 31 | 32 |
| Cue blind | 0.50 | 0.50 | 64/64 | 31 | 27 |

[Block results](choice.json) show zero spikes even outside the decision
windows. Every choice came from tie sampling. Every eligibility matrix
was zero. No weights changed, clipped or spent time at bounds. The bound
hit rate among eligible changes is undefined. Neither learning nor reward
frequency sensitivity can be assessed. The common wrapper stores the
sampled action and policy through reward, two presynaptic traces and four
eligibilities. Event-time decay includes arrivals before coincident spikes,
with eligibility cleared at reward and recovery carried into the next trial.

Extending block zero's frozen warmup from 120 to 240 ms preserved both
silent decisions but changed one resting calcium measurement by 14.40%
relative to the shorter warmup (5% limit). This is a separate failure.

## Diagnostic evidence and limits

- [Instrumented frozen prefix](delivery.json), block zero only. Each cue
  connection had five expected conductance peaks over two trials including
  background. Active dendritic sites peaked between −53.93 and −46.78 mV.
  Somatic peaks were −75.01 to −73.20 mV against a −10 mV detector.
  This supports insufficient somatic recruitment in this prefix.
- A scripted X burst followed by both outputs firing at 20 ms yielded
  eligibility 0.891 at reward. Rewarding A or penalizing B moved X weights
  from 6.5 to 6.523 and 6.477 nS respectively, leaving Y unchanged. This
  checks credit direction under imposed spikes only.
- P01 used one historical-scale configuration. Four blocks only balance
  marginal assignments. Starting cue and mapping covary, making the first
  target always A in acquisition and B in reversal. Silence prevents
  validating resistance to positional shortcuts. Cross these factors
  independently in a successor protocol.
- Reserve a new pilot version before changing inputs. First establish
  stable resting calcium and screen label-independent background excitation
  for both outputs with relay rotation. More trials or a higher learning
  rate alone cannot change an identically zero update. No reduced models,
  chemistry substitutions or held-out evaluations were run.
