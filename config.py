import os

# App & model configuration
APP_NAME = "Campus placement Assistant agent"
# Fast general-purpose Gemini model ID; change if your AI Studio project uses another tier.
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PORT = int(os.getenv("PORT", "8080"))
CHAT_HISTORY_FILE = os.getenv("CHAT_HISTORY_FILE", "chat_history.json")