import os
import sqlite3
import time
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import BaseChatMessageHistory, InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_ollama import ChatOllama
# --- LANGCHAIN AGENT IMPORTS (VERSION COMPATIBILITY) ---
try:
    from langchain.agents import AgentExecutor, create_tool_calling_agent
except ImportError:
    from langchain_classic.agents import AgentExecutor, create_tool_calling_agent

from tools import agent_tools

app = FastAPI(title="Local LLM API", description="API wrapper for local Ollama models")

# --- GLOBAL LLM CONFIGURATION ---
# Using host.docker.internal so Docker can reach Ollama on your host PC
llm = ChatOllama(
    model="llama3.1:latest", 
    temperature=0, 
    base_url="http://host.docker.internal:11434"
)

# --- PYDANTIC REQUEST MODELS ---
class GenerateRequest(BaseModel):
    prompt: str

class AgentRequest(BaseModel):
    prompt: str
    session_id: str = "default_user"

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect("api_logs.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS request_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt TEXT,
            response TEXT,
            latency REAL
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def save_log_to_db(prompt: str, response: str, latency: float):
    conn = sqlite3.connect("api_logs.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO request_logs (prompt, response, latency) VALUES (?, ?, ?)", 
        (prompt, response, latency)
    )
    conn.commit()
    conn.close()

# --- IN-MEMORY SESSION STORE ---
store = {}

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()
    return store[session_id]

# --- CONSTRUCT AGENT ONCE (GLOBAL SCOPE) ---
# --- CONSTRUCT AGENT ONCE (GLOBAL SCOPE) ---
agent_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a helpful AI assistant equipped with system tools. "
        "For normal questions and conversation, reply directly in plain text. "
        "Only call tools when the user explicitly commands you to perform a file operation, create a document, or run a script."
    )),
    ("placeholder", "{chat_history}"),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

agent = create_tool_calling_agent(llm, agent_tools, agent_prompt)
agent_executor = AgentExecutor(agent=agent, tools=agent_tools, verbose=True)

# Wrap agent executor with history manager globally
agent_with_chat_history = RunnableWithMessageHistory(
    agent_executor,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
)

# --- ENDPOINTS ---

@app.get("/health")
async def health_check():
    return {"status": "active", "message": "The API is up and running."}

@app.post("/generate")
async def generate_text(request: GenerateRequest, background_tasks: BackgroundTasks):
    start_time = time.time()
    
    response = llm.invoke(request.prompt)
    
    end_time = time.time()
    latency = end_time - start_time
    
    # Extract string content from AIMessage
    text_output = response.content
    
    background_tasks.add_task(save_log_to_db, request.prompt, text_output, latency)
    
    return {
        "prompt": request.prompt, 
        "response": text_output,
        "latency_seconds": round(latency, 2)
    }

@app.post("/generate/stream")
async def generate_stream(request: GenerateRequest):
    async def stream_generator():
        async for chunk in llm.astream(request.prompt):
            # Extract string content from chunk
            yield chunk.content
    return StreamingResponse(stream_generator(), media_type="text/plain")

@app.post("/agent/run")
async def run_agent(request: AgentRequest):
    try:
        # Reuses the globally initialized agent and global LLM host settings
        result = await agent_with_chat_history.ainvoke(
            {"input": request.prompt},
            config={"configurable": {"session_id": request.session_id}}
        )
        return {"response": result["output"], "session_id": request.session_id}
    except Exception as e:
        return {"error": str(e)}