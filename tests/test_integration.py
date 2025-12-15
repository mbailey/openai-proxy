"""
End-to-end integration tests for the proxy
"""

import pytest
import requests
import json
import time

class TestIntegration:
    """Test complete workflows through the proxy"""
    
    def test_chat_to_tts_pipeline(self, proxy_url):
        """Test generating text and converting to speech"""
        # Step 1: Generate text via chat
        chat_response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [
                    {"role": "user", "content": "Say something nice in one sentence"}
                ],
                "max_tokens": 50
            }
        )
        
        assert chat_response.status_code == 200
        chat_data = chat_response.json()
        generated_text = chat_data["choices"][0]["message"]["content"]
        assert len(generated_text) > 0
        
        # Step 2: Convert text to speech
        tts_response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": generated_text,
                "voice": "nova"
            }
        )
        
        assert tts_response.status_code == 200
        assert tts_response.headers["content-type"] in ["audio/mpeg", "audio/mp3"]
        assert len(tts_response.content) > 0
        
    def test_audio_round_trip(self, proxy_url, test_audio_file):
        """Test speech → text → speech conversion"""
        # Step 1: Transcribe audio
        with open(test_audio_file, 'rb') as f:
            transcribe_response = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        
        assert transcribe_response.status_code == 200
        transcription = transcribe_response.json()["text"]
        assert len(transcription) > 0
        
        # Step 2: Convert back to speech
        tts_response = requests.post(
            f"{proxy_url}/v1/audio/speech",
            headers={"Content-Type": "application/json"},
            json={
                "model": "tts-1",
                "input": transcription,
                "voice": "echo"
            }
        )
        
        assert tts_response.status_code == 200
        assert len(tts_response.content) > 0
        
    def test_multi_backend_workflow(self, proxy_url, test_audio_file):
        """Test using different backends in one workflow"""
        # Each service uses a different backend based on config
        
        # 1. Chat (Ollama backend)
        chat_resp = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hello"}]
            }
        )
        assert chat_resp.status_code == 200
        assert "ollama" in chat_resp.headers.get("X-Mock-Backend", "")
        
        # 2. Transcription (Whisper backend)
        with open(test_audio_file, 'rb') as f:
            trans_resp = requests.post(
                f"{proxy_url}/v1/audio/transcriptions",
                files={"file": ("test.wav", f, "audio/wav")},
                data={"model": "whisper-1"}
            )
        assert trans_resp.status_code == 200
        assert "whisper" in trans_resp.headers.get("X-Mock-Backend", "")
        
        # 3. TTS (Local backend)
        tts_resp = requests.post(
            f"{proxy_url}/v1/audio/speech",
            json={
                "model": "tts-1",
                "input": "Test",
                "voice": "alloy"
            }
        )
        assert tts_resp.status_code == 200
        assert "tts" in tts_resp.headers.get("X-Mock-Backend", "")
        
    def test_concurrent_requests(self, proxy_url):
        """Test handling multiple simultaneous requests"""
        import concurrent.futures
        
        def make_chat_request(i):
            return requests.post(
                f"{proxy_url}/v1/chat/completions",
                json={
                    "model": "llama2",
                    "messages": [{"role": "user", "content": f"Request {i}"}]
                }
            )
        
        # Make 10 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_chat_request, i) for i in range(10)]
            responses = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        # All should succeed
        for response in responses:
            assert response.status_code == 200
            
    def test_error_recovery(self, proxy_url):
        """Test system handles errors gracefully"""
        # Send invalid JSON
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            data="invalid json"
        )
        assert response.status_code == 400
        
        # System should still work after error
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Working?"}]
            }
        )
        assert response.status_code == 200
        
    def test_all_endpoints_accessible(self, proxy_url):
        """Test that all documented endpoints are accessible"""
        endpoints = [
            ("GET", "/health", None, 200),
            ("GET", "/", None, 200),
            ("GET", "/v1/models", None, 200),
            ("POST", "/v1/chat/completions", 
             {"model": "test", "messages": []}, [200, 400]),
            ("POST", "/v1/audio/transcriptions",
             None, [400]),  # Expects file
            ("POST", "/v1/audio/speech",
             {"model": "tts-1", "input": "test", "voice": "alloy"}, [200]),
            ("GET", "/v1/audio/voices", None, [200])
        ]
        
        for method, path, data, expected_status in endpoints:
            if method == "GET":
                response = requests.get(f"{proxy_url}{path}")
            else:
                response = requests.post(
                    f"{proxy_url}{path}",
                    json=data if data else {}
                )
            
            if isinstance(expected_status, list):
                assert response.status_code in expected_status
            else:
                assert response.status_code == expected_status
                
    def test_request_id_consistency(self, proxy_url):
        """Test X-Request-ID is consistent within a request"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Test"}]
            }
        )
        
        assert response.status_code == 200
        request_id = response.headers.get("X-Request-ID")
        assert request_id is not None
        assert len(request_id) > 0
        
        # Make another request - should get different ID
        response2 = requests.post(
            f"{proxy_url}/v1/chat/completions",
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Test 2"}]
            }
        )
        
        request_id2 = response2.headers.get("X-Request-ID")
        assert request_id2 != request_id