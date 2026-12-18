# SETUP — Generative UI + Suffix Decoding 재현

이 문서대로 따라 하면 clone한 뒤 바로 데모를 띄우고 SD 측정을 재현할 수 있습니다.

- 기준 환경: Windows 11, RTX 4070 SUPER 12 GB, Python 3.11(uv).
- 맥(Apple Silicon)은 6절을 보세요.

캐시(`runs/cache/ui.jsonl`, `plan.jsonl`)는 git에 들어 있으므로 따로 만들 필요가 없습니다.

## 1. 환경 (약 5분, 약 6 GB)
```bash
git clone <repo> && cd HTML-SuffixDecoding
uv venv --python 3.11 .venv
uv pip install --python .venv torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install --python .venv transformers==5.22.2 bitsandbytes==0.50.2 accelerate==1.15.0 tokenizers==0.23.3 \
    huggingface_hub==2.4.0 safetensors==0.8.0 numpy==2.4.6 psutil==7.2.2
```
아래 명령은 모두 Git Bash 기준입니다. 파이썬은 항상 `-I`로 실행합니다.

## 2. 모델 (Gemma 4 E4B QAT, 15 GB 다운로드, 약 30분)
```bash
.venv/Scripts/python.exe -I scripts/download_models.py E4B
sha256sum models/gemma-4-E4B-it-qat-q4_0-unquantized/model.safetensors
# ad8ef515194b15ab13b6f98d54d37652b691c9a2c787cdf7ed5f951f5ed2c7fa
```
- 받은 폴더는 `models/gemma-4-E4B-it-qat-q4_0-unquantized`이고, 코드의 기본 경로가 이 폴더입니다.
- 다른 곳에 두었다면 `GENUI_MODEL=<폴더>`로 지정합니다.
- 로드할 때 GPU 4비트(NF4)로 양자화하며, VRAM은 약 6 GB를 씁니다. 여유 RAM이 8 GB보다 적으면 로드를 거부합니다.

## 3. 확인 (모델 가중치 없이 수 초)
```bash
.venv/Scripts/python.exe -I scripts/test_suffix.py     # "ok" 두 줄과 "skip  engine tests: no mlx"가 나오면 정상
```
- 이 스크립트는 SD 매칭 규칙과 캐시 빌드를 검사합니다.
- 엔진 검사(SD를 써도 출력이 같은지)는 MLX에서만 돕니다(6절).
- CUDA 엔진은 실측으로 확인합니다. `runs/sd_bench/report.md`의 "output equal to the recorded plain output" 항목을 보세요.

## 4. 데모
```bash
.venv/Scripts/python.exe -I scripts/serve_app.py --model genui.gemma_model:ours     # SD + 캐시
.venv/Scripts/python.exe -I scripts/serve_app.py --model genui.gemma_model:gemma    # 비교용, SD 없음
```
- 브라우저에서 http://127.0.0.1:8600/ 을 엽니다. 단계별 시간이 화면에 나옵니다.
- 처음 로드할 때 CUDA 그래프를 만드느라 30–60초가 걸립니다.

## 5. 결과 재현 (GPU 약 1.5시간)
```bash
bash scripts/sd_chain.sh             # record(약 6분) -> 캐시 빌드(약 55분) -> 측정(약 30분) -> 보고서
bash scripts/sd_chain.sh skip-record # 기록 단계는 건너뜀 (runs/sd_bench/prompts.jsonl을 다시 씀)
.venv/Scripts/python.exe -I scripts/study_cache_replay.py   # CPU 재생 분석 -> runs/study/cache_replay.md
```
- 캐시를 처음부터 다시 만들려면 체인을 돌리기 전에 `runs/cache`를 지웁니다.
  - 그대로 두면 빌드 단계가 이어서 하다가 바로 끝납니다.
  - 프롬프트(`src/genui/agent.py`)나 모델을 바꿨다면 반드시 지워야 합니다. 캐시는 대상 모델이 직접 쓴 출력이어야 합니다.
- 측정 결과는 `runs/sd_bench/report.md`에 나옵니다. 우리 결과(51개 요청, 3회 반복)는 다음과 같습니다.

  | | 일반 Gemma | 요청 트리 | SD + 캐시 |
  |---|---|---|---|
  | 요청당 | 5.23초 | 3.60초 | 3.08초 (1.70x) |
  | 화면 호출 | 3.41초 | 2.12초 | 1.85초 |

  GPU가 다르면 절대 시간은 달라지지만, 배율은 비슷해야 합니다.
- 측정하는 동안에는 상위 폴더에 `.gpu_busy` 파일이 생깁니다. 다른 GPU 작업은 끝난 뒤에 하세요.

## 6. 맥 (Apple Silicon, MLX) — 이번 결과로는 검증하지 않음
```bash
uv venv --python 3.11 .venv && uv pip install --python .venv mlx-lm==0.31.3 numpy
# MLX 4bit E4B를 models/gemma-4-e4b-it-4bit 에 둡니다 (또는 GENUI_MODEL=<폴더>)
.venv/bin/python -I scripts/serve_app.py --model genui.mlx_gemma:ours
```
- 캐시는 CUDA의 QAT 모델이 만든 것입니다.
- 출력은 SD를 쓰든 안 쓰든 같습니다. 다만 모델이 다르면 캐시가 덜 맞아서 속도 이득이 줄 수 있습니다.

## 파일
| 경로 | 내용 |
|---|---|
| `src/genui/suffix.py` | SD 알고리즘 (요청 트리 + 캐시, 논문 방식) |
| `src/genui/gemma_model.py` | 정적 KV 캐시, CUDA 그래프, `gemma`/`tree`/`ours` |
| `src/genui/agent.py`, `data/ui_examples.json` | 프롬프트와 앱별 예시 화면 (에이전트가 작성) |
| `runs/cache/` | SD 캐시: 화면 999개(96k 토큰), 계획 740개(26k 토큰) |
| `runs/cache_v1/` | 옛 프롬프트로 만든 캐시 (비교용) |
| `scripts/build_cache.py`, `data/cache/extra_requests.json` | 캐시 빌드와 그 요청 |
| `scripts/bench_sd.py`, `scripts/sd_chain.sh` | GPU 측정 |
