# Suffix decoding latency, RTX 4070 SUPER (`runs/sd_bench/times.jsonl`)

51 requests, 153 model calls, 3 reps, order shuffled per rep. Seconds per request = sum over its calls (app choice, plan, screens), mean over reps. CI: paired bootstrap over requests, 10,000 draws.

## all (51 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 5.23 | 3.60 | 3.08 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.45x | 1.70x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.40x | 1.64x |

- gemma - ours, s/request: +2.155 [+1.791, +2.540] (median +2.044); relative to gemma: +36.755 [+32.898, +40.291] (median +39.046) %
- gemma - tree, s/request: +1.632 [+1.309, +1.988] (median +1.216); relative to gemma: +26.542 [+23.103, +29.825] (median +26.233) %
- tree - ours, s/request: +0.523 [+0.406, +0.635] (median +0.547); relative to tree: +13.653 [+10.230, +16.854] (median +12.583) %

## ui (42 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 3.90 | 2.43 | 2.12 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.61x | 1.84x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.53x | 1.82x |

- gemma - ours, s/request: +1.781 [+1.386, +2.215] (median +1.593); relative to gemma: +42.370 [+38.571, +46.034] (median +43.852) %
- gemma - tree, s/request: +1.469 [+1.095, +1.883] (median +1.217); relative to gemma: +31.734 [+27.570, +35.894] (median +30.616) %
- tree - ours, s/request: +0.312 [+0.206, +0.406] (median +0.222); relative to tree: +14.116 [+8.150, +19.055] (median +13.069) %

## plan (47 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 2.00 | 1.54 | 1.25 |
| speedup vs gemma (ratio of sums) | 1.00x | 1.30x | 1.60x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 1.30x | 1.64x |

- gemma - ours, s/request: +0.754 [+0.616, +0.903] (median +0.701); relative to gemma: +36.538 [+32.710, +40.255] (median +37.725) %
- gemma - tree, s/request: +0.466 [+0.364, +0.584] (median +0.355); relative to gemma: +21.764 [+19.185, +24.440] (median +21.287) %
- tree - ours, s/request: +0.287 [+0.217, +0.362] (median +0.241); relative to tree: +18.883 [+15.101, +22.646] (median +20.751) %

## apps (51 requests)

| | gemma | tree | ours |
|---|---|---|---|
| mean s/request | 0.18 | 0.19 | 0.18 |
| speedup vs gemma (ratio of sums) | 1.00x | 0.96x | 0.96x |
| speedup vs gemma (mean of per-request ratios) | 1.00x | 0.96x | 0.96x |

- gemma - ours, s/request: -0.007 [-0.011, -0.002] (median -0.005); relative to gemma: -4.751 [-7.424, -2.040] (median -2.619) %
- gemma - tree, s/request: -0.008 [-0.012, -0.003] (median -0.011); relative to gemma: -5.579 [-8.286, -2.691] (median -6.871) %
- tree - ours, s/request: +0.001 [-0.001, +0.004] (median +0.002); relative to tree: +0.554 [-1.227, +2.275] (median +0.467) %

- gemma: tokens/pass 0.99, accepted/drafted 0/0, draft time 0.0% of total, output equal to the recorded plain output 408/459
- tree: tokens/pass 1.73, accepted/drafted 9942/25695, draft time 0.1% of total, output equal to the recorded plain output 417/459
- ours: tokens/pass 2.28, accepted/drafted 13164/32649, draft time 0.3% of total, output equal to the recorded plain output 417/459
