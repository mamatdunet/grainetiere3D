"""Prepare the photographs shown over the guided tour: cropped, resized, and listed with their authors and licences.

Named here: pictures of Wikimedia Commons, credited as their licences ask, old prints in the public domain, and
pictures from the project's own files, used at the request of the project's owner, all rights reserved. The originals stay in data/photos/ (not in Git); those of Commons are fetched when missing.
Writes app/src/photos/*.jpg and app/src/photos.json: python pipeline/make_photos.py
(or only some of them: python pipeline/make_photos.py sillons labour)
"""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "data" / "photos"
OUT = ROOT / "app" / "src" / "photos"
SIZE = 900
AGENT = {"User-Agent": "abbey-viewer-photos/1.0"}
SELBYMAY = ("Selbymay", "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/deed.fr")
PLATE = ("Plaque photographique ancienne, auteur non identifié", "droits réservés", None)
PROJECT = ("Collection du projet", "droits réservés", None)
VRIGNAUD = ("Georges Vrignaud", "droits réservés", None)
PUY = ("Puy Story", "droits réservés", None)
LASER = ("Image tirée du relevé laser AGP", "droits réservés", None)
SERIES = "Les Herbiers - Abbaye Notre-Dame de la Grainetière {:02}.jpg"


def laser(name, caption, box=None):
    """A still of the survey, taken by shoot_cloud.py."""
    return {"file": f"releve/{name}.jpg", "by": LASER, "caption": caption, "box": box}


def series(number, caption, box=None):
    return {"commons": SERIES.format(number), "by": SELBYMAY, "caption": caption, "box": box}


