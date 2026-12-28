import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request
from google import genai
from google.genai import types

from config import APP_NAME, CHAT_HISTORY_FILE, MODEL_NAME, PORT
from placement_tools import (
    check_eligibility,
    get_drive_schedule,
    get_placement_rules,
    score_resume_keywords,
)

app = Flask(__name__)

SYSTEM_INSTRUCTION = """
You are the Campus placement Assistant agent.
Help students and placement coordinators with:
1. Placement rules and policies (use get_placement_rules).
2. Eligibility checks (use check_eligibility).
3. Drive schedules (use get_drive_schedule).
4. Ranking resumes against a job description (use score_resume_keywords, then explain strengths and gaps clearly).

Always ground facts in tool outputs. If a student's CGPA, backlogs, or branch is missing for an eligibility check, ask briefly.
"""

TOOLS = [
    get_placement_rules,
    check_eligibility,
    get_drive_schedule,
    score_resume_keywords,
]


def load_history() -> list[dict]:
    if not os.path.exists(CHAT_HISTORY_FILE):
        return []
    with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_history(messages: list[dict]) -> None:
    with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(messages[-200:], f, indent=2)


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")
    return genai.Client(api_key=api_key)


@app.get("/")
def index():
    return render_template("index.html", app_name=APP_NAME)


@app.get("/api/history")
def api_history():
    return jsonify({"messages": load_history()})


@app.post("/api/chat")
def api_chat():
    payload = request.get_json(silent=True) or {}
    user_message = (payload.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Message is required."}), 400

    history = load_history()
    history.append({
        "role": "user",
        "text": user_message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    try:
        client = get_client()
        # Build lightweight conversation context for the model
        contents = [
            f"{m['role'].upper()}: {m['text']}" for m in history[-12:]
        ]
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                tools=TOOLS,
                temperature=0.2,
            ),
        )
        reply_text = response.text or "No response generated."
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500

    history.append({
        "role": "assistant",
        "text": reply_text,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    save_history(history)

    return jsonify({"reply": reply_text, "history": history})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)