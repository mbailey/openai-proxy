# OpenAI Proxy Test Suite Makefile

# Variables
PYTHON := python3
PIP := pip3
PYTEST := pytest
BATS := bats
DOCKER_COMPOSE := docker-compose

# Test directories
TEST_DIR := tests
MOCK_SERVICES_DIR := $(TEST_DIR)/mock_services

# Coverage settings
COV_MIN := 80
COV_REPORT := htmlcov

# Colors for output
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

.PHONY: all test test-smoke test-unit test-integration test-all \
        install-deps setup-test clean-test coverage help \
        start-mocks stop-mocks start-proxy stop-proxy

# Default target
all: test

# Help target
help:
	@echo "$(GREEN)OpenAI Proxy Test Suite$(NC)"
	@echo ""
	@echo "Available targets:"
	@echo "  $(YELLOW)make test$(NC)          - Run all tests (smoke + pytest)"
	@echo "  $(YELLOW)make test-smoke$(NC)    - Run quick BATS smoke tests"
	@echo "  $(YELLOW)make test-unit$(NC)     - Run unit tests with mocks"
	@echo "  $(YELLOW)make test-integration$(NC) - Run integration tests"
	@echo "  $(YELLOW)make test-coverage$(NC) - Run tests with coverage report"
	@echo "  $(YELLOW)make test-parallel$(NC) - Run tests in parallel"
	@echo "  $(YELLOW)make setup-test$(NC)    - Install test dependencies"
	@echo "  $(YELLOW)make clean-test$(NC)    - Clean test artifacts"
	@echo "  $(YELLOW)make start-proxy$(NC)   - Start proxy for manual testing"
	@echo "  $(YELLOW)make stop-proxy$(NC)    - Stop proxy"

# Install test dependencies
install-deps:
	@echo "$(GREEN)Installing test dependencies...$(NC)"
	$(PIP) install -r $(TEST_DIR)/requirements.txt
	@command -v bats >/dev/null 2>&1 || { \
		echo "$(YELLOW)Installing BATS...$(NC)"; \
		if command -v npm >/dev/null 2>&1; then \
			npm install -g bats; \
		else \
			echo "$(RED)Please install BATS manually: https://github.com/bats-core/bats-core$(NC)"; \
			exit 1; \
		fi \
	}

# Setup test environment
setup-test: install-deps
	@echo "$(GREEN)Test environment ready!$(NC)"

# Run smoke tests with BATS
test-smoke:
	@echo "$(GREEN)Running BATS smoke tests...$(NC)"
	@if command -v bats >/dev/null 2>&1; then \
		$(BATS) $(TEST_DIR)/smoke_tests.bats; \
	else \
		echo "$(YELLOW)BATS not found, skipping smoke tests$(NC)"; \
		echo "$(YELLOW)Install with: npm install -g bats$(NC)"; \
	fi

# Run unit tests (fast, with mocks)
test-unit:
	@echo "$(GREEN)Running unit tests...$(NC)"
	$(PYTEST) $(TEST_DIR)/test_chat_completions.py \
	          $(TEST_DIR)/test_audio_transcription.py \
	          $(TEST_DIR)/test_audio_speech.py \
	          $(TEST_DIR)/test_routing.py \
	          -v --tb=short

# Run integration tests
test-integration:
	@echo "$(GREEN)Running integration tests...$(NC)"
	$(PYTEST) $(TEST_DIR)/test_integration.py -v --tb=short

# Run all pytest tests
test-pytest:
	@echo "$(GREEN)Running all pytest tests...$(NC)"
	$(PYTEST) $(TEST_DIR) -v --tb=short \
	          --ignore=$(MOCK_SERVICES_DIR) \
	          --timeout=30

# Run all tests (default)
test: test-smoke test-pytest
	@echo "$(GREEN)All tests completed!$(NC)"

# Run tests with coverage
test-coverage:
	@echo "$(GREEN)Running tests with coverage...$(NC)"
	$(PYTEST) $(TEST_DIR) -v --tb=short \
	          --ignore=$(MOCK_SERVICES_DIR) \
	          --cov=. \
	          --cov-report=html \
	          --cov-report=term-missing \
	          --cov-fail-under=$(COV_MIN)
	@echo "$(GREEN)Coverage report generated in $(COV_REPORT)/index.html$(NC)"

# Run tests in parallel
test-parallel:
	@echo "$(GREEN)Running tests in parallel...$(NC)"
	$(PYTEST) $(TEST_DIR) -v --tb=short \
	          --ignore=$(MOCK_SERVICES_DIR) \
	          -n auto \
	          --timeout=30

