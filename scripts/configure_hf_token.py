"""Securely add or update MenuMate's Hugging Face token in macOS Keychain.

Run with: python3 configure_hf_token.py
The token is entered by the macOS `security` prompt and is never an argv value.
"""
import os, shutil, subprocess, sys

SERVICE="com.wqf7002.menumate.huggingface"
if sys.platform != "darwin":
    raise SystemExit("This helper stores the token in macOS Keychain. On other systems, set HF_TOKEN in your shell.")
security=shutil.which("security")
if not security:
    raise SystemExit("macOS `security` command was not found.")
account=os.getenv("USER")
if not account:
    raise SystemExit("Could not determine the current macOS account.")
print("A macOS Keychain prompt will ask for the Hugging Face token.")
print("Paste it at that prompt; it will not be printed or saved in this project.")
try:
    result=subprocess.run([security,"add-generic-password","-U","-a",account,"-s",SERVICE,"-l","MenuMate Hugging Face token","-w"],check=False)
except OSError as e:
    raise SystemExit(f"Could not run Keychain helper: {e}")
if result.returncode:
    raise SystemExit("Keychain did not save the token. Try again in macOS Terminal.")
check=subprocess.run([security,"find-generic-password","-s",SERVICE,"-a",account,"-w"],capture_output=True,text=True,check=False)
stored=check.stdout.strip()
if check.returncode or not stored.startswith("hf_") or len(stored)<20:
    raise SystemExit("The Keychain value does not look like a Hugging Face access token. Re-run this helper and enter a token copied from Hugging Face Settings. Do not send the token in chat.")
print("Token saved in the current user's Keychain.")
