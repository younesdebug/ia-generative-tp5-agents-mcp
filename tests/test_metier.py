import base64
import io
import unittest
from datetime import date
from PIL import Image
from sav.evidence import DATA
from sav.redaction import rag_local
from sav.metier import categorie, garantie, numero_serie


class SAVTest(unittest.TestCase):
    def test_photo_de_l_enonce(self):
        r = rag_local("Mon imprimante PX-200 affiche un voyant clignotant.", "img_px200_01")
        self.assertEqual([s["id"] for s in r["sources"]], ["PX-p12-F3"])
        self.assertIn("fig. F3", r["reponse"])

    def test_pixels_differents(self):
        raw = base64.b64encode((DATA / "encre.png").read_bytes()).decode()
        self.assertEqual(rag_local("Quel voyant ?", image_b64=raw)["sources"][0]["id"], "PX-p13-F4")

    def test_sans_preuve(self):
        for r in (rag_local("Mon voyant clignote"), rag_local("Comment cuire des pâtes ?"),
                  rag_local("Quel voyant ?", "photo_absente"), rag_local("Wi-Fi du modèle ZX-999"),
                  rag_local("Voyant ?", image_b64="INVALIDE::")):
            self.assertFalse(r["sources"])

    def test_image_uniforme(self):
        data = io.BytesIO()
        Image.new("RGB", (60,60), "white").save(data, "PNG")
        r = rag_local("Symbole ?", image_b64=base64.b64encode(data.getvalue()).decode())
        self.assertFalse(r["sources"])

    def test_deuxieme_recherche(self):
        r = rag_local("Comment imprimer sur les deux faces ?")
        self.assertIn("reformuler", r["trace"])
        self.assertEqual(r["sources"][0]["id"], "PX-p21")

    def test_routes(self):
        q = "Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042."
        self.assertEqual(categorie(q), "garantie")
        self.assertEqual(numero_serie(q), "PX200-0042")
        self.assertEqual(categorie("PX200-0042 ne se connecte plus au wifi"), "documentation")

    def test_registre(self):
        for d in (date(2026,2,1),date(2028,1,31)):
            self.assertIn("active", garantie("PX200-0042", d))
        self.assertIn("à venir", garantie("PX200-0042", date(2026,1,31)))
        self.assertIn("expirée", garantie("PX200-0042", date(2028,2,1)))
        self.assertIn("absent", garantie("PX200-9999"))
        self.assertIn("Indiquez", garantie(""))
