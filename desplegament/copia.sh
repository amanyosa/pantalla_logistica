#!/bin/bash
# Copia de la base de la pantalla al disc dur.
# Cron la crida a les 3 amb "nit" (copia sempre) i cada hora i en arrencar
# sense arguments (nomes copia si l'ultima te mes de 26 h). Aixi una nit
# perduda, amb la Raspberry apagada o el disc sense muntar, es recupera sola.
BASE="$HOME/pantalla/pantalla.db"
DESTI="/media/copies-pantalla"
ESTAT="$HOME/pantalla/copia.estat"
ara() { date +%F\ %T; }

# Si el disc no esta muntat, provem de muntar-lo (cal l'opcio "user" a fstab).
# Si no hi ha manera, no fem res: millor cap copia que una copia
# escrita sobre el punt de muntatge buit de la SD.
if ! mountpoint -q /media; then
    mount /media 2>/dev/null
    if ! mountpoint -q /media; then
        echo "$(ara) disc no muntat, salto"
        echo "ERROR $(ara) disc no muntat" > "$ESTAT"
        exit 1
    fi
    echo "$(ara) disc muntat de nou"
fi
mkdir -p "$DESTI"

# Fora de la copia de la nit, nomes recuperem si fa massa que no se'n fa cap.
if [ "$1" != "nit" ] && [ -n "$(find "$DESTI" -name 'pantalla-*.db' -mmin -1560 -print -quit)" ]; then
    exit 0
fi

D=$(date +%Y%m%d-%H%M)
if ! sqlite3 "$BASE" ".backup '$DESTI/pantalla-$D.db'"; then
    echo "$(ara) error fent la copia"
    echo "ERROR $(ara) sqlite3 ha fallat" > "$ESTAT"
    exit 1
fi
find "$DESTI" -name 'pantalla-*.db' -mtime +30 -delete
echo "$(ara) copia feta: pantalla-$D.db"
echo "OK $(ara) pantalla-$D.db" > "$ESTAT"
