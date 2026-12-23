"""Prepare the photographs shown over the guided tour: cropped, resized, and listed with their authors and licences.

Named here: pictures of Wikimedia Commons, credited as their licences ask, old prints in the public domain, and six
pictures from the project's own files, used at the request of the project's owner, all rights reserved. The originals stay in data/photos/ (not in Git); those of Commons are fetched when missing.
Writes app/src/photos/*.jpg and app/src/photos.json: python pipeline/make_photos.py
"""
import json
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
SERIES = "Les Herbiers - Abbaye Notre-Dame de la Grainetière {:02}.jpg"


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
    "tour": series(1, "La tour de l’abbé", (0.12, 0, 1, 1)),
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
    listed = {}
    for name, photo in PHOTOS.items():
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
