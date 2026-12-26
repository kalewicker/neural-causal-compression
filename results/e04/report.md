# E04 · Matched CPU costs

The unit of timing is one fresh process running a fixed historical episode.
All comparisons use the same fixture, output mode and numerical settings.
Each cell episode spans 248 ms. Each 3E/1I episode spans 820 ms for the entire circuit.
Each row has five measured batches after one excluded warmup.
The bracketed values are the first and third quartiles.
These repetitions measure execution variability on a single machine.

![Serial phase costs](cost.png)

## Serial latency

Cost includes process launch, imports, construction, stepping, output and validation.
Speedup divides reference median by candidate median. Peak RSS is the largest
individual process high-water mark in the five timed serial batches.

| Fixture | Output | Model | Wall s / sim s [Q1, Q3] | Speedup | Peak MiB | Output bytes |
|---|---|---|---:|---:|---:|---:|
| Cell 1 | lean | Reference | 7.579 [7.554, 7.603] | 1.00× | 154.8 | 32 |
| Cell 1 | lean | Pop19 | 4.608 [4.575, 4.634] | 1.64× | 145.3 | 32 |
| Cell 1 | lean | Joint19 | 4.672 [4.656, 4.681] | 1.62× | 149.4 | 24 |
| Cell 1 | lean | Blend75 | 4.645 [4.642, 4.664] | 1.63× | 145.1 | 24 |
| Cell 1 | diagnostic | Reference | 7.600 [7.570, 7.610] | 1.00× | 152.0 | 158,816 |
| Cell 1 | diagnostic | Pop19 | 4.698 [4.673, 4.707] | 1.62× | 149.0 | 158,816 |
| Cell 1 | diagnostic | Joint19 | 4.675 [4.648, 4.724] | 1.63× | 149.4 | 158,808 |
| Cell 1 | diagnostic | Blend75 | 4.707 [4.677, 4.728] | 1.61× | 149.4 | 158,808 |
| 3E/1I | lean | Reference | 12.328 [12.298, 12.345] | 1.00× | 179.7 | 6,205 |
| 3E/1I | lean | Pop19 | 2.243 [2.240, 2.260] | 5.50× | 160.8 | 6,233 |
| 3E/1I | lean | Joint19 | 2.271 [2.265, 2.285] | 5.43× | 160.9 | 6,207 |
| 3E/1I | lean | Blend75 | 2.269 [2.254, 2.271] | 5.43× | 161.9 | 6,209 |
| 3E/1I | diagnostic | Reference | 12.367 [12.199, 12.393] | 1.00× | 180.2 | 224,943 |
| 3E/1I | diagnostic | Pop19 | 2.257 [2.251, 2.273] | 5.48× | 162.6 | 224,963 |
| 3E/1I | diagnostic | Joint19 | 2.267 [2.265, 2.271] | 5.46× | 162.7 | 224,824 |
| 3E/1I | diagnostic | Blend75 | 2.262 [2.245, 2.268] | 5.47× | 159.6 | 224,831 |

## Worker time by phase

Values are independent medians in milliseconds per episode. Outside includes
imports and teardown. Advance includes automatic sampling in NEURON.
Other loop includes Python, NumPy, chemistry and any weight updates.
Export includes materializing outputs and the cell diagnostic clamp check.

