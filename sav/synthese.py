"""Une invocation correspond à une demande. Le superviseur revoit systématiquement la réponse."""
from typing import Literal, TypedDict
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from sav.metier import categorie, garantie, numero_serie
from sav.remote import appeler_rag


class Demande(TypedDict, total=False):
    question: str
    reference: str
    image_b64: str


class Etat(Demande, total=False):
    categorie: Literal["documentation", "garantie"]
    prochain: str
    agent: str
    finale: str
    sources: list[dict]
    trace: list[str]


@tool
def consulter_garantie(numero: str) -> str:
    """Consulte le registre en lecture seule pour un numéro de série."""
    return garantie(numero)


def initialiser(s):
    return {"finale": "", "sources": [], "trace": [], "agent": ""}


def orchestrer(s):
    trace = s["trace"] + ["orchestrateur"]
    if s["finale"]:
        return {"prochain": "fin", "trace": trace, "reference": "", "image_b64": ""}
    cat = categorie(s["question"])
    return {"categorie": cat, "prochain": cat, "trace": trace}


async def documentaire(s):
    try:
        r = await appeler_rag(s["question"], s.get("reference", ""), s.get("image_b64", ""))
    except (ExceptionGroup, OSError, RuntimeError) as exc:
        return {"finale": f"Service documentaire indisponible ({type(exc).__name__}). Vérifiez le serveur MCP puis réessayez.",
                "agent": "agent_documentaire", "sources": [], "trace": s["trace"] + ["agent_documentaire"]}
    return {"finale": r["reponse"], "sources": r["sources"], "agent": "agent_documentaire",
            "trace": s["trace"] + ["agent_documentaire"]}


def verifier(s):
    result = consulter_garantie.invoke({"numero": numero_serie(s["question"])})
    return {"finale": result, "agent": "agent_garantie", "sources": [], "trace": s["trace"] + ["agent_garantie"]}


def construire():
    g = StateGraph(Etat, input_schema=Demande)
    g.add_node("nouvelle_demande", initialiser)
    g.add_node("orchestrateur", orchestrer)
    g.add_node("agent_documentaire", documentaire)
    g.add_node("agent_garantie", verifier)
    g.add_edge(START, "nouvelle_demande")
    g.add_edge("nouvelle_demande", "orchestrateur")
    g.add_conditional_edges("orchestrateur", lambda s: s["prochain"],
                            {"documentation": "agent_documentaire", "garantie": "agent_garantie", "fin": END})
    for nom in ("agent_documentaire", "agent_garantie"):
        g.add_edge(nom, "orchestrateur")
    return g.compile()


graph = construire()
