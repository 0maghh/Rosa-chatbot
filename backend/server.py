"""
FastAPI backend server for Rosa ChatGPT-class conversational AI.

Provides WebSocket streaming interface for real-time multi-turn conversations.
Supports both general chat and coding-specific requests with deterministic execution.
"""

import asyncio
import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Import Rosa agent and utilities
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from hybrid_agent.agent import Rosa
from backend.token_utils import count_tokens, trim_messages, get_system_prompt


# Global state
rosa_instance: Optional[Rosa] = None
sessions: Dict[str, Dict[str, Any]] = {}


def init_session(session_id: str) -> Dict[str, Any]:
    """
    Initialize a new session with system prompt.
    
    Args:
        session_id: Unique session identifier
        
    Returns:
        Session dict with messages and pending_action
    """
    return {
        "messages": [{"role": "system", "content": get_system_prompt()}],
        "pending_action": None,
        "created_at": datetime.now().isoformat(),
        "last_activity": datetime.now().isoformat(),
    }




def get_rosa_singleton() -> Rosa:
    """
    Get or create the global Rosa singleton.
    
    Ensures only one Rosa instance exists across all sessions.
    """
    global rosa_instance
    if rosa_instance is None:
        rosa_instance = Rosa(
            memory_file=str(project_root / "rosa_memory.json"),
            max_interactions=100
        )
    return rosa_instance


def initialize_app() -> FastAPI:
    """
    Initialize FastAPI application with CORS and WebSocket support.
    """
    app = FastAPI(title="Rosa Chat API")
    
    # CORS middleware - allow all origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    return app


app = initialize_app()


@app.on_event("startup")
async def startup_event():
    """Initialize Rosa singleton on startup."""
    get_rosa_singleton()


def detect_coding_intent(message: str) -> bool:
    """
    Detect if user message has coding intent.
    
    Uses same detection as Rosa agent.
    
    Args:
        message: User message
        
    Returns:
        True if coding intent detected
    """
    input_lower = message.lower()
    coding_keywords = [
        "explain", "what does", "describe", "how does",
        "improve", "optimize", "suggest", "better", "enhance",
        "boilerplate", "template", "generate code", "generate",
        "refactor", "restructure", "reorganize", "code", "function",
        "class", "python", "file", "script"
    ]
    return any(keyword in input_lower for keyword in coding_keywords)


async def stream_openai_response(
    messages: List[Dict[str, str]]
) -> str:
    """
    Stream OpenAI ChatCompletion response.
    
    Args:
        messages: Conversation messages
        
    Returns:
        Full response text
    """
    try:
        from openai import OpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable not set")
        
        client = OpenAI(api_key=api_key)
        
        response_text = ""
        
        # Stream from OpenAI
        stream = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            stream=True,
            temperature=0.7,
            max_tokens=2000
        )
        
        # Collect response for return
        for chunk in stream:
            if chunk.choices[0].delta.content:
                response_text += chunk.choices[0].delta.content
        
        return response_text.strip()
        
    except Exception as e:
        raise RuntimeError(f"OpenAI API error: {str(e)}")





@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chat.
    
    Handles both general conversation and coding requests.
    Streams responses token-by-token.
    
    Protocol:
        Client sends: {"session_id": str, "message": str}
        Server sends: 
            {"type": "chunk", "content": str}
            {"type": "done"}
            {"type": "error", "message": str}
    """
    await websocket.accept()
    session_id = None
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message_data = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON format"
                })
                continue
            
            # Extract session_id and message
            session_id = message_data.get("session_id")
            user_message = message_data.get("message", "").strip()
            
            if not session_id:
                await websocket.send_json({
                    "type": "error",
                    "message": "Missing session_id"
                })
                continue
            
            if not user_message:
                await websocket.send_json({
                    "type": "error",
                    "message": "Empty message"
                })
                continue
            
            # Initialize session if needed
            if session_id not in sessions:
                sessions[session_id] = init_session(session_id)
            
            session = sessions[session_id]
            
            # Append user message to session
            session["messages"].append({"role": "user", "content": user_message})
            session["last_activity"] = datetime.now().isoformat()
            
            # Trim messages if token budget exceeded
            session["messages"] = trim_messages(session["messages"], max_tokens=12000)
            
            try:
                # Determine if coding intent
                is_coding = detect_coding_intent(user_message)
                
                rosa = get_rosa_singleton()
                
                # Restore pending_action from session
                rosa.pending_action = session.get("pending_action")
                
                if is_coding:
                    # Route to Rosa coding handler
                    coding_result = rosa.process_input(user_message)
                    
                    # Save pending_action
                    session["pending_action"] = rosa.pending_action
                    
                    if not coding_result.get("success", True):
                        # Coding error
                        error_msg = coding_result.get("error", "Unknown error")
                        assistant_response = f"I encountered an issue with your coding request: {error_msg}"
                    else:
                        # Extract coding response
                        if "explanation" in coding_result:
                            assistant_response = coding_result.get("explanation", "")
                        elif "suggestions" in coding_result:
                            assistant_response = coding_result.get("suggestions", "")
                        elif "code" in coding_result:
                            code = coding_result.get("code", "")
                            name = coding_result.get("name", "code")
                            assistant_response = f"Here's the generated code for {name}:\n\n```python\n{code}\n```"
                        else:
                            assistant_response = str(coding_result)
                else:
                    # Route to OpenAI chat
                    session["pending_action"] = None  # Clear for general chat
                    assistant_response = await stream_openai_response(session["messages"])
                
                # Stream response
                if assistant_response:
                    chunk_size = 50
                    for i in range(0, len(assistant_response), chunk_size):
                        chunk = assistant_response[i:i + chunk_size]
                        await websocket.send_json({
                            "type": "chunk",
                            "content": chunk
                        })
                        await asyncio.sleep(0.01)
                
                # Append assistant response to session
                session["messages"].append({
                    "role": "assistant",
                    "content": assistant_response
                })
                
                # Send done signal
                await websocket.send_json({
                    "type": "done"
                })
                
            except RuntimeError as e:
                # LLM or runtime error
                error_message = str(e)
                
                # Check for quota errors
                if "429" in error_message or "quota" in error_message.lower():
                    error_msg = "API quota limit reached. Please try again later."
                else:
                    error_msg = error_message
                
                # Preserve pending_action on error
                session["pending_action"] = rosa.pending_action
                
                await websocket.send_json({
                    "type": "error",
                    "message": error_msg
                })
                    
            except Exception as e:
                # Unexpected error
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unexpected error: {str(e)}"
                })
                
    except WebSocketDisconnect:
        # Client disconnected - session persists in memory
        pass
    except Exception as e:
        # Unexpected error during WebSocket handling
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"Connection error: {str(e)}"
            })
        except Exception:
            pass




@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "Rosa Chat API"}


@app.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """
    Get session information.
    
    For debugging and session inspection.
    """
    if session_id not in sessions:
        return {"error": "Session not found"}, 404
    
    session = sessions[session_id]
    return {
        "session_id": session_id,
        "message_count": len(session.get("messages", [])),
        "has_pending_action": session.get("pending_action") is not None,
        "created_at": session.get("created_at"),
        "last_activity": session.get("last_activity"),
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )

