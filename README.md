# Rosa

ChatGPT-class conversational AI with integrated coding expertise and deterministic execution.

## Overview

Rosa is a hybrid AI assistant that combines general conversational intelligence with specialized coding capabilities. It can discuss any topic naturally while providing expert-level code assistance. Built as a full-stack web application with real-time WebSocket streaming.

## Architecture

```
Frontend (HTML/JS)
    ↕ WebSocket (streaming)
FastAPI Backend  
    ↕ 
Session Memory Store
    ↕
Chat Engine (OpenAI or Rosa Coding)
```

## Features

- **ChatGPT-class Conversation**: Natural language discussion on any topic
- **Integrated Coding**: Coding requests route to deterministic Rosa tools
- **Real-time Streaming**: Token-by-token response delivery via WebSocket
- **Session Memory**: Multi-turn conversations with context preservation
- **Token Management**: Automatic message trimming to stay within token budget
- **Pending Action Preservation**: Survives errors without state loss
- **Deterministic Coding**: No planner interference, pure execution mode
- **Error Resilience**: Graceful handling of API quotas and failures

## Technology Stack

- **Frontend**: HTML/CSS/JavaScript (no frameworks)
- **Backend**: FastAPI + WebSocket
- **Chat**: OpenAI GPT-4o-mini with streaming
- **Coding**: Rosa hybrid agent (execution-only mode)
- **Token Management**: tiktoken library

## Project Structure

```
Rosa/
├── backend/
│   ├── server.py           # Main FastAPI app with WebSocket
│   └── token_utils.py      # Token counting and message trimming
├── frontend/
│   └── index.html          # Chat UI
├── hybrid_agent/           # Rosa coding agent
│   ├── agent.py            # Core execution engine
│   ├── llm/               # LLM integration
│   └── skills/            # Coding skills (tools)
├── requirements.txt        # Dependencies
└── README.md              # This file
```

## Installation

## Installation

Install dependencies:

```bash
pip install -r requirements.txt
```

Set your OpenAI API key:

**Windows (CMD):**
```cmd
set OPENAI_API_KEY=your-api-key-here
```

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY="your-api-key-here"
```

**Linux/Mac:**
```bash
export OPENAI_API_KEY=your-api-key-here
```

## Running the Application

### Start Backend Server

```bash
python backend/server.py
```

The server will start on `http://localhost:8000`
- WebSocket endpoint: `ws://localhost:8000/ws`
- Health check: `http://localhost:8000/health`

### Open Frontend

Open `frontend/index.html` in your browser or serve via HTTP:

```bash
python -m http.server 8080
```

Then navigate to `http://localhost:8080/frontend/index.html`

## Chat Modes

### General Conversation

Ask Rosa anything and she responds naturally:
- "What is machine learning?"
- "Tell me about Python decorators"
- "How do I write better code?"
- "Explain quantum computing"

### Coding Assistance

Rosa automatically detects coding requests and routes them to specialized tools:
- "Explain the function `process_data` in `utils.py`"
- "Suggest improvements for `models.py`"
- "Generate a class template for `User`"
- "Refactor `file.py` safely"

The coding system:
- ✓ Routes to deterministic Rosa execution tools (no LLM planning)
- ✓ Supports directory selection for ambiguous paths
- ✓ Preserves `pending_action` across multi-turn flows
- ✓ Falls back to general chat for non-coding topics
- ✓ Full read-only file analysis with LLM

## Token Management

Rosa automatically manages conversation context:

- **Token Budget**: 12,000 tokens per session
- **Auto-trimming**: Removes oldest messages when budget exceeded
- **Preservation**: System prompt never trimmed
- **Coding Context**: Pending actions and context preserved

## API Endpoints

### WebSocket: `/ws`

Real-time bidirectional communication.

**Client Message:**
```json
{
  "session_id": "string",
  "message": "string"
}
```

**Server Messages:**
```json
{"type": "chunk", "content": "string"}
{"type": "done"}
{"type": "error", "message": "string"}
```

### Health Check: `/health`

```bash
curl http://localhost:8000/health
```

### Session Info: `/sessions/{session_id}`

Get session state (debug only):

```bash
curl http://localhost:8000/sessions/session_abc123
```

## How It Works

1. **User sends message** → Frontend sends JSON via WebSocket
2. **Backend receives** → Routes to chat engine
3. **Coding detection** → If coding intent detected:
   - Route to Rosa.process_input() (execution tools)
   - Use deterministic code analysis
4. **General chat** → If not coding:
   - Send to OpenAI ChatCompletion API
   - Stream response tokens
5. **Response streaming** → Server sends chunks via WebSocket
6. **Storage** → Full message appended to session memory

## Session Memory Structure

```json
{
  "messages": [
    {"role": "system", "content": "You are Rosa..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ],
  "pending_action": null,
  "created_at": "2026-02-13T...",
  "last_activity": "2026-02-13T..."
}
```