| Fixture | Output | Model | Outside | Setup | Advance | Other loop | Export | Evaluate |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Cell 1 | lean | Reference | 1046.00 | 231.64 | 598.33 | 0.26 | 0.04 | 0.07 |
| Cell 1 | lean | Pop19 | 1029.89 | 41.72 | 49.51 | 19.55 | 0.03 | 0.05 |
| Cell 1 | lean | Joint19 | 1046.68 | 42.36 | 50.11 | 19.52 | 0.03 | 0.05 |
| Cell 1 | lean | Blend75 | 1040.63 | 41.97 | 49.72 | 19.36 | 0.03 | 0.04 |
| Cell 1 | diagnostic | Reference | 1044.38 | 233.03 | 604.08 | 0.27 | 0.84 | 0.15 |
| Cell 1 | diagnostic | Pop19 | 1049.49 | 41.49 | 53.36 | 19.30 | 0.72 | 0.15 |
| Cell 1 | diagnostic | Joint19 | 1043.36 | 42.18 | 53.22 | 19.32 | 0.68 | 0.15 |
| Cell 1 | diagnostic | Blend75 | 1052.52 | 42.50 | 53.31 | 19.13 | 0.70 | 0.15 |
| 3E/1I | lean | Reference | 1046.66 | 1181.86 | 7797.22 | 86.49 | 0.30 | 0.46 |
| 3E/1I | lean | Pop19 | 1034.57 | 142.54 | 428.11 | 235.41 | 0.43 | 0.44 |
| 3E/1I | lean | Joint19 | 1036.21 | 141.56 | 438.27 | 239.34 | 0.46 | 0.43 |
| 3E/1I | lean | Blend75 | 1048.63 | 142.42 | 431.27 | 235.10 | 0.49 | 0.44 |
| 3E/1I | diagnostic | Reference | 1045.98 | 1187.19 | 7829.32 | 86.72 | 0.28 | 0.80 |
| 3E/1I | diagnostic | Pop19 | 1040.21 | 143.44 | 430.29 | 236.28 | 0.41 | 0.79 |
| 3E/1I | diagnostic | Joint19 | 1047.50 | 141.61 | 433.20 | 233.70 | 0.41 | 0.76 |
| 3E/1I | diagnostic | Blend75 | 1036.14 | 142.20 | 434.51 | 238.72 | 0.38 | 0.78 |

## Throughput

Median simulated seconds completed per wall second. Each parallel batch
runs independent copies of the same episode. Scaling is relative to one worker.
The CSV also reports dispersion and peak worker RSS for parallel runs.

| Fixture | Output | Model | 1 worker | 2 workers | 4 workers | 4 vs 1 |
|---|---|---|---:|---:|---:|---:|
| Cell 1 | lean | Reference | 0.132 | 0.257 | 0.498 | 3.77× |
| Cell 1 | lean | Pop19 | 0.217 | 0.417 | 0.796 | 3.67× |
| Cell 1 | lean | Joint19 | 0.214 | 0.418 | 0.800 | 3.74× |
| Cell 1 | lean | Blend75 | 0.215 | 0.418 | 0.789 | 3.67× |
| Cell 1 | diagnostic | Reference | 0.132 | 0.255 | 0.497 | 3.78× |
| Cell 1 | diagnostic | Pop19 | 0.213 | 0.418 | 0.790 | 3.71× |
| Cell 1 | diagnostic | Joint19 | 0.214 | 0.416 | 0.789 | 3.69× |
| Cell 1 | diagnostic | Blend75 | 0.212 | 0.418 | 0.791 | 3.72× |
| 3E/1I | lean | Reference | 0.081 | 0.159 | 0.311 | 3.83× |
| 3E/1I | lean | Pop19 | 0.446 | 0.859 | 1.665 | 3.74× |
| 3E/1I | lean | Joint19 | 0.440 | 0.859 | 1.649 | 3.74× |
| 3E/1I | lean | Blend75 | 0.441 | 0.860 | 1.659 | 3.76× |
| 3E/1I | diagnostic | Reference | 0.081 | 0.158 | 0.312 | 3.86× |
| 3E/1I | diagnostic | Pop19 | 0.443 | 0.859 | 1.652 | 3.73× |
| 3E/1I | diagnostic | Joint19 | 0.441 | 0.857 | 1.659 | 3.76× |
| 3E/1I | diagnostic | Blend75 | 0.442 | 0.855 | 1.657 | 3.75× |

### Capacity planning

The fixed workload repeats each of the 16 configurations 100 times.
For a given concurrency its estimate sums 100 × episode duration divided
by the measured median rate. To check contention, the last two columns
compare five waves per configuration under perfect serial-based scaling
with actual timed batch sums. The wave workload grows with concurrency.
These checks use the benchmark sample itself, with no independent forecast test.

