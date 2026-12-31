# WQF7002 · MenuMate

[Open MenuMate on Hugging Face Spaces](https://huggingface.co/spaces/CodingSu/MenuMate) · [ZeroGPU results and screenshots](assignments/a1/evidence/zerogpu/)

The public Gradio Space uses Qwen3-4B-Instruct-2507 on ZeroGPU. Visitor quotas apply. If anonymous GPU calls are exhausted, sign in to Hugging Face or wait for a reset. The app never asks visitors to paste credentials.

## Local router version

Open the **WQF7002** folder in PyCharm. Select the existing interpreter at `.venv/bin/python` and run [app.py](app.py). From a terminal in this directory, run

```sh
.venv/bin/python app.py
```

For a fresh checkout, create the environment with Python 3.12 and install dependencies first.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `HF_TOKEN` there or use [the macOS Keychain helper](scripts/configure_hf_token.py). Exported variables take precedence. The Hugging Face router uses `openai/gpt-oss-20b` by default. An optional `HF_MODEL` override must support tool calls. Hosted inference requires provider access and available credits.

## Where to work

| Location | Purpose |
| --- | --- |
| [app.py](app.py) | Gradio interface and examples |
| [menumate/agent.py](menumate/agent.py) | Shared entry point. Calling `process(text)` returns an answer and a list of tool traces. |
| [menumate/tools.py](menumate/tools.py) | Four sample recipes, bilingual search, scaling for 1–12 servings, shopping lists, schemas and validation |
| [menumate/guardrails.py](menumate/guardrails.py) | Input restrictions applied before inference |
| [menumate/huggingface.py](menumate/huggingface.py) | Model configuration, credentials and network requests |
| [menumate/formatting.py](menumate/formatting.py) | English and Chinese answers grounded in tool results |
| [Assignment 1](assignments/a1/) | Design, evaluation and [recorded evidence](assignments/a1/evidence/) |
| [Assignment 2](assignments/a2/) | Responsible AI audit, frozen baseline, improved agent, [test results](assignments/a2/test_suite.csv), [screenshots](assignments/a2/evidence/screenshots/) and [source ZIP](assignments/a2/MenuMate_A2_Source.zip) |

## Evaluation

```sh
.venv/bin/python -m tests.test_scenarios
.venv/bin/python -m assignments.a1.run_live_scenarios
```

The first command runs 22 scripted checks offline. The second runs the local GPT-OSS router evaluation and sends live requests to Hugging Face and saves a timestamped folder under `assignments/a1/runs/`. HTTP 402 marks affected cases as blocked. Append `--render-only` to regenerate cards from the latest new run without inference. Browser screenshots are captured separately.

The recorded A1 evidence is a snapshot. Future runs use the current shared code. Local archives hold the earlier scripted report generator, rendered drafts and Ollama records.

## Deployment

The deployed dependency pins and Space metadata are in [scripts/deploy_space.py](scripts/deploy_space.py). The owner can redeploy with `.venv/bin/python scripts/deploy_space.py` using a private HF_DEPLOY_TOKEN in the ignored .env file. The script uploads an explicit runtime file list. No token is sent as an application secret. The Space loads the pinned model from the Hub at startup.
