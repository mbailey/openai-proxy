"""
Test audio transcription endpoints through the proxy
"""

import pytest
import requests
import io

class TestAudioTranscription:
    """Test /v1/audio/transcriptions endpoint routing and functionality"""
    
    def test_transcribe_audio_file(self, proxy_url, test_audio_file):
        """Test successful audio transcription"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "text" in data
        assert len(data["text"]) > 0
        
    def test_backend_routing_header(self, proxy_url, test_audio_file):
        """Test that transcription routes to correct backend"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        
        assert response.status_code == 200
        # Should route to Whisper based on test config
        assert "X-Backend" in response.headers
        assert "whisper" in response.headers["X-Backend"].lower()
        
    def test_response_format_json(self, proxy_url, test_audio_file):
        """Test JSON response format (default)"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "response_format": "json"
                }
            )
        
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        data = response.json()
        assert "text" in data
        
    def test_response_format_text(self, proxy_url, test_audio_file):
        """Test plain text response format"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "response_format": "text"
                }
            )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain"
        assert len(response.text) > 0
        
    def test_response_format_srt(self, proxy_url, test_audio_file):
        """Test SRT subtitle response format"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "response_format": "srt"
                }
            )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain"
        # SRT format has numbered entries
        assert "1\n" in response.text
        assert "-->" in response.text
        
    def test_missing_file_error(self, proxy_url):
        """Test error when file is missing"""
        response = requests.post(
            f"{proxy_url}/v1/audio/transcriptions",
            data={"model": "whisper-1"}
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        
    def test_language_parameter(self, proxy_url, test_audio_file):
        """Test language parameter handling"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "language": "en"
                }
            )
        
        assert response.status_code == 200
        
    def test_temperature_parameter(self, proxy_url, test_audio_file):
        """Test temperature parameter for transcription"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "temperature": 0.5
                }
            )
        
        assert response.status_code == 200
        
    def test_different_audio_formats(self, proxy_url, test_audio_file):
        """Test different audio file extensions are accepted"""
        # Create a dummy file with different extension
        audio_content = b"dummy audio content"
        
        for ext, mimetype in [
            ("mp3", "audio/mpeg"),
            ("m4a", "audio/mp4"),
            ("wav", "audio/wav"),
            ("webm", "audio/webm")
        ]:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": (f"test.{ext}", io.BytesIO(audio_content), mimetype)},
                data={"model": "whisper-1"}
            )
            
            # Mock accepts any file
            assert response.status_code == 200
            
    def test_authorization_header_forwarding(self, proxy_url, test_audio_file):
        """Test Authorization header is forwarded"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                headers={"Authorization": "Bearer test-key"},
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        
        assert response.status_code == 200
        
    def test_prompt_parameter(self, proxy_url, test_audio_file):
        """Test prompt parameter for guided transcription"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={
                    "model": "whisper-1",
                    "prompt": "The audio contains technical terms like API and HTTP"
                }
            )
        
        assert response.status_code == 200
        
    def test_request_id_header(self, proxy_url, test_audio_file):
        """Test X-Request-ID header is added"""
        with open(test_audio_file, 'rb') as f:
            response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers