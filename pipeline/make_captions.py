"""Date what the page shows over the tour while the voice speaks: subtitles, figures and photographs.

Everything is dated on the voice itself, to the character, from the recordings (see make_voice.py): a figure or a
photograph comes up on the words it is named by here. To be run again whenever the voice changes, as aim_tour.py.
Writes app/src/captions.json: python pipeline/make_captions.py
When the raw recordings are not at hand, the maps alone, or the maps, the pictures and the figures of some places, dated on
the subtitles that are there: python pipeline/make_captions.py maps, or python pipeline/make_captions.py cloitre boutique
"""
import json
import re
import sys

import make_voice as voice

APP = voice.ROOT / "app" / "src"
LINE = 84               # characters: two short lines on a screen
SHORT = 40              # a sentence this short goes with its neighbour
LINGER = 0.6            # seconds a subtitle stays after its last word, when nothing follows
FIGURE = 5.5            # seconds a figure stays, unless another one comes
PHOTO = 7.0
MAP = 7.0
APART = 0.3

# For each place: the words it comes up on, what goes above, the figure, what goes below, and what is listed under it
# as the voice names it.
FIGURES = {
    "abords": [
        ("vers 1130", "vers", "1130", "Le don d’un terrain aux moines"),
        ("avant 1145", "avant", "1145", "La Grainetière devient une abbaye"),
        ("plus de cinquante ans", "plus de", "50 ans", "de chantier"),
        ("en 1946", "", "1946", "Monument historique"),
        ("depuis 1978", "depuis", "1978", "Des bénédictins y vivent à nouveau")],
    "cloitre": [
        ("quatre galeries", "", "4 galeries", "autour de la cour"),
        ("avant 1850", "avant", "1850", "Les galeries nord et est sont démolies"),
        ("en 1969", "", "1969", "Les maisons de cultivateurs disparaissent"),
        ("presque quatre siècles", "presque", "4 siècles", "d’âge d’or"),
        ("prieurés, à", "", "4 prieurés", "", "Sainte-Florence", "Saint-Fulgent", "Saint-Michel-Mont-Mercure", "Maché"),
        ("En 1372", "", "1372", "Une troupe anglo-gasconne aux portes"),
        ("trois fois", "", "3 attaques", "", "1560", "1569", "1574"),
        ("En 1790", "", "1790", "L’abbaye est vendue en trois parties"),
        ("trente hectares", "", "30 hectares", "de ferme, pour deux familles"),
        ("vingtaine de passionnés", "", "1963", "Une vingtaine de passionnés, réunis en société civile (SCI)"),
        ("fin 1978", "fin", "1978", "Des moines reviennent"),
        ("Ils donnent l’abbaye", "", "2004", "La société donne l’abbaye à une association")],
    "salle_capitulaire": [
        ("dix mètres", "", "10 × 10 m", "un carré parfait"),
        ("avant 1180", "avant", "1180", "Les trois ouvertures romanes"),
        ("quatorzième siècle", "", "XIVᵉ siècle", "Les voûtes gothiques"),
        ("jusqu’en 1965", "jusqu’en", "1965", "La salle sert d’écurie")],
    "grand_refectoire": [
        ("Vers 1200", "vers", "1200", "Le grand réfectoire"),
        ("deux cents mètres", "environ", "200 m²", "sous trois grandes voûtes"),
        ("neuf hautes baies", "", "9 baies", "ouvertes à la lumière du sud"),
        ("vers 1620", "vers", "1620", "Le réfectoire est coupé en deux")],
    "boutique": [
        ("environ soixante-dix", "environ", "70 m²", "un tiers du grand réfectoire"),
        ("années 1200", "années", "1200", "La porte du premier réfectoire")],
    "galerie_ouest": [
        ("né en 1203", "", "1203 – 1230", "Guillaume de Lusignan, dit de Valence")],
    "tour_sommet": [
        ("entre 1999", "", "1999 – 2002", "La tour est rénovée")],
    "mur_ouest": [
        ("vers 1830", "vers", "1830", "Le mur disparu, encore en partie debout"),
        ("en 1372", "", "1372", "La basse-cour est ravagée")],
    "nef": [
        ("cinquante-cinq mètres", "", "55 m", "de long"),
        ("trois grandes travées", "", "3 travées", "sans doute voûtées d’ogives"),
        ("mars 1793", "mars", "1793", "L’acquéreur de l’abbaye est tué"),
        ("En 1806", "", "1806", "Son fils achète l’église, pour la démolir")],
    "abside": [
        ("Presque deux siècles", "presque", "2 siècles", "pour tenir une promesse"),
        ("années 1980", "années", "1980", "Des fouilles sous l’abside")],
    "transept_nord": [
        ("facilement cinq", "", "5 autels", "que l’on sait situer"),
        ("inventaire de 1790", "", "7 autels", "dans l’inventaire de 1790"),
        ("trois mètres", "à environ", "3 m", "sous la croisée")],
    "absidioles_sud": [
        ("trois portes", "", "3 portes", "", "sacristie", "dortoir des moines", "cloître")],
    "cote_est": [
        ("En 1760", "", "1760", "Il ne reste qu’un seul moine"),
        ("février 1794", "février", "1794", "Le dernier religieux est tué par les bleus")],
    "tour_defense": [("fin du douzième", "fin du", "XIIᵉ siècle", "La tour de défense")],
    "passage_champs": [("vers le 15 août", "vers le", "15 août", "Un festival, chaque année")],
}
# For each place: the words it comes up on, the name of the picture in make_photos.py, and how long it stays.
PHOTOS = {
    "abords": [("une petite communauté", "chantier", 7)],
    "cloitre": [("son très vieux puits", "puits", 3), ("Les belles arcades", "arcades", 6), ("des corbeaux de pierre", "corbeaux", 5.5),
                ("deux maisons de cultivateurs", "maison", 7),
                ("Elle devient une métairie", "labour", 3.4), ("où vivent", "charrettes", 3.6), ("Sa dernière propriétaire", "sillons", 2.9),
                ("une vingtaine de passionnés", "echelles", 4), ("d’importants travaux", "chantier", 4), ("qui en prend soin", "cloitre", 6)],
    "salle_capitulaire": [("Les trois ouvertures", "ouvertures", 4.4), ("Admirez les voûtes", "voutes", 13), ("Après la Révolution", "ecurie", 3), ("d’écurie, jusqu’en", "remise", 5)],
    "salle_saint_benoit": [("une cuve baptismale", "cuve", 8)],
    "grand_refectoire": [("neuf hautes baies", "baies", 6), ("Cherchez dans le mur", "chaire", 7.5), ("Sur ce mur", "pignon", 7.9),
                         ("Et dans les angles", "colonnettes", 5)],
    "boutique": [("admirez la belle porte", "porte-boutique", 4.6), ("elle date des années", "porte-moulures", 6)],
    # The model of this gallery is the poorest: its photographs, large, nearly all along.
    "galerie_ouest": [
        ("La galerie ouest", "galerie-facade", 2.2, "large"), ("musée de pierres", "galerie-musee", 3.8, "large"),
        ("Le schiste", "mur-schiste", 3.4, "large"), ("Mais les belles pierres", "chapiteaux", 3.4, "large"), ("corbeaux, sont en granite", "galerie-soleil", 5.8, "large"),
        ("Regardez les corbeaux", "corbeaux-galerie", 1.9, "large"), ("Sur l’un", "tete-femme", 3, "large"), ("croix grecque", "croix-grecque", 4.8, "large"), ("Le calcaire", "galerie-musee", 4, "large"),
        ("ce beau gisant", "gisant", 3, "large"), ("Il représente", "gisant-dessus", 12.7, "large"),
        ("Grand bienfaiteur", "gisant-cote", 3.6, "large"), ("être inhumé", "gisant-eglise", 5.6, "large"), ("Et le baron", "gisant-visage", 9.4, "large")],
    "ancienne_cuisine": [("Voici l’ancienne cuisine", "cuisine", 3), ("L’un donnait", "passe-plat", 3), ("L’autre donnait", "passe-plat-dehors", 5.5)],
    "tour_garde": [("Leurs meurtrières", "meurtriere", 5), ("Un étroit escalier", "escalier", 5)],
    "tour_sommet": [("superbement rénovée", "tour", 5)],
    "mur_ouest": [("On voit encore", "cheminee", 2.8), ("en granit", "cheminee-photo", 3.4), ("Regardez maintenant", "arc", 7.4), ("D’ordinaire", "arc-photo", 7.2),
                  ("Or ici", "arc", 6.6), ("Plus loin, un pressoir", "pressoir", 7.6)],
    "nef": [("À l’angle", "colonne", 7.7), ("un massif clocher", "gravure-eglise", 9)],
    "abside": [("La table d’autel", "autel", 8), ("la grande niche", "niche", 5)],
    "transept_nord": [("L’absidiole qui subsiste", "absidiole", 7)],
    "absidioles_sud": [("À l’entrée", "feuillages", 4.4), ("En haut à droite", "dragons", 4.8), ("Au douzième siècle", "dragons-photo", 6), ("trois portes", "transept", 9),
                       ("la grande armoire", "armoire-releve", 5), ("le petit bec", "bec", 5)],
    "cote_est": [("ses pierres de granite", "chevet", 6), ("on reconnaît", "baies-est", 4.2)],
    "tour_defense": [("Plus simple", "tour-defense", 8.5)],
    "passage_champs": [("Il s’ouvre entre", "passage", 6)],
}

# For each place: the words it comes up on, the name of the map in make_maps.py, how long it stays, its caption, and what
# lights up on it as the voice names it.
DRAWN = "Dessin imaginé pour la visite"
MAPS = {
    "abords": [("Vendée où", "france", 5, "La Vendée, dans l’ouest de la France, à 340 km de Paris"),
               ("Que sait-on", "vendee", MAP, "Au nord-est de la Vendée, sur la commune des Herbiers"),
               ("de Fontdouce", "fontdouce", MAP, "Les premiers moines viennent de Fontdouce, à 125 km au sud"),
               ("des seigneurs", "voisins", 9.5, "Les seigneurs voisins aident à bâtir l’abbaye",
                ("Mouchamps", "mouchamps"), ("Les Herbiers", "herbiers"), ("Ardelay, La", "ardelay"), ("La Barotière", "barotiere"), ("Vendrennes", "vendrennes"))],
    # Drawn for the visit, not maps: hence their own credit.
    "cloitre": [("alimenté par", "veine", 6.2, "Une veine d’eau passe sous l’église et le cloître, et remplit le puits", DRAWN),
                ("la fontaine de Boulocheau", "boulocheau", 6.5, "La fontaine de Boulocheau, qui ne tarit jamais : on y venait en charrette", DRAWN)],
}


def split(text):
    """Cuts a text into subtitles: whole sentences where they fit, otherwise at the punctuation nearest to equal parts."""
    if len(text) <= LINE:
        return [text]
    parts = -(-len(text) // LINE)
    ideal = len(text) / parts
    breaks = [found.end() for found in re.finditer(r"[,:;] ", text) if ideal * 0.45 <= found.end() <= LINE]
    if not breaks:
        breaks = [found.end() for found in re.finditer(r" (?=(et|ou|qui|que|dont|pour|par|dans|avec|sans|sur|portaient|est|sont)\b)", text)
                  if ideal * 0.45 <= found.end() <= LINE] or [text.rfind(" ", 0, LINE) + 1]
    cut = min(breaks, key=lambda at: abs(at - ideal))
    return [text[:cut], *split(text[cut:])]


def subtitles(text, starts, moment):
    """[from, to, text] for each line of the subtitles."""
    lines, at = [], 0
    for paragraph in text.split(voice.BREAK):
        pieces = []
        for sentence in re.findall(r"[^.!?]+[.!?]+\s*", paragraph):
            if pieces and len(pieces[-1] + sentence.strip()) <= LINE and min(len(pieces[-1]), len(sentence)) <= SHORT:
                pieces[-1] += sentence
            else:
                pieces += split(sentence)
        if "".join(pieces) != paragraph:
            raise SystemExit(f"lost some text of {paragraph[:40]!r}")
        for piece in pieces:
            lines.append([at, at + len(piece.rstrip()) - 1, piece.strip()])
            at += len(piece)
        at += len(voice.BREAK)
    shown = []
    for i, (first, last, line) in enumerate(lines):
        begin, end = moment(starts[first]), moment(starts[last]) + LINGER
        if i + 1 < len(lines):
            following = moment(starts[lines[i + 1][0]])
            end = following if following - end < APART else end
        shown.append([round(begin - 0.1, 2), round(end - 0.1, 2), line])
    return shown


def hearing(name, lines):
    """Tells when words are said, from the subtitles: to a fraction of a second, without the raw recording."""
    def heard(words, after=0):
        found = [(line, line[2].lower().find(words.lower())) for line in lines if words.lower() in line[2].lower() and line[1] > after]
        if not found or (not after and len(found) != 1):
            raise SystemExit(f"{name}: {words!r} found {len(found)} times in the subtitles")
        (begin, end, text), at = found[0]
        return round(begin + (end - begin) * at / len(text), 2)
    return heard


def maps_of(name, lines, length):
    """The maps of a place, dated on its subtitles: to a fraction of a second, without the raw recording."""
    heard = hearing(name, lines)
    maps = []
    for words, drawn, stay, caption, *named in MAPS.get(name, []):
        if not (APP / "maps" / f"{drawn}.svg").exists():
            raise SystemExit(f"{name}: no map named {drawn}")
        begin = heard(words)
        credit = {"credit": named.pop(0)} if named and isinstance(named[0], str) else {}
        maps.append({"from": begin, "to": min(begin + stay, length), "map": drawn, "caption": caption, **credit,
                     **({"items": [[heard(said), key] for said, key in named]} if named else {})})
    for shown, following in zip(maps, [*maps[1:], None]):
        shown["to"] = round(min(shown["to"], following["from"] if following else length), 2)
    return {"maps": maps} if maps else {}


def shown_of(name, lines, length, before):
    """The photographs and figures of a place, dated the same way. Those of before, dated on the recordings, keep their time."""
    dated = {item.get("figure") or item["photo"]: item for item in [*before.get("figures", []), *reversed(before.get("photos", []))]}
    heard, photos, figures = hearing(name, lines), [], []
    known = json.loads((APP / "photos.json").read_text())
    for words, picture, stay, *large in PHOTOS.get(name, []):
        if picture not in known:
            raise SystemExit(f"{name}: no picture named {picture}")
        # A picture shown a second time is dated by its words, not by its first showing.
        again = any(photo["photo"] == picture for photo in photos)
        begin = (None if again else dated.get(picture, {}).get("from")) or heard(words)
        photos.append({"from": begin, "to": round(min(begin + stay, length), 2), "photo": picture, **({"large": True} if large else {})})
    for photo, following in zip(photos, photos[1:]):
        photo["to"] = min(photo["to"], following["from"])
    for words, above, figure, below, *items in FIGURES.get(name, []):
        if figure in dated:
            figures.append({**dated[figure], "above": above, "below": below})
            continue
        begin = heard(words)
        listed = [[heard(item, begin), item[0].upper() + item[1:]] for item in items]
        end = max([begin, *(when for when, _ in listed)]) + (FIGURE if not items else 3.5)
        figures.append({"from": begin, "to": end, "above": above, "figure": figure, "below": below, **({"items": listed} if items else {})})
    for figure, following in zip(figures, [*figures[1:], None]):
        figure["to"] = round(min(figure["to"], length, following["from"] - APART if following else length), 2)
    return {**({"figures": figures} if figures else {}), **({"photos": photos} if photos else {})}


def only_maps(places=()):
    captions = json.loads((APP / "captions.json").read_text())
    for place in json.loads((voice.ROOT / "pipeline" / "tour_plan.json").read_text())["places"]:
        entry = captions[place["id"]]
        entry.pop("maps", None)
        entry |= maps_of(place["id"], entry["lines"], place["to"] - place["from"])
        if place["id"] in places:
            entry |= shown_of(place["id"], entry["lines"], place["to"] - place["from"], entry)
    (APP / "captions.json").write_text(json.dumps(captions, ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    texts = json.loads((voice.ROOT / "pipeline" / "narration.json").read_text())
    known = json.loads((APP / "photos.json").read_text())
    captions = {}
    for place in json.loads((voice.ROOT / "pipeline" / "tour_plan.json").read_text())["places"]:
        name, length = place["id"], place["to"] - place["from"]
        text = voice.BREAK.join(texts[name])
        starts, moment = voice.timing(name, text), voice.clock(name, text, length)

        def said(words, after=0):
            at = text.find(words, after)
            if at < 0 or (not after and text.count(words) != 1):
                raise SystemExit(f"{name}: {words!r} found {text.count(words)} times")
            return at

        entry = {"lines": subtitles(text, starts, moment)}
        figures = []
        for words, above, figure, below, *items in FIGURES.get(name, []):
            at = said(words)
            # On the figure itself, not on the "vers" before it.
            begin = moment(starts[at + len(above) + 1 if above and words.lower().startswith(above) else at])
            listed = [[round(moment(starts[said(item, at)]), 2), item[0].upper() + item[1:]] for item in items]
            end = max([begin, *(when for when, _ in listed)]) + (FIGURE if not items else 3.5)
            figures.append({"from": round(begin, 2), "to": end, "above": above, "figure": figure, "below": below,
                            **({"items": listed} if items else {})})
        for figure, following in zip(figures, [*figures[1:], None]):
            figure["to"] = round(min(figure["to"], length, following["from"] - APART if following else length), 2)
        photos = []
        for words, picture, *stay in PHOTOS.get(name, []):
            if picture not in known:
                raise SystemExit(f"{name}: no picture named {picture}")
            begin = moment(starts[said(words)])
            photos.append({"from": round(begin, 2), "to": round(min(begin + (stay[0] if stay else PHOTO), length), 2), "photo": picture,
                           **({"large": True} if "large" in stay else {})})
        for photo, following in zip(photos, photos[1:]):
            photo["to"] = min(photo["to"], following["from"])
        entry |= maps_of(name, entry["lines"], length)
        entry |= {"figures": figures} if figures else {}
        entry |= {"photos": photos} if photos else {}
        captions[name] = entry
    lines = [line for entry in captions.values() for line in entry["lines"]]
    pace = max(len(text) / (end - begin) for begin, end, text in lines)
    print(f"{len(lines)} subtitles, the longest {max(len(text) for *_, text in lines)} characters, at most {pace:.0f} characters/s; "
          f"{sum(len(e.get('figures', [])) for e in captions.values())} figures, {sum(len(e.get('photos', [])) for e in captions.values())} photographs")
    (APP / "captions.json").write_text(json.dumps(captions, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    only_maps(sys.argv[1:]) if sys.argv[1:] else main()
