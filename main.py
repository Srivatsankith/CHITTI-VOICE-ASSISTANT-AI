import os
import time
import re
from collections import deque
from pathlib import Path
from threading import Lock
from urllib.parse import urlencode, urlsplit
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

app = FastAPI(title="CHITTI")
lock = Lock()
hits = {}
global_hits = deque()

class Turn(BaseModel):
    role: str
    text: str = Field(max_length=4000)

class Prompt(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=6)

@app.get("/api/health")
def health():
    return {"status": "ok"}

def limit(request):
    now = time.monotonic()
    ip = request.client.host if request.client else "unknown"
    with lock:
        for key in list(hits):
            if now - hits[key][-1] >= 60:
                del hits[key]
        while global_hits and now - global_hits[0] >= 60:
            global_hits.popleft()
        if len(global_hits) >= 60:
            raise HTTPException(429, "Service busy. Try again shortly.")
        queue = hits.setdefault(ip, deque())
        while queue and now - queue[0] >= 60:
            queue.popleft()
        if len(queue) >= 10:
            raise HTTPException(429, "Please wait before sending another request.")
        queue.append(now)
        global_hits.append(now)

def route(query):
    q = query.strip()
    lower = q.lower()
    if lower in {"hi", "hello", "hey", "hey chitti", "hi chitti", "hello chitti"}:
        return {"reply": "Hello! I am CHITTI. How can I help you?"}
    if lower in {"bye", "goodbye", "exit", "quit"}:
        return {"reply": "Goodbye! Have a great day."}
    if lower in {"thanks", "thank you"}:
        return {"reply": "You're welcome!"}
    if lower in {"who are you", "what are you", "introduce yourself"}:
        return {"reply": "I am CHITTI, your AI voice assistant."}
    match = re.fullmatch(r"play (.+) on youtube", q, re.I)
    if match:
        return {"reply": "Here are YouTube results.", "url": "https://www.youtube.com/results?" + urlencode({"search_query": match[1]})}
    match = re.fullmatch(r"(?:search(?: for)?|google|look up) (.+)", q, re.I)
    if match:
        return {"reply": "Here are your search results.", "url": "https://www.google.com/search?" + urlencode({"q": match[1]})}
    match = re.fullmatch(r"open (.+)", q, re.I)
    if match:
        target = match[1].strip()
        aliases = {"youtube": "https://www.youtube.com", "google": "https://www.google.com", "github": "https://github.com"}
        url = aliases.get(target.lower())
        if not url and re.fullmatch(r"(?:https://)?(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(?:/[^\s]*)?", target):
            url = target if target.startswith("https://") else "https://" + target
        if url:
            return {"reply": "Open this website using the link.", "url": url}
        return {"reply": "I cannot launch desktop apps from the web. I can search for them online.", "url": "https://www.google.com/search?" + urlencode({"q": target})}
    return None

@app.post("/api/chat")
def chat(prompt: Prompt, request: Request):
    limit(request)
    query = prompt.query.strip()
    if not query:
        raise HTTPException(422, "Enter a message.")
    result = route(query)
    if result:
        return result
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise HTTPException(503, "AI service is not configured.")
    contents = [types.Content(role=t.role, parts=[types.Part(text=t.text)]) for t in prompt.history if t.role in {"user", "model"}]
    contents.append(types.Content(role="user", parts=[types.Part(text=query)]))
    try:
        with genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30000)) as client:
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
                contents=contents,
                config=types.GenerateContentConfig(system_instruction="You are CHITTI, a helpful voice assistant. Give concise, clear answers. Never claim to have performed actions you cannot perform.", max_output_tokens=1024),
            )
        return {"reply": response.text or "I could not generate a response."}
    except Exception:
        raise HTTPException(502, "AI service unavailable. Please try again.")

app.mount("/", StaticFiles(directory=Path(__file__).parent / "www", html=True), name="frontend")
