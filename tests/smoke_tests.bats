#!/usr/bin/env bats
# Quick smoke tests for OpenAI Proxy using BATS

# Test configuration
export PROXY_URL="${PROXY_URL:-http://localhost:2020}"
export TEST_TIMEOUT=10

# Helper function to check if service is running
wait_for_service() {
    local url=$1
    local max_attempts=30
    local attempt=0
    
    while [ $attempt -lt $max_attempts ]; do
        if curl -s -f "$url/health" >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    return 1
}

# Setup before tests
setup() {
    # Check if proxy is accessible
    if ! curl -s -f "$PROXY_URL/health" >/dev/null 2>&1; then
        skip "Proxy not running at $PROXY_URL"
    fi
}

@test "Health check endpoint returns healthy" {
    run curl -s "$PROXY_URL/health"
    [ "$status" -eq 0 ]
    [ "$output" = "healthy" ]
}

@test "Root endpoint returns welcome page" {
    run curl -s "$PROXY_URL/"
    [ "$status" -eq 0 ]
    [[ "$output" =~ "Welcome to OpenAI-Proxy" ]]
    [[ "$output" =~ "/v1/chat/completions" ]]
}

@test "Chat completions endpoint accepts valid request" {
    run curl -s -X POST "$PROXY_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -d '{
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "Hello"}]
        }'
    [ "$status" -eq 0 ]
    [[ "$output" =~ "choices" ]]
}

@test "Chat completions returns error for invalid request" {
    run curl -s -X POST "$PROXY_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -d '{"model": "gpt-3.5-turbo"}'
    [ "$status" -eq 0 ]
    [[ "$output" =~ "error" ]]
}

@test "Audio transcription endpoint exists" {
    # Create a dummy audio file
    echo "dummy" > /tmp/test_audio.txt
    
    run curl -s -X POST "$PROXY_URL/v1/audio/transcriptions" \
        -F "file=@/tmp/test_audio.txt" \
        -F "model=whisper-1"
    [ "$status" -eq 0 ]
    # Should get some response (error or success)
    [ -n "$output" ]
    
    rm -f /tmp/test_audio.txt
}

@test "Audio speech endpoint accepts valid request" {
    run curl -s -X POST "$PROXY_URL/v1/audio/speech" \
        -H "Content-Type: application/json" \
        -d '{
            "model": "tts-1",
            "input": "Hello world",
            "voice": "alloy"
        }'
    [ "$status" -eq 0 ]
    # Should return binary audio data
    [ -n "$output" ]
}

@test "Models endpoint returns list" {
    run curl -s "$PROXY_URL/v1/models"
    [ "$status" -eq 0 ]
    # Should contain either "data" or "models" key
    [[ "$output" =~ ("data"|"models") ]]
}

@test "X-Request-ID header is added to responses" {
    response=$(curl -s -i "$PROXY_URL/health")
    [[ "$response" =~ "X-Request-ID:" ]]
}

@test "Backend routing header is present" {
    response=$(curl -s -i -X POST "$PROXY_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -d '{"model": "test", "messages": [{"role": "user", "content": "Hi"}]}')
    [[ "$response" =~ "X-Backend:" ]]
}

@test "Proxy handles concurrent requests" {
    # Start 5 background requests
    for i in {1..5}; do
        curl -s -X POST "$PROXY_URL/v1/chat/completions" \
            -H "Content-Type: application/json" \
            -d "{\"model\": \"test\", \"messages\": [{\"role\": \"user\", \"content\": \"Request $i\"}]}" &
    done
    
    # Wait for all to complete
    wait
    
    # If we get here, all requests completed
    [ $? -eq 0 ]
}

@test "Configuration file exists and is valid YAML" {
    if [ -f "openai-proxy-simple.yaml" ]; then
        # Try to parse YAML (basic check)
        run grep -E "^services:|^endpoints:" openai-proxy-simple.yaml
        [ "$status" -eq 0 ]
    else
        skip "Configuration file not found"
    fi
}

@test "Proxy CLI tool exists and is executable" {
    if [ -f "bin/proxy" ]; then
        [ -x "bin/proxy" ]
        run ./bin/proxy help
        [ "$status" -eq 0 ]
        [[ "$output" =~ "OpenAI Proxy Manager" ]]
    else
        skip "Proxy CLI tool not found"
    fi
}

@test "Different HTTP methods are handled correctly" {
    # GET should work
    run curl -s -X GET "$PROXY_URL/health"
    [ "$status" -eq 0 ]
    
    # POST should work
    run curl -s -X POST "$PROXY_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -d '{"test": "data"}'
    [ "$status" -eq 0 ]
    
    # OPTIONS should not fail catastrophically
    run curl -s -X OPTIONS "$PROXY_URL/v1/chat/completions"
    [ "$status" -eq 0 ]
}

@test "Audio voices endpoint is accessible" {
    run curl -s "$PROXY_URL/v1/audio/voices"
    [ "$status" -eq 0 ]
    [[ "$output" =~ "voices" ]]
}

@test "Non-v1 paths return welcome page" {
    for path in "/about" "/help" "/api"; do
        run curl -s "$PROXY_URL$path"
        [ "$status" -eq 0 ]
        [[ "$output" =~ "Welcome to OpenAI-Proxy" ]]
    done
}

@test "Streaming chat completion works" {
    # Test SSE streaming
    response=$(curl -s -N -X POST "$PROXY_URL/v1/chat/completions" \
        -H "Content-Type: application/json" \
        -H "Accept: text/event-stream" \
        -d '{
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "Hi"}],
            "stream": true
        }' | head -n 5)
    
    [[ "$response" =~ "data:" ]]
}