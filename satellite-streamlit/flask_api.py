"""
flask_api.py — IBM watsonx.ai proxy backend
Runs on http://localhost:5000
Handles IAM token exchange and text generation securely.
"""

import os
import time
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

# ── Credentials ──────────────────────────────────────────────────────────────
WATSONX_API_KEY    = os.getenv("WATSONX_API_KEY",    "EeJSqTWaKW6DWDYLy3Dtja5O4-3ADXb08vD0_cqEZj8K")
WATSONX_PROJECT_ID = os.getenv("WATSONX_PROJECT_ID", "76c9083c-af6a-4340-8c49-7f1e69bba787")
WATSONX_URL        = os.getenv("WATSONX_URL",        "https://us-south.ml.cloud.ibm.com")
MODEL_ID           = os.getenv("MODEL_ID",           "ibm/granite-13b-chat-v2")
IAM_URL            = "https://iam.cloud.ibm.com/identity/token"

# ── Token cache ───────────────────────────────────────────────────────────────
_token_cache = {"token": None, "expiry": 0}


def get_iam_token() -> str:
    """Return a cached or fresh IBM IAM Bearer token."""
    now = time.time()
    if _token_cache["token"] and now < _token_cache["expiry"] - 60:
        return _token_cache["token"]

    resp = requests.post(
        IAM_URL,
        data={
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
            "apikey":     WATSONX_API_KEY,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    _token_cache["token"]  = data["access_token"]
    _token_cache["expiry"] = now + data["expires_in"]
    return _token_cache["token"]


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return jsonify({"status": "ok", "model": MODEL_ID, "region": "us-south"})


@app.post("/generate")
def generate():
    body = request.get_json(force=True, silent=True) or {}
    prompt      = body.get("prompt", "").strip()
    temperature = float(body.get("temperature", 0.7))
    max_tokens  = int(body.get("max_tokens", 800))

    if not prompt:
        return jsonify({"error": "prompt is required"}), 400

    try:
        token = get_iam_token()
    except Exception as e:
        return jsonify({"error": f"IAM auth failed: {e}"}), 502

    payload = {
        "model_id":   MODEL_ID,
        "input":      prompt,
        "parameters": {
            "decoding_method":    "greedy",
            "max_new_tokens":     min(max(max_tokens, 50), 2000),
            "temperature":        min(max(temperature, 0.0), 1.0),
            "repetition_penalty": 1.1,
            "stop_sequences":     ["Human:", "\n\nHuman:"],
        },
        "project_id": WATSONX_PROJECT_ID,
    }

    endpoint = f"{WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    try:
        r = requests.post(
            endpoint,
            json=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type":  "application/json",
                "Accept":        "application/json",
            },
            timeout=60,
        )
        r.raise_for_status()
        data   = r.json()
        result = (
            (data.get("results") or [{}])[0].get("generated_text", "").strip()
            or data.get("generated_text", "No response generated.")
        )
        return jsonify({
            "response":      result,
            "model":         MODEL_ID,
            "input_tokens":  (data.get("results") or [{}])[0].get("input_token_count", 0),
            "output_tokens": (data.get("results") or [{}])[0].get("generated_token_count", 0),
        })
    except requests.HTTPError as e:
        msg = ""
        try:
            msg = e.response.json().get("errors", [{}])[0].get("message", "")
        except Exception:
            pass
        return jsonify({"error": f"watsonx error {e.response.status_code}: {msg or str(e)}"}), e.response.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 502


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n[Satellite] Satellite Communication Flask API")
    print("   Listening on http://localhost:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False)
