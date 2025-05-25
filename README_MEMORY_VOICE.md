# Memory Voice Agent for Keke

This extension to the Keke assistant adds memory capabilities and automatic topic detection to the voice agent, creating a more intelligent and proactive experience.

## Features

### Memory System
- **Persistent Memory**: The agent remembers information across conversations
- **Topic Detection**: Automatically identifies important topics to remember
- **User Preferences**: Stores user preferences for personalized interactions
- **Reminders**: Creates and tracks user reminders
- **Conversation History**: Maintains a summary of past conversations

### Voice Interaction
- **Wake Word Detection**: Activate with "hey keke"
- **Automatic Speech End Detection**: Uses voice activity detection to automatically determine when speech has ended
- **Natural Conversation Flow**: No need to manually stop recording

### Proactive Capabilities
- **Context-Aware Responses**: Uses past knowledge to inform current responses
- **Memory-Enhanced Interactions**: The agent refers to past conversations when relevant

## How It Works

1. **Continuous Listening**: The agent continuously listens for the wake word
2. **Voice Activity Detection**: Once activated, it collects speech until a silence is detected
3. **Speech-to-Text**: Converts the audio to text using OpenAI's Whisper model
4. **Topic Detection**: Analyzes the conversation to extract important information
5. **Memory Updates**: Stores relevant information in the persistent memory
6. **Response Generation**: Generates a response using the conversation history and memory
7. **Text-to-Speech**: Converts the response to speech using OpenAI's TTS API

## Running the Demo

```bash
# Run in interactive mode (60 seconds)
python memory_voice_demo.py --mode interactive --duration 60

# Run the demo with predefined interactions
python memory_voice_demo.py --mode demo

# Customize the voice and model
python memory_voice_demo.py --voice nova --model gpt-4.1-nano
```

## Architecture

The system builds on the existing Keke voice agent architecture, adding:

1. **MemoryVoiceAgent class**: Extends ContinuousVoiceAgent with memory capabilities
2. **Topic Detection**: Uses the LLM to analyze conversations for important information
3. **Memory Storage**: Maintains structured memory across conversations
4. **Enhanced Instructions**: Automatically adds memory context to agent instructions

## Memory Structure

The memory is structured as follows:

```json
{
  "user_preferences": {
    "key": "value"
  },
  "important_topics": {
    "topic": {
      "description": "description",
      "last_updated": "timestamp"
    }
  },
  "reminders": [
    {
      "text": "reminder text",
      "created_at": "timestamp",
      "completed": false
    }
  ],
  "conversation_history": [
    {
      "timestamp": "timestamp",
      "user_input": "input",
      "response": "response",
      "summary": "summary"
    }
  ]
}
```

## Implementation Details

- Uses OpenAI's Whisper for speech-to-text
- Uses OpenAI's TTS for text-to-speech
- Memory is stored in a JSON file for persistence
- Voice activity detection uses energy threshold for silence detection
- Topic detection prompts the LLM to extract important information

## Future Improvements

- Add a more sophisticated voice activity detection system
- Implement a vector database for better memory retrieval
- Add ability to proactively start conversations based on reminders
- Improve memory organization with hierarchical categories
- Add multi-user support with separate memory spaces 