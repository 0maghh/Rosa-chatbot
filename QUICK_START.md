# Rosa Chat - Quick Start

## Setup (2 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set API key
# Windows CMD:
set OPENAI_API_KEY=your-api-key-here

# Windows PowerShell:
$env:OPENAI_API_KEY="your-api-key-here"

# Linux/Mac:
export OPENAI_API_KEY=your-api-key-here
```

## Running (1 minute)

### Terminal 1: Start Backend
```bash
python backend/server.py
# Starts on http://localhost:8000
```

### Terminal 2 or Browser: Open Frontend
```bash
# Option A: Direct file
Open: file:///path/to/Rosa/frontend/index.html

# Option B: HTTP Server
python -m http.server 8080
# Then visit: http://localhost:8080/frontend/index.html
```

## Try It Out

### General Chat
```
You: "Hello, what can you do?"
Rosa: [Natural conversational response]
```

### Coding Help
```
You: "Explain the function process in utils.py"
Rosa: [Routes to code analysis tools]
```

### Multi-turn
```
You: "What is Python?"
Rosa: [Explains Python]

You: "Tell me about decorators"
Rosa: [Continues naturally]
```

## Features

✓ Chat about anything  
✓ Get coding help with files  
✓ Real-time streaming responses  
✓ Multi-turn conversations  
✓ Automatic context management  
✓ Graceful error handling  

## Troubleshooting

### "Connection failed" in browser
- Ensure backend is running on port 8000
- Check WebSocket is not blocked by firewall
- Verify `ws://localhost:8000/ws` is accessible

### "API key not set"
- Set OPENAI_API_KEY environment variable
- Restart backend after setting

### "Token limit exceeded"
- Automatic trimming handles this
- Oldest messages removed, newest preserved

## Architecture

- **Frontend**: Pure HTML/JS chat UI
- **Backend**: FastAPI with WebSocket
- **Routing**: Coding intent detection
  - Coding → Rosa execution tools
  - General → OpenAI ChatCompletion
- **Memory**: Session-based with 12K token budget

## Files

- `backend/server.py` - Main server
- `backend/token_utils.py` - Token management
- `frontend/index.html` - Chat UI
- `requirements.txt` - Dependencies
- `README.md` - Full documentation

## Support

See README.md for detailed documentation, testing procedures, and API endpoints.
