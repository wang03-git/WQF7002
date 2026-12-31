#!/bin/zsh
set -eu
cd "${0:A:h:h}"
.venv/bin/python - <<'PY'
from pathlib import Path
import getpass, os, re, tempfile
from huggingface_hub import HfApi
path = Path(".env")
if not os.isatty(os.open("/dev/tty", os.O_RDONLY)):
    raise SystemExit("Please open this script in Terminal.")
token = getpass.getpass("Paste HF_DEPLOY_TOKEN (hidden), then press Return: ").strip()
if not re.fullmatch(r'hf_[a-zA-Z0-9]+',token):
    raise SystemExit("Invalid token format. No changes made.")
try:
    account = HfApi(token=token).whoami()
except Exception:
    raise SystemExit("Could not verify token. No changes made.")
if account["name"] != "CodingSu" or account["auth"]["accessToken"]["role"] != "write":
    raise SystemExit("Use a CodingSu Write token. No changes made.")
lines = path.read_text().splitlines()
if token in path.read_text() and not any(line.strip()=="HF_DEPLOY_TOKEN="+token for line in lines):
    raise SystemExit("Use a separate deployment token.")
with tempfile.NamedTemporaryFile(mode="w", dir=".", prefix=".env.",delete=False) as tmp:
    for line in lines:
        if line.partition("=")[0].strip() != "HF_DEPLOY_TOKEN":
            print(line,file=tmp)
    print("HF_DEPLOY_TOKEN="+token,file=tmp)
os.replace(tmp.name,path)
print("Saved HF_DEPLOY_TOKEN locally for CodingSu.")
PY
