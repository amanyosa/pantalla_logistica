"""
temps.py — previsio del temps d'avui i dema (Open-Meteo, sense clau).

Es guarda en memoria TEMPS_MINUTS: la tauleta en demana sovint i el temps
no canvia tan de pressa. Si Open-Meteo falla, es torna l'ultima previsio bona.
"""

import json
import threading
import time
import urllib.parse
import urllib.request

import configuracio as conf

# Codis WMO -> paraula curta en catala.
CODIS = [
    ((0,), "serè"),
    ((1, 2), "poc ennuvolat"),
    ((3,), "ennuvolat"),
    ((45, 48), "boira"),
    ((51, 53, 55, 56, 57), "plugim"),
    ((61, 63, 65, 66, 67, 80, 81, 82), "pluja"),
    ((71, 73, 75, 77, 85, 86), "neu"),
    ((95, 96, 99), "tempesta"),
]

_guardat = {"quan": 0, "dades": None}
_pany = threading.Lock()


def descripcio(codi):
    for codis, text in CODIS:
        if codi in codis:
            return text
    return ""


def consulta():
    params = urllib.parse.urlencode({
        "latitude": conf.TEMPS["lat"],
        "longitude": conf.TEMPS["lon"],
        "current": "temperature_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max",
        "timezone": conf.ZONA,
        "forecast_days": 2,
    })
    with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{params}", timeout=10) as r:
        d = json.load(r)
    dia = d["daily"]
    return {
        "lloc": conf.TEMPS["lloc"],
        "ara": round(d["current"]["temperature_2m"]),
        "cel": descripcio(d["current"]["weather_code"]),
        "max": round(dia["temperature_2m_max"][0]),
        "min": round(dia["temperature_2m_min"][0]),
        "dema": {
            "cel": descripcio(dia["weather_code"][1]),
            "pluja": dia["precipitation_probability_max"][1],
        },
    }


def previsio():
    with _pany:
        if _guardat["dades"] is None or time.time() - _guardat["quan"] > conf.TEMPS_MINUTS * 60:
            try:
                _guardat["dades"] = consulta()
                _guardat["quan"] = time.time()
            except Exception:
                # Sense xarxa o Open-Meteo caigut: millor l'ultima previsio que res.
                # Es torna a provar d'aqui a 5 minuts, no a cada peticio.
                _guardat["quan"] = time.time() - conf.TEMPS_MINUTS * 60 + 300
        return _guardat["dades"]
