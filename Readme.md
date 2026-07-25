# 🤖 Local Agentic AI Backend (FastAPI + LangChain + Ollama + Docker)

A lightweight, privacy-focused local AI Agent backend built with FastAPI and LangChain, running local Llama 3.1 models via Ollama inside a Dockerized environment.

## 🚀 Features

- **100% Local Inference:** Runs Llama 3.1 8B locally via Ollama with zero external API calls or data leaks.
- **Stateful Memory:** Multi-session chat history tracking using LangChain memory primitives.
- **Agentic Tool Calling:** Built-in tool calling capabilities with custom prompt guardrails for safe file operations.
- **Async Latency Analytics:** Background task logging (`SQLite`) tracking request execution times and response metrics.
- **Dockerized Dev Workflow:** Docker containerization configured with volume mounting for instant live code hot-reloading.

## 🛠️ Tech Stack

- **Framework:** FastAPI, Uvicorn, Pydantic
- **AI / LLM Orchestration:** LangChain, Ollama (Llama 3.1)
- **Database:** SQLite
- **DevOps:** Docker, Docker Compose

## ⚡ Quickstart

1. **Serve Ollama on all interfaces (Host PC):**
   ```bash
   OLLAMA_HOST=0.0.0.0 ollama serve