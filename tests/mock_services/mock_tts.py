#!/usr/bin/env python3
"""
Mock TTS (Text-to-Speech) server for testing the proxy
Simulates Kokoro-FastAPI or similar TTS service
"""

import json
import time
import io
import wave
import struct
from flask import Flask, request, jsonify, Response, send_file
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# Available voices
VOICES = {
    "alloy": {"gender": "neutral", "style": "balanced"},
    "echo": {"gender": "male", "style": "smooth"},
    "fable": {"gender": "neutral", "style": "narrative"},
    "onyx": {"gender": "male", "style": "deep"},
    "nova": {"gender": "female", "style": "friendly"},
    "shimmer": {"gender": "female", "style": "warm"}
}

def generate_silence_wav(duration_seconds=1.0, sample_rate=22050):
    """Generate a WAV file with silence"""
    num_samples = int(sample_rate * duration_seconds)
    
    # Create a BytesIO object to hold the WAV data
    wav_buffer = io.BytesIO()
    
    # Open WAV file for writing
    with wave.open(wav_buffer, 'wb') as wav_file:
        # Set WAV parameters
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)   # 16-bit
        wav_file.setframerate(sample_rate)
        
        # Generate silence (all zeros)
        silence_data = struct.pack('<' + 'h' * num_samples, *([0] * num_samples))
        wav_file.writeframes(silence_data)
    
    wav_buffer.seek(0)
    return wav_buffer

def generate_simple_mp3():
    """Generate a minimal valid MP3 file"""
    # This is a very small valid MP3 (silent)
    mp3_data = bytes([
        # ID3v2 header
        0x49, 0x44, 0x33, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        # MPEG frame header (Layer 3, 128kbps, 44.1kHz)
        0xFF, 0xFB, 0x90, 0x00,
        # Minimal frame data
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        # Another frame for validity
        0xFF, 0xFB, 0x90, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    ])
    return io.BytesIO(mp3_data)

@app.before_request
def log_request():
    """Log incoming requests for debugging"""
    app.logger.info(f"{request.method} {request.path} - Headers: {dict(request.headers)}")

@app.after_request
def add_mock_header(response):
    """Add header to identify mock backend"""
    response.headers['X-Mock-Backend'] = 'mock-tts'
    return response

@app.route('/v1/audio/speech', methods=['POST'])
def generate_speech():
    """OpenAI-compatible TTS endpoint"""
    try:
        data = request.get_json()
        
        # Validate request
        if not data or 'input' not in data:
            return jsonify({"error": "input field is required"}), 400
        
        text = data['input']
        model = data.get('model', 'tts-1')
        voice = data.get('voice', 'alloy')
        response_format = data.get('response_format', 'mp3')
        speed = data.get('speed', 1.0)
        
        app.logger.info(f"Generating speech: '{text[:50]}...', voice: {voice}, format: {response_format}")
        
        # Validate voice
        if voice not in VOICES:
            return jsonify({"error": f"Invalid voice: {voice}"}), 400
        
        # Generate audio based on format
        if response_format == 'wav':
            audio_buffer = generate_silence_wav(duration_seconds=1.0)
            mimetype = 'audio/wav'
            filename = 'speech.wav'
        else:  # Default to mp3
            audio_buffer = generate_simple_mp3()
            mimetype = 'audio/mpeg'
            filename = 'speech.mp3'
        
        return send_file(
            audio_buffer,
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename,
            conditional=False
        )
    
    except Exception as e:
        app.logger.error(f"Error in TTS: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/v1/audio/voices', methods=['GET'])
def list_voices():
    """List available voices"""
    voices_list = []
    for voice_id, properties in VOICES.items():
        voices_list.append({
            "voice_id": voice_id,
            "name": voice_id.capitalize(),
            "gender": properties["gender"],
            "style": properties["style"],
            "preview_url": f"/v1/audio/voices/{voice_id}/preview"
        })
    
    return jsonify({
        "voices": voices_list,
        "count": len(voices_list)
    })

@app.route('/v1/audio/voices/<voice_id>/preview', methods=['GET'])
def preview_voice(voice_id):
    """Preview a specific voice"""
    if voice_id not in VOICES:
        return jsonify({"error": f"Voice not found: {voice_id}"}), 404
    
    # Return a sample audio
    audio_buffer = generate_simple_mp3()
    return send_file(
        audio_buffer,
        mimetype='audio/mpeg',
        as_attachment=True,
        download_name=f'{voice_id}_preview.mp3'
    )

@app.route('/synthesize', methods=['POST'])
def synthesize():
    """Alternative TTS endpoint (Kokoro-style)"""
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({"error": "text field is required"}), 400
        
        text = data['text']
        voice = data.get('voice', 'default')
        language = data.get('language', 'en')
        
        app.logger.info(f"Synthesizing: '{text[:50]}...', voice: {voice}")
        
        # Generate audio
        audio_buffer = generate_silence_wav(duration_seconds=1.5)
        
        return send_file(
            audio_buffer,
            mimetype='audio/wav',
            as_attachment=True,
            download_name='synthesis.wav'
        )
    
    except Exception as e:
        app.logger.error(f"Error in synthesis: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "tts",
        "models_loaded": True,
        "available_voices": len(VOICES)
    })

@app.route('/', methods=['GET'])
def index():
    """Root endpoint"""
    return jsonify({
        "service": "Mock TTS Server",
        "endpoints": [
            "/v1/audio/speech",
            "/v1/audio/voices",
            "/synthesize",
            "/health"
        ],
        "available_voices": list(VOICES.keys()),
        "version": "1.0.0"
    })

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8880
    app.run(host='0.0.0.0', port=port, debug=True)