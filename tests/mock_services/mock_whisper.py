#!/usr/bin/env python3
"""
Mock Whisper transcription server for testing the proxy
Simulates whisper.cpp server behavior
"""

import json
import time
import os
from flask import Flask, request, jsonify
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

@app.before_request
def log_request():
    """Log incoming requests for debugging"""
    app.logger.info(f"{request.method} {request.path} - Headers: {dict(request.headers)}")

@app.after_request
def add_mock_header(response):
    """Add header to identify mock backend"""
    response.headers['X-Mock-Backend'] = 'mock-whisper'
    return response

@app.route('/inference', methods=['POST'])
def whisper_inference():
    """Whisper.cpp server inference endpoint"""
    try:
        # Check for file
        if 'file' not in request.files:
            return jsonify({"error": "file field is required"}), 400
        
        file = request.files['file']
        
        # Get parameters
        response_format = request.form.get('response_format', 'json')
        language = request.form.get('language', 'en')
        temperature = float(request.form.get('temperature', '0'))
        
        app.logger.info(f"Transcribing file: {file.filename}, format: {response_format}")
        
        # Simulate transcription based on filename
        if 'test' in file.filename.lower():
            text = "This is a test audio file transcription"
        elif 'hello' in file.filename.lower():
            text = "Hello, this is a transcription of your audio"
        else:
            text = f"Mock Whisper transcription of {file.filename}"
        
        # Return based on format
        if response_format == 'text':
            return text, 200, {'Content-Type': 'text/plain'}
        
        elif response_format == 'srt':
            srt_content = f"1\n00:00:00,000 --> 00:00:05,000\n{text}\n"
            return srt_content, 200, {'Content-Type': 'text/plain'}
        
        elif response_format == 'vtt':
            vtt_content = f"WEBVTT\n\n00:00.000 --> 00:05.000\n{text}\n"
            return vtt_content, 200, {'Content-Type': 'text/vtt'}
        
        else:  # json
            return jsonify({
                "text": text,
                "language": language,
                "duration": 5.0,
                "segments": [{
                    "id": 0,
                    "seek": 0,
                    "start": 0.0,
                    "end": 5.0,
                    "text": text,
                    "temperature": temperature,
                    "avg_logprob": -0.5,
                    "compression_ratio": 1.2,
                    "no_speech_prob": 0.01
                }]
            })
    
    except Exception as e:
        app.logger.error(f"Error in inference: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/v1/audio/transcriptions', methods=['POST'])
def openai_transcriptions():
    """OpenAI-compatible transcription endpoint"""
    try:
        # Check for file
        if 'file' not in request.files:
            return jsonify({"error": "file field is required"}), 400
        
        file = request.files['file']
        model = request.form.get('model', 'whisper-1')
        response_format = request.form.get('response_format', 'json')
        
        app.logger.info(f"OpenAI-style transcription: {file.filename}")
        
        # Mock transcription
        text = f"Mock Whisper (OpenAI-compatible) transcription of {file.filename}"
        
        if response_format == 'text':
            return text, 200, {'Content-Type': 'text/plain'}
        else:
            return jsonify({"text": text})
    
    except Exception as e:
        app.logger.error(f"Error in OpenAI transcription: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/load', methods=['POST'])
def load_model():
    """Whisper.cpp model loading endpoint"""
    data = request.get_json() or {}
    model = data.get('model', 'base.en')
    
    return jsonify({
        "status": "success",
        "message": f"Model {model} loaded successfully",
        "model": model
    })

@app.route('/models', methods=['GET'])
def list_models():
    """List available Whisper models"""
    return jsonify({
        "models": [
            {"name": "tiny.en", "size": "39M"},
            {"name": "base.en", "size": "74M"},
            {"name": "small.en", "size": "244M"},
            {"name": "medium.en", "size": "769M"},
            {"name": "large", "size": "1550M"}
        ]
    })

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "model_loaded": True,
        "service": "whisper.cpp"
    })

@app.route('/', methods=['GET'])
def index():
    """Root endpoint"""
    return jsonify({
        "service": "Mock Whisper.cpp Server",
        "endpoints": [
            "/inference",
            "/v1/audio/transcriptions",
            "/load",
            "/models",
            "/health"
        ],
        "version": "1.0.0"
    })

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 2022
    app.run(host='0.0.0.0', port=port, debug=True)