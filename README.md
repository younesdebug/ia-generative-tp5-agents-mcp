# TP · Agents conversationnels pour le service après-vente
**Younes Radouani · EMSI Casablanca · 5IA G2**

Une imprimante de démonstration, deux demandes possibles. Le chatbot retrouve la signification d’un pictogramme dans un manuel illustré. Quand un client demande sa garantie, le superviseur sélectionne un autre spécialiste, qui consulte le registre local. Le manuel et le registre sont fictifs.

## Démarrer sur Windows

Extraire tout le ZIP. Ouvrir PowerShell dans le dossier qui contient `app.py`. Utiliser Python 3.11 ou 3.12. Les commandes suivantes utilisent directement le Python de l’environnement virtuel.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[studio]"
Copy-Item .env.example .env
.\.venv\Scripts\python -m sav.server
```

Laisser ce terminal ouvert. Dans un deuxième PowerShell, depuis le même dossier, lancer l’interface.

```powershell
.\.venv\Scripts\python -m streamlit run app.py
```

Ouvrir **http://localhost:8501**. Choisir **Service après-vente**, sélectionner **Exemple img_px200_01**, puis poser la question de dépannage. Pour le deuxième essai, sélectionner **Aucune**, puis demander « Est-ce que mon imprimante PX200-0042 est encore sous garantie ? ». Déplier **Voir le parcours** sous chaque réponse.

Sur macOS ou Linux, créer l’environnement avec `python3 -m venv .venv`, l’activer avec `source .venv/bin/activate`, puis utiliser `python -m pip install -e ".[studio]"` et `cp .env.example .env`. Pour les commandes abrégées ci-dessous, activer d’abord l’environnement sur Windows avec `.\.venv\Scripts\Activate.ps1`. Si PowerShell empêche l’activation, utiliser les exécutables sous `.venv\Scripts\` comme ci-dessus.

## Quel fichier ouvrir ?

| Partie | Point d’entrée | Mise en évidence |
|---|---|---|
| A · LangChain | `sav/langchain_tp.py` | Agent simple, mémoire par fil, outils, middlewares et agent documentaire |
| B · LangGraph | `sav/bases.py`, `sav/rag_graph.py`, `app.py` | État, réducteur, décision, boucle de recherche, Studio et chat Streamlit |
| C · MCP | `sav/server.py`, `sav/mcp_agent.py`, `n8n/agent_sav.json` | Deux outils servis en Streamable HTTP, utilisables par deux clients |
| D · Synthèse | `sav/synthese.py`, `sav/remote.py` | Routage exclusif, retour au superviseur et arrêt |
| Parcours guidé | `Atelier_SAV.ipynb` | Cellules A à D à exécuter dans VS Code ou Jupyter avec le même environnement |
| Données | `sav/data/manuel_PX200.html`, `sav/data/garanties.json` | Manuel lisible hors ligne, figures correspondantes et périodes de garantie |

Pour le notebook, installer le noyau avec `python -m pip install ipykernel` et choisir l’environnement du projet dans l’éditeur. Les cellules qui appellent un modèle nécessitent une clé.

## A · LangChain, étape par étape

Dans `.env`, renseigner `OPENAI_API_KEY` pour les agents LangChain et `TAVILY_API_KEY` pour Tavily. Les variables `MODEL` et `MODEL_ADVANCED` donnent les noms des modèles auxquels le compte a accès. Les exemples B et D démarrent en mode local sans clé de modèle. Le mode génératif facultatif s’active avec `RAG_LLM=1` puis un redémarrage des applications.

| Commande | Manipulation et résultat à observer |
|---|---|
| `python -m sav.langchain_tp simple` | Le modèle explique le rôle d’un agent. |
| `python -m sav.langchain_tp memoire` | Deux appels partagent un `thread_id`. Le second retrouve le prénom du premier tour. `InMemorySaver` conserve cet état pendant le processus. |
| `python -m sav.langchain_tp outil` | `cout_lot` multiplie 7 par 18,50. Le résultat attendu est 129,50 DH. |
| `python -m sav.langchain_tp avance --niveau débutant` | Les outils et middlewares partagent la même conversation. Voir les essais ci-dessous. |
| `python -m sav.langchain_tp rag` | Demander « À quoi sert la goutte clignotante ? ». Le modèle dispose de `chercher_manuel`, puis construit sa réponse à partir de l’extrait avec sa référence. |

**Essais dans le mode avancé**

1. « Utilise DuckDuckGo pour retrouver la documentation officielle de LangGraph. » Refaire la recherche en nommant Tavily. Vérifier le nom de l’outil appelé. Ces recherches utilisent Internet.
2. « Utilise Python pour afficher la somme des carrés des entiers de 1 à 10. » Lire le code proposé. Répondre `oui` pour exécuter le calcul (385), puis refaire l’essai en répondant `non`. Le REPL exécute le code sur la machine du TP.
3. « Mon adresse est eleve@example.org. Répète mon adresse. » Le garde-fou `PIIMiddleware` masque l’adresse dans le message destiné au modèle.
4. Utiliser `--niveau expert` pour le prompt dynamique. Quand l’historique transmis au modèle dépasse quatre messages, `dynamic_model` sélectionne `MODEL_ADVANCED`. Les appels d’outils font partie de cet historique.
5. Une quantité négative dans `cout_lot` produit une erreur de validation. `tool_error_handling` la transmet au modèle sous forme de message d’outil. Le test automatisé force cet argument pour reproduire le cas même si un modèle décide de demander une précision avant l’appel.

## B · Du notebook fourni au chatbot LangGraph

Dans `demo-langgraph.ipynb`, le nœud lit un état et renvoie sa mise à jour. L’exemple `python -m sav.bases` reprend la transformation majuscules/inversion. Le compteur désigne le prochain mot, le réducteur accumule les résultats et une arête conditionnelle termine la boucle à la fin de la liste.

Dans le graphe `rag`, le premier nœud prépare la requête, le second récupère les passages. Une décision examine les preuves. Une recherche vide déclenche une seule reformulation. Un résultat ambigu conduit à une question de précision. En mode local, la réponse reprend le passage retenu. En mode génératif, le modèle peut reformuler la recherche et rédiger la réponse à partir du passage sélectionné. La référence est ajoutée par le code. Streamlit conserve le fil et affiche le parcours de chaque tour.

**Tester dans LangGraph Studio**

1. Garder le serveur MCP allumé. Depuis le projet, lancer `langgraph dev`. La console affiche l’adresse du serveur (port 2024) et le lien vers Studio.
2. Ouvrir le lien Studio affiché. Sélectionner le graphe **rag**, créer un fil et envoyer l’entrée ci-dessous dans la vue Graph. Les nœuds visités apparaissent dans la trace.
3. Comparer avec « Comment configurer le réseau ? ». Cette demande trouve directement la page 18. La question sur les « deux faces » passe par la reformulation avant de retrouver la page 21.
4. Sélectionner ensuite **sav**, ouvrir un nouveau fil pour chaque exemple de la partie D et regarder le second passage par l’orchestrateur.
5. Pour rejouer les mêmes assertions sur l’API locale de Studio, lancer `python verifier_studio.py` dans un autre terminal.

```json
{"messages":[{"role":"user","content":"Comment imprimer sur les deux faces ?"}]}
```

## C · Serveur MCP, Inspector et n8n

L’URL commune est `http://127.0.0.1:8000/mcp`. Le serveur expose exactement `lister_manuels` et `rag_multimodal`. L’agent LangChain découvre les deux outils au démarrage. Le spécialiste documentaire du SAV appelle directement l’outil prévu par l’énoncé via une session MCP.