| Workers | Fixed workload (hours) | Episodes in measured waves | Ideal (s) | Actual (s) |
|---:|---:|---:|---:|---:|
| 1 | 1.169 | 80 | 210.4 | 209.0 |
| 2 | 0.599 | 160 | 210.4 | 215.1 |
| 4 | 0.309 | 320 | 210.4 | 222.9 |

Elapsed time including warmups and orchestration was 781.7 s.
Historical fitting time is unknown. For fitting overhead F in seconds,
divide F by saved_s_per_trial in serial.csv and round up. Nonpositive
savings give no break-even point. Include shared teacher generation,
passive identification, calibration and failed searches in that overhead.

## Logical state inventory

The untimed inventory counts voltage nodes, density-mechanism gates,
native bulk calcium, learned reservoir values, filter/history values and
the held local calcium driving SK. Gates include inserted mechanisms with
zero conductance. The count excludes solver workspace and does not measure degrees
of freedom or a byte estimate for a complete process.

| Fixture | Model | V | Gates | Ca | Reservoir | History | SK input | Listed total |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Cell 1 | Reference | 642 | 4047 | 378 | 0 | 0 | 0 | 5067 |
| Cell 1 | Pop19 | 19 | 96 | 7 | 195 | 19 | 5 | 341 |
| Cell 1 | Joint19 | 19 | 96 | 7 | 195 | 19 | 5 | 341 |
| Cell 1 | Blend75 | 19 | 96 | 7 | 195 | 19 | 5 | 341 |
| 3E/1I | Reference | 2244 | 14781 | 1392 | 0 | 0 | 0 | 18417 |
| 3E/1I | Pop19 | 57 | 398 | 32 | 764 | 79 | 26 | 1356 |
| 3E/1I | Joint19 | 57 | 398 | 32 | 764 | 79 | 26 | 1356 |
| 3E/1I | Blend75 | 57 | 398 | 32 | 764 | 79 | 26 | 1356 |

### Buffers and event costs

Selected static arrays are G, C, projection weights, pooling matrices and
the reservoir fit for each reduced cell. The native teacher has no corresponding
arrays. Morphology, mechanism parameters, auxiliary objects, solver workspace,
native queue allocation and library memory are outside this partial census.
Buffer bytes cover the listed diagnostic vectors and episode arrays in state.json.
Queue peaks below exclude external events and are reconstructed from source
times and delays across all recurrent routes. They measure event counts.

| Fixture | Model | Selected arrays (bytes) | Diagnostic buffers (bytes) | External events | Peak recurrent in flight |
|---|---|---:|---:|---:|---:|
| Cell 1 | Reference | 0 | 476,352 | 0 | 0 |
| Cell 1 | Pop19 | 117,544 | 476,352 | 0 | 0 |
| Cell 1 | Joint19 | 117,544 | 476,352 | 0 | 0 |
| Cell 1 | Blend75 | 117,544 | 476,352 | 0 | 0 |
| 3E/1I | Reference | 0 | 1,064,016 | 206 | 8 |
| 3E/1I | Pop19 | 399,704 | 1,747,088 | 206 | 7 |
| 3E/1I | Joint19 | 399,704 | 1,747,088 | 206 | 7 |
| 3E/1I | Blend75 | 399,704 | 1,747,088 | 206 | 7 |

Each excitatory cell has five external Exp2Syn sites. The circuit adds
six recurrent excitatory synapses, three inhibitory synapses and three
connections to the point inhibitor. Each Exp2Syn contributes two kinetic
states. Each learned edge retains one weight, one pretrace and an 821-sample
pretrace history. The legacy learner also holds twelve rest values,
821 arrival buckets and six update records per edge. Increasing fan-in
raises edge and history storage even at a fixed cell count. The number
of queued events also depends on traffic and delay.

[Protocol](../../E04.md) · [Reproduction](../../REPRODUCE.md#e04) · [Serial CSV](serial.csv) · [Throughput CSV](throughput.csv) · [State details](state.json)
