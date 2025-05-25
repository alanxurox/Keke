# Voice Architecture - Service Layer Implementation

This document describes the new voice architecture that follows the project's service-oriented design patterns.

## Architecture Overview

The voice functionality has been refactored to follow proper separation of concerns using a service layer architecture:

```
Agents (agents/)
├── VoiceAgent          # Basic voice interaction
└── AmbientAgent        # Passive conversation monitoring

Services (services/)
├── VoiceService        # Audio processing (STT/TTS)
├── MemoryService       # Memory management
└── VectorStoreService  # Semantic search

Utils (utils/)
└── audio_utils         # Low-level audio utilities
```

## Design Principles

### 1. **Service Layer Pattern**
- All major functionality is implemented in services
- Agents use services through dependency injection
- Clean, testable interfaces

### 2. **Single Responsibility Principle**
- `VoiceService`: Audio processing only
- `MemoryService`: Memory management only
- `VectorStoreService`: Semantic search only
- Agents: Conversation logic only

### 3. **Dependency Injection**
- Services are injected into agents via configuration objects
- No hard dependencies between layers
- Easy to mock and test

### 4. **Configuration-Driven**
- All services use Pydantic config objects
- Type-safe configuration
- Easy to customize behavior

## Services

### VoiceService

Handles all audio-related functionality:

```python
from services import VoiceService, VoiceConfig

config = VoiceConfig(
    voice_id="alloy",
    vad_threshold=0.2,
    silence_duration=1.5,
    sample_rate=24000,
    audio_format="mp3"
)

voice_service = VoiceService(config)

# Basic functionality
text = voice_service.speech_to_text()
voice_service.text_to_speech("Hello world")

# Continuous listening
voice_service.start_continuous_listening(callback_function)
```

**Features:**
- OpenAI Whisper integration for STT
- OpenAI TTS integration for voice synthesis
- Continuous audio monitoring
- Voice Activity Detection (VAD)
- Wake word detection
- Cross-platform audio playback

### MemoryService

Manages conversation memory and knowledge extraction:

```python
from services import MemoryService, MemoryConfig

config = MemoryConfig(
    memory_file="agent_memory.json",
    auto_save=True,
    max_processed_items=100,
    processing_interval=60
)

memory_service = MemoryService(config)

# Add transcripts
memory_service.add_raw_transcript("Some conversation text")

# Search memory
results = memory_service.search_memory("project discussion")

# Get statistics
stats = memory_service.get_memory_stats()
```

**Features:**
- Structured memory storage (people, entities, topics, etc.)
- Background processing of transcriptions
- Knowledge extraction and categorization
- Memory search functionality
- Automatic persistence
- Configurable limits and intervals

### VectorStoreService

Provides semantic search capabilities:

```python
from services import VectorStoreService, VectorStoreConfig

config = VectorStoreConfig(
    store_directory="knowledge_base/vector_store",
    embedding_model="text-embedding-ada-002"
)

vector_service = VectorStoreService(config)

# Add documents
vector_service.add_document("Content", {"source": "conversation"})

# Search
results = vector_service.search_with_scores("query", k=5)
```

**Features:**
- FAISS vector storage
- OpenAI embeddings integration
- Semantic similarity search
- Metadata filtering
- Persistent storage
- Document management

## Agents

### VoiceAgent

Basic voice interaction agent:

```python
from agents import VoiceAgent
from services import VoiceConfig

config = VoiceConfig(voice_id="alloy")

agent = VoiceAgent(
    name="Assistant",
    instructions="You are a helpful assistant",
    voice_config=config
)

# Voice interaction
response = await agent.voice_run()

# Continuous mode
agent.start_continuous_voice_mode(wake_word="hey keke")
```

**Features:**
- Speech-to-text input
- Text-to-speech output
- Voice conversations
- Continuous listening modes
- Wake word support

### AmbientAgent

Passive conversation monitoring agent:

```python
from agents import AmbientAgent
from services import VoiceConfig, MemoryConfig, VectorStoreConfig

agent = AmbientAgent(
    name="Ambient Monitor",
    instructions="Extract conversation insights",
    voice_config=VoiceConfig(),
    memory_config=MemoryConfig(),
    vector_config=VectorStoreConfig(),
    passive_mode=True
)

# Start monitoring
agent.start_ambient_monitoring(duration=300)  # 5 minutes

# Query knowledge
results = await agent.query_knowledge("meeting topics")
```

