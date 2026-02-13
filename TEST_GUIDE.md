# Rosa Chat - Comprehensive Test Guide

## Pre-requisites

- Python 3.10+
- OpenAI API key set in environment
- Backend running on port 8000
- Frontend accessible in browser

## Test Categories

## 1. General Chat Tests

### 1.1 Basic Greeting
```
Input: "Hello"
Expected: Natural conversational greeting
Verify: ✓ Response is friendly and natural
```

### 1.2 General Knowledge
```
Input: "What is machine learning?"
Expected: Informative, accurate explanation
Verify: ✓ Response is well-structured
        ✓ No code analysis attempted
        ✓ Uses general LLM (not Rosa coding)
```

### 1.3 Multi-turn Conversation
```
Turn 1:
Input: "Tell me about Python"
Expected: Explanation of Python

Turn 2:
Input: "Now tell me about decorators"
Expected: Continuation on Python decorators, references context
Verify: ✓ Bot remembers first turn
        ✓ Conversation flows naturally
        ✓ Context preserved
```

### 1.4 Multiple Languages
```
Input: "Bonjour, comment allez-vous?"
Expected: Responds in French or English
Verify: ✓ Handles non-English input
```

## 2. Coding Request Tests

### 2.1 Simple File Explanation
```
Input: "Explain the function process in utils.py"
Expected: Routes to Rosa coding tools, explains function
Verify: ✓ Detects "explain" + file reference
        ✓ Reads actual file (if exists)
        ✓ Provides detailed explanation
```

### 2.2 Improvement Suggestions
```
Input: "Suggest improvements for models.py"
Expected: Code analysis and suggestions
Verify: ✓ Detects "suggest" + file reference
        ✓ Analyzes code structure
        ✓ Returns improvement list
```

### 2.3 Boilerplate Generation
```
Input: "Generate boilerplate for a class called User"
Expected: Generated Python class template
Verify: ✓ Detects "generate" intent
        ✓ Returns valid Python code
        ✓ Includes type hints and docstrings
```

### 2.4 Refactoring
```
Input: "Refactor utils.py safely"
Expected: Refactoring suggestions
Verify: ✓ Detects "refactor" keyword
        ✓ Provides structured improvements
        ✓ Read-only (no file modifications)
```

## 3. Directory Selection Flow Tests

### 3.1 Directory with Multiple Files
```
Input: "Explain the function X in src/"
Expected: Lists files, requests selection
Verify: ✓ Detects directory path
        ✓ Lists available Python files
        ✓ Awaits numeric selection
        ✓ Sets pending_action
```

### 3.2 Directory Selection
```
After listing:
Input: "1"
Expected: Analyzes first file
Verify: ✓ Resolves selection to file
        ✓ Executes original command
        ✓ Clears pending_action
```

### 3.3 Cancel Selection
```
After listing:
Input: "Nevermind"
Expected: Handles non-numeric gracefully
Verify: ✓ Doesn't crash
        ✓ Asks for valid selection or exits
        ✓ pending_action still active
```

## 4. Error Handling Tests

### 4.1 Empty Message
```
Input: [send empty]
Expected: Error message
Verify: ✓ Handles empty input
        ✓ Prompts for message
```

### 4.2 Missing File
```
Input: "Explain function in nonexistent.py"
Expected: Error response
Verify: ✓ File not found handled
        ✓ Pending action preserved
        ✓ pending_action not cleared
```

### 4.3 LLM API Error
```
Trigger: Hit OpenAI rate limit
Expected: User-friendly message
Verify: ✓ Shows quota error
        ✓ pending_action preserved
        ✓ Session survives
        ✓ Reconnect works
```

### 4.4 Invalid JSON Response
```
Trigger: Malformed message from frontend
Expected: Error response
Verify: ✓ Server doesn't crash
        ✓ Error returned via WebSocket
```

## 5. Token Management Tests

### 5.1 Long Conversation
```
Input: Send 50+ messages
Expected: System still responsive
Verify: ✓ Token trimming activates
        ✓ Oldest messages removed
        ✓ System prompt preserved
        ✓ Recent context maintained
```

### 5.2 Large Code Files
```
Input: "Explain" on large Python file (>10K tokens)
Expected: Works correctly
Verify: ✓ Token counting accurate
        ✓ File content handled properly
```

### 5.3 Token Budget Exceeded
```
Simulate: 12K+ tokens in session
Expected: Auto-trim activates
Verify: ✓ Oldest messages removed first
        ✓ System message never removed
        ✓ Conversation continues
```

## 6. Connection & Network Tests

### 6.1 Normal Connection
```
Expected: Connect on page load
Verify: ✓ WebSocket opens
        ✓ Status shows "Connected"
        ✓ Ready to receive messages
```

### 6.2 Disconnect & Reconnect
```
Trigger: Close WebSocket manually
Expected: Auto-reconnect after 3 seconds
Verify: ✓ Status shows "Disconnected"
        ✓ Shows "Reconnecting..."
        ✓ Automatically reconnects
        ✓ Session preserved
```

