"""Intégration réelle. Démarrer python -m sav.server avant ce test."""
import unittest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from sav.config import mcp_url
from sav.remote import appeler_rag


class TransportTest(unittest.IsolatedAsyncioTestCase):
    async def test_catalogue(self):
        async with streamable_http_client(mcp_url()) as (r,w,_):
            async with ClientSession(r,w) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertEqual({t.name for t in tools.tools}, {"rag_multimodal","lister_manuels"})
                res = await session.call_tool("lister_manuels", {})
                self.assertFalse(res.isError)
                self.assertIn("PX-200", str(res.content))

    async def test_photo_via_http(self):
        r = await appeler_rag("Que signifie ce voyant clignotant ?", "img_px200_01")
        self.assertEqual(r["sources"][0]["id"], "PX-p12-F3")

    async def test_agent_langchain_sur_http(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from sav.mcp_agent import main
        from tests.test_langchain import ModeleDeTest, appel
        modele = ModeleDeTest(messages=iter([appel("rag_multimodal",{
            "question":"Quel voyant ?", "reference":"img_px200_01"}), "Réponse de test."]))
        with patch("sav.mcp_agent.modele", return_value=modele), redirect_stdout(StringIO()):
            await main("Quel voyant ? img_px200_01")