**MCP Inspector** · Avec Node.js installé, lancer `npx -y @modelcontextprotocol/inspector`. Ouvrir le lien affiché, choisir **Streamable HTTP**, saisir l’URL, puis **Connect → Tools → List Tools**. Appeler `lister_manuels` sans arguments et `rag_multimodal` avec la question et la référence de l’exemple 1. Les opérations sont également reproductibles dans le terminal.

```text
npx -y @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --method tools/list
npx -y @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --method tools/call --tool-name lister_manuels
npx -y @modelcontextprotocol/inspector --cli http://127.0.0.1:8000/mcp --transport http --method tools/call --tool-name rag_multimodal --tool-arg "question=Que signifie ce voyant ?" --tool-arg reference=img_px200_01
```

**Agent LangChain** · Lancer `python -m sav.mcp_agent "Que signifie le voyant de la photo img_px200_01 ?"`. Le modèle peut choisir le bon outil et reprendre la citation fournie par le serveur.

**Agent n8n** · Utiliser n8n en local sur la même machine et hors conteneur pour reprendre l’URL fournie. Avec Node.js 24, lancer `npx n8n@2`, puis ouvrir http://localhost:5678. Dans un workflow vide, choisir **Import from File**, sélectionner `n8n/agent_sav.json`, puis associer ses identifiants OpenAI au nœud **Modèle OpenAI**. Ouvrir **Chat** et envoyer successivement « Quelles rubriques figurent dans le manuel ? » puis « Selon la photo img_px200_01, que signifie le voyant ? ». Dans l’exécution, ouvrir **Manuels MCP** et vérifier le nom de l’outil appelé. Les connexions livrées relient le Chat Trigger à l’AI Agent, et le modèle et le client MCP aux entrées spécialisées de l’agent.

## D · Synthèse et résultats attendus

