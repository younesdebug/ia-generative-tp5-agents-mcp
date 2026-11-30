"""Réponses de modèle scénarisées. Les outils, les middlewares et le graphe sont réels."""
import unittest
from unittest.mock import patch
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.types import Command
from sav.langchain_tp import Profil, construire


class ModeleDeTest(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def appel(nom, args):
    return AIMessage(content="", tool_calls=[{"name":nom, "args":args, "id":"appel-1"}])


class TestAgents(unittest.TestCase):
    def construire_agent(self, etape, messages):
        faux = ModeleDeTest(messages=iter(messages))
        mock = patch("sav.langchain_tp.modele", return_value=faux)
        self.addCleanup(mock.stop)
        self.model_factory = mock.start()
        return construire(etape)

    def test_memoire(self):
        agent = self.construire_agent("memoire", ["Bonjour Younes", "Younes"])
        cfg = {"configurable":{"thread_id":"a"}}
        agent.invoke({"messages":[("user","Mon prénom est Younes.")]}, cfg)
        r = agent.invoke({"messages":[("user","Quel est mon prénom ?")]}, cfg)
        self.assertEqual(len(r["messages"]), 4)
        self.assertEqual(r["messages"][0].content, "Mon prénom est Younes.")
        self.assertFalse(agent.get_state({"configurable":{"thread_id":"b"}}).values)

    def test_rag_outil(self):
        agent = self.construire_agent("rag", [appel("chercher_manuel",{"requete":"papier"}), "Source p. 12."])
        r = agent.invoke({"messages":[("user","Comment charger le papier ?")]},
                         {"configurable":{"thread_id":"rag"}})
        outils = [m for m in r["messages"] if isinstance(m,ToolMessage)]
        self.assertIn("fig. F3", outils[0].content)

    def test_humain_et_garde_fou(self):
        for decision in ["approve", "reject"]:
            with self.subTest(decision=decision):
                agent = self.construire_agent("avance", [appel("Python_REPL",{"query":"print(7 * 18)"}), "Terminé"])
                cfg = {"configurable":{"thread_id":decision}}
                r = agent.invoke({"messages":[("user","Contact test@example.org, calcule 7 fois 18")]},
                                 cfg, context=Profil())
                self.assertIn("__interrupt__", r)
                self.assertNotIn("test@example.org", r["messages"][0].content)
                accord = {"type":decision}
                if decision=="reject":
                    accord["message"]="Refus utilisateur"
                r = agent.invoke(Command(resume={"decisions":[accord]}), cfg, context=Profil())
                retours = [m.content for m in r["messages"] if isinstance(m,ToolMessage)]
                self.assertTrue(retours)
                self.assertEqual("126" in retours[0], decision=="approve")

    def test_erreur_et_modele_dynamique(self):
        agent = self.construire_agent("avance",[appel("cout_lot",{"prix_unitaire":4,"quantite":-1}),"Corrigez la quantité.","Suite."])
        cfg = {"configurable":{"thread_id":"lots"}}
        r = agent.invoke({"messages":[("user","Calcul de prix")]},cfg,context=Profil("expert"))
        self.assertTrue(any(isinstance(m,ToolMessage) and m.status=="error" for m in r["messages"]))
        agent.invoke({"messages":[("user","Précisions ?")]},cfg,context=Profil("expert"))
        self.model_factory.assert_any_call(advanced=True)
