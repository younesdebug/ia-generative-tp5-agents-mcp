"""Tests de l'API locale utilisée par Studio. Démarrer les serveurs MCP et LangGraph avant le script."""
import httpx

CAS = [
    ("rag", {"messages": [{"role":"user","content":"Comment imprimer sur les deux faces ?"}]},
     ["preparer","chercher","reformuler","chercher","repondre"], "p. 21"),
    ("sav", {"question":"Que signifie ce voyant ?", "reference":"img_px200_01"},
     ["orchestrateur","agent_documentaire","orchestrateur"], "fig. F3"),
    ("sav", {"question":"Mon imprimante est-elle sous garantie ? PX200-0042"},
     ["orchestrateur","agent_garantie","orchestrateur"], "PX200-0042"),
]
if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:2024", trust_env=False, timeout=45) as client:
        etat = client.get("/ok")
        etat.raise_for_status()
        for graph, demande, trace, attendu in CAS:
            r = client.post("/runs/wait", json={"assistant_id":graph,"input":demande})
            r.raise_for_status()
            sortie = r.json()
            texte = sortie.get("finale") or sortie["messages"][-1]["content"]
            assert sortie["trace"] == trace and attendu in texte, sortie
            print(graph, "·", " → ".join(trace))
            print(texte, "\n")