### 6.3 Network Latency
```
Trigger: Slow network
Expected: Still functional
Verify: ✓ Streaming completes (slower)
        ✓ No timeouts
        ✓ All data arrives eventually
```

### 6.4 Rapid Reconnect
```
Trigger: Disconnect and immediately send message
Expected: Queues or waits for connection
Verify: ✓ Message held until connected
        ✓ Sends once ready
        ✓ No lost messages
```

## 7. Pending Action Preservation Tests

### 7.1 Pending Action Created
```
Input: "Explain function in ambiguous_dir/"
Expected: pending_action set
Verify: ✓ pending_action stored in session
        ✓ Check via /sessions/{id} endpoint
```

### 7.2 Pending Action Survives Error
```
Input: Hit rate limit during file read
Expected: pending_action still exists
Verify: ✓ Check /sessions/{id} → pending_action exists
        ✓ Can continue with numeric selection
```

### 7.3 Pending Action Cleared on Success
```
Input: Select valid file during pending
Expected: pending_action cleared
Verify: ✓ Check /sessions/{id} → pending_action is null
```

## 8. Streaming Tests

### 8.1 Chunk Arrival
```
Input: Send long-response-triggering message
Expected: Chunks arrive progressively
Verify: ✓ First chunk appears quickly
        ✓ Message builds as chunks arrive
        ✓ No message shown before first chunk
```

### 8.2 Typing Indicator
```
Expected: Shows typing animation
Verify: ✓ Indicator visible while streaming
        ✓ Disappears on "done"
        ✓ Smooth animation
```

### 8.3 Large Response
```
Input: Trigger very long response
Expected: All text arrives
Verify: ✓ Complete message received
        ✓ No truncation
        ✓ All chunks processed
```

## 9. Session Persistence Tests

### 9.1 Session Survives Disconnect
```
Trigger: Disconnect mid-conversation
Expected: Session data persists
Verify: ✓ Check /sessions/{id} still exists
        ✓ Message history intact
```

### 9.2 Multiple Concurrent Sessions
```
Trigger: Open two browser windows with different session_ids
Expected: Independent conversations
Verify: ✓ Each session maintains separate history
        ✓ No message cross-contamination
```

### 9.3 Session Expiry
```
Note: Sessions in memory only (no expiry implemented)
Verify: ✓ Sessions last for process lifetime
        ✓ Restart backend clears sessions
```

## 10. UI/UX Tests

### 10.1 Auto-scroll
```
Input: Send multiple messages
Expected: Messages always visible
Verify: ✓ Chat scrolls to bottom
        ✓ Latest message always visible
```

### 10.2 Connection Status Display
```
Trigger: Connect/disconnect/reconnect
Expected: Status updates visually
Verify: ✓ Color changes (green/yellow/red)
        ✓ Text shows state
        ✓ Updates in real-time
```

### 10.3 Message Formatting
```
Input: Code response
Expected: Proper formatting
Verify: ✓ Code blocks visible
        ✓ Inline code styled differently
        ✓ Line breaks preserved
```

### 10.4 Responsiveness
```
Trigger: Send rapid messages
Expected: UI stays responsive
Verify: ✓ Can still type while receiving
        ✓ Buttons work
        ✓ No freezing/stuttering
```

## 11. Edge Cases

### 11.1 Very Long Message
```
Input: Paste 5000+ character message
Expected: Handles gracefully
Verify: ✓ Sends successfully
        ✓ Token counted correctly
        ✓ Response generated
```

### 11.2 Special Characters
```
Input: Unicode, emojis, symbols
Expected: Preserved and displayed
Verify: ✓ All characters appear correctly
        ✓ No encoding errors
```

### 11.3 HTML/Script Injection
```
Input: "<script>alert('xss')</script>"
Expected: Treated as text, not executed
Verify: ✓ Displayed as text
        ✓ No script execution
```

### 11.4 Rapid Fire Messages
```
Input: Send 5 messages quickly
Expected: All processed in order
Verify: ✓ Queue respected
        ✓ No message loss
        ✓ Responses arrive in order
```

## Test Results Template

```
Test: [Name]
Input: [What you sent]
Expected: [What should happen]
Actual: [What happened]
Status: [PASS/FAIL]
Notes: [Any observations]
```

## Quick Test Checklist

- [ ] General chat works
- [ ] Coding detection works
- [ ] Multi-turn conversation works
- [ ] Directory selection flow works
- [ ] Pending action preserved
- [ ] Token trimming works
- [ ] Connection/reconnection works
- [ ] Streaming works
- [ ] Error handling works
- [ ] UI is responsive
- [ ] No console errors
- [ ] Performance acceptable

## Known Issues / Limitations

- Sessions not persisted (in-memory only)
- No user authentication
- Single global Rosa instance
- Token trimming removes oldest messages (not configurable)
- No message editing/deletion
- No file upload capability
- No persistent chat history

## Performance Metrics

Expected timings (OpenAI API dependent):

- **Connection**: < 100ms
- **First response token**: 1-2 seconds
- **Full short response**: 2-5 seconds
- **Streaming delay**: ~10ms per chunk
- **UI render**: < 50ms per chunk
