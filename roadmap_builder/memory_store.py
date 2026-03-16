"""
DevMap — AI-Powered Learning Platform
Persistent memory module for storing user data, roadmaps, conversations, and progress.
"""

import json
import os
import datetime

MEMORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory.json")

def _load():
    """Load the memory file."""
    if not os.path.exists(MEMORY_FILE):
        return {"users": {}, "roadmaps": {}, "conversations": {}, "quiz_history": {}, "knowledge_gaps": {}, "user_progress": {}}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"users": {}, "roadmaps": {}, "conversations": {}, "quiz_history": {}, "knowledge_gaps": {}, "user_progress": {}}

def _save(data):
    """Save the memory file."""
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
    except IOError:
        pass

def save_user(username, email=""):
    """Register a user."""
    mem = _load()
    if username not in mem["users"]:
        mem["users"][username] = {"email": email, "created": str(datetime.datetime.now()), "last_login": str(datetime.datetime.now())}
    else:
        mem["users"][username]["last_login"] = str(datetime.datetime.now())
    _save(mem)

def save_roadmap(username, topic, roadmap_data):
    """Save a generated roadmap."""
    mem = _load()
    if username not in mem["roadmaps"]:
        mem["roadmaps"][username] = []
    mem["roadmaps"][username].append({"topic": topic, "data": roadmap_data, "created": str(datetime.datetime.now())})
    # Keep last 20
    mem["roadmaps"][username] = mem["roadmaps"][username][-20:]
    _save(mem)

def get_roadmaps(username):
    """Get all roadmaps for a user."""
    mem = _load()
    return mem.get("roadmaps", {}).get(username, [])

def save_conversation(username, messages):
    """Persist conversation history."""
    mem = _load()
    mem["conversations"][username] = messages[-50:]  # keep last 50
    _save(mem)

def get_conversation(username):
    """Retrieve previous conversation."""
    mem = _load()
    return mem.get("conversations", {}).get(username, [])

def save_quiz_result(username, topic, score, total, gaps):
    """Save a quiz result."""
    mem = _load()
    if username not in mem["quiz_history"]:
        mem["quiz_history"][username] = []
    mem["quiz_history"][username].append({
        "topic": topic, "score": score, "total": total,
        "percentage": round((score/total)*100) if total else 0,
        "date": str(datetime.date.today()), "gaps": gaps
    })
    mem["quiz_history"][username] = mem["quiz_history"][username][-50:]
    _save(mem)

def get_quiz_history(username):
    """Get quiz history."""
    mem = _load()
    return mem.get("quiz_history", {}).get(username, [])

def save_knowledge_gaps(username, gaps_dict):
    """Save knowledge gaps."""
    mem = _load()
    mem["knowledge_gaps"][username] = gaps_dict
    _save(mem)

def get_knowledge_gaps(username):
    """Retrieve knowledge gaps."""
    mem = _load()
    return mem.get("knowledge_gaps", {}).get(username, {})

def save_progress(username, progress_data):
    """Save learning progress."""
    mem = _load()
    mem["user_progress"][username] = progress_data
    _save(mem)

def get_progress(username):
    """Get learning progress."""
    mem = _load()
    return mem.get("user_progress", {}).get(username, {})

def save_active_session(state_dict):
    """Persist the entire session state to survive page refreshes."""
    mem = _load()
    mem["active_session"] = state_dict
    _save(mem)

def get_active_session():
    """Retrieve the last active session to restore on refresh."""
    mem = _load()
    return mem.get("active_session", {})

def clear_active_session():
    """Clear the active session (e.g. on logout)."""
    mem = _load()
    mem["active_session"] = {}
    _save(mem)
