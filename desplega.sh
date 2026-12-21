#!/bin/bash
# desplega.sh — copia la pantalla a la Raspberry i reinicia el servei.
#
# Us (des del Mac, a l'arrel del projecte):
#     ./desplega.sh
#
# On es la Raspberry: la variable PANTALLA_RPI o el fitxer desplega.local
# (no es puja al repositori), amb una linia com ara "usuari@192.168.1.50".
#
# No toca mai les dades de la Raspberry (pantalla.db, icloud.json, copia.estat, copia.log):
# nomes copia el codi i la web.
set -euo pipefail

cd "$(dirname "$0")"
RPI="${PANTALLA_RPI:-$(cat desplega.local 2>/dev/null || true)}"
if [ -z "$RPI" ]; then
    echo "Cal dir on es la Raspberry: PANTALLA_RPI=usuari@ip ./desplega.sh, o escriviu-ho a desplega.local"
    exit 1
fi
if [ ! -f dades_casa.py ]; then
    echo "Avis: no hi ha dades_casa.py; la Raspberry fara servir les dades d'exemple."
fi

ssh "$RPI" 'mkdir -p ~/pantalla/web ~/.config/systemd/user'

rsync -a ./*.py desplegament/copia.sh "$RPI:pantalla/"
rsync -a --delete web/ "$RPI:pantalla/web/"
rsync -a desplegament/pantalla.service "$RPI:.config/systemd/user/pantalla.service"

ssh "$RPI" 'bash -s' <<'REMOT'
set -euo pipefail
chmod 775 ~/pantalla/copia.sh

# Copia nocturna: s'afegeix al crontab nomes la primera vegada.
if ! crontab -l 2>/dev/null | grep -q 'pantalla/copia.sh'; then
    { crontab -l 2>/dev/null
      echo "# Copia de la pantalla: cada nit a les 3, i recuperacio cada hora i en arrencar si se n ha perdut alguna"
      echo "5 3 * * * $HOME/pantalla/copia.sh nit >> $HOME/pantalla/copia.log 2>&1"
      echo "25 * * * * $HOME/pantalla/copia.sh >> $HOME/pantalla/copia.log 2>&1"
      echo "@reboot sleep 200 && $HOME/pantalla/copia.sh >> $HOME/pantalla/copia.log 2>&1"
    } | crontab -
    echo "Afegida la copia nocturna al crontab"
fi

systemctl --user daemon-reload
systemctl --user enable --quiet pantalla
systemctl --user restart pantalla
sleep 2
if systemctl --user is-active --quiet pantalla; then
    echo "Pantalla en marxa a http://$(hostname -I | cut -d' ' -f1):8081"
else
    echo "El servei no ha arrencat:"
    journalctl --user -u pantalla -n 20 --no-pager
    exit 1
fi
if [ "$(loginctl show-user "$USER" -p Linger --value)" != "yes" ]; then
    echo "Avis: falta 'sudo loginctl enable-linger $USER' perque arrenqui sol amb la Raspberry"
fi
REMOT
