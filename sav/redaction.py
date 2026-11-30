"""La génération est facultative. Les références proviennent toujours de l’index local."""
import os
from .config import modele
from .evidence import conclure, reformuler, source, sonder, rechercher


def seconde_requete(question):
    q = reformuler(question)
    if os.getenv("RAG_LLM") != "1":
        return q
    result = modele().invoke([("system", "Reformule la question en mots-clés français pour un manuel technique. "
                                "Conserve le modèle et les symptômes. Ne donne pas de réponse."),
                               ("user", q)])
    return result.text


def rediger(question, hits, raison, trace):
    r = conclure(hits, raison, trace)
    if os.getenv("RAG_LLM") == "1" and len(hits) == 1 and not raison:
        p = hits[0]
        rep = modele().invoke([("system", "Réponds en français à partir du seul extrait technique fourni. "
                                "Donne les actions dans l'ordre. N'ajoute aucune procédure, ni citation. "
                                "Si la preuve ne suffit pas, demande une précision."),
                               ("user", f'Question : {question}\nExtrait du manuel : {p["texte"]}')])
        r["reponse"] = f'{rep.text.strip()} [{source(p)}]'
    return r


def rag_local(question, reference="", image_b64=""):
    """Agent extractif borné : choisit sa modalité, juge les preuves et retente une fois."""
    hits, raison = sonder(question, reference, image_b64)
    trace = ["comparer_figures" if reference or image_b64 else "chercher_passages", "evaluer"]
    if not hits and not raison:
        hits = rechercher(seconde_requete(question))
        trace.extend(["reformuler", "chercher_passages", "evaluer"])
    return rediger(question, hits, raison, trace + ["repondre"])
