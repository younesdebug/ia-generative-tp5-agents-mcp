import asyncio
import base64
from uuid import uuid4
import streamlit as st
from langgraph.checkpoint.memory import InMemorySaver
from sav.evidence import DATA
from sav.rag_graph import construire
from sav.synthese import graph as sav_graph

st.set_page_config(page_title="Atelier SAV · PX-200", page_icon="🖨️")
st.title("Assistance PX-200")
mode = st.sidebar.radio("Application", ["Chatbot documentaire", "Service après-vente"])
st.sidebar.caption("Manuel, pictogrammes et registre fictifs pour le TP.")
if st.sidebar.button("Nouvelle conversation") or "chat_id" not in st.session_state:
    st.session_state.chat_id = uuid4().hex
    st.session_state.historique = {}
    st.session_state.rag = construire(InMemorySaver())

historique = st.session_state.historique.setdefault(mode, [])
photo = None
reference = ""
if mode == "Service après-vente":
    st.caption("Décrivez un symptôme ou demandez une vérification de garantie avec le numéro de série.")
    choix = st.radio("Photo du pictogramme", ["Aucune", "Exemple img_px200_01", "Joindre une photo"], horizontal=True)
    if choix.startswith("Exemple"):
        reference = "img_px200_01"
        st.image(str(DATA / "img_px200_01.jpg"), width=150, caption=reference)
    elif choix.startswith("Joindre"):
        photo = st.file_uploader("Pictogramme recadré, JPG ou PNG (2 Mo maximum)", type=["jpg","jpeg","png"])
else:
    st.caption("Posez une question sur le manuel, par exemple « Comment imprimer sur les deux faces ? ».")


def afficher(msg):
    with st.chat_message(msg["role"]):
        st.write(msg["texte"])
        for src in msg.get("sources", []):
            if src["figure"]:
                st.image(str(DATA / src["figure"]), width=110, caption=src["citation"])
        if msg.get("trace"):
            with st.expander("Voir le parcours"):
                st.write(" → ".join(msg["trace"]))


for msg in historique:
    afficher(msg)
if q := st.chat_input("Votre question"):
    if photo and photo.size > 2_000_000:
        st.error("La photo dépasse 2 Mo.")
        st.stop()
    user = {"role":"user", "texte":q}
    historique.append(user)
    afficher(user)
    if mode == "Chatbot documentaire":
        r = st.session_state.rag.invoke({"messages": [("user", q)]},
                 config={"configurable":{"thread_id":st.session_state.chat_id}})
        texte = r["messages"][-1].content
    else:
        payload = base64.b64encode(photo.getvalue()).decode("ascii") if photo else ""
        r = asyncio.run(sav_graph.ainvoke({"question":q, "reference":reference, "image_b64":payload}))
        texte = r["finale"]
    answer = {"role":"assistant", "texte":texte, "sources":r["sources"], "trace":r["trace"]}
    historique.append(answer)
    afficher(answer)
