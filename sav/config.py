import os
from dotenv import load_dotenv

load_dotenv()


def mcp_url():
    return os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp")


def modele(advanced=False):
    from langchain_openai import ChatOpenAI
    name = os.getenv("MODEL_ADVANCED", "gpt-4o") if advanced else os.getenv("MODEL", "gpt-4o-mini")
    return ChatOpenAI(model=name, temperature=0, timeout=40, max_retries=1)
