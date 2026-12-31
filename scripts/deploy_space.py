"""Publish the minimal MenuMate app to a new public Gradio Space."""
import os
import re
from pathlib import Path
from huggingface_hub import HfApi, CommitOperationAdd

ROOT = Path(__file__).resolve().parents[1]
SPACE = "CodingSu/MenuMate"
CARD = """---
title: MenuMate
emoji: 🍅
colorFrom: green
colorTo: yellow
sdk: gradio
sdk_version: 5.49.1
python_version: "3.12.12"
app_file: app.py
---
# MenuMate

Search four recipes, scale ingredients for 1–12 servings or combine shopping lists.
Expand the trace to see which tools ran. The planner runs Qwen3-4B-Instruct-2507 on ZeroGPU. Do not enter private information.
"""

def main():
    settings = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() in {"HF_TOKEN", "HF_DEPLOY_TOKEN"}:
            settings[key.strip()] = value.strip().strip("\"'")
    deploy = os.getenv("HF_DEPLOY_TOKEN") or settings.get("HF_DEPLOY_TOKEN")
    infer = os.getenv("HF_TOKEN") or settings.get("HF_TOKEN")
    if not deploy or deploy == infer:
        raise SystemExit("Set separate HF_DEPLOY_TOKEN and HF_TOKEN values in .env.")
    names = ["app.py", "requirements.txt"] + [
        f"menumate/{name}.py" for name in
        ("__init__", "agent", "tools", "huggingface", "guardrails", "formatting", "zerogpu")
    ]
    files = {name: (ROOT / name).read_bytes() for name in names}
    files["requirements.txt"] += b"\nspaces\ntorch==2.8.0\ntransformers==4.57.3\naccelerate>=1.2,<2\n"
    files["README.md"] = CARD.encode()
    if any(re.search(rb"hf_[A-Za-z0-9]{20,}", data) or deploy.encode() in data or (infer and infer.encode() in data) for data in files.values()):
        raise SystemExit("Credential detected in deployment files.")
    api = HfApi(token=deploy)
    if api.whoami()["name"] != SPACE.split("/")[0]:
        raise SystemExit("Wrong Space owner.")
    api.create_repo(SPACE, repo_type="space", space_sdk="gradio", space_hardware="zero-a10g", private=False, exist_ok=True)
    existing = set(api.list_repo_files(SPACE, repo_type="space"))
    if existing - set(files) - {".gitattributes"}:
        raise SystemExit("Review unexpected files in the Space before publishing.")
    api.create_commit(repo_id=SPACE, repo_type="space", commit_message="Deploy MenuMate",
        operations=[CommitOperationAdd(path_in_repo=k, path_or_fileobj=v) for k,v in files.items()])

    print("https://huggingface.co/spaces/" + SPACE)

if __name__ == "__main__":
    main()
