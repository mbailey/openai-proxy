#!/bin/sh
# Generate HAProxy configuration from simple YAML config

set -e

# Default paths
CONFIG_FILE="${CONFIG_FILE:-./openai-proxy-simple.yaml}"
OUTPUT_FILE="${OUTPUT_FILE:-./haproxy.cfg}"
TEMPLATE_FILE="${TEMPLATE_FILE:-./openai-proxy.cfg}"

# Parse YAML using awk (works in Alpine)
parse_yaml() {
    local file=$1
    local prefix=$2
    
    awk -F': ' '
    /^[a-zA-Z]/ && !/^#/ {
        gsub(/[[:space:]]+$/, "", $1)
        gsub(/[[:space:]]+$/, "", $2)
        key = $1
        value = $2
        gsub(/[[:space:]]/, "_", key)
        if (value && value !~ /^[[:space:]]*$/) {
            print prefix key "=\"" value "\""
        }
    }
    /^  [a-zA-Z]/ && !/^#/ {
        gsub(/^[[:space:]]+/, "", $1)
        gsub(/[[:space:]]+$/, "", $2)
        sub_key = $1
        sub_value = $2
        gsub(/[[:space:]]/, "_", sub_key)
        if (sub_value && sub_value !~ /^[[:space:]]*$/) {
            print prefix key "_" sub_key "=\"" sub_value "\""
        }
    }' "$file"
}

echo "Generating HAProxy configuration..."

# Parse configuration
eval $(parse_yaml "$CONFIG_FILE" "CONFIG_")

# Set defaults
CHAT_BACKEND="${CONFIG_services_chat:-openai}"
TRANSCRIPTION_BACKEND="${CONFIG_services_transcription:-openai}"
SPEECH_BACKEND="${CONFIG_services_speech:-openai}"

# Generate HAProxy frontend section
cat > "$OUTPUT_FILE" << 'EOF'
# Auto-generated HAProxy Configuration
# Generated from openai-proxy-simple.yaml
# DO NOT EDIT - Changes will be overwritten

global
    log stdout local0
    
defaults
    log global
    mode http
    option httplog
    timeout connect 10s
    timeout client 30s
    timeout server 30s

frontend openai_proxy
    bind *:2020 v4v6
    mode http
    
    # Add custom request ID
    http-response set-header X-Request-ID %[unique-id]
    
    # Proxy headers
    http-request set-header X-Forwarded-Proto https if { ssl_fc }
    http-request set-header X-Forwarded-Port %[dst_port]
    http-request set-header X-Forwarded-For %[src]
    
    # Health check
    acl path_health path /health
    http-request return status 200 content-type "text/plain" string "healthy" if path_health
    
    # Path ACLs
    acl path_chat path_beg /v1/chat/completions
    acl path_transcription path_beg /v1/audio/transcriptions
    acl path_speech path_beg /v1/audio/speech
    acl path_v1 path_beg /v1
    
    # Welcome page
    acl path_root path /
    http-request return status 200 content-type "text/html" file /usr/local/etc/haproxy/welcome.html if path_root
    
EOF

# Add backend routing based on configuration
echo "    # Backend routing (from openai-proxy-simple.yaml)" >> "$OUTPUT_FILE"
echo "    use_backend backend_chat_${CHAT_BACKEND} if path_chat" >> "$OUTPUT_FILE"
echo "    use_backend backend_transcription_${TRANSCRIPTION_BACKEND} if path_transcription" >> "$OUTPUT_FILE"
echo "    use_backend backend_speech_${SPEECH_BACKEND} if path_speech" >> "$OUTPUT_FILE"
echo "    use_backend backend_openai if path_v1" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

# Generate backends
cat >> "$OUTPUT_FILE" << 'EOF'
# Chat Backends
backend backend_chat_openai
    mode http
    http-request set-header Host api.openai.com
    server openai api.openai.com:443 ssl verify none

backend backend_chat_ollama
    mode http
    http-request set-header Host localhost
EOF
echo "    server ollama ${CONFIG_endpoints_ollama:-localhost:11434}" >> "$OUTPUT_FILE"

cat >> "$OUTPUT_FILE" << 'EOF'

# Transcription Backends
backend backend_transcription_openai
    mode http
    http-request set-header Host api.openai.com
    server openai api.openai.com:443 ssl verify none

backend backend_transcription_ailocal
    mode http
    http-request set-header Host api.ailocal.org
    server ailocal api.ailocal.org:443 ssl verify none

backend backend_transcription_whisper
    mode http
    http-request set-header Host localhost
    http-request set-path /inference if { path -m beg /v1/audio/transcriptions }
EOF
echo "    server whisper ${CONFIG_endpoints_whisper:-localhost:2022}" >> "$OUTPUT_FILE"

cat >> "$OUTPUT_FILE" << 'EOF'

# Speech Backends  
backend backend_speech_openai
    mode http
    http-request set-header Host api.openai.com
    server openai api.openai.com:443 ssl verify none

backend backend_speech_local
    mode http
    http-request set-header Host localhost
EOF
echo "    server tts ${CONFIG_endpoints_local_tts:-localhost:8880}" >> "$OUTPUT_FILE"

cat >> "$OUTPUT_FILE" << 'EOF'

# Default OpenAI Backend
backend backend_openai
    mode http
    http-request set-header Host api.openai.com
    server openai api.openai.com:443 ssl verify none
EOF

# Add custom backends if configured
if [ -n "$CONFIG_custom_chat" ]; then
    echo "" >> "$OUTPUT_FILE"
    echo "backend backend_chat_custom" >> "$OUTPUT_FILE"
    echo "    mode http" >> "$OUTPUT_FILE"
    echo "    server custom ${CONFIG_custom_chat#http://}" >> "$OUTPUT_FILE"
fi

if [ -n "$CONFIG_custom_transcription" ]; then
    echo "" >> "$OUTPUT_FILE"
    echo "backend backend_transcription_custom" >> "$OUTPUT_FILE"
    echo "    mode http" >> "$OUTPUT_FILE"
    echo "    server custom ${CONFIG_custom_transcription#http://}" >> "$OUTPUT_FILE"
fi

if [ -n "$CONFIG_custom_speech" ]; then
    echo "" >> "$OUTPUT_FILE"
    echo "backend backend_speech_custom" >> "$OUTPUT_FILE"
    echo "    mode http" >> "$OUTPUT_FILE"
    echo "    server custom ${CONFIG_custom_speech#http://}" >> "$OUTPUT_FILE"
fi

echo "Configuration generated successfully!"