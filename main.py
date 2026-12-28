import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types
from data import PLACEMENT_RULES, DRIVE_SCHEDULE

# 1. Start the web app
app = FastAPI()

# 2. Connect to Google's Gemini AI using your secret API key
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# --- OUR TOOLS (The "Buttons" the AI can press) ---

def get_placement_rules() -> str:
    """Returns the official campus placement rules and eligibility criteria."""
    return PLACEMENT_RULES

def get_drive_schedule(company_name: str = "") -> str:
    """Returns the upcoming placement drive schedule. Can filter by company name."""
    if company_name:
        matches = [d for d in DRIVE_SCHEDULE if company_name.lower() in d["company"].lower()]
        return str(matches) if matches else f"No drive found for {company_name}."
    return str(DRIVE_SCHEDULE)

def rank_resume(resume_text: str, job_description: str) -> str:
    """Compares a student's resume against a job description and calculates a keyword match score."""
    # Simple beginner-friendly word-matching algorithm
    stop_words = {"the", "and", "a", "an", "to", "in", "of", "for", "with", "on", "is", "are"}
    jd_words = {w.strip(".,").lower() for w in job_description.split() if len(w) > 2} - stop_words
    resume_words = {w.strip(".,").lower() for w in resume_text.split() if len(w) > 2} - stop_words
    
    if not jd_words:
        return "Job description was too short to score."
        
    matched = jd_words.intersection(resume_words)
    missing = jd_words - resume_words
    score = round((len(matched) / len(jd_words)) * 100)
    
    return f"Match Score: {score}%. Matched skills/words: {list(matched)[:10]}. Missing keywords to add: {list(missing)[:10]}."

# Tell Gemini what tools it is allowed to use
my_tools = [get_placement_rules, get_drive_schedule, rank_resume]

# Keep track of chat history in memory (for simple testing)
chat_history = []

# What a message from the user looks like
class ChatRequest(BaseModel):
    message: str

# The doorway where the web page sends messages to our Python brain
@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    # Save user's message
    chat_history.append(types.Content(role="user", parts=[types.Part.from_text(text=req.message)]))
    
    # Ask Gemini to answer using our tools
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=chat_history,
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are the Campus Placement Assistant Agent. "
                "Always use your tools to check placement rules, drive schedules, or rank resumes. "
                "Be friendly, clear, and concise."
            ),
            tools=my_tools,
            temperature=0.2,
        )
    )
    
    bot_reply = response.text or "Sorry, I couldn't process that right now."
    
    # Save bot's reply so it remembers the conversation
    chat_history.append(types.Content(role="model", parts=[types.Part.from_text(text=bot_reply)]))
    
    return {"reply": bot_reply}

# Connect the web page folder so users see our chat screen
app.mount("/", StaticFiles(directory="static", html=True), name="static")