"""Chatbot documentaire LangGraph. Chaque tour peut déclencher une seconde recherche."""
from typing import TypedDict
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from sav.redaction import seconde_requete, rediger
from sav.evidence import rechercher, reformuler, sonder


class Entree(MessagesState):
    pass


class Etat(Entree, total=False):
    requete: str
    preuves: list[dict]
    raison: str
    essai: int
    sources: list[dict]
    trace: list[str]


def preparer(s):
    users = [str(m.content) for m in s["messages"] if isinstance(m, HumanMessage)]
    q = users[-1] if users else ""
    # Une relance elliptique reprend le dernier sujet documentaire identifié.
    if q.lower().strip(" ?.！!") in {"et ensuite", "et après", "comment faire", "répète", "peux-tu préciser"}:
        for ancienne in reversed(users[:-1]):
            if rechercher(reformuler(ancienne)):
                q = ancienne
                break
    return {"requete": q, "essai": 0, "raison": "", "preuves": [], "sources": [], "trace": ["preparer"]}


def chercher(s):
    hits, raison = sonder(s["requete"])
    return {"preuves": hits, "raison": raison, "trace": s["trace"] + ["chercher"]}


def evaluer(s):
    return "reformuler" if not s["preuves"] and not s["raison"] and s["essai"] == 0 else "repondre"


def reprendre(s):
    q = seconde_requete(s["requete"])
    return {"requete": q, "essai": 1, "trace": s["trace"] + ["reformuler"]}


def repondre(s):
    resultat = rediger(str(s["messages"][-1].content), s["preuves"], s["raison"], s["trace"] + ["repondre"])
    return {"messages": [AIMessage(content=resultat["reponse"])], "sources": resultat["sources"], "trace": resultat["trace"]}


def construire(memoire=None):
    g = StateGraph(Etat, input_schema=Entree)
    for nom, noeud in [("preparer", preparer), ("chercher", chercher),
                       ("reformuler", reprendre), ("repondre", repondre)]:
        g.add_node(nom, noeud)
    g.add_edge(START, "preparer")
    g.add_edge("preparer", "chercher")
    g.add_conditional_edges("chercher", evaluer, ["reformuler", "repondre"])
    g.add_edge("reformuler", "chercher")
    g.add_edge("repondre", END)
    return g.compile(checkpointer=memoire)


graph = construire()
