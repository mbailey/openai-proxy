"""
Test text-to-speech endpoints through the proxy
"""

import pytest
import requests
import io

class TestAudioSpeech:
    """Test /v1/audio/speech endpoint routing and functionality"""
    
    def test_generate_speech_success(self, proxy_url):
        """Test successful text-to-speech generation"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": "Hello, this is a test",
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] in ["audio/mpeg", "audio/mp3"]
        assert len(response.content) > 0
        
    def test_backend_routing_header(self, proxy_url):
        """Test that TTS routes to correct backend"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": "Test routing",
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        # Should route to local TTS based on test config
        assert "X-Backend" in response.headers
        assert "local" in response.headers["X-Backend"].lower()
        
    def test_different_voices(self, proxy_url):
        """Test different voice options"""
        voices = ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]
        
        for voice in voices:
            response = requests.post(
                f"{proxy_url}/v1/audio/speech",
                headers={"Content-Type": "application/json"},
                json={
                    "model": "tts-1",
                    "input": f"Testing {voice} voice",
                    "voice": voice
                }
            )
            
            assert response.status_code == 200
            assert len(response.content) > 0
            
    def test_missing_input_error(self, proxy_url):
        """Test error when input text is missing"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "voice": "alloy"
                # missing "input"
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        
    def test_response_format_parameter(self, proxy_url):
        """Test different audio format outputs"""
        formats = ["mp3", "wav", "flac", "aac"]
        
        for audio_format in formats:
            response = requests.post(
                f"{proxy_url}/v1/audio/speech",
                headers={"Content-Type": "application/json"},
                json={
                    "model": "tts-1",
                    "input": "Test audio format",
                    "voice": "alloy",
                    "response_format": audio_format
                }
            )
            
            # Mock may not support all formats, but should handle request
            assert response.status_code == 200
            
    def test_speed_parameter(self, proxy_url):
        """Test speech speed adjustment"""
        speeds = [0.25, 1.0, 2.0, 4.0]
        
        for speed in speeds:
            response = requests.post(
                f"{proxy_url}/v1/audio/speech",
                headers={"Content-Type": "application/json"},
                json={
                    "model": "tts-1",
                    "input": "Testing speed",
                    "voice": "alloy",
                    "speed": speed
                }
            )
            
            assert response.status_code == 200
            
    def test_long_text_handling(self, proxy_url):
        """Test TTS with long text input"""
        long_text = "This is a long text. " * 100  # ~2000 chars
        
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": long_text,
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        assert len(response.content) > 0
        
    def test_unicode_text(self, proxy_url):
        """Test TTS with unicode characters"""
        unicode_texts = [
            "Hello 世界",  # Chinese
            "Привет мир",  # Russian
            "مرحبا بالعالم",  # Arabic
            "🌍 Hello World 🎉"  # Emojis
        ]
        
        for text in unicode_texts:
            response = requests.post(
                f"{proxy_url}/v1/audio/speech",
                headers={"Content-Type": "application/json"},
                json={
                    "model": "tts-1",
                    "input": text,
                    "voice": "alloy"
                }
            )
            
            assert response.status_code == 200
            
    def test_authorization_header_forwarding(self, proxy_url):
        """Test Authorization header is forwarded"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-api-key"
            },
            json={
                "model": "tts-1",
                "input": "Test auth",
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        
    def test_content_disposition_header(self, proxy_url):
        """Test Content-Disposition header for file download"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": "Download test",
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        # Check if Content-Disposition is set for download
        if "Content-Disposition" in response.headers:
            assert "attachment" in response.headers["Content-Disposition"]
            
    def test_model_variations(self, proxy_url):
        """Test different TTS model names"""
        models = ["tts-1", "tts-1-hd"]
        
        for model in models:
            response = requests.post(
                f"{proxy_url}/v1/audio/speech",
                headers={"Content-Type": "application/json"},
                json={
                    "model": model,
                    "input": f"Testing {model}",
                    "voice": "alloy"
                }
            )
            
            assert response.status_code == 200
            
    def test_request_id_header(self, proxy_url):
        """Test X-Request-ID header is added"""
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": "Request ID test",
                "voice": "alloy"
            }
        )
        
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers