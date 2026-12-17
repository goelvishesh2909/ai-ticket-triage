"""Checks your setup, step by step, and tells you how to fix anything that's wrong.

    python check_setup.py          # checks Python, packages and .env
    python check_setup.py --live   # also makes one tiny real call to Gemini (costs a fraction of a cent)

It never prints your API key.
"""
import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
ok_all = True


def report(ok: bool, msg: str, fix: str = "") -> bool:
    global ok_all
    print(("  ✅ " if ok else "  ❌ ") + msg)
    if not ok:
        ok_all = False
        if fix:
            print("     → " + fix)
    return ok


print("\n1. Python")
v = sys.version_info
report(v >= (3, 10), f"Python {v.major}.{v.minor}", "Install Python 3.10 or newer from python.org, then recreate the .venv.")
report(sys.prefix != sys.base_prefix, "Running inside a virtual environment",
       "Activate it: source .venv/bin/activate   (Windows: .venv\\Scripts\\activate)")

print("\n2. Packages")
for mod, pkg in [("fastapi", "fastapi"), ("uvicorn", "uvicorn"), ("pydantic", "pydantic"), ("google.genai", "google-genai"),
                 ("dotenv", "python-dotenv"), ("streamlit", "streamlit"), ("requests", "requests"), ("pytest", "pytest")]:
    try:
        importlib.import_module(mod)
        report(True, pkg)
    except ImportError:
        report(False, pkg, "pip install -r requirements.txt")

print("\n3. Your .env file")
env = ROOT / ".env"
if report(env.exists(), ".env exists", "cp .env.example .env   (Windows: copy .env.example .env)"):
    from dotenv import load_dotenv
    load_dotenv(env)
key = os.getenv("GEMINI_API_KEY", "")
fake = os.getenv("FAKE_LLM", "off")
model = os.getenv("GEMINI_MODEL", "")
has_key = bool(key) and key != "paste-your-key-here"
if fake != "off":
    report(True, f"FAKE_LLM={fake}: using the offline fake model (no key needed)")
else:
    report(has_key, "GEMINI_API_KEY is set" + (f" ({len(key)} characters)" if has_key else ""),
           "Get a key at https://aistudio.google.com/apikey and paste it into .env after GEMINI_API_KEY=  (no quotes, no spaces)")
    if has_key and (key != key.strip() or key.startswith(("'", '"'))):
        report(False, "Key has spaces or quotes around it", "Remove them in .env")
report(bool(model), f"GEMINI_MODEL={model or '(not set)'}", "Add GEMINI_MODEL=gemini-3.5-flash-lite to .env")

if "--live" in sys.argv:
    print("\n4. One real call to Gemini")
    if not has_key:
        report(False, "Skipped: no API key in .env")
    else:
        try:
            from google import genai
            client = genai.Client(api_key=key)  # keep a reference, or the client closes mid-call
            r = client.models.generate_content(model=model, contents="Reply with the single word: ready")
            report(True, f"{model} answered: {r.text.strip()[:40]!r}")
        except Exception as e:  # show a plain-English hint for the common failures
            msg = str(e)
            hint = ("Key rejected: copy it again from AI Studio." if "API_KEY_INVALID" in msg or "401" in msg or "403" in msg
                    else "That model isn't available to you: try GEMINI_MODEL=gemini-3.5-flash-lite." if "404" in msg
                    else "Rate limit: wait a minute and retry." if "429" in msg
                    else "Check your internet connection, or set FAKE_LLM=ok to work offline.")
            report(False, f"Call failed: {type(e).__name__}", hint)

print("\n" + ("All good. You're ready. 🎉" if ok_all else "Fix the ❌ items above, then run this again.") + "\n")
sys.exit(0 if ok_all else 1)