# box: left, top, right, bottom, as shares of the original picture.
PHOTOS = {
    "ciel": {"commons": "Abbaye Notre-Dame de La Grainetière.jpg", "caption": "L’abbaye aujourd’hui, vue du ciel",
             "by": ("Théo Brosset", "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/deed.fr")},
    "arcades": series(2, "Les arcades et le bahut de la galerie ouest"),
    "corbeaux": series(3, "Des corbeaux de pierre, sous la charpente", (0.55, 0, 0.84, 0.31)),
    "gravure-cloitre": {"file": "rochebrune.jpg", "caption": "Le cloître au dix-neuvième siècle, gravé par Octave de Rochebrune",
                        "by": ("Octave de Rochebrune", "domaine public", None)},
    "baies": series(22, "Les hautes baies du réfectoire, côté sud", (0, 0, 0.42, 0.8)),
    "gisant": series(3, "Le gisant, dans la galerie ouest", (0.54, 0.478, 0.67, 0.619)),
    "meurtriere": series(28, "Une meurtrière adaptée aux armes à feu", (0.64, 0.24, 1, 0.94)),
    "tour": series(1, "La tour de l’abbé aujourd’hui", (0.12, 0, 1, 1)),
    "gravure-eglise": {"file": "france-militaire.jpg", "box": (0.105, 0.115, 0.915, 0.85),
                       "caption": "Les ruines de l’église et de son clocher, gravées dans les années 1830",
                       "by": ("« France militaire »", "domaine public", None)},
    "autel": series(10, "La table d’autel, revenue à sa place", (0.2, 0.3, 0.8, 1)),
    "niche": series(16, "La niche liturgique, dans le mur de l’abside", (0.28, 0.42, 0.68, 0.84)),
    "absidiole": series(15, "L’absidiole nord, la seule encore debout de ce côté"),
    "transept": series(11, "Le mur du transept sud, avec ses portes et l’armoire liturgique"),
    "armoire": series(11, "L’armoire liturgique", (0.16, 0.46, 0.46, 0.86)),
    "chevet": series(18, "Les absidioles du sud, vues de l’extérieur"),
    "passage": series(20, "Le passage aux champs, vu de l’est"),
    "cloitre": series(26, "Le cloître aujourd’hui"),
    "maison": {"file": "maison.jpg", "caption": "Une maison de cultivateurs, contre le mur nord du cloître",
               "by": ("Georges Vrignaud", "droits réservés", None)},
    "ecurie": {"file": "plaque-capitulaire.jpg", "caption": "La salle capitulaire, au temps de la ferme", "by": PLATE},
    "gisant-eglise": {"file": "plaque-gisant.jpg", "caption": "Le gisant autrefois, au fond de l’absidiole nord", "by": PLATE},
    "puits": {"file": "plaque-puits.jpg", "caption": "Le puits et les arcades, autrefois", "by": PLATE},
    "cuve": {"file": "49-DSC00075.jpg", "caption": "La cuve et son décor sculpté", "by": PROJECT,
             "box": (0.181, 0.586, 0.342, 0.784)},
    "corbeaux-galerie": {"file": "4-IMG_2710.jpg", "caption": "Les corbeaux de la galerie ouest", "by": PROJECT,
                         "box": (0, 0.065, 0.605, 0.482)},
    # The farm, then those who gave the abbey its life back.
    "sillons": {"file": "absidioles-1-GV.jpg", "caption": "Des sillons à la place de l’église, au temps de la ferme",
                "by": ("Carte postale ancienne, collection Georges Vrignaud", "droits réservés", None)},
    "labour": {"file": "absidioles-5-GV.jpg", "caption": "On laboure avec des bœufs là où s’élevait la nef",
               "by": ("Carte postale ancienne, collection Georges Vrignaud", "droits réservés", None)},
    "charrettes": {"file": "cloitre-2-Yvonne-Jospin.jpg", "caption": "Des charrettes et des poules dans le cloître",
                   "by": ("Carte postale ancienne, collection Yvonne Jospin", "droits réservés", None), "box": (0.015, 0.03, 0.97, 0.97)},
    "chantier": {"file": "chaumiere-avant-destruction-2-GV.jpg", "caption": "Au travail dans le cloître, avant la démolition de la maison, vers 1969", "by": VRIGNAUD},
    "echelles": {"file": "chaumiere-avant-destruction-1-GV.jpg", "caption": "Le chantier dans le cloître, vers 1969", "by": VRIGNAUD},
    "remise": {"file": "Ruines10.jpg", "caption": "L’intérieur de la salle capitulaire, au temps de la ferme", "by": PLATE},
    "galerie-ferme": {"file": "Ruines9.jpg", "caption": "La galerie ouest au temps de la ferme : charrette, brouette et tonneaux", "by": PLATE},
    "porte-boutique": {"file": "DSC_7016.JPG", "caption": "La porte de la boutique, vue de l’intérieur", "by": VRIGNAUD, "box": (0.055, 0, 0.36, 0.7)},
    "porte-moulures": {"file": "DSC_6576.JPG", "caption": "La même porte et ses moulures des années 1200, au bout de la galerie ouest", "by": VRIGNAUD, "box": (0.375, 0.05, 0.572, 0.56)},
    "galerie-facade": series(7, "La galerie ouest, vue du cloître"),
    "galerie-musee": series(3, "Le petit musée de pierres, le long du mur", (0.02, 0.1, 1, 1)),
    "mur-schiste": {"file": "DSC_0104.jpg", "caption": "Un mur de schiste et de mortier", "by": PUY, "box": (0.02, 0.03, 0.98, 0.72)},
    "chapiteaux": series(4, "Colonnes et chapiteaux de granite", (0, 0.12, 0.95, 0.72)),
    "galerie-soleil": {"file": "DSC_8058.JPG", "caption": "Les arcades de granite, au soleil", "by": VRIGNAUD},
    "gisant-dessus": {"file": "DSC_0824.jpg", "caption": "Le gisant vu d’au-dessus de la tête : le visage, les mains, et le fils contre lui", "by": PUY, "box": (0.08, 0.34, 0.985, 0.965)},
    "gisant-cote": {"file": "DSC_6330.jpg", "caption": "Le gisant de côté, avec son écu", "by": PUY, "box": (0.08, 0.3, 0.8, 0.9)},
    "cuisine": {"file": "DSC_0796.jpg", "caption": "L’ancienne cuisine aujourd’hui : une cour à ciel ouvert, au pied de la tour de l’abbé", "by": PUY, "box": (0.03, 0.4, 0.95, 0.97)},
    "gisant-visage": {"file": "DSC_0108.jpg", "caption": "Un visage rongé par le temps", "by": PUY, "box": (0.03, 0.04, 0.96, 0.9)},
    # What the voice points at, stone by stone: a photograph where there is one, otherwise the survey itself.
    "ouvertures": {"file": "DSC_0228.jpg", "caption": "Les trois ouvertures de la salle capitulaire, vues du cloître", "by": PUY, "box": (0.33, 0.38, 0.72, 0.8)},
    "voutes": laser("voutes", "Les arcs retombent sur des piles rondes, sans chapiteau sculpté", (0, 0, 1, 0.9)),
    "chaire": laser("chaire", "La chaire du lecteur aujourd’hui : une niche et ses colonnettes", (0.1, 0.12, 0.9, 1)),
    "pignon": laser("pignon", "La trace du toit à deux pentes, dessinée dans le mur"),
    "colonnettes": laser("colonnettes", "Une colonnette d’origine, à droite, dans l’angle du réfectoire"),
    "tete-femme": {"file": "DSC_0126.jpg", "caption": "Un corbeau sculpté d’un visage", "by": PUY, "box": (0.08, 0.05, 0.89, 0.91)},
    "croix-grecque": {"file": "DSC_0127.jpg", "caption": "Le corbeau à la croix grecque", "by": PUY, "box": (0.2, 0.04, 0.8, 0.94)},
    "passe-plat": {"file": "DSC_0136.jpg", "caption": "Aujourd’hui : le passe-plat vers le réfectoire, muré, sous son linteau de granit", "by": PUY, "box": (0.1, 0.18, 0.9, 0.95)},
    "passe-plat-dehors": {"file": "DSC_0811.jpg", "caption": "Aujourd’hui : le passe-plat vers l’extérieur", "by": PUY, "box": (0.2, 0.16, 0.86, 0.92)},
    "escalier": laser("escalier", "L’escalier en vis de la tour, vu d’en bas", (0, 0, 0.93, 0.86)),
    "cheminee": laser("cheminee", "Les deux montants de la grande cheminée, contre le mur"),
    "cheminee-photo": {"file": "DSC_0141.jpg", "caption": "Les mêmes montants de granit, en photo", "by": PUY, "box": (0.03, 0.04, 0.97, 0.93)},
    "arc": laser("arc", "Les pierres dressées dessinent un grand arc, en partie caché par le lierre", (0, 0.1, 1, 1)),
    "arc-photo": {"file": "DSC_0152.jpg", "caption": "Les mêmes pierres, de près", "by": PUY, "box": (0.03, 0.04, 0.88, 0.93)},
    "pressoir": laser("pressoir", "Le pressoir, adossé au mur ouest"),
    "colonne": laser("colonne", "La colonne suspendue et la tête qui la porte", (0.28, 0.12, 0.84, 0.86)),
    "feuillages": {"file": "DSC_0159.jpg", "caption": "Un chapiteau à feuillages", "by": PUY, "box": (0.03, 0.04, 0.93, 0.96)},
    "dragons": laser("dragons", "Le chapiteau aux deux dragons", (0.06, 0, 1, 0.95)),
    "dragons-photo": {"file": "DSC_0179.jpg", "caption": "Le même chapiteau, en photo", "by": PUY, "box": (0.1, 0.03, 0.9, 0.95)},
    "armoire-releve": laser("armoire-releve", "L’armoire liturgique, dans le mur du transept", (0.2, 0, 1, 0.94)),
    "bec": laser("bec", "Le bec de pierre, côté cloître", (0.12, 0.04, 1, 0.96)),
    "baies-est": laser("baies-est", "Les trois baies de la salle capitulaire, vues de l’est"),
    "tour-defense": laser("tour-defense", "La tour de défense et ses murs de schiste"),
}