## Error Handling

- **429 (Rate Limit)**: Friendly message, session preserved
- **API Errors**: Structured error JSON via WebSocket
- **Unexpected Errors**: Connection resilience with auto-reconnect
- **Token Overflow**: Safe message trimming

## Preserved Behaviors

✓ **Coding execution-only mode** - No planner interference
✓ **Directory selection flow** - Multi-turn path resolution
✓ **Pending action preservation** - Survives errors
✓ **Deterministic tools** - No randomness in code operations
✓ **Rosa core logic** - Completely untouched
Rosa: Here's the plan I've created:

============================================================
PLAN
============================================================

Step 1: Analyze requirements and break down the task
  - Action: analyze_requirements
  - Priority: High
  - Estimated effort: 15 minutes

Step 2: Design the solution architecture
  - Action: design_architecture
  - Priority: High
  - Estimated effort: 30 minutes
  - Depends on: 1

Step 3: Implement the core functionality
  - Action: implement_code
  - Priority: High
  - Estimated effort: 1-2 hours
  - Depends on: 2

Step 4: Test and validate the implementation
  - Action: test_code
  - Priority: Medium
  - Estimated effort: 30 minutes
  - Depends on: 3

============================================================

## Testing

### Test Cases

1. **General Chat**:
   ```
   User: "Hello, what can you do?"
   Rosa: [Natural conversational response]
   ```

2. **Coding Request**:
   ```
   User: "Explain the function process in utils.py"
   Rosa: [Routes to Rosa coding tools, returns explanation]
   ```

3. **Multi-turn Conversation**:
   ```
   User: "What is Python?"
   Rosa: [General explanation]
   User: "Now explain decorators"
   Rosa: [Continues conversation naturally]
   ```

4. **Directory Selection**:
   ```
   User: "Suggest improvements for src/"
   Rosa: [Lists files, awaits selection]
   User: "1"
   Rosa: [Routes to selected file]
   ```

5. **Long Conversation**:
   - Send 50+ messages
   - Verify context preserved (token trimming works)
   - Verify session history maintained

6. **Error Handling**:
   - Disconnect network → verify auto-reconnect
   - Hit rate limit → verify friendly error
   - Invalid message → verify error response

### Manual Testing

```bash
# Terminal 1: Start backend
python backend/server.py

# Terminal 2: Open frontend (or use Python server)
python -m http.server 8080
```

Then open `http://localhost:8080/frontend/index.html` and test various queries.

## Debugging

### Check Session State
```bash
curl http://localhost:8000/sessions/session_abc123
```

### View Logs
Backend logs printed to stdout with request/response info.

### Token Count
Session endpoint shows message count. Use for debugging trimming.

## Known Limitations

- Token trimming removes oldest messages (newest always preserved)
- System prompt never trimmed (by design)
- Pending actions not persisted to disk (in-memory only)
- Single global Rosa instance (not user-specific)

## Performance

- WebSocket streaming provides real-time feedback
- Average response time: 2-5 seconds (depends on OpenAI API)
- Token budget: 12,000 tokens per session (trimmed automatically)
- Supports multiple concurrent sessions

## Requirements

- Python 3.10+
- FastAPI 0.104+
- Uvicorn 0.24+
- OpenAI 1.3+
- tiktoken (optional, for accurate token counting)

Full list in `requirements.txt`
{
  "interactions": [
    {
      "user_input": "...",
      "plan": [
        {
          "step_id": 1,
          "description": "...",
          "action": "...",
          "priority": "high",
          "estimated_effort": "15 minutes",
          "dependencies": []
        }
      ],
      "timestamp": "..."
    }
  ],
  "last_updated": "..."
}
```

## LLM Provider Configuration

Rosa supports multiple LLM providers through the abstract `LLMProvider` interface:

### OpenAI (Default)

1. Install the OpenAI package: `pip install openai`
2. Set `OPENAI_API_KEY` environment variable
3. Rosa automatically detects and uses OpenAI if available

### Adding Custom Providers

1. Create a new class inheriting from `LLMProvider` in `llm/`
2. Implement `generate()` and `is_available()` methods
3. Update `planner.py` to use your provider

Example:
```python
from hybrid_agent.llm.base import LLMProvider

class CustomLLM(LLMProvider):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        # Your implementation
        pass
    
    def is_available(self) -> bool:
        # Check if provider is configured
        pass
```

## Extending Rosa

The modular architecture makes it easy to extend:

1. **Add new LLM providers**: Implement `LLMProvider` interface
2. **Add new planning strategies**: Extend the `Planner` class
3. **Enhance memory**: Add new methods to the `Memory` class
4. **Custom interfaces**: Create new interfaces similar to `cli.py`
5. **Customize personality**: Modify `config.py` or `llm/prompts.py` to adjust Rosa's behavior

## License

This is a local development framework. Use as needed.

