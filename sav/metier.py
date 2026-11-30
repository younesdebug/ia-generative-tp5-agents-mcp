import json
import re
from datetime import date
from .evidence import DATA, normalise


def categorie(question):
    texte = normalise(question)
    if re.search(r"\b(garantie|garanti[es]?|couvert[e]?|couverture|warranty|prise en charge)\b", texte):
        return "garantie"
    return "documentation"


def numero_serie(question):
    found = re.search(r"\b([a-z]{2,4})[- ]?(\d{2,4})[- ](\d{4,8})\b", question, re.I)
    return f"{found[1].upper()}{found[2]}-{found[3]}" if found else ""


def garantie(serie, au=None):
    if not serie:
        return "Indiquez le numéro de série de l’appareil (exemple : PX200-0042)."
    registre = json.loads((DATA / "garanties.json").read_text(encoding="utf-8"))
    row = registre.get(serie.upper().strip())
    if not row:
        return f"Le numéro {serie} est absent du registre de démonstration. Vérifiez sa transcription."
    jour = au or date.today()
    debut, fin = (date.fromisoformat(row[k]) for k in ("debut", "fin"))
    statut = "active" if debut <= jour <= fin else ("expirée" if jour > fin else "à venir")
    return (f'{row["produit"]} · {serie} — garantie {statut} au {jour:%d/%m/%Y}. '
            f'Période enregistrée du {debut:%d/%m/%Y} au {fin:%d/%m/%Y} inclus. [Registre SAV fictif]')
