"""Le compteur, le nœud de transformation et la boucle reprennent les notions du notebook fourni."""
import operator
from typing import Annotated, TypedDict
from langgraph.graph import END, START, StateGraph


class Etat(TypedDict):
    mots: list[str]
    compteur: int
    resultat: Annotated[list[str], operator.add]


def traiter(etat):
    i = etat["compteur"]
    return {"resultat": [etat["mots"][i].upper()[::-1]], "compteur": i + 1}


def suivant(etat):
    return "traiter" if etat["compteur"] < len(etat["mots"]) else END


builder = StateGraph(Etat)
builder.add_node("traiter", traiter)
for origine in (START, "traiter"):
    builder.add_conditional_edges(origine, suivant, ["traiter", END])
graph = builder.compile()

if __name__ == "__main__":
    for update in graph.stream({"mots": ["agent", "graphe"], "compteur": 0, "resultat": []}):
        print(update)
