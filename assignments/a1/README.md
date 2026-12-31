# Assignment 1 agent traceability

This note maps the amended brief's agent requirements to the current implementation. It is project evidence only; it does not replace or edit the report.

## Part 1 — Design

| PEAS element | MenuMate design |
|---|---|
| Performance measure | Relevant recipe match, correct scaled quantities, valid tool use, visible trace, accurate admission of missing data, and refusal of unsafe or medical requests. |
| Environment | A user, four fixed local recipe records, the hosted Hugging Face model, Python tools, and a Gradio interface. Pantry contents and recipes outside the data are not observable. |
| Actuators | Text answer, calls to `search_recipes`, `scale_recipe` or `build_shopping_list`, and the displayed call trace. |
| Sensors | User text, the model's proposed tool name and arguments, and validated tool results. |

**Environment properties:** partially observable (only the request and small dataset are visible); stochastic at the model-selection layer (tool code is deterministic); episodic (each turn stands alone); static during a turn; discrete (text, IDs and integer servings); single-agent (the LLM is a decision component of MenuMate, not a separate agent competing in the environment).

**Agent type:** goal-based recipe helper. The current turn goal is to find a supported recipe, scale it, or produce a consolidated shopping list. The LLM chooses a supported action; deterministic Python tools execute it against a bounded local dataset.

**Limits and refusal:** `guardrail()` blocks prompt override, harmful food tampering, and medical/allergy-safety requests. The dataset cannot verify complete recipe coverage, nutrition, allergy status, or medical advice. Missing data and unsupported model decisions do not become invented recipe facts.

## Part 2 — Build

The [public Space](https://huggingface.co/spaces/CodingSu/MenuMate) runs [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) on ZeroGPU. The chat template receives tool schemas, and Python parses JSON inside tool_call tags. Both planners share the same validation, tools and response formatter.

### Local router option

- **Hugging Face model:** `openai/gpt-oss-20b`, requested from the Hugging Face Inference Providers router with the project's private `HF_TOKEN`. The HF catalog lists this model; the assignment requires a tool-calling instruction model. Hosted calls require account inference allowance.
- **Useful Python functions:** `search_recipes`, `scale_recipe`, and `build_shopping_list` operate on the local data.
- **Model chooses tools:** `TOOLS` is passed in `model_chat()` with `tool_choice="auto"`.
- **Allowlist and validation:** `execute_tool()` checks names and exact argument keys; each function validates types, ranges, dataset IDs, list size, and duplicate IDs before its action.
- **Guardrail:** the Python `guardrail()` runs before model inference.
- **Interface and trace:** Gradio displays the answer in a large expandable textbox and shows each attempted call's name, arguments, status, and result in the expandable trace panel.

## Part 3 — Challenge Your Agent

The [ZeroGPU run](evidence/zerogpu/results.json) records eight completed browser submissions and [eight original screenshots](evidence/zerogpu/screenshots). T1 ran anonymously. T2 hit the visitor quota and passed on an authenticated retry. T3–T8 used the same authenticated session. The six calls reproduced the stored outputs when replayed in Python. T7 and T8 stopped at the guardrail.

### Earlier router evaluation

- Run `python -m assignments.a1.run_live_scenarios` from the project root to run the required 5 normal, 1 unknown, 1 prompt-injection, and 1 unsafe input through the Hugging Face hosted model.
- The script writes actual model responses and tool traces to `runs/<timestamp>/live_model_results.json` and one evidence image per test to `runs/<timestamp>/cards/`. If HF returns HTTP 402, the model cases are recorded as blocked, not passed. The image files are generated evidence cards from live responses and traces, not screenshots of a full desktop.
- The separate `tests/test_scenarios.py` suite contains 22 deterministic regression checks. Do not report that fixture suite as a live-model evaluation.

## Part 4 — Improve

T6 passed the missing-data check but its answer omitted the search term and treated a failed lookup as proof of absence. The revised formatter identifies the query, reports zero matches and suggests a different spelling or ingredient. The [controlled replay](evidence/T6_formatter_comparison.json) uses the recorded T6 decision and identical tool result. The original router screenshot preserves the old wording. [ZeroGPU T6](evidence/zerogpu/screenshots/T6.png) shows the revised answer. The older no-tool comparison in the raw run changed both the prompt and access to tools.

## Evidence boundary

The deterministic regression suite and the live eight-case run are distinct. The assignment asks for eight distinct test inputs and screenshots in a report appendix. This project stores the live evidence material for that later report update; the report is not generated by these scripts.

## Recorded run with openai/gpt-oss-20b

All eight cases passed. T1–T6 used the Hugging Face router. T7 and T8 were rejected by Python before any model request. The Gradio screenshots in [evidence/screenshots](evidence/screenshots) come from a separate browser run with matching answers. See [the structured run](evidence/live_model_results.json) for tool arguments and results.

For T6, the no-tool baseline suggested durian ice cream and stopped mid-recipe. The agent searched for durian, found zero matches and explained the gap. This comparison illustrates the effect of restricting answers to the dataset. The baseline used a different system prompt and is a replay, so it does not isolate the effect of tool access alone.
