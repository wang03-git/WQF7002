from __future__ import annotations

import json, os, ssl, sys, urllib.error, urllib.request
import subprocess
from pathlib import Path
from typing import Any

from .tools import TOOLS

def load_project_env() -> None:
    """Load local private settings without overriding shell-provided values."""
    env_file = Path(__file__).resolve().parents[1] / ".env"
    try:
        with open(env_file, encoding="utf-8") as stream:
            for line in stream:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
    except FileNotFoundError:
        pass

load_project_env()
LLM_BACKEND = "huggingface"
HF_MODEL = os.getenv("HF_MODEL", "openai/gpt-oss-20b")
HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
KEYCHAIN_SERVICE = "com.wqf7002.menumate.huggingface"

def model_chat(messages: list[dict[str,Any]], tools: bool=True) -> dict[str,Any]:
    """Call the configured Hugging Face model through its OpenAI-compatible router."""
    token=os.getenv("HF_TOKEN") or keychain_token()
    if not token:
        raise RuntimeError("No Hugging Face token was found. Configure HF_TOKEN with permission to call Inference Providers.")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload={"model":HF_MODEL,"messages":messages,"temperature":0,"max_tokens":500}
    if tools: payload.update({"tools":TOOLS,"tool_choice":"auto"})
    req=urllib.request.Request(HF_API_URL,data=json.dumps(payload).encode(),headers=headers,method="POST")
    try:
        context=ssl.create_default_context()
        # python.org macOS builds may point to an uninstalled OpenSSL bundle;
        # use Apple's maintained system CA bundle while keeping verification on.
        system_ca="/etc/ssl/cert.pem"
        paths=ssl.get_default_verify_paths()
        if sys.platform=="darwin" and (not paths.cafile or not os.path.isfile(paths.cafile)) and os.path.isfile(system_ca):
            context=ssl.create_default_context(cafile=system_ca)
        with urllib.request.urlopen(req,timeout=60,context=context) as resp:
            try:
                return json.loads(resp.read())
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                raise RuntimeError("The model server returned invalid JSON.") from e
    except urllib.error.HTTPError as e:
        detail=e.read().decode(errors="replace")[:500]
        if e.code == 402:
            raise RuntimeError("Hugging Face returned HTTP 402: this account has no usable Inference Providers credits. No local model fallback is configured. Check current account credits or model/provider access, then retry.") from e
        raise RuntimeError(f"Hugging Face request failed ({e.code}): {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Hugging Face connection or TLS verification failed: {e.reason}") from e
    except TimeoutError as e:
        raise RuntimeError("The Hugging Face model request timed out after 60 seconds.") from e

def keychain_token() -> str | None:
    """Read the project token from the current macOS user's login Keychain."""
    if os.name != "posix" or not os.path.exists("/usr/bin/security"):
        return None
    try:
        result=subprocess.run(
            ["/usr/bin/security","find-generic-password","-s",KEYCHAIN_SERVICE,"-a",os.getenv("USER",""),"-w"],
            capture_output=True,text=True,timeout=8,check=False,
        )
        return result.stdout.strip() if result.returncode==0 and result.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None
