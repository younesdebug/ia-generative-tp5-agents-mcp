"""Partie A. Exemple : python -m sav.langchain_tp memoire"""
import argparse
import os
from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.agents.middleware import (
    HumanInTheLoopMiddleware, PIIMiddleware, dynamic_prompt, wrap_model_call, wrap_tool_call,
)
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from .config import modele
from .evidence import rechercher, reformuler, source


@tool
def cout_lot(prix_unitaire: float, quantite: int) -> float:
    """Calcule le prix d’un lot en dirhams à partir d’un prix positif et d’une quantité positive."""
    if prix_unitaire < 0 or quantite < 1:
        raise ValueError("Le prix doit être positif ou nul et la quantité supérieure à zéro.")
    return round(prix_unitaire * quantite, 2)


@tool
def chercher_manuel(requete: str) -> list[dict]:
    """Cherche les passages du manuel PX-200. Reformuler avec les mots du manuel si aucun résultat."""
    return [{"extrait": p["texte"], "source": source(p)} for p in rechercher(reformuler(requete))]


@dataclass
class Profil:
    niveau: str = "débutant"


@dynamic_prompt
def adapter_prompt(request):
    niveau = request.runtime.context.niveau
    return (f"Tu es un tuteur francophone. Niveau : {niveau}. Explique chaque étape à un débutant "
            "ou donne une réponse technique concise à un expert. Utilise les outils pour les calculs. "
            "Si un outil échoue, demande la valeur manquante. Respecte tout refus de l'utilisateur.")


@wrap_model_call
def dynamic_model(request, handler):
    if len(request.state["messages"]) > 4:
        return handler(request.override(model=modele(advanced=True)))
    return handler(request)


@wrap_tool_call
def tool_error_handling(request, handler):
    try:
        return handler(request)
    except (ValueError, ArithmeticError) as exc:
        return ToolMessage(content=f"Entrée à corriger : {exc}", tool_call_id=request.tool_call["id"],
                           status="error")


def construire(etape):
    llm = modele()
    if etape == "simple":
        return create_agent(llm, tools=[], system_prompt="Réponds en français en deux phrases.")
    memoire = InMemorySaver()
    if etape == "memoire":
        return create_agent(llm, tools=[], checkpointer=memoire)
    if etape == "rag":
        return create_agent(llm, [chercher_manuel], checkpointer=memoire, system_prompt=(
            "Tu es documentaliste pour la PX-200. Pour tout dépannage, consulte chercher_manuel. "
            "Si nécessaire, réessaie avec d'autres mots. Cite la page et la figure renvoyées. "
            "Sans passage pertinent, demande une précision. N'invente ni procédure ni source."))
    if etape == "outil":
        return create_agent(llm, [cout_lot], system_prompt="Appelle cout_lot pour tous les prix de lots.")
    from langchain_community.tools import DuckDuckGoSearchRun
    from langchain_experimental.tools import PythonREPLTool

    repl = PythonREPLTool()
    outils = [cout_lot, DuckDuckGoSearchRun(), repl]
    if os.getenv("TAVILY_API_KEY"):
        from langchain_tavily import TavilySearch
        outils.append(TavilySearch(max_results=3))
    else:
        print("Tavily est désactivé. Renseignez TAVILY_API_KEY pour l’essai Tavily.")
    return create_agent(llm, outils, checkpointer=memoire, context_schema=Profil,
                        middleware=[PIIMiddleware("email", strategy="redact", apply_to_input=True),
                                    dynamic_model, adapter_prompt, tool_error_handling,
                                    HumanInTheLoopMiddleware(interrupt_on={
                                        repl.name: {"allowed_decisions": ["approve", "reject"]}})])


def afficher(agent, question, config, **kwargs):
    r = agent.invoke({"messages": [{"role": "user", "content": question}]}, config=config, **kwargs)
    while r.get("__interrupt__"):
        actions = r["__interrupt__"][0].value["action_requests"]
        decisions = []
        for action in actions:
            print(f"Action proposée : {action['name']}\nArguments : {action['args']}")
            if input("Autoriser cette exécution ? [oui/non] ").strip().lower() == "oui":
                decisions.append({"type": "approve"})
            else:
                decisions.append({"type": "reject", "message": "Exécution refusée. Termine sans réessayer."})
        r = agent.invoke(Command(resume={"decisions": decisions}), config=config, **kwargs)
    for m in r["messages"]:
        if getattr(m, "tool_calls", None):
            print("Outils appelés :", [t["name"] for t in m.tool_calls])
    print(r["messages"][-1].content)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("etape", choices=["simple", "memoire", "outil", "avance", "rag"])
    p.add_argument("--niveau", choices=["débutant", "expert"], default="débutant")
    args = p.parse_args()
    agent = construire(args.etape)
    config = {"configurable": {"thread_id": "tp-younes"}, "recursion_limit": 18}
    questions = {"simple": ["Explique en une phrase le rôle d’un agent."],
                 "memoire": ["Mon prénom est Younes.", "Quel prénom viens-je de te donner ?"],
                 "outil": ["Combien coûtent 7 lots à 18,50 DH chacun ?"]}
    if args.etape in questions:
        for q in questions[args.etape]:
            print("Vous :", q)
            afficher(agent, q, config)
    else:
        while q := input("Vous (Entrée pour quitter) > ").strip():
            kwargs = {"context": Profil(args.niveau)} if args.etape == "avance" else {}
            afficher(agent, q, config, **kwargs)


if __name__ == "__main__":
    main()
