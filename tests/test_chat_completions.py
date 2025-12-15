"""
Test chat completion endpoints through the proxy
"""

import pytest
import requests
import json
import time

class TestChatCompletions:
    """Test /v1/chat/completions endpoint routing and functionality"""
    
    def test_chat_completion_success(self, proxy_url):
        """Test successful chat completion request"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [
                    {"role": "user", "content": "Say hello"}
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "id" in data
        assert "choices" in data
        assert len(data["choices"]) > 0
        assert "message" in data["choices"][0]
        assert data["choices"][0]["message"]["role"] == "assistant"
        assert "content" in data["choices"][0]["message"]
        
    def test_backend_routing_header(self, proxy_url):
        """Test that X-Backend header indicates correct backend"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "test"}]
            }
        )
        
        assert response.status_code == 200
        # Should route to Ollama based on test config
        assert "X-Backend" in response.headers
        assert "ollama" in response.headers["X-Backend"].lower()
        
    def test_streaming_response(self, proxy_url):
        """Test SSE streaming chat completion"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Accept": "text/event-stream"
            },
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hello"}],
                "stream": True
            },
            stream=True
        )
        
        assert response.status_code == 200
        assert response.headers.get("content-type") == "text/event-stream"
        
        # Collect streamed chunks
        chunks = []
        for line in response.iter_lines():
            if line:
                line_text = line.decode('utf-8')
                if line_text.startswith('data: '):
                    chunk_data = line_text[6:]  # Remove 'data: ' prefix
                    if chunk_data != '[DONE]':
                        chunks.append(json.loads(chunk_data))
        
        # Verify we got chunks
        assert len(chunks) > 0
        
        # Verify chunk structure
        assert "choices" in chunks[0]
        assert "delta" in chunks[0]["choices"][0]
        
    def test_missing_messages_error(self, proxy_url):
        """Test error when messages field is missing"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2"
                # missing "messages"
            }
        )
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        
    def test_model_validation(self, proxy_url):
        """Test different model names are accepted"""
        models = ["llama2", "mistral", "gpt-3.5-turbo", "gpt-4"]
        
        for model in models:
            response = requests.post(
                f"{proxy_url}/v1/chat/completions",
                headers={"Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "Hi"}]
                }
            )
            
            # Should accept any model name (backend decides validity)
            assert response.status_code in [200, 404]
            
    def test_system_message_handling(self, proxy_url):
        """Test handling of system messages"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant"},
                    {"role": "user", "content": "What are you?"}
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "choices" in data
        
    def test_max_tokens_parameter(self, proxy_url):
        """Test max_tokens parameter is handled"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Count to 100"}],
                "max_tokens": 10
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Mock might not respect max_tokens, but request should succeed
        assert "choices" in data
        
    def test_temperature_parameter(self, proxy_url):
        """Test temperature parameter handling"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hello"}],
                "temperature": 0.7
            }
        )
        
        assert response.status_code == 200
        
    def test_authorization_header_forwarding(self, proxy_url):
        """Test that Authorization header is forwarded"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-key-123"
            },
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hello"}]
            }
        )
        
        assert response.status_code == 200
        
    @pytest.mark.parametrize("content_type", [
        "application/json",
        "application/json; charset=utf-8",
        "application/json;charset=UTF-8"
    ])
    def test_content_type_variations(self, proxy_url, content_type):
        """Test different Content-Type header variations"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": content_type},
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hi"}]
            }
        )
        
        assert response.status_code == 200
        
    def test_request_id_header(self, proxy_url):
        """Test that X-Request-ID is added to responses"""
        response = requests.post(
            f"{proxy_url}/v1/chat/completions",
            headers={"Content-Type": "application/json"},
            json={
                "model": "llama2",
                "messages": [{"role": "user", "content": "Hello"}]
            }
        )
        
        assert response.status_code == 200
        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) > 0