def original(photo):
    if "file" in photo:
        return SOURCES / photo["file"]
    path = SOURCES / "commons" / photo["commons"]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        address = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(photo["commons"])
        while True:
            try:
                with urllib.request.urlopen(urllib.request.Request(address, headers=AGENT), timeout=120) as answer:
                    path.write_bytes(answer.read())
                break
            except urllib.error.HTTPError as error:
                if error.code != 429:
                    raise
                time.sleep(int(error.headers.get("retry-after") or 60))
    return path


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Named on the command line: those only, for the originals of the others may not be at hand.
    chosen = sys.argv[1:] or list(PHOTOS)
    listed = json.loads((ROOT / "app" / "src" / "photos.json").read_text()) if sys.argv[1:] else {}
    for name in chosen:
        photo = PHOTOS[name]
        picture = Image.open(original(photo)).convert("RGB")
        if photo.get("box"):
            width, height = picture.size
            left, top, right, bottom = photo["box"]
            picture = picture.crop((round(left * width), round(top * height), round(right * width), round(bottom * height)))
        picture.thumbnail((SIZE, SIZE), Image.LANCZOS)
        picture.save(OUT / f"{name}.jpg", quality=80, optimize=True, progressive=True)
        author, licence, address = photo["by"]
        listed[name] = {"caption": photo["caption"], "author": author, "licence": licence, "size": picture.size}
        if address:
            listed[name]["licenceUrl"] = address
        if "commons" in photo:
            listed[name]["page"] = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(photo["commons"].replace(" ", "_"))
        if photo.get("box"):
            listed[name]["cropped"] = True
        print(f"{name:18}{picture.size} {(OUT / f'{name}.jpg').stat().st_size // 1000} kB")
    (ROOT / "app" / "src" / "photos.json").write_text(json.dumps(listed, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
