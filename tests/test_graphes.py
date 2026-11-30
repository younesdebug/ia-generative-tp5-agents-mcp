"""Nécessite les dépendances du projet et le serveur MCP pour la branche documentaire."""
import unittest
from sav.bases import graph as bases
from sav.synthese import graph as sav
from sav.rag_graph import graph as rag


class GraphesTest(unittest.IsolatedAsyncioTestCase):
    def test_bases(self):
        self.assertEqual(bases.invoke({"mots":["abc","de"],"compteur":0,"resultat":[]})["resultat"], ["CBA","ED"])
        self.assertEqual(bases.invoke({"mots":[],"compteur":0,"resultat":[]})["resultat"], [])

    def test_reformulation(self):
        r = rag.invoke({"messages":[("user","Comment imprimer sur les deux faces ?")]})
        self.assertEqual(r["trace"], ["preparer","chercher","reformuler","chercher","repondre"])
        self.assertEqual(r["sources"][0]["id"], "PX-p21")

    async def test_deux_exemples(self):
        for q, ref, cat, agent in [
            ("Que signifie le voyant sur la photo ?", "img_px200_01", "documentation", "agent_documentaire"),
            ("Est-elle sous garantie ? PX200-0042", "", "garantie", "agent_garantie")]:
            r = await sav.ainvoke({"question":q,"reference":ref})
            self.assertEqual(r["categorie"], cat)
            self.assertEqual(r["trace"], ["orchestrateur",agent,"orchestrateur"])
            self.assertIn("fig. F3" if ref else "PX200-0042", r["finale"])
