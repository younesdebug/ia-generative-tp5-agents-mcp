"""Serveur MCP documentaire. Le registre de garantie reste local à l’orchestrateur."""
from mcp.server.fastmcp import FastMCP
from .evidence import PASSAGES, source
from .redaction import rag_local

mcp = FastMCP("Manuels SAV", host="127.0.0.1", port=8000, stateless_http=True, json_response=True)


@mcp.tool()
def lister_manuels() -> list[str]:
    """Liste les rubriques et les figures du catalogue de démonstration."""
    return [f'{source(p)} — {p["titre"]}' for p in PASSAGES]


@mcp.tool()
def rag_multimodal(question: str, reference: str = "", image_b64: str = "") -> dict:
    """Recherche des passages ou compare une photo de pictogramme aux figures. Renvoie réponse, sources et trace."""
    return rag_local(question, reference, image_b64)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
