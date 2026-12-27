"""Draw the maps that place the abbey, for the first stop of the tour: France, Vendée, the way from Fontdouce, the neighbours.

The outlines come from the IGN (Admin Express and BD Carto, Licence Ouverte 2.0), asked of its public service at each run.
The page writes the words in its own fonts and colours (see .tour-map in style.css); when they show is in make_captions.py.
Writes app/src/maps/*.svg: python pipeline/make_maps.py
"""
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import shapely
from shapely.geometry import LineString, Point, box, shape

OUT = Path(__file__).resolve().parents[1] / "app" / "src" / "maps"
SERVICE = "https://data.geopf.fr/wfs/ows"
SIZE = 440              # side of a map, in its own units: about the pixels it takes on a computer
FINE = 0.9              # units: no detail smaller than this

ABBEY = (-1.0592, 46.8303)
PARIS = (2.3488, 48.8534)
FONTDOUCE = (-0.4579, 45.7700)
SHAPES = {
    "departments": ("ADMINEXPRESS-COG-CARTO-PE.2026:departement", "code_insee < '96'"),
    "communes": ("ADMINEXPRESS-COG-CARTO-PE.2026:commune", "BBOX(geometrie,-1.25,46.70,-0.90,46.95,'EPSG:4326')"),
    "land": ("BDCARTO_V5:occupation_du_sol", "nature IN ('Forêt','Bâti') AND BBOX(geometrie,-1.25,46.70,-0.90,46.95,'EPSG:4326')"),
    "rivers": ("BDCARTO_V5:cours_d_eau", "toponyme IN ('la Loire','la Charente','la Sèvre Nantaise','le Lay','le Petit Lay')"),
}


def ask(name):
    """[(what it is, its shape in metres)]"""
    layer, which = SHAPES[name]
    query = urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": layer, "srsName": "EPSG:2154",
                       "outputFormat": "application/json", "CQL_FILTER": which})
    with urlopen(Request(f"{SERVICE}?{query}", headers={"User-Agent": "claude-client/1.0"}), timeout=60) as answer:
        found = json.load(answer)
    if not found["features"] or len(found["features"]) < found["numberMatched"]:
        raise SystemExit(f"{name}: {len(found['features'])} shapes out of {found['numberMatched']}")
    return [(one["properties"], shapely.make_valid(shape(one["geometry"]))) for one in found["features"]]


def metres(place):
    """Longitude and latitude to Lambert 93."""
    lon, lat = (math.radians(value) for value in place)
    e = 0.0818191910428158
    iso = math.asinh(math.tan(lat)) - e * math.atanh(e * math.sin(lat))
    r = 11754255.426096 * math.exp(-0.725607765053267 * iso)
    turn = 0.725607765053267 * (lon - math.radians(3))
    return 700000 + r * math.sin(turn), 12655612.049876 - r * math.cos(turn)


def distance(a, b):
    """Kilometres, as the crow flies."""
    (lon, lat), (lon2, lat2) = ([math.radians(value) for value in one] for one in (a, b))
    return 6371 * math.acos(math.sin(lat) * math.sin(lat2) + math.cos(lat) * math.cos(lat2) * math.cos(lon - lon2))


class Map:
    """A square window, by its middle and its width in metres."""

    def __init__(self, middle, width):
        self.left, self.top, self.scale = middle[0] - width / 2, middle[1] + width / 2, SIZE / width
        self.window = box(middle[0] - width / 2, middle[1] - width / 2, middle[0] + width / 2, middle[1] + width / 2)
        self.parts = []

    def spot(self, x, y):
        return round((x - self.left) * self.scale, 1), round((self.top - y) * self.scale, 1)

    def path(self, form, kind):
        form = form.intersection(self.window.buffer(4 / self.scale))
        lines = []
        for part in shapely.get_parts(form):
            if part.geom_type == "Polygon" and part.area * self.scale ** 2 > 3:
                lines += [(ring, "Z") for ring in (part.exterior, *part.interiors)]
            elif part.geom_type == "LineString":
                lines.append((part, ""))
        drawn = "".join("M" + "L".join(f"{x:g} {y:g}" for x, y in (self.spot(*at[:2]) for at in line.coords)) + end for line, end in lines)
        if drawn:
            self.parts.append(f'<path class="{kind}" d="{drawn}"/>')

    def areas(self, forms, kinds):
        """Neighbours simplified together, so that they still touch."""
        for form, kind in zip(shapely.coverage_simplify(forms, FINE / self.scale), kinds):
            self.path(form, kind)

    def lines(self, forms, kind):
        self.path(shapely.line_merge(shapely.union_all(forms)).simplify(FINE / self.scale), kind)

    def words(self, x, y, text, kind, side="start"):
        self.parts.append(f'<text class="{kind}" x="{x:g}" y="{y:g}" text-anchor="{side}">{text}</text>')

    def town(self, place, name, side="right", kind="town", key=None):
        x, y = self.spot(*metres(place))
        self.parts.append(f'<g{f""" data-name="{key}\"""" if key else ""}>')
        self.parts.append(f'<circle class="{kind}" cx="{x:g}" cy="{y:g}" r="{3.5 if kind == "town" else 5}"/>')
        dx, dy, anchor = {"right": (9, 5, "start"), "left": (-9, 5, "end"), "above": (0, -10, "middle"), "below": (0, 21, "middle")}[side]
        self.words(x + dx, y + dy, name, f"{kind}-name", anchor)
        self.parts.append("</g>")

    def abbey(self, name=(), side="right"):
        x, y = self.spot(*metres(ABBEY))
        self.parts.append(f'<circle class="abbey-ring" cx="{x:g}" cy="{y:g}" r="7"/><circle class="abbey" cx="{x:g}" cy="{y:g}" r="6"/>')
        for i, line in enumerate(name):
            self.words(x + (13 if side == "right" else -13), y + 6 + 19 * i, line, "abbey-name", "start" if side == "right" else "end")

    def ruler(self, km):
        length = km * 1000 * self.scale
        self.parts.append(f'<path class="ruler" d="M16 {SIZE - 20}v6h{length:.1f}v-6"/>')
        self.words(16 + length + 8, SIZE - 13, f"{km} km", "ruler-name")

    def write(self, name):
        OUT.mkdir(exist_ok=True)
        text = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}">{"".join(self.parts)}</svg>\n'
        (OUT / f"{name}.svg").write_text(text)
        print(f"{name}.svg: {len(text) / 1000:.0f} kB")


def main():
    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(SHAPES, pool.map(ask, SHAPES)))
    codes = [what["code_insee"] for what, _ in found["departments"]]
    departments = [form for _, form in found["departments"]]
    if len(codes) != 96:
        raise SystemExit(f"{len(codes)} departments")
    rivers = {}
    for what, form in found["rivers"]:
        rivers.setdefault(what["toponyme"], []).append(form)
    vendee = departments[codes.index("85")]
    kinds = ["land here" if code == "85" else "land" for code in codes]
    print(f"Paris {distance(ABBEY, PARIS):.0f} km, Fontdouce {distance(ABBEY, FONTDOUCE):.0f} km")

    france = Map((672000, 6580000), 1190000)
    france.areas(departments, kinds)
    france.lines(rivers["la Loire"], "river")
    france.town(PARIS, "Paris")
    france.town((-1.5534, 47.2181), "Nantes", "above")
    france.town((-0.5792, 44.8378), "Bordeaux")
    france.town((4.8357, 45.7640), "Lyon")
    france.words(*france.spot(195000, 6630000), "Vendée", "here-name", "middle")
    france.abbey()
    france.write("france")

    x, y = vendee.centroid.coords[0]
    county = Map((x + 12000, y + 4000), 150000)
    county.areas(departments, kinds)
    for name in ("la Loire", "la Sèvre Nantaise", "le Lay", "le Petit Lay"):
        county.lines(rivers[name], "river")
    county.words(16, 330, "Océan", "sea-name")
    county.words(16, 350, "Atlantique", "sea-name")
    county.town((-1.5534, 47.2181), "Nantes")
    county.town((-0.8790, 47.0600), "Cholet", "above")
    county.town((-1.4291, 46.6704), "La Roche-sur-Yon", "below")
    county.town((-1.7836, 46.4969), "Les Sables-d’Olonne", "right")
    county.town((-0.8067, 46.4669), "Fontenay-le-Comte", "below")
    county.town((-1.1517, 46.1591), "La Rochelle", "above")
    county.town((-1.0135, 46.8691), "Les Herbiers", "above")
    county.abbey(("Abbaye de", "la Grainetière"), "left")
    county.ruler(20)
    county.write("vendee")

    (ax, ay), (fx, fy) = metres(ABBEY), metres(FONTDOUCE)
    way = Map(((ax + fx) / 2 + 12000, (ay + fy) / 2), 190000)
    way.areas(departments, kinds)
    for name in ("la Loire", "la Charente"):
        way.lines(rivers[name], "river")
    way.path(LineString([(fx, fy), (ax, ay)]), "way")
    way.town((-1.1517, 46.1591), "La Rochelle", "above")
    way.town((0.3404, 46.5802), "Poitiers", "left")
    way.town((-0.6326, 45.7460), "Saintes", "left")
    way.town((-1.5534, 47.2181), "Nantes")
    way.words(*way.spot(408000, 6503000), "Saintonge", "area-name", "middle")
    way.town(FONTDOUCE, "Fontdouce", "right", "mother")
    way.abbey(("La Grainetière",))
    way.ruler(20)
    way.write("fontdouce")

    near = Map((ax + 100, ay + 100), 14500)
    near.areas([form for _, form in found["communes"]], ["land"] * len(found["communes"]))
    for nature, kind in (("Forêt", "wood"), ("Bâti", "built")):
        near.path(shapely.union_all([form for what, form in found["land"] if what["nature"] == nature]).simplify(FINE / near.scale), kind)
    near.areas([form for _, form in found["communes"]], ["border"] * len(found["communes"]))
    near.town((-1.0637, 46.7785), "Mouchamps", "right", "lord", "mouchamps")
    near.town((-1.0135, 46.8691), "Les Herbiers", "above", "lord", "herbiers")
    near.town((-1.0057, 46.8522), "Ardelay", "below", "lord", "ardelay")
    near.town((-1.0999, 46.8589), "La Barotière", "above", "lord", "barotiere")
    near.town((-1.1225, 46.8261), "Vendrennes", "above", "lord", "vendrennes")
    near.words(*near.spot(*metres((-1.0770, 46.8130))), "Forêt du Parc-Soubise", "wood-name", "middle")
    near.abbey(("La Grainetière",))
    near.ruler(2)
    near.write("voisins")


if __name__ == "__main__":
    main()
