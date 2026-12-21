"""
dades_exemple.py — dades inventades perque la pantalla funcioni de seguida.

Per fer-la servir a casa vostra, copieu aquest fitxer a dades_casa.py i
canvieu-hi les vostres dades. dades_casa.py no es puja al repositori
(.gitignore), i configuracio.py el fa servir si existeix.
"""

import os

# Persones amb color (clau -> nom i color). La resta de l'agenda surt en gris.
PERSONES = {
    "anna": {"nom": "Anna", "color": "#e8742c"},
    "pere": {"nom": "Pere", "color": "#3e9b4f"},
}

# Ordre de les tasques a la tauleta i a Planificar (claus de PERSONES).
ORDRE_TASQUES = ["anna", "pere"]

# Calendaris d'iCloud que surten a la pantalla, i de qui son (clau de PERSONES).
# None = gris (coses de casa o dels nens). Els que no hi son, no es llegeixen.
CALENDARIS = {
    "Anna": "anna",
    "Pere": "pere",
    "Casa": None,
}

# Menu del menjador de l'escola (dl..dv). Nomes es el valor inicial: es
# canvia a la pagina Setmana base i aleshores val el que s'hi ha desat.
ESCOLA = {
    "nom": "Escola",
    "menu": [
        "lliure",
        "verdura + proteïna",
        "llegum + fruita",
        "pasta + làctic",
        "arròs + proteïna + fruita",
    ],
}

# Temps (Open-Meteo, sense clau).
TEMPS = {"lloc": "Girona", "lat": 41.98, "lon": 2.82}

# Copies nocturnes que la pantalla vigila. Per a cadascuna:
#   carpeta  -> on son les copies (al disc dur)
#   patro    -> nom dels fitxers de copia
#   estat    -> fitxer on copia.sh apunta l'ultim resultat
COPIES = {
    "pantalla": {
        "carpeta": "/media/copies-pantalla",
        "patro": "pantalla-*.db",
        "estat": os.path.expanduser("~/pantalla/copia.estat"),
    },
}

# Tasques per comencar (python3 tasques.py importa-inicials).
TASQUES_INICIALS = {
    # Tasques de plantilla: (nom, persona, setmanes del mes, variants per setmana)
    "plantilla": [
        ("Regar les plantes", "anna", [1, 2, 3, 4], {}),
        ("Canviar llençols", "pere", [1, 3], {}),
        ("Netejar la nevera", "anna", [2], {}),
        ("Fer pa", "pere", [1, 2, 3], {"2": "Fer pa de motlle"}),
    ],
    # Trimestrals: (nom, persona)
    "trimestrals": [
        ("Netejar vidres", "pere"),
        ("Revisar la farmaciola", "anna"),
    ],
    "puntuals": ["Netejar el forn"],
}

# Plats que ja s'havien fet (python3 plats.py importa-historic).
# (nom, vegades a dinar, vegades a sopar)
PLATS_HISTORIC = [
    ("Amanida de cigrons", 3, 0),
    ("Canelons", 4, 0),
    ("Crema de carbassa", 0, 2),
    ("Llenties", 3, 0),
    ("Peix amb patates", 1, 2),
    ("Pizza", 0, 5),
    ("Truita de patates", 1, 3),
]