**Features:**
- Passive conversation monitoring
- Automatic knowledge extraction
- Background processing
- Semantic search integration
- Knowledge persistence
- Statistics and analytics

## Usage Examples

### Basic Voice Interaction

```python
import asyncio
from agents import VoiceAgent

async def voice_demo():
    agent = VoiceAgent(
        name="Assistant",
        instructions="You are helpful and concise"
    )
    
    # Single interaction
    await agent.voice_run()
    
    # Multi-turn conversation
    await agent.voice_conversation(turns=3)

asyncio.run(voice_demo())
```

### Ambient Monitoring

```python
import asyncio
from agents import AmbientAgent
from services import MemoryConfig

async def ambient_demo():
    config = MemoryConfig(memory_file="meeting_memory.json")
    
    agent = AmbientAgent(
        name="Meeting Monitor",
        instructions="Extract meeting insights",
        memory_config=config
    )
    
    # Monitor for 30 minutes
    agent.start_ambient_monitoring(duration=1800)
    
    # Query what was discussed
    results = await agent.query_knowledge("action items")
    print(results)

asyncio.run(ambient_demo())
```

## Demo Scripts

Run the provided demo scripts to test functionality:

```bash
# Voice interaction demo
python demos/voice_demo.py

# Ambient monitoring demo
python demos/ambient_demo.py
```

## Configuration

### Environment Variables

Create a `.env` file with your API keys:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

### Service Configuration

Each service can be configured independently:

```python
# Voice configuration
voice_config = VoiceConfig(
    voice_id="nova",           # TTS voice
    vad_threshold=0.3,         # Voice activity threshold
    silence_duration=2.0,      # Silence before stopping
    sample_rate=24000,         # Audio sample rate
    audio_format="mp3"         # TTS output format
)

# Memory configuration
memory_config = MemoryConfig(
    memory_file="custom_memory.json",
    auto_save=True,
    max_processed_items=200,
    max_raw_transcripts=2000,
    processing_interval=30
)

# Vector store configuration
vector_config = VectorStoreConfig(
    store_directory="custom_kb",
    index_name="custom_index",
    embedding_model="text-embedding-ada-002",
    max_documents=20000
)
```

## Migration from Old Architecture

### Old Monolithic Approach

```python
# Old way - everything in one class
class OldVoiceAgent(BaseAgent):
    def __init__(self):
        # Audio processing code
        # Memory management code
        # Vector storage code
        # Conversation logic
        pass
```

### New Service-Oriented Approach

```python
# New way - separated concerns
from agents import VoiceAgent
from services import VoiceConfig, MemoryConfig

agent = VoiceAgent(
    name="Assistant",
    instructions="You are helpful",
    voice_config=VoiceConfig(),
    memory_config=MemoryConfig()
)
```

### Benefits of New Architecture

1. **Maintainability**: Each service has a single responsibility
2. **Testability**: Services can be mocked and tested independently
3. **Reusability**: Services can be used by multiple agents
4. **Scalability**: Services can be scaled independently
5. **Flexibility**: Easy to swap service implementations

## Troubleshooting

### Audio Issues

```python
# Check microphone calibration
voice_service = VoiceService()
# Service automatically calibrates on initialization

# Adjust VAD threshold if needed
config = VoiceConfig(vad_threshold=0.1)  # More sensitive
```

### Memory Issues

```python
# Check memory file permissions
memory_service = MemoryService(MemoryConfig(memory_file="test.json"))

# Monitor memory usage
stats = memory_service.get_memory_stats()
print(f"Raw transcripts: {stats['raw_transcripts']}")
```

### Vector Store Issues

```python
# Verify vector store initialization
vector_service = VectorStoreService()
count = vector_service.get_document_count()
print(f"Documents in store: {count}")

# Clear corrupted store
vector_service.clear_all()
```

## Best Practices

1. **Always use configuration objects** instead of hardcoded values
2. **Handle service initialization errors** gracefully
3. **Monitor memory usage** for long-running ambient monitoring
4. **Use appropriate VAD thresholds** for your environment
5. **Save knowledge regularly** in ambient mode
6. **Test audio setup** before starting voice interactions

## Future Enhancements

- [ ] Support for local STT models (Whisper.cpp)
- [ ] Real-time audio streaming
- [ ] Multi-language support
- [ ] Emotion detection in voice
- [ ] Speaker identification
- [ ] Integration with other vector stores (Pinecone, Weaviate)
- [ ] Advanced memory organization (knowledge graphs)
- [ ] Voice activity visualization 