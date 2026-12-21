"""
configuracio.py — parametres ajustables de la pantalla de casa.

Tot el que pot canviar sense tocar la logica va aqui.
"""

import os

# Les dades de casa (persones, calendaris, escola, lloc, copies, tasques i plats
# inicials) son a dades_casa.py, que no es puja al repositori. Si no hi es, es
# fan servir les dades inventades de dades_exemple.py.
try:
    import dades_casa as _dades
except ImportError:
    import dades_exemple as _dades

PERSONES = _dades.PERSONES
ORDRE_TASQUES = _dades.ORDRE_TASQUES
CALENDARIS = _dades.CALENDARIS
ESCOLA = _dades.ESCOLA
TEMPS = _dades.TEMPS
COPIES = _dades.COPIES
TASQUES_INICIALS = _dades.TASQUES_INICIALS
PLATS_HISTORIC = _dades.PLATS_HISTORIC

PORT = 8081
ZONA = "Europe/Madrid"

SINCRONITZA_MINUTS = 5
# Dies que es llegeixen a partir del dilluns d'aquesta setmana
# (aquesta setmana i la vinent, per planificar el diumenge).
DIES_AGENDA = 14

# Temps (Open-Meteo, sense clau): el lloc es a les dades de casa.
TEMPS_MINUTS = 30

# La tauleta s'apaga (pantalla negra) entre aquestes hores.
NIT = {"inici": "22:30", "fi": "07:00"}

# La tauleta te dues pantalles (agenda i tasques). Si es deixa a la de
# tasques, torna sola a l'agenda al cap d'aquests segons sense tocar-la.
TORNAR_AGENDA_SEGONS = 60

# Si la copia mes nova te mes de COPIA_MAX_HORES, la pantalla avisa.
COPIA_MAX_HORES = 26

# Resum anual de tasques fetes (qui ha fet que). En comencar l'any es desa el
# de l'any anterior en CSV a ANYS_CARPETA (SD) i, si el disc dur hi es, tambe
# a ANYS_COPIA.
ANYS_CARPETA = os.path.expanduser("~/pantalla/anys")
ANYS_COPIA = "/media/copies-pantalla/anys"
