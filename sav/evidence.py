"""Recherche locale de passages et de figures dans le manuel du TP."""
import base64
import io
import json
import re
import unicodedata
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, ImageStat, UnidentifiedImageError

DATA = Path(__file__).parent / "data"
PASSAGES = json.loads((DATA / "passages.json").read_text(encoding="utf-8"))
PHOTOS = {"img_px200_01": "img_px200_01.jpg"}
ALIASES = {"sans fil": "wifi", "wi-fi": "wifi", "deux cotes": "duplex",
           "deux faces": "duplex", "recharge d impression": "cartouche",
           "rame": "papier", "reservoir d encre": "cartouche"}


def normalise(texte):
    return "".join(c for c in unicodedata.normalize("NFKD", texte.lower())
                   if not unicodedata.combining(c))


def reformuler(question):
    texte = normalise(question)
    for expression, mot in ALIASES.items():
        texte = texte.replace(expression, mot)
    return texte


def rechercher(question):
    mots = set(re.findall(r"[a-z0-9]+", normalise(question)))
    scores = [(len(mots.intersection(p["termes"])), p) for p in PASSAGES]
    best = max(s for s, _ in scores)
    return [p for s, p in scores if best and s == best]


def masque(image):
    # Séparer le pictogramme sombre du fond clair et normaliser son cadrage.
    gray = ImageOps.grayscale(image)
    low, high = gray.getextrema()
    if high - low < 45:
        return None
    ink = gray.point(lambda x: 255 if x < (low + high) / 2 else 0)
    box = ink.getbbox()
    if not box:
        return None
    return ImageOps.pad(ink.crop(box), (64, 64), color=0)


def lire_image(reference, image_b64):
    if reference and image_b64:
        raise ValueError("Choisissez la référence ou le fichier joint.")
    if image_b64:
        if len(image_b64) > 2_800_000:
            raise ValueError("La photo dépasse 2 Mo.")
        try:
            raw = base64.b64decode(image_b64, validate=True)
            if len(raw) > 2_000_000:
                raise ValueError("La photo dépasse 2 Mo.")
            with Image.open(io.BytesIO(raw), formats=["PNG", "JPEG"]) as im:
                if im.width * im.height > 6_000_000:
                    raise ValueError("La photo dépasse 6 mégapixels.")
                return masque(ImageOps.exif_transpose(im))
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as exc:
            raise ValueError("Fournissez un pictogramme JPG ou PNG lisible, de 2 Mo et 6 Mpx maximum.") from exc
    if reference not in PHOTOS:
        raise ValueError("Référence photo inconnue. Joignez une image ou sélectionnez img_px200_01.")
    with Image.open(DATA / PHOTOS[reference]) as im:
        return masque(im)


def reconnaitre(reference, image_b64):
    glyph = lire_image(reference, image_b64)
    if glyph is None:
        return []
    candidats = []
    for p in PASSAGES:
        if p["image"]:
            with Image.open(DATA / p["image"]) as im:
                diff = ImageChops.difference(glyph, masque(im))
            candidats.append((ImageStat.Stat(diff).mean[0] / 255, p))
    candidats.sort(key=lambda item: item[0])
    best, suivant = candidats[:2]
    return [best[1]] if best[0] < .18 and suivant[0] - best[0] > .07 else []


def source(p):
    figure = f', fig. {p["figure"]}' if p["figure"] else ''
    return f'Manuel {p["modele"]}, p. {p["page"]}{figure}'


def sonder(question, reference="", image_b64=""):
    modeles = re.findall(r"\b[a-z]{2,4}[- ]?\d{2,4}\b", normalise(question))
    if any(re.sub(r"[- ]", "", m) != "px200" for m in modeles):
        return [], "Le seul manuel disponible concerne la PX-200. Précisez le modèle ou fournissez son manuel."
    if reference or image_b64:
        try:
            hits = reconnaitre(reference, image_b64)
        except ValueError as exc:
            return [], str(exc)
        if not hits:
            return [], "Je ne reconnais pas le symbole. Envoyez une photo recadrée sur le pictogramme ou décrivez sa forme."
        return hits, ""
    return rechercher(question), ""


def conclure(hits, raison="", trace=()):
    if raison:
        reponse = raison
    elif len(hits) == 1:
        p = hits[0]
        reponse = f'{p["texte"]} [{source(p)}]'
    elif hits:
        reponse = "Plusieurs rubriques correspondent. Précisez votre demande : " + ", ".join(p["titre"] for p in hits) + "."
    else:
        reponse = "Quel symbole ou symptôme observez-vous sur la PX-200 ? Vous pouvez joindre une photo du pictogramme."
    return {"reponse": reponse, "sources": [dict(id=p["id"], citation=source(p), figure=p["image"]) for p in hits],
            "trace": list(trace)}

