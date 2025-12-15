# OpenAI Proxy Test Specification

## Overview

This document defines the comprehensive testing strategy for the OpenAI Proxy HAProxy configuration. The tests verify that API requests are correctly routed to appropriate backends and that responses conform to OpenAI API specifications.

## Testing Approach

### Primary Framework: Python + pytest
- Full HTTP API testing with actual requests
- Rich assertion capabilities
- Parametrized tests for multiple backends
- Fixtures for service lifecycle management

### Secondary Framework: BATS
- Quick smoke tests
- Shell script validation
- Configuration file testing

## Test Structure

```
tests/
├── conftest.py                 # Shared fixtures and configuration
├── mock_services/              # Mock OpenAI-compatible services
│   ├── mock_openai.py          # Mock OpenAI API server
│   ├── mock_ollama.py          # Mock Ollama server
│   ├── mock_whisper.py         # Mock Whisper transcription
│   └── mock_tts.py             # Mock TTS service
├── test_chat_completions.py    # Chat endpoint tests
├── test_audio_transcription.py # Transcription endpoint tests
├── test_audio_speech.py        # TTS endpoint tests
├── test_routing.py             # HAProxy routing logic tests
├── test_configuration.py       # Config generation tests
├── test_error_handling.py      # Error scenarios
├── test_integration.py         # End-to-end tests
├── smoke_tests.bats           # BATS smoke tests
└── requirements.txt           # Test dependencies
```

## Test Cases

### 1. Chat Completions (`/v1/chat/completions`)

#### 1.1 Basic Functionality
- **test_chat_completion_success**: Valid request returns proper response
- **test_chat_streaming_response**: SSE streaming works correctly
- **test_chat_model_validation**: Different models are accepted
- **test_chat_message_formats**: System/user/assistant messages

#### 1.2 Backend Routing
- **test_route_to_ollama**: Requests routed to Ollama when configured
- **test_route_to_openai**: Requests routed to OpenAI when configured
- **test_route_to_custom**: Custom endpoints work correctly
- **test_backend_header**: X-Backend header indicates correct backend

#### 1.3 Request Validation
- **test_missing_messages**: 400 error for missing messages
- **test_invalid_model**: Appropriate handling of invalid models
- **test_max_tokens_limit**: Token limits are respected
- **test_authorization_header**: Auth header is forwarded correctly

### 2. Audio Transcription (`/v1/audio/transcriptions`)

#### 2.1 Basic Functionality
- **test_transcribe_audio_file**: MP3/WAV files are transcribed
- **test_supported_formats**: All audio formats work (mp3, wav, m4a, etc.)
- **test_language_detection**: Auto language detection works
- **test_response_format**: JSON/text/SRT formats supported

#### 2.2 Backend Routing
- **test_route_to_whisper**: Local Whisper backend works
- **test_route_to_ailocal**: AILocal public API works
- **test_route_to_openai_whisper**: OpenAI Whisper works
- **test_whisper_path_rewrite**: /inference path rewriting for whisper.cpp

#### 2.3 File Handling
- **test_large_file_upload**: Files up to 25MB work
- **test_multipart_parsing**: Multipart form data handled correctly
- **test_file_validation**: Non-audio files rejected
- **test_empty_file**: Empty files handled gracefully

### 3. Text-to-Speech (`/v1/audio/speech`)

#### 3.1 Basic Functionality
- **test_generate_speech**: Text converted to audio successfully
- **test_voice_selection**: Different voices work (alloy, echo, etc.)
- **test_audio_formats**: MP3/WAV/FLAC formats supported
- **test_speed_parameter**: Speech speed can be adjusted

#### 3.2 Backend Routing
- **test_route_to_local_tts**: Local TTS backend works
- **test_route_to_openai_tts**: OpenAI TTS works
- **test_custom_tts_backend**: Custom TTS endpoints work

#### 3.3 Response Handling
- **test_audio_content_type**: Correct Content-Type headers
- **test_streaming_audio**: Audio streams properly
- **test_long_text_handling**: Long texts are processed
- **test_unicode_text**: International characters work

### 4. Routing and Configuration

#### 4.1 HAProxy Routing
- **test_path_based_routing**: Correct backend selection by path
- **test_default_backend**: Unknown paths go to default backend
- **test_health_check**: /health endpoint returns 200
- **test_welcome_page**: Root path shows welcome page

#### 4.2 Configuration Management
- **test_yaml_config_parsing**: YAML parsed correctly
- **test_config_generation**: HAProxy config generated properly
- **test_backend_switching**: Dynamic backend changes work
- **test_env_var_override**: Environment variables override config

#### 4.3 Headers and Middleware
- **test_request_id_header**: X-Request-ID added to responses
- **test_forwarded_headers**: X-Forwarded-* headers set correctly
- **test_cors_headers**: CORS handled appropriately
- **test_authorization_forwarding**: Auth headers passed through

### 5. Error Handling

#### 5.1 Backend Failures
- **test_backend_timeout**: Timeouts handled gracefully
- **test_backend_unavailable**: 503 when backend is down
- **test_partial_backend_failure**: Failover behavior
- **test_connection_refused**: Connection errors handled

#### 5.2 Invalid Requests
- **test_malformed_json**: 400 for invalid JSON
- **test_missing_auth**: 401 for missing authentication
- **test_rate_limiting**: 429 for rate limit exceeded
- **test_method_not_allowed**: 405 for wrong HTTP method

### 6. Integration Tests

#### 6.1 End-to-End Workflows
- **test_chat_to_tts_pipeline**: Generate text → Convert to speech
- **test_audio_round_trip**: Speech → Text → Speech validation
- **test_multi_backend_workflow**: Different backends in one flow

#### 6.2 Performance Tests
- **test_concurrent_requests**: Handle multiple simultaneous requests
- **test_large_payload_handling**: Large chat contexts work
- **test_streaming_performance**: SSE streams don't timeout
- **test_file_upload_performance**: Audio uploads are efficient

## Mock Services

### Mock OpenAI API
```python
# Implements OpenAI API endpoints with predictable responses
- Returns canned responses for testing
- Validates request format
- Adds X-Mock-Backend header
```

### Mock Ollama
```python
# Simulates Ollama API behavior
- Supports model listing
- Streaming responses
- Custom model responses
```

### Mock Whisper
```python
# Simulates Whisper transcription
- Accepts audio files
- Returns predictable transcriptions
- Supports multiple response formats
```

### Mock TTS
```python
# Simulates TTS service
- Generates small audio files
- Supports different voices
- Returns proper audio headers
```

## Test Execution

### Quick Tests (BATS)
```bash
make test-smoke     # Quick smoke tests
```

### Unit Tests
```bash
make test-unit      # Test individual components
```

### Integration Tests
```bash
make test-integration  # Test with mock services
```

### Full Test Suite
```bash
make test           # Run all tests
```

### Coverage Report
```bash
make test-coverage  # Generate coverage report
```

## CI/CD Integration

Tests run automatically on:
- Pull requests
- Commits to main branch
- Nightly builds
- Release tags

## Success Criteria

- All tests pass with 100% success rate
- Code coverage > 80%
- No flaky tests
- Tests complete in < 5 minutes
- Mock services start reliably
- No port conflicts
- Clean test isolation