L’état contient la demande, la catégorie, le spécialiste, les sources, la réponse finale et la trace. Le routage français emploie les termes de garantie ou de couverture. Un numéro de série dans une demande de dépannage ne suffit pas à choisir la garantie. Le sujet suppose qu’une demande relève d’une seule catégorie.

```mermaid
flowchart TD
    S([Début]) --> O{Orchestrateur}
    O -->|Documentation| D[Agent documentaire]
    O -->|Garantie| G[Agent garantie]
    D -->|Réponse sourcée| O
    G -->|Résultat du registre| O
    O -->|Réponse finale disponible| F([Fin])
```

| Entrée | Catégorie et spécialiste | Réponse vérifiable |
|---|---|---|
| « Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ? » avec `reference=img_px200_01` | documentation · agent_documentaire | Feuille clignotante, bac vide ou mal engagé. Voir **Manuel PX-200, p. 12, fig. F3**. |
| « Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042. » | garantie · agent_garantie | La période fictive va du **01/02/2026 au 31/01/2028 inclus**. Le statut est calculé à la date d’exécution. |

Dans Studio, saisir les champs du SAV comme ci-dessous.

```json
{"question":"Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ?","reference":"img_px200_01"}
```

```json
{"question":"Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042."}
```

**Comment la photo influence la réponse.** La référence ouvre un vrai fichier image de simulation. Le moteur extrait les pixels du pictogramme, normalise le cadrage puis compare les formes aux deux figures indexées. Une distance faible et un écart suffisant entre les deux candidats permettent de retrouver la figure et son passage associé. Streamlit accepte aussi un JPG ou PNG recadré. Une image inconnue ou illisible déclenche une demande de précision. Cette démonstration couvre les deux pictogrammes du mini-manuel. Les photos de scènes générales exigeraient un corpus et un système de vision plus larges.

**Garantie.** `consulter_garantie` ouvre le registre JSON en lecture seule. Tester aussi `PX200-0017` (période passée), `PX200-9999` (inconnu) et une demande sans numéro. La branche fonctionne quand le serveur MCP est arrêté.

## Vérification

Avec le serveur MCP actif, lancer `python -m unittest discover -v`. Les tests couvrent notamment les limites des dates, le changement de figure, les images rejetées, la seconde recherche, les deux chemins du superviseur, le protocole HTTP, la mémoire et la validation humaine. Les tests LangChain utilisent un modèle scénarisé pour forcer les appels d’outils et reproduire les deux décisions humaines.

### Résultats des essais du 19 novembre 2026

| Essai | Observation |
|---|---|
| Suite Python | 17 tests réussis. Les deux parcours demandés reviennent au superviseur puis terminent. |
| Inspector en CLI | Deux outils découverts. Les deux appels HTTP ont abouti, dont la lecture de la figure F3. |
| Serveur local de Studio | Trois graphes chargés. Trois exécutions par l’API ont validé la reformulation, le dépannage et la garantie. La navigation dans l’interface graphique Studio reste à vérifier. |
| Streamlit | Le pilote de test de l’application a soumis une question documentaire, une photo de démonstration et une demande de garantie. |
| n8n 2.48.6 | Workflow livré importé. Une copie de test avec déclenchement manuel et modèle local scénarisé a découvert les outils, appelé le serveur MCP et renvoyé la citation F3. |
| Services avec clés | Les appels aux services OpenAI et Tavily restent à vérifier avec les identifiants du compte. |

## Ressources

- [Agents LangChain](https://docs.langchain.com/oss/python/langchain/agents) et [validation humaine](https://docs.langchain.com/oss/python/langchain/human-in-the-loop).
- [LangGraph Studio](https://docs.langchain.com/langsmith/studio) et [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector).
- [Nœud MCP Client Tool de n8n](https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolmcp/).
- Vidéos de l’énoncé : [LangChain](https://www.youtube.com/watch?v=Py_pgBfIbu0), [RAG](https://www.youtube.com/watch?v=knU0fSNOo9M), [bases de LangGraph](https://www.youtube.com/watch?v=RVUyZ9yVthk), [RAG LangGraph](https://www.youtube.com/watch?v=LTVHV8JLY8E), [MCP](https://www.youtube.com/watch?v=Uv68wa74uv0).

## Vérification du dépôt

La vérification GitHub démarre les serveurs MCP et LangGraph, exécute les 17 tests automatisés, rejoue trois parcours via l’API utilisée par Studio et interroge le catalogue des outils avec MCP Inspector. Les tests LangChain utilisent des réponses de modèle scénarisées et les tests MCP passent réellement par HTTP. Le workflow n8n est fourni dans `n8n/agent_sav.json`. Son exécution interactive utilise les identifiants du fournisseur de modèle configurés dans n8n.
