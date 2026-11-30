import json
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from .config import mcp_url


async def appeler_rag(question, reference="", image_b64=""):
    async with streamable_http_client(mcp_url()) as (reader, writer, _):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            result = await session.call_tool("rag_multimodal", {
                "question": question, "reference": reference, "image_b64": image_b64})
            if result.isError:
                raise RuntimeError("Échec du serveur documentaire.")
            if result.structuredContent is not None:
                return result.structuredContent
            return json.loads(result.content[0].text)
