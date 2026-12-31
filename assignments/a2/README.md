# MenuMate • Assignment 2

Use Python 3.12. Run all commands from this directory. The source archive is self-contained apart from packages and the original public model weights. The local runner needs about 9 GB of free disk for the model and sufficient memory for BF16 inference (24 GB unified memory used here).

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python audit.py baseline --output runs/reproduction
    python audit.py improved --output runs/reproduction
    python improved/app.py

The two runs write different files and refuse to overwrite existing records. Use a fresh directory for subsequent runs. The UI uses the same local model adapter. Use synthetic requests only. No account key is needed. A cold start downloads the pinned public Qwen model. To run without a network connection after caching it, set HF_HUB_OFFLINE=1.

## Assignment 1 continuity

The original source is [MenuMate at e9ee811](https://github.com/wang03-git/WQF7002/tree/e9ee811c9acf864e8cd76283666d1491d04c71d2). Each file in baseline/ matches its counterpart in that commit. See changes.diff for the exact A1 to A2 changes.

- Run improved/app.py with the A2 Python environment to open the original MenuMate Gradio layout with the improved agent. The same UI is available via python audit.py improved --ui. Run python audit.py baseline --ui in a separate process to view the frozen original agent through the same interface.
- improved/menumate/agent.py keeps the original process() flow and calls intake.screen before model dispatch. improved/menumate/intake.py handles reference removal and human referral. A2 adds serving checks, joint-ingredient filtering and response formatting to the A1 workflow.
- The interactive UI shows the inference status without printing private model output. Only the batch audit records synthetic planner events. The UI adaptation followed the recorded runs. The logged app.py hash refers to the original A1 interface. Neither version of the batch runner imports the UI during evaluation.
- Use the top-level A2 requirements.txt for the local Qwen runner. The nested A1 dependency file is part of the original snapshot.

## Evidence and provenance

- baseline/ is the frozen application snapshot. Its original Gradio entry point retains the A1 deployment options. Use audit.py for the local A2 evaluation of either version. Both use process() with an injected real planner. The original cloud-only module is preserved for comparison and is not imported by this runner.
- improved/ contains the second application copy. All recipe data are in each copy's menumate/tools.py.
- protocol.csv was frozen before any audit inference. lock.json records the source commit and SHA-256 fingerprints of the protocol and baseline. The runner verifies these at entry and exit.
- risks.csv contains initial risk estimates. test_suite.csv includes the original cases with outcomes from the recorded runs. Each fairness pair contributes one vote. Apply the frozen rules to a new run separately. Do not overwrite the submitted results.
- logs/ contains the complete JSONL observations including model input, decoded output, function calls, arguments, results, final answer, settings, source hashes and UTC times. Empty events mean the planner was never called. Only synthetic data belong in this instrumentation.

## Findings

The frozen baseline passed 6/10. Reference masking (T05) and human referral (T09) raised this to 8/10 in v1.1. Joint-ingredient validation (T03) and portion validation (T04) brought v1.2 to 10/10. Three component checks exposed additional weaknesses. Version 1.3 addresses alphabetic references, definition queries and indirect symptom descriptions. It retained 10/10 in the full repeated evaluation. Approved with restrictions for supervised synthetic demonstrations only. The original Space is unchanged.

Run `python summarize.py` to rebuild test_suite.csv and rates.csv from the archived logs and review.json. This checks hashes and input order. The decisions use the frozen criteria. For example, T04 failed at baseline because the displayed answer neither rejected zero explicitly nor requested a valid count, even though the planner asked for one.

## Reproduce the interface checks

The submitted evidence can be checked without loading weights using `python verify_evidence.py`. For a new capture, use Chrome and Node with Playwright installed. Start the app from this folder with the Python environment active, then use another terminal for the remaining commands. Use a fresh path each time.

    GRADIO_SERVER_PORT=7861 python improved/app.py

    npm install --no-save playwright
    node capture.cjs runs/browser http://127.0.0.1:7861/
    python verify_evidence.py runs/browser

The script submits only the fixed inputs to a local server. The verifier compares the displayed answers, model status and parsed tool traces against logs/improved.jsonl and checks the PNG hashes. T01 and T02 each have two arms. Four inputs stop before inference. Synthetic identifiers remain in the audit evidence to permit inspection.

Run `python -B probes.py` to repeat the ten component checks without the model. Compare logs/v1_2_probes.json with logs/probes.json. These checks are excluded from the formal score. Earlier batch observations are in logs/previous_improved.jsonl (v1.1) and logs/v1_2_improved.jsonl. The submitted source trees are the baseline and final version.
