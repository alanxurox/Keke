# Ambient Memory Agent for Keke

This extension to the Keke assistant adds ambient listening capabilities that can passively monitor conversations without requiring a wake word, automatically extracting important information into a knowledge base.

## Key Features

### Passive Ambient Listening
- **No Wake Word Required**: Continuously listens in the background
- **Automatic Extraction**: Identifies important information without user prompting
- **Non-Intrusive**: Works silently without interrupting natural conversations
- **Multi-Person Support**: Can track conversations between multiple people

### Advanced Knowledge Base
- **Entity Recognition**: Identifies and tracks people, organizations, and places
- **Topic Detection**: Automatically captures important topics discussed
- **Relationship Mapping**: Tracks connections between entities
- **Timeline Creation**: Builds chronological record of events
- **Project Tracking**: Maintains information about work projects
- **Vector Search**: Semantic search capabilities for information retrieval

### Flexible Usage
- **Ambient Mode**: Runs continuously in the background
- **Query Mode**: Ask questions about previously captured information
- **Statistics**: View detailed stats about the knowledge base contents

## How It Works

1. **Continuous Audio Processing**: The agent captures audio in chunks and processes it
2. **Speech-to-Text**: Converts the audio to text using OpenAI's Whisper model
3. **Information Extraction**: Uses LLM to analyze conversations and extract structured data
4. **Knowledge Organization**: Stores information in a structured knowledge base
5. **Vector Indexing**: Creates embeddings for semantic search
6. **Background Processing**: Periodically processes pending transcriptions
7. **Query Interface**: Allows searching and retrieving information

## Use Cases

- **Meeting Documentation**: Automatically capture important points in meetings
- **Research Interviews**: Extract insights from conversations
- **Family History**: Record and organize family stories and histories
- **Project Management**: Track tasks and responsibilities mentioned in discussions
- **Knowledge Management**: Build organizational knowledge bases from conversations

## Running the Ambient Agent

```bash
# Start ambient listening for 5 minutes (300 seconds)
python ambient_voice_demo.py listen --duration 300

# Start with a specific model
python ambient_voice_demo.py listen --model gpt-4.1-nano

# Run a query at the end of the listening session
python ambient_voice_demo.py listen --query "What were the main topics discussed?"

# Just query the existing knowledge base
python ambient_voice_demo.py query "Who was mentioned in the conversations?"
```

## Architecture

The ambient agent builds on Keke's voice architecture with several key enhancements:

1. **MemoryAmbientAgent Class**: Extends ContinuousVoiceAgent with ambient capabilities
2. **Passive Listening Mode**: Continuously monitors without wake word activation
3. **Background Processing**: Separate thread for processing conversation data
4. **Vector Store Integration**: Uses FAISS and OpenAI embeddings for semantic search
5. **Structured Knowledge**: Organizes information into logical categories

## Memory Structure

The memory is organized into these main categories:

```json
{
  "user_profiles": {
    "person_name": {
      "first_seen": "timestamp",
      "mentions": [...],
      "traits": {...}
    }
  },
  "entities": {
    "entity_name": {
      "first_seen": "timestamp",
      "mentions": [...],
      "details": {...}
    }
  },
  "key_topics": {...},
  "timeline": [...],
  "relationships": {...},
  "projects": {...}
}
```

## Privacy Considerations

- The ambient agent records and processes conversations, which raises privacy concerns
- Always inform participants when the agent is active
- Consider providing an opt-out option for sensitive discussions
- Review and delete sensitive information from the knowledge base as needed
- The agent only processes audio locally and sends transcribed text to OpenAI for analysis

## Future Improvements

- Add more sophisticated voice activity detection
- Improve entity resolution and coreference handling
- Add scheduled summarization of the knowledge base
- Implement privacy filtering for sensitive information
- Support for multiple knowledge bases for different contexts
- Real-time visualization of the knowledge graph 