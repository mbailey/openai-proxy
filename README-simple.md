# OpenAI Proxy - Simple Setup Guide

This guide shows how to quickly set up the OpenAI Proxy without any HAProxy knowledge.

## Quick Start (30 seconds)

1. **Edit the simple config file** (`openai-proxy-simple.yaml`):
   ```yaml
   services:
     chat: ollama          # Your LLM choice
     transcription: ailocal # Your speech-to-text choice  
     speech: local         # Your text-to-speech choice
   ```

2. **Start the proxy**:
   ```bash
   ./bin/proxy start
   ```

3. **Test it**:
   ```bash
   ./bin/proxy test chat
   ```

That's it! Your proxy is running on `http://localhost:2020`.

## Using the Simple CLI Tool

The `proxy` command makes everything easy:

```bash
# Start/stop/restart the proxy
./bin/proxy start
./bin/proxy stop
./bin/proxy restart

# Check what's configured
./bin/proxy status

# Interactively switch backends
./bin/proxy switch

# Test endpoints
./bin/proxy test chat
./bin/proxy test transcription
./bin/proxy test speech

# View logs
./bin/proxy logs
./bin/proxy logs -f  # Follow logs
```

## Configuration Options

### Service Backends

Edit `openai-proxy-simple.yaml` to choose your backends:

**Chat/LLM Options:**
- `openai` - Use OpenAI's GPT models (requires API key)
- `ollama` - Use local Ollama instance
- `custom` - Use your own endpoint

**Transcription Options:**
- `openai` - Use OpenAI's Whisper API (requires API key)
- `ailocal` - Use free public Whisper service
- `whisper` - Use local Whisper server
- `custom` - Use your own endpoint

**Speech/TTS Options:**
- `openai` - Use OpenAI's TTS (requires API key)
- `local` - Use local TTS service
- `custom` - Use your own endpoint

### Example Configurations

**All Local Services** (no API keys needed):
```yaml
services:
  chat: ollama
  transcription: whisper
  speech: local

endpoints:
  ollama: localhost:11434
  whisper: localhost:2022
  local_tts: localhost:8880
```

**Hybrid** (save money on expensive operations):
```yaml
services:
  chat: openai          # Keep using OpenAI for chat
  transcription: whisper # Use local Whisper to save costs
  speech: local         # Use local TTS to save costs

openai_api_key: sk-...
```

**All OpenAI** (original behavior):
```yaml
services:
  chat: openai
  transcription: openai
  speech: openai

openai_api_key: sk-...
```

## Docker Compose Usage

If you prefer Docker Compose directly:

```bash
# Start with Docker Compose
docker-compose up -d

# Start with Ollama included
docker-compose --profile with-ollama up -d

# View logs
docker-compose logs -f

# Stop everything
docker-compose down
```

## Setting Up Local Services

### Ollama (Local LLM)
```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model
ollama pull llama2

# It's automatically available at localhost:11434
```

### Whisper (Local Transcription)
```bash
# Using whisper.cpp server
docker run -d -p 2022:8080 \
  --name whisper-server \
  ghcr.io/ggerganov/whisper.cpp:main-server
```

### Local TTS
```bash
# Using Kokoro TTS
docker run -d -p 8880:8880 \
  --name kokoro-tts \
  ghcr.io/kokoro-tts/kokoro:latest
```

## Troubleshooting

**"Connection refused" errors:**
- Check if your local services are running
- If running in Docker, use `host.docker.internal` instead of `localhost`

**"Unauthorized" errors:**
- If using `openai` backend, ensure your API key is set
- For local services, API keys are usually not required

**Testing endpoints:**
```bash
# Test chat
./bin/proxy test chat

# Test with curl directly
curl http://localhost:2020/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-3.5-turbo", "messages": [{"role": "user", "content": "Hi"}]}'
```

## Advanced Users

If you need more control, you can:
1. Edit the generated `haproxy.cfg` directly
2. Use the original `openai-proxy.cfg` configuration
3. Add custom HAProxy rules to the generator script

The simple configuration system is just a friendly wrapper around HAProxy - all the power is still there when you need it!