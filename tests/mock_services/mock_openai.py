#!/usr/bin/env python3
"""
Mock OpenAI API server for testing the proxy
"""

import json
import time
import uuid
from flask import Flask, request, jsonify, Response, stream_with_context
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Mock responses
MOCK_CHAT_RESPONSE = {
    "id": "chatcmpl-mock",
    "object": "chat.completion",
    "created": int(time.time()),
    "model": "gpt-3.5-turbo",
    "choices": [{
        "index": 0,
        "message": {
            "role": "assistant",
            "content": "This is a mock response from the test server"
        },
        "finish_reason": "stop"
    }],
    "usage": {
        "prompt_tokens": 10,
        "completion_tokens": 8,
        "total_tokens": 18
    }
}

MOCK_TRANSCRIPTION_RESPONSE = {
    "text": "This is a mock transcription of the audio file"
}

@app.before_request
def log_request():
    """Log incoming requests for debugging"""
    app.logger.info(f"{request.method} {request.path} - Headers: {dict(request.headers)}")

@app.after_request
def add_mock_header(response):
    """Add header to identify mock backend"""
    response.headers['X-Mock-Backend'] = 'mock-openai'
    response.headers['X-Request-ID'] = str(uuid.uuid4())
    return response

@app.route('/v1/chat/completions', methods=['POST'])
def chat_completions():
    """Mock chat completions endpoint"""
    try:
        data = request.get_json()
        
        # Validate request
        if not data or 'messages' not in data:
            return jsonify({"error": "messages field is required"}), 400
        
        # Check for streaming
        if data.get('stream', False):
            return stream_chat_response(data)
        
        # Return mock response
        response = MOCK_CHAT_RESPONSE.copy()
        response['model'] = data.get('model', 'gpt-3.5-turbo')
        
        # Simulate processing based on message content
        if data['messages']:
            last_message = data['messages'][-1]['content']
            response['choices'][0]['message']['content'] = f"Mock response to: {last_message[:50]}..."
        
        return jsonify(response)
    
    except Exception as e:
        app.logger.error(f"Error in chat completions: {e}")
        return jsonify({"error": str(e)}), 500

def stream_chat_response(data):
    """Generate streaming SSE response"""
    def generate():
        # Initial response
        yield f"data: {json.dumps({'choices': [{'delta': {'role': 'assistant'}, 'index': 0}]})}\n\n"
        
        # Stream content
        words = "This is a streaming mock response from the test server".split()
        for word in words:
            chunk = {
                "choices": [{
                    "delta": {"content": f"{word} "},
                    "index": 0,
                    "finish_reason": None
                }]
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            time.sleep(0.1)  # Simulate typing
        
        # Final chunk
        final = {
            "choices": [{
                "delta": {},
                "index": 0,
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

@app.route('/v1/audio/transcriptions', methods=['POST'])
def audio_transcriptions():
    """Mock audio transcription endpoint"""
    try:
        # Check for file
        if 'file' not in request.files:
            return jsonify({"error": "file field is required"}), 400
        
        file = request.files['file']
        model = request.form.get('model', 'whisper-1')
        response_format = request.form.get('response_format', 'json')
        
        app.logger.info(f"Transcribing file: {file.filename}, model: {model}")
        
        # Return different formats
        if response_format == 'text':
            return MOCK_TRANSCRIPTION_RESPONSE['text'], 200, {'Content-Type': 'text/plain'}
        elif response_format == 'srt':
            srt_content = "1\n00:00:00,000 --> 00:00:05,000\nThis is a mock transcription of the audio file\n"
            return srt_content, 200, {'Content-Type': 'text/plain'}
        else:
            return jsonify(MOCK_TRANSCRIPTION_RESPONSE)
    
    except Exception as e:
        app.logger.error(f"Error in transcription: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/v1/audio/speech', methods=['POST'])
def audio_speech():
    """Mock text-to-speech endpoint"""
    try:
        data = request.get_json()
        
        # Validate request
        if not data or 'input' not in data:
            return jsonify({"error": "input field is required"}), 400
        
        text = data['input']
        voice = data.get('voice', 'alloy')
        model = data.get('model', 'tts-1')
        
        app.logger.info(f"Generating speech: '{text[:50]}...', voice: {voice}")
        
        # Generate a small valid MP3 file (silence)
        # This is a minimal valid MP3 (ID3v2 + one silent frame)
        mp3_data = bytes([
            # ID3v2 header
            0x49, 0x44, 0x33, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            # MP3 frame header (MPEG1 Layer 3, 128kbps, 44.1kHz)
            0xFF, 0xFB, 0x90, 0x00,
            # Minimal frame data (silence)
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        ])
        
        return Response(
            mp3_data,
            mimetype='audio/mpeg',
            headers={
                'Content-Disposition': 'attachment; filename="speech.mp3"',
                'X-Voice-Used': voice
            }
        )
    
    except Exception as e:
        app.logger.error(f"Error in TTS: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/v1/models', methods=['GET'])
def list_models():
    """Mock models endpoint"""
    return jsonify({
        "object": "list",
        "data": [
            {"id": "gpt-3.5-turbo", "object": "model", "owned_by": "openai"},
            {"id": "gpt-4", "object": "model", "owned_by": "openai"},
            {"id": "whisper-1", "object": "model", "owned_by": "openai"},
            {"id": "tts-1", "object": "model", "owned_by": "openai"}
        ]
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return "healthy", 200

@app.route('/', methods=['GET'])
def index():
    """Root endpoint"""
    return jsonify({
        "service": "Mock OpenAI API",
        "endpoints": [
            "/v1/chat/completions",
            "/v1/audio/transcriptions", 
            "/v1/audio/speech",
            "/v1/models"
        ]
    })

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001
    app.run(host='0.0.0.0', port=port, debug=True)