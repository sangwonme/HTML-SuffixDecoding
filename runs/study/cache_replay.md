# 캐시 기여도: CPU 정확 재생 (`scripts/study_cache_replay.py`)

모든 수치의 출처는 `runs/study/cache_replay.json`이며, 괄호 안은 그 파일의 키다. 스냅샷 2026-12-18 18:00.

## 방법

- `Engine.generate`의 루프를 그대로 재생한다. 초안은 `suffix.best_draft`(DEPTH 24)를 import해 만들고, 목표는 기록된 plain greedy 출력이다(이상적 greedy target).
- 예측 시간 = 패스마다 C(초안 길이+1)의 합. C(n)은 record 실행이 잰 패스 시간이다(`snapshot.cost_lines.record`). **forward 수 기반 예측이며 wall-clock이 아니다**(prefill, 초안 계산 시간 제외).
- 비교는 요청 단위 짝 차이, 부트스트랩 10,000회. 감소율은 요청 평균과 합계 기준을 함께 쓴다.
- 재생에서는 `Cache.w`를 int64로 바꿔 썼다. 값이 같아 초안도 같다. int32이면 `searchsorted`가 Python int와 비교하려고 패스마다 열 전체를 형변환해서, UI 0.59M 토큰 캐시에서 재생이 패스당 15.7 ms에서 0.3 ms로 빨라졌다(CPU 1코어, 결과 동일 확인).
- 평가: 팀 요청 51개, 모델 호출 153개(`runs/sd_bench/prompts.jsonl`). 캐시에는 없다.
- **캐시 크기(이 수치에 쓴 것)**: 완료된 단위 673개 / 계획 673개(use case와 추가 요청; 완료분 중 추가 요청 350개)(`snapshot.cache_use_cases_done`, `runs/cache/done.jsonl` 기준), UI 항목 999개·96,137 토큰, plan 항목 740개 + 호출 형식 = 55,297 토큰(`snapshot.cached_tokens_full`).

## 시뮬레이터 검증

- record(gemma 모드) 패스 수 = 출력 길이(+종료 토큰): 153/153 (`snapshot.record_passes_equal_len_plus_eos`).
- 캐시 생성 실행(ours 모드, 처음 309개 호출, 그때의 부분 캐시 재구성): 패스 수 일치 307/309 (`checks.build`). 로그에는 C(n)이 0.1 ms 단위로 반올림되어 있어, 비용 인식 길이 선택에서 근소한 동률이 뒤바뀔 수 있다. 따로 확인한 불일치 4건(catchtable-1 plan, kb_bank-1/1·musinsa-1·oliveyoung-1 ui)은 모두 C(n)에 ±0.02–0.05·n ms를 더하면 패스·초안·수락 수가 로그와 정확히 같아졌다.
- GPU 측정 `runs/sd_bench/times.jsonl`: 일치 1257/1377, 출력이 record와 같은 행 1242/1242, 다른 행 15/135 (`checks.times`).

## 1. gemma / tree / ours (전체 캐시)

| 단계 | gemma 예측 ms | tree | ours | ours 속도향상(합계) | tokens/pass tree → ours |
|---|---|---|---|---|---|
| all | 218,917 | 137,167 | 112,053 | 1.954x [1.868, 2.037] | 1.762 → 2.293 |
| plan | 53,862 | 35,487 | 23,930 | 2.251x [2.073, 2.442] | 1.721 → 2.702 |
| ui | 158,287 | 95,148 | 81,590 | 1.940x [1.815, 2.061] | 1.824 → 2.284 |

(`totals`, `ours_vs_gemma.<단계>.speedup_sum`)

- 캐시의 몫(ours vs tree), all: 요청 평균 +18.0% (중앙값 +15.6%, 95% CI [+14.8, +21.3], 유의), 합계 기준 +18.3% [+15.5, +21.4] (`ours_vs_tree.all`)
- tree vs gemma, all: 요청 평균 +31.5% (중앙값 +31.3%, 95% CI [+27.3, +35.3], 유의), 합계 기준 +37.3% [+34.3, +40.0] (`tree_vs_gemma.all`)
- 캐시의 몫(ours vs tree), plan: 요청 평균 +33.0% (중앙값 +35.5%, 95% CI [+28.3, +37.4], 유의), 합계 기준 +32.6% [+26.2, +38.4] (`ours_vs_tree.plan`)
- tree vs gemma, plan: 요청 평균 +32.3% (중앙값 +33.0%, 95% CI [+28.9, +35.8], 유의), 합계 기준 +34.1% [+30.6, +37.5] (`tree_vs_gemma.plan`)
- 캐시의 몫(ours vs tree), ui: 요청 평균 +16.7% (중앙값 +14.7%, 95% CI [+13.3, +20.5], 유의), 합계 기준 +14.2% [+11.3, +17.7] (`ours_vs_tree.ui`)
- tree vs gemma, ui: 요청 평균 +34.0% (중앙값 +34.3%, 95% CI [+30.3, +37.8], 유의), 합계 기준 +39.9% [+35.8, +43.1] (`tree_vs_gemma.ui`)

## 2. 캐시 크기

| 캐시 % | UI 토큰(seed 평균) | tree 대비 감소 all / plan / ui (%, 3 seed 평균) | gemma 대비 속도향상 all |
|---|---|---|---|
| 10 | 8,134 | 10.6 / 21.9 / 7.1 | 1.784x |
| 25 | 23,876 | 14.0 / 26.1 / 10.4 | 1.855x |
| 50 | 49,278 | 15.1 / 29.2 / 10.9 | 1.881x |
| 75 | 72,448 | 16.7 / 31.4 / 12.3 | 1.915x |
| 100 | 96,137 | 18.3 / 32.6 / 14.2 | 1.954x |

- 캐시가 두 배가 될 때 tree 대비 감소율 증가(OLS 기울기, %p): all +2.10, plan +3.24, ui +1.81 (`scaling.slope_pp_per_doubling_vs_tree`). 점 추정이며 CI 없음.

## 3. 구성 (감소율은 tree 대비, all)

- use case 첫 턴만: 요청 평균 +14.7% (중앙값 +14.1%, 95% CI [+11.8, +17.8], 유의), 합계 기준 +15.3% [+12.6, +18.2]; 전체 캐시와의 차이(음수 = 더 느림) 합계 기준 -3.7% (`composition.comp_cases`)
- use case + 후속 탭: 요청 평균 +16.2% (중앙값 +14.1%, 95% CI [+13.0, +19.4], 유의), 합계 기준 +16.5% [+13.7, +19.6]; 전체 캐시와의 차이(음수 = 더 느림) 합계 기준 -2.2% (`composition.comp_cases_taps`)
- 전체(+ 추가 요청 350개, `snapshot.extra_requests_done`) = 1절 ours.

## 4. 처음 보는 앱 (감소율은 tree 대비)

요청의 앱(팀 케이스의 app 필드 ∪ record의 apps 단계가 고른 앱)과 겹치는 캐시 use case를 모두 뺐다. 캐시 use case의 앱 = id의 앱 ∪ app 필드 ∪ 생성 때 고른 앱(가장 엄격한 정의).

- 호출 형식 유지, all: 요청 평균 +11.9% (중앙값 +11.6%, 95% CI [+8.9, +14.9], 유의), 합계 기준 +12.5% [+9.9, +15.2] (`unseen_app.unseen_forms.vs_tree.all`)
- 호출 형식 유지, plan: 요청 평균 +23.0% (중앙값 +24.1%, 95% CI [+18.2, +27.5], 유의), 합계 기준 +23.4% [+17.2, +29.2] (`unseen_app.unseen_forms.vs_tree.plan`)
- 호출 형식 유지, ui: 요청 평균 +11.7% (중앙값 +10.7%, 95% CI [+8.3, +15.2], 유의), 합계 기준 +9.3% [+6.8, +11.9] (`unseen_app.unseen_forms.vs_tree.ui`)
  - 전체 캐시와의 차이(음수 = 더 느림), all 합계 기준 -7.1% (`unseen_app.unseen_forms.vs_ours_full`)
- 그 앱의 호출 형식도 제거, all: 요청 평균 +9.7% (중앙값 +10.0%, 95% CI [+7.1, +12.2], 유의), 합계 기준 +10.1% [+7.7, +12.5] (`unseen_app.unseen_noforms.vs_tree.all`)
- 그 앱의 호출 형식도 제거, plan: 요청 평균 +11.7% (중앙값 +11.4%, 95% CI [+6.9, +16.6], 유의), 합계 기준 +14.1% [+8.6, +19.4] (`unseen_app.unseen_noforms.vs_tree.plan`)
  - 전체 캐시와의 차이(음수 = 더 느림), all 합계 기준 -10.1% (`unseen_app.unseen_noforms.vs_ours_full`)

## 5. 효율 손잡이 (dev에서만 고름)

dev = 캐시 use case의 20%(135개, 호출 590개)를 목표로, 나머지 80%를 캐시로 썼다. 후보: MIN_P [0.1, 0.15, 0.2, 0.3] × 같은 캐시 항목 중복 제거(d) × 앱 단위 트리(a: 같은 앱 use case만 모은 두 번째 캐시). dev 총 예측 시간으로 골랐다. dev 수치는 튜닝에 쓴 데이터라 낙관적이다.

| 설정(dev 예측 ms 순, 상위 5 + 기본값 + tree) | dev 예측 ms |
|---|---|
| ours_p0.1_d1_a0 | 371,115 |
| ours_p0.1_d0_a0 | 371,145 |
| ours_p0.1_d1_a1 | 372,124 |
| ours_p0.15_d1_a1 | 372,164 |
| ours_p0.1_d0_a1 | 372,169 |
| ours_p0.2_d0_a0 | 375,286 |
| tree_p0.2 | 477,754 |

- dev 최선: `ours_p0.1_d1_a0`. 기본값 `ours_p0.2_d0_a0` 대비 dev에서 all 요청 평균 -0.4% (중앙값 -1.0%, 95% CI [-1.2, +0.5], 유의하지 않음), 합계 기준 +1.1% [+0.4, +1.8] (`knobs.best_vs_default_dev`, 전체 표는 `knobs.dev`).
- 그 한 설정을 평가 요청 51개에 한 번만 적용(튜닝에 안 쓴 데이터): 기본값 대비 all 요청 평균 -0.5% (중앙값 +0.5%, 95% CI [-1.7, +0.6], 유의하지 않음), 합계 기준 +0.6% [-0.6, +1.6] (`knobs.eval_best_vs_default`).