# Start mock services for manual testing
start-mocks:
	@echo "$(GREEN)Starting mock services...$(NC)"
	@$(PYTHON) $(MOCK_SERVICES_DIR)/mock_openai.py 5001 > /tmp/mock_openai.log 2>&1 &
	@$(PYTHON) $(MOCK_SERVICES_DIR)/mock_ollama.py 11434 > /tmp/mock_ollama.log 2>&1 &
	@$(PYTHON) $(MOCK_SERVICES_DIR)/mock_whisper.py 2022 > /tmp/mock_whisper.log 2>&1 &
	@$(PYTHON) $(MOCK_SERVICES_DIR)/mock_tts.py 8880 > /tmp/mock_tts.log 2>&1 &
	@sleep 2
	@echo "$(GREEN)Mock services started!$(NC)"
	@echo "  OpenAI mock: http://localhost:5001"
	@echo "  Ollama mock: http://localhost:11434"
	@echo "  Whisper mock: http://localhost:2022"
	@echo "  TTS mock: http://localhost:8880"

# Stop mock services
stop-mocks:
	@echo "$(YELLOW)Stopping mock services...$(NC)"
	@pkill -f "mock_openai.py" || true
	@pkill -f "mock_ollama.py" || true
	@pkill -f "mock_whisper.py" || true
	@pkill -f "mock_tts.py" || true
	@echo "$(GREEN)Mock services stopped$(NC)"

# Start proxy with test configuration
start-proxy: stop-proxy
	@echo "$(GREEN)Starting OpenAI proxy...$(NC)"
	@if [ -f docker-compose.yml ]; then \
		$(DOCKER_COMPOSE) up -d; \
		echo "$(GREEN)Proxy started with Docker Compose$(NC)"; \
	else \
		./bin/proxy start; \
		echo "$(GREEN)Proxy started with CLI tool$(NC)"; \
	fi
	@echo "Proxy running at: http://localhost:2020"

# Stop proxy
stop-proxy:
	@echo "$(YELLOW)Stopping OpenAI proxy...$(NC)"
	@if [ -f docker-compose.yml ]; then \
		$(DOCKER_COMPOSE) down; \
	else \
		./bin/proxy stop 2>/dev/null || true; \
	fi
	@echo "$(GREEN)Proxy stopped$(NC)"

# Clean test artifacts
clean-test:
	@echo "$(YELLOW)Cleaning test artifacts...$(NC)"
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name ".coverage" -delete 2>/dev/null || true
	@rm -f /tmp/mock_*.log 2>/dev/null || true
	@rm -f /tmp/test_audio.* 2>/dev/null || true
	@echo "$(GREEN)Test artifacts cleaned$(NC)"

# Run a specific test file
test-file:
	@if [ -z "$(FILE)" ]; then \
		echo "$(RED)Usage: make test-file FILE=test_chat_completions.py$(NC)"; \
		exit 1; \
	fi
	$(PYTEST) $(TEST_DIR)/$(FILE) -v --tb=short

# Run tests matching a pattern
test-match:
	@if [ -z "$(MATCH)" ]; then \
		echo "$(RED)Usage: make test-match MATCH=chat$(NC)"; \
		exit 1; \
	fi
	$(PYTEST) $(TEST_DIR) -k $(MATCH) -v --tb=short

# Continuous testing (watch mode)
test-watch:
	@echo "$(GREEN)Starting test watcher...$(NC)"
	@while true; do \
		clear; \
		$(MAKE) test-pytest; \
		echo "$(YELLOW)Waiting for changes... (Ctrl+C to exit)$(NC)"; \
		sleep 2; \
	done

# Check if all services are healthy
health-check:
	@echo "$(GREEN)Checking service health...$(NC)"
	@curl -s http://localhost:2020/health || echo "$(RED)Proxy not responding$(NC)"
	@curl -s http://localhost:11434/ || echo "$(YELLOW)Ollama not responding$(NC)"
	@curl -s http://localhost:2022/ || echo "$(YELLOW)Whisper not responding$(NC)"
	@curl -s http://localhost:8880/ || echo "$(YELLOW)TTS not responding$(NC)"

# Generate test report
test-report: test-coverage
	@if command -v open >/dev/null 2>&1; then \
		open $(COV_REPORT)/index.html; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open $(COV_REPORT)/index.html; \
	else \
		echo "$(GREEN)Coverage report: $(COV_REPORT)/index.html$(NC)"; \
	fi

# Quick test for CI/CD
test-ci:
	@echo "$(GREEN)Running CI tests...$(NC)"
	$(PYTEST) $(TEST_DIR) \
	          --ignore=$(MOCK_SERVICES_DIR) \
	          --tb=short \
	          --timeout=60 \
	          --junit-xml=test-results.xml

# Lint Python test files
lint-tests:
	@echo "$(GREEN)Linting test files...$(NC)"
	@if command -v ruff >/dev/null 2>&1; then \
		ruff $(TEST_DIR); \
	elif command -v flake8 >/dev/null 2>&1; then \
		flake8 $(TEST_DIR); \
	else \
		echo "$(YELLOW)No Python linter found$(NC)"; \
	fi