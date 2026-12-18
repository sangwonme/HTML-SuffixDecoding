# Suffix decoding latency, RTX 4070 SUPER (`runs/sd_bench/times.jsonl`)

51 requests, 156 model calls, 3 reps, order shuffled per rep. Seconds per request = sum over its calls (app choice, plan, screens), mean over reps. CI: paired bootstrap over requests, 10,000 draws.

## all (51 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 15.08 | 10.52 | 8.40 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.43x | 1.80x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.38x | 1.77x |

- gemma - ours, s/request: +6.684 [+5.509, +7.967] (median +5.991); relative to gemma: +40.587 [+36.369, +44.576] (median +44.117) %
- gemma - tree, s/request: +4.566 [+3.507, +5.749] (median +3.669); relative to gemma: +25.056 [+21.278, +28.795] (median +26.523) %
- tree - ours, s/request: +2.118 [+1.610, +2.618] (median +1.989); relative to tree: +20.138 [+15.864, +24.295] (median +19.898) %

## ui (45 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 14.09 | 9.61 | 7.70 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.47x | 1.83x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.41x | 1.91x |

- gemma - ours, s/request: +6.398 [+5.265, +7.639] (median +5.218); relative to gemma: +44.878 [+40.997, +48.453] (median +46.854) %
- gemma - tree, s/request: +4.485 [+3.374, +5.746] (median +3.883); relative to gemma: +26.535 [+22.227, +30.630] (median +28.492) %
- tree - ours, s/request: +1.913 [+1.381, +2.413] (median +1.809); relative to tree: +23.154 [+17.982, +28.267] (median +21.556) %

## plan (47 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 2.63 | 1.97 | 1.51 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.34x | 1.75x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.34x | 1.81x |

- gemma - ours, s/request: +1.127 [+0.945, +1.329] (median +0.976); relative to gemma: +42.181 [+38.622, +45.691] (median +43.617) %
- gemma - tree, s/request: +0.662 [+0.519, +0.823] (median +0.551); relative to gemma: +23.859 [+21.011, +26.745] (median +23.686) %
- tree - ours, s/request: +0.465 [+0.374, +0.567] (median +0.413); relative to tree: +24.042 [+20.518, +27.642] (median +21.991) %

## apps (51 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 0.22 | 0.22 | 0.22 |
| speedup vs gemma (ratio of sums) | 1.00x | 0.99x | 1.00x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 0.99x | 1.01x |

- gemma - ours, s/request: +0.000 [-0.009, +0.010] (median -0.002); relative to gemma: -2.133 [-7.226, +2.974] (median -1.072) %
- gemma - tree, s/request: -0.002 [-0.011, +0.007] (median -0.006); relative to gemma: -3.187 [-7.822, +1.293] (median -2.818) %
- tree - ours, s/request: +0.002 [-0.005, +0.009] (median +0.002); relative to tree: +0.534 [-3.093, +4.197] (median +1.322) %

- gemma: tokens/pass 0.99, accepted/drafted 0/0, draft time 0.0% of total, output equal to the recorded plain output 354/468
- tree: tokens/pass 1.64, accepted/drafted 24414/67116, draft time 0.1% of total, output equal to the recorded plain output 342/468
- ours: tokens/pass 2.29, accepted/drafted 35181/99675, draft time 0.4% of total, output equal to the recorded plain output 351/468
