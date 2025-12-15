"""
Pytest configuration and shared fixtures for OpenAI Proxy tests
"""

import os
import sys
import time
import pytest
import subprocess
import socket
import yaml
import shutil
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock_services'))

# Configuration
PROXY_PORT = 2020
MOCK_OPENAI_PORT = 5001
MOCK_OLLAMA_PORT = 5002
MOCK_WHISPER_PORT = 5003
MOCK_TTS_PORT = 5004

def find_free_port(start_port):
    """Find a free port starting from start_port"""
    port = start_port
    while port < start_port + 100:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(('', port))
            sock.close()
            return port
        except OSError:
            port += 1
    raise RuntimeError(f"Could not find free port starting from {start_port}")

@pytest.fixture(scope="session")
def test_ports():
    """Find free ports for all services"""
    return {
        'proxy': find_free_port(PROXY_PORT),
        'mock_openai': find_free_port(MOCK_OPENAI_PORT),
        'mock_ollama': find_free_port(MOCK_OLLAMA_PORT),
        'mock_whisper': find_free_port(MOCK_WHISPER_PORT),
        'mock_tts': find_free_port(MOCK_TTS_PORT)
    }

@pytest.fixture(scope="session")
def mock_services(test_ports):
    """Start all mock services"""
    services = []
    mock_dir = Path(__file__).parent / "mock_services"
    
    # Start mock services
    service_configs = [
        ('mock_openai.py', test_ports['mock_openai']),
        ('mock_ollama.py', test_ports['mock_ollama']),
        ('mock_whisper.py', test_ports['mock_whisper']),
        ('mock_tts.py', test_ports['mock_tts'])
    ]
    
    for service_file, port in service_configs:
        service_path = mock_dir / service_file
        process = subprocess.Popen(
            [sys.executable, str(service_path), str(port)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        services.append(process)
        
        # Wait for service to start
        time.sleep(0.5)
        for _ in range(20):
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                sock.connect(('localhost', port))
                sock.close()
                break
            except:
                time.sleep(0.1)
        else:
            raise RuntimeError(f"Failed to start {service_file} on port {port}")
    
    yield test_ports
    
    # Cleanup: stop all services
    for process in services:
        process.terminate()
        process.wait(timeout=5)

@pytest.fixture(scope="session")
def proxy_config(tmp_path_factory, test_ports):
    """Create test proxy configuration"""
    config_dir = tmp_path_factory.mktemp("config")
    
    # Create simple YAML config
    simple_config = {
        'services': {
            'chat': 'ollama',
            'transcription': 'whisper',
            'speech': 'local'
        },
        'endpoints': {
            'ollama': f'localhost:{test_ports["mock_ollama"]}',
            'whisper': f'localhost:{test_ports["mock_whisper"]}',
            'local_tts': f'localhost:{test_ports["mock_tts"]}'
        }
    }
    
    simple_config_path = config_dir / "openai-proxy-simple.yaml"
    with open(simple_config_path, 'w') as f:
        yaml.dump(simple_config, f)
    
    # Generate HAProxy config
    project_root = Path(__file__).parent.parent
    generate_script = project_root / "bin" / "generate-config.sh"
    haproxy_config_path = config_dir / "haproxy.cfg"
    
    # Copy and modify the generate script to use test ports
    test_generate_script = config_dir / "generate-config.sh"
    shutil.copy(generate_script, test_generate_script)
    os.chmod(test_generate_script, 0o755)
    
    env = os.environ.copy()
    env['CONFIG_FILE'] = str(simple_config_path)
    env['OUTPUT_FILE'] = str(haproxy_config_path)
    
    subprocess.run([str(test_generate_script)], env=env, check=True)
    
    # Modify the generated config to use test proxy port
    with open(haproxy_config_path, 'r') as f:
        config_content = f.read()
    
    config_content = config_content.replace(
        'bind *:2020',
        f'bind *:{test_ports["proxy"]}'
    )
    
    # Also update mock service ports in the config
    config_content = config_content.replace(
        'api.openai.com:443',
        f'localhost:{test_ports["mock_openai"]}'
    )
    config_content = config_content.replace(
        'ssl verify none',
        ''
    )
    
    with open(haproxy_config_path, 'w') as f:
        f.write(config_content)
    
    return {
        'simple_config_path': simple_config_path,
        'haproxy_config_path': haproxy_config_path,
        'config_dir': config_dir
    }

@pytest.fixture(scope="session")
def proxy_server(proxy_config, mock_services, test_ports):
    """Start HAProxy with test configuration"""
    # Start HAProxy
    haproxy_process = subprocess.Popen([
        'haproxy',
        '-f', str(proxy_config['haproxy_config_path'])
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait for HAProxy to start
    time.sleep(1)
    for _ in range(20):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect(('localhost', test_ports['proxy']))
            sock.close()
            break
        except:
            time.sleep(0.1)
    else:
        stdout, stderr = haproxy_process.communicate(timeout=1)
        raise RuntimeError(f"Failed to start HAProxy: {stderr.decode()}")
    
    yield f"http://localhost:{test_ports['proxy']}"
    
    # Cleanup
    haproxy_process.terminate()
    haproxy_process.wait(timeout=5)

@pytest.fixture
def proxy_url(proxy_server):
    """Get proxy URL"""
    return proxy_server

@pytest.fixture
def test_audio_file(tmp_path):
    """Create a test audio file"""
    # Create a minimal WAV file
    import wave
    import struct
    
    audio_path = tmp_path / "test.wav"
    
    with wave.open(str(audio_path), 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)   # 16-bit
        wav_file.setframerate(22050)
        
        # Generate 1 second of silence
        duration = 1.0
        num_samples = int(22050 * duration)
        silence_data = struct.pack('<' + 'h' * num_samples, *([0] * num_samples))
        wav_file.writeframes(silence_data)
    
    return audio_path

@pytest.fixture
def update_proxy_config(proxy_config, proxy_server, test_ports):
    """Fixture to update proxy configuration during tests"""
    def _update_config(services):
        # Update simple YAML config
        with open(proxy_config['simple_config_path'], 'r') as f:
            config = yaml.safe_load(f)
        
        config['services'].update(services)
        
        with open(proxy_config['simple_config_path'], 'w') as f:
            yaml.dump(config, f)
        
        # Regenerate HAProxy config
        env = os.environ.copy()
        env['CONFIG_FILE'] = str(proxy_config['simple_config_path'])
        env['OUTPUT_FILE'] = str(proxy_config['haproxy_config_path'])
        
        subprocess.run([
            str(proxy_config['config_dir'] / 'generate-config.sh')
        ], env=env, check=True)
        
        # Reload HAProxy (simplified - in real tests you'd send SIGHUP)
        # For now, tests that need config changes will need to handle this
    
    return _update_config