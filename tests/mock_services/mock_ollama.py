#!/usr/bin/env python3
"""
Mock Ollama server for testing the proxy
"""

import json
import time
import uuid
from flask import Flask, request, jsonify, Response, stream_with_context
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Ollama-style models
OLLAMA_MODELS = {
    "llama2": {
        "name": "llama2",
        "modified_at": "2024-01-01T00:00:00Z",
        "size": 3826793472,
        "digest": "mock-digest-llama2"
    },
    "mistral": {
        "name": "mistral",
        "modified_at": "2024-01-01T00:00:00Z", 
        "size": 4109865984,
        "digest": "mock-digest-mistral"
    }
}

@app.before_request
def log_request():
    """Log incoming requests for debugging"""
    app.logger.info(f"{request.method} {request.path} - Headers: {dict(request.headers)}")

@app.after_request
def add_mock_header(response):
    """Add header to identify mock backend"""
    response.headers['X-Mock-Backend'] = 'mock-ollama'
    return response

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """OpenAI-compatible chat endpoint (Ollama supports this)"""
    try:
        data = request.get_json()
        
        # Validate request
        if not data or 'messages' not in data:
            return jsonify({"error": "messages field is required"}), 400
        
        model = data.get('model', 'llama2')
        
        # Check if model exists
        if model not in OLLAMA_MODELS:
            return jsonify({"error": f"model '{model}' not found"}), 404
        
        # Check for streaming
        if data.get('stream', False):
            return stream_chat_response(data)
        
        # Return Ollama-style response
        response = {
            "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "system_fingerprint": f"fp_{uuid.uuid4().hex[:8]}",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"Mock Ollama ({model}) response to your message"
                },
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 10,
                "total_tokens": 30
            }
        }
        
        return jsonify(response)
    
    except Exception as e:
        app.logger.error(f"Error in chat completions: {e}")
        return jsonify({"error": str(e)}), 500

def stream_chat_response(data):
    """Generate streaming SSE response (Ollama-style)"""
    def generate():
        model = data.get('model', 'llama2')
        
        # Initial response
        yield f"data: {json.dumps({'model': model, 'choices': [{'delta': {'role': 'assistant'}, 'index': 0}]})}\n\n"
        
        # Stream content
        words = f"Streaming response from Ollama {model} model".split()
        for word in words:
            chunk = {
                "model": model,
                "choices": [{
                    "index": 0,
                    "delta": {"content": f"{word} "},
                    "finish_reason": None
                }]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            time.sleep(0.05)  # Ollama is fast
        
        # Final chunk
        final = {
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop"
            }]
        }
        yield f"data: {json.dumps(final)}\n\n"
        yield "data: [DONE]\n\n"
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )

@app.route('/api/tags', methods=['GET'])
def list_models():
    """Ollama's native model listing endpoint"""
    models = []
    for name, info in OLLAMA_MODELS.items():
        models.append({
            "name": name,
            "modified_at": info["modified_at"],
            "size": info["size"],
            "digest": info["digest"],
            "details": {
                "format": "gguf",
                "family": "llama" if "llama" in name else "mistral",
                "parameter_size": "7B",
                "quantization_level": "Q4_0"
            }
        })
    
    return jsonify({"models": models})

@app.route('/api/generate', methods=['POST'])
def generate():
    """Ollama's native generation endpoint"""
    try:
        data = request.get_json()
        
        if not data or 'prompt' not in data:
            return jsonify({"error": "prompt field is required"}), 400
        
        model = data.get('model', 'llama2')
        prompt = data['prompt']
        stream = data.get('stream', False)
        
        if stream:
            def generate_stream():
                response_text = f"Ollama {model} response to: {prompt[:50]}..."
                for char in response_text:
                    yield json.dumps({"response": char, "done": False}) + "\n"
                    time.sleep(0.01)
                yield json.dumps({
                    "response": "",
                    "done": True,
                    "context": [1, 2, 3],  # Mock context
                    "total_duration": 1000000000,
                    "load_duration": 500000,
                    "eval_duration": 999500000
                }) + "\n"
            
            return Response(generate_stream(), mimetype='application/x-ndjson')
        else:
            return jsonify({
                "model": model,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "response": f"Ollama {model} response to: {prompt[:50]}...",
                "done": True,
                "total_duration": 1000000000,
                "eval_duration": 999500000
            })
    
    except Exception as e:
        app.logger.error(f"Error in generate: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/pull', methods=['POST'])
def pull_model():
    """Mock model pulling"""
    data = request.get_json()
    model = data.get('name', 'llama2')
    
    # Simulate already having the model
    return jsonify({
        "status": "success",
        "digest": f"mock-digest-{model}"
    })

@app.route('/', methods=['GET'])
def index():
    """Root endpoint"""
    return jsonify({
        "service": "Mock Ollama API",
        "version": "0.1.0",
        "endpoints": {
            "OpenAI Compatible": ["/v1/chat/completions"],
            "Ollama Native": ["/api/tags", "/api/generate", "/api/pull"]
        }
    })

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 11434
    app.run(host='0.0.0.0', port=port, debug=True)