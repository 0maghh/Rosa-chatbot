# Rosa Chat - Architecture & Design

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND LAYER                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  frontend/index.html                                      │  │
│  │  • Chat UI with message display                           │  │
│  │  • WebSocket client with auto-reconnect                   │  │
│  │  • Session ID generation                                  │  │
│  │  • Real-time streaming display                            │  │
│  │  • Connection status indicator                            │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         ↓↑  WebSocket Connection (ws://localhost:8000/ws)
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND LAYER (FastAPI)                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  backend/server.py                                        │  │
│  │  • WebSocket endpoint /ws                                 │  │
│  │  • Session manager (in-memory sessions dict)              │  │
│  │  • Message router                                         │  │
│  │  • Error handler                                          │  │
│  │  • Global Rosa singleton                                  │  │
│  └──────────────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  backend/token_utils.py                                   │  │
│  │  • Token counting (tiktoken)                              │  │
│  │  • Message trimming (12K budget)                          │  │
│  │  • System prompt                                          │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                    ↓↑  Python Function Calls
┌─────────────────────────────────────────────────────────────────┐
│                    CHAT ENGINE (Routing)                         │
│                                                                  │
│  ┌─────────────────────────────┐  ┌─────────────────────────┐  │
│  │   Coding Intent Detector     │  │  Session Memory Store   │  │
│  │   • Keyword matching         │  │  • Message history      │  │
│  │   • Pattern detection        │  │  • pending_action       │  │
│  └──────────────┬────────────────┘  │  • Timestamps           │  │
│                 │                    └────────────┬────────────┘  │
│          Has coding intent?                      │                │
│         /                       \               │                │
│        /                         \              │                │
│       ↓                           ↓             ↓                │
│  ┌────────────┐            ┌──────────────┐    │                │
│  │Rosa Coding │            │OpenAI Chat   │    │                │
│  │Handler     │            │Completion    │    │                │
│  │(Exec Tools)│            │(Streaming)   │    │                │
│  └────────────┘            └──────────────┘    │                │
│        │                          │             │                │
│        └──────────┬───────────────┘             │                │
│                   └──────────────┬──────────────┘                │
│                    Response Text (assembled)                    │
└─────────────────────────────────────────────────────────────────┘
            ↓↑  Chunk-by-Chunk Streaming via WebSocket
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Browser)                        │
│  • Displays chunks as they arrive                               │
│  • Shows typing indicator during streaming                      │
│  • Auto-scrolls message view                                    │
│  • Displays errors with proper styling                          │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. User Sends Message
```javascript
// Frontend sends via WebSocket
{
  "session_id": "session_abc123",
  "message": "Explain the function X in file.py"
}
```

### 2. Backend Receives
```python
# FastAPI WebSocket endpoint
message_data = {"session_id": "...", "message": "..."}

# Initialize or load session
if session_id not in sessions:
    sessions[session_id] = init_session(session_id)

# Append user message
session["messages"].append({"role": "user", "content": message})

# Trim if needed
session["messages"] = trim_messages(session["messages"], max_tokens=12000)
```

### 3. Route Decision
```python
is_coding = detect_coding_intent(message)

if is_coding:
    # Route to Rosa execution tools
    result = rosa.process_input(message)
    response = extract_response(result)
else:
    # Route to OpenAI
    response = await stream_openai_response(session["messages"])
```

### 4. Stream Response
```python
# Stream response in chunks
chunk_size = 50
for i in range(0, len(response), chunk_size):
    chunk = response[i:i+chunk_size]
    await websocket.send_json({
        "type": "chunk",
        "content": chunk
    })
    await asyncio.sleep(0.01)

# Signal completion
await websocket.send_json({"type": "done"})

# Store in session
session["messages"].append({
    "role": "assistant",
    "content": response
})
```

### 5. Frontend Displays
```javascript
// Handle streaming chunks
if (data.type === 'chunk') {
    // Append chunk to current message
    lastMsg.querySelector('.message-content').textContent += data.content
}

// Handle completion
if (data.type === 'done') {
    // Hide typing indicator
    removeTypingIndicator()
}

// Handle errors
if (data.type === 'error') {
    // Display error message
    addMessage(data.message, 'error')
}
```

## Session Memory Structure

```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are Rosa, an intelligent, helpful assistant..."
    },
    {
      "role": "user",
      "content": "What is Python?"
    },
    {
      "role": "assistant",
      "content": "Python is a high-level programming language..."
    },
    {
      "role": "user",
      "content": "Tell me about decorators"
    },
    {
      "role": "assistant",
      "content": "Decorators are a powerful feature in Python..."
    }
  ],
  "pending_action": {
    "action": "select_path",
    "command": "explain",
    "candidates": ["file1.py", "file2.py"],
    "original_input": "Explain the function X in src/"
  },
  "created_at": "2026-02-13T10:30:45.123456",
  "last_activity": "2026-02-13T10:35:20.654321"
}
```

## Token Budget Management

```python
# System prompt (always preserved)
system_msg = {"role": "system", "content": "..."}  # ~400 tokens

# User conversation messages
message_1 = {"role": "user", "content": "..."}     # ~50 tokens
message_2 = {"role": "assistant", "content": "..."} # ~500 tokens
...

# Total tokens: ~950 / 12000 budget
# When budget exceeded: remove oldest (message_1, message_2, ...)
# Preserve: system_msg, pending_action context
```

## Coding Detection Logic

```python
coding_keywords = [
    "explain", "describe", "how does",
    "improve", "optimize", "suggest",
    "boilerplate", "template", "generate",
    "refactor", "restructure", "code",
    "function", "class", "python", "file"
]

is_coding = any(keyword in message.lower() for keyword in coding_keywords)
```

## Error Handling Flow

```
Exception
    ↓
Check Type
    ├─→ 429/Quota Error
    │   └─→ "API quota limit reached"
    ├─→ Runtime Error
    │   ├─→ Preserve pending_action
    │   └─→ Send error message
    └─→ Unexpected Error
        └─→ Send structured error JSON
            └─→ Keep session alive (no crash)
```

## Pending Action Preservation

```python
# Before processing message
rosa.pending_action = session["pending_action"]

# If coding request and path is ambiguous
# rosa.pending_action gets set by path resolver
# Example:
pending_action = {
    "action": "select_path",
    "command": "explain",
    "candidates": ["utils.py", "tools.py", "helpers.py"],
    "original_input": "Explain function X in utils/"
}

# On next message
if pending_action exists:
    # User response selects one path
    # Execute original command with selected path
    # Clear pending_action on success
    # Preserve on error
```

## Performance Characteristics

- **Response Time**: 2-5 seconds (OpenAI API dependent)
- **Streaming Latency**: ~10ms per chunk
- **Token Budget**: 12,000 tokens/session
- **Memory Usage**: ~1MB per session
- **Concurrent Sessions**: Limited by Python/FastAPI
- **Message Size**: No hard limit (trimmed automatically)

## Security Considerations

- ✓ CORS enabled for localhost development
- ✓ No authentication (assumes trusted network)
- ✓ Input validation (JSON parsing, message length)
- ✓ No file write operations (read-only)
- ✓ Environment variable for API key (never hardcoded)
- ✓ WebSocket handles disconnects gracefully

## Extensibility Points

1. **Add new LLM provider**: Modify OpenAI call
2. **Custom coding detection**: Update `detect_coding_intent()`
3. **New tools**: Add to Rosa agent skills
4. **Storage backend**: Implement session persistence
5. **Authentication**: Add token validation to WebSocket
6. **Rate limiting**: Add per-session or per-IP limits
