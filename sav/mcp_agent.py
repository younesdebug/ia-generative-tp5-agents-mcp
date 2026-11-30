import argparse
import asyncio
from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from .config import mcp_url, modele


async def main(question):
    client = MultiServerMCPClient({"manuels": {"url": mcp_url(), "transport": "streamable_http"}})
    tools = await client.get_tools()
    agent = create_agent(modele(), tools, system_prompt=(
        "Tu es documentaliste. Appelle lister_manuels pour le catalogue, rag_multimodal pour le dépannage. "
        "Transmets la référence photo si fournie. Cite le manuel et sa page."))
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    print(result["messages"][-1].content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default="Quelles rubriques contient le manuel ?")
    asyncio.run(main(parser.parse_args().question))
