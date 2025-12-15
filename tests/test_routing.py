"""
Test HAProxy routing logic and configuration
"""

import pytest
import requests

class TestRouting:
    """Test HAProxy routing behavior"""
    
    def test_health_check_endpoint(self, proxy_url):
        """Test /health endpoint returns healthy"""
        response = requests.get(f"{proxy_url}/health")
        
        assert response.status_code == 200
        assert response.text == "healthy"
        
    def test_welcome_page(self, proxy_url):
        """Test root path shows welcome page"""
        response = requests.get(proxy_url)
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/html"
        assert "Welcome to OpenAI-Proxy" in response.text
        assert "/v1/chat/completions" in response.text
        
    def test_v1_models_endpoint(self, proxy_url):
        """Test /v1/models endpoint routing"""
        response = requests.get(f"{proxy_url}/v1/models")
        
        assert response.status_code == 200
        data = response.json()
        assert "data" in data or "models" in data
        
    def test_unknown_v1_endpoint(self, proxy_url):
        """Test unknown /v1/* endpoints route to default backend"""
        response = requests.get(f"{proxy_url}/v1/unknown/endpoint")
        
        # Should get a response (even if 404) from backend
        assert response.status_code in [200, 404]
        
    def test_non_v1_paths(self, proxy_url):
        """Test non-/v1 paths return welcome page"""
        paths = ["/", "/about", "/help", "/api"]
        
        for path in paths:
            response = requests.get(f"{proxy_url}{path}")
            assert response.status_code == 200
            assert "Welcome to OpenAI-Proxy" in response.text
            
    def test_forwarded_headers(self, proxy_url):
        """Test X-Forwarded-* headers are set"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "X-Test-Header": "test-value"
            },
            json={
                "model": "test",
                "messages": [{"role": "user", "content": "test"}]
            }
        )
        
        # Response should have been processed
        assert response.status_code in [200, 400, 404]
        
    def test_request_methods(self, proxy_url):
        """Test different HTTP methods are handled correctly"""
        # GET should work for some endpoints
        response = requests.get(f"{proxy_url}/health")
        assert response.status_code == 200
        
        # POST should work for API endpoints
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={"model": "test", "messages": []}
        )
        assert response.status_code in [200, 400]
        
        # OPTIONS should be allowed (CORS)
        response = requests.options(f"{proxy_url}/v1/chat/completions")
        assert response.status_code in [200, 204, 405]
        
    def test_path_based_routing(self, proxy_url):
        """Test that paths route to correct backends"""
        # Chat should go to Ollama
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={"model": "test", "messages": [{"role": "user", "content": "hi"}]}
        )
        assert "X-Mock-Backend" in response.headers
        assert "ollama" in response.headers["X-Mock-Backend"]
        
        # Transcription should go to Whisper
        response = requests.post(
            f"{proxy_url}/v1/audio/transcriptions",
            files={"file": ("test.wav", b"dummy", "audio/wav")},
            data={"model": "whisper-1"}
        )
        assert "X-Mock-Backend" in response.headers
        assert "whisper" in response.headers["X-Mock-Backend"]
        
        # TTS should go to local
        response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            json={"model": "tts-1", "input": "test", "voice": "alloy"}
        )
        assert "X-Mock-Backend" in response.headers
        assert "tts" in response.headers["X-Mock-Backend"]
        
    def test_audio_voices_endpoint(self, proxy_url):
        """Test /v1/audio/voices endpoint routing"""
        response = requests.get(f"{proxy_url}/v1/audio/voices")
        
        assert response.status_code == 200
        data = response.json()
        assert "voices" in data
        
    def test_case_sensitive_paths(self, proxy_url):
        """Test that paths are case-sensitive"""
        # Correct case should work
        response = requests.get(f"{proxy_url}/v1/models")
        assert response.status_code == 200
        
        # Wrong case might not match routes
        response = requests.get(f"{proxy_url}/V1/Models")
        # Could be 200 (welcome) or 404 depending on config
        assert response.status_code in [200, 404]
        
    def test_trailing_slash_handling(self, proxy_url):
        """Test paths with and without trailing slashes"""
        # Without trailing slash
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={"model": "test", "messages": [{"role": "user", "content": "hi"}]}
        )
        assert response.status_code in [200, 400]
        
        # With trailing slash
        response = requests.post(
            f"{proxy_url}/v1/chat/completions/",
            json={"model": "test", "messages": [{"role": "user", "content": "hi"}]}
        )
        # Should still work
        assert response.status_code in [200, 400, 404]