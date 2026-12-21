"""
plats.py — plats que ja hem fet, per suggerir-los a les caselles de Planificar.

Junta dues fonts: la taula `plat` (l'historic d'abans de la pantalla, importat
una vegada) i la taula `apat` (tot el que s'ha desat a Planificar). Els noms es
comparen sense majuscules, accents ni espais de mes, de manera que
"Pizza", "PIZZA" i "pizza " son el mateix plat.

Importar l'historic de PLATS_HISTORIC (dades de casa); es pot repetir:
    python3 plats.py importa-historic pantalla.db
"""

import sys
import unicodedata

import base
import configuracio as conf


def clau(text):
    """Forma per comparar noms: sense accents, en minuscules i amb un sol espai."""
    sense = unicodedata.normalize("NFKD", text)
    sense = "".join(c for c in sense if not unicodedata.combining(c))
    return " ".join(sense.lower().split())


def suggeriments(cami_db):
    """[{nom, dinar, sopar}]: cada plat amb les vegades que s'ha fet a cada apat."""
    con = base.connecta(cami_db)
    try:
        plats = {}
        for f in con.execute("SELECT nom, dinar, sopar FROM plat"):
            plats[clau(f["nom"])] = {"nom": f["nom"], "dinar": f["dinar"], "sopar": f["sopar"]}
        # Dels apats, el nom que es mostra es el de la vegada mes recent.
        for f in con.execute("SELECT text, quin FROM apat ORDER BY data"):
            k = clau(f["text"])
            if not k:
                continue
            p = plats.get(k)
            if p is None:
                p = plats[k] = {"nom": f["text"].strip(), "dinar": 0, "sopar": 0, "historic": False}
            elif p.get("historic") is False:
                p["nom"] = f["text"].strip()
            p[f["quin"]] += 1
    finally:
        con.close()
    for p in plats.values():
        p.pop("historic", None)
    return sorted(plats.values(), key=lambda p: clau(p["nom"]))


def importa_historic(cami_db):
    con = base.connecta(cami_db)
    try:
        with con:
            for nom, dinar, sopar in conf.PLATS_HISTORIC:
                con.execute("INSERT INTO plat (nom, dinar, sopar) VALUES (?, ?, ?) "
                            "ON CONFLICT (nom) DO UPDATE SET dinar = excluded.dinar, sopar = excluded.sopar",
                            (nom, dinar, sopar))
        print(f"Importats {len(conf.PLATS_HISTORIC)} plats de l'historic.")
    finally:
        con.close()


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "importa-historic":
        cami = sys.argv[2] if len(sys.argv) > 2 else "pantalla.db"
        base.migra(cami)
        importa_historic(cami)
    else:
        print(__doc__)
