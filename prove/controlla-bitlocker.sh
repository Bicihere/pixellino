#!/bin/sh
# Prove di installazione/controlla-bitlocker con uno stato finto: quando deve passare al menu del PC e
# quando no. Si lancia sul PC di sviluppo:   sh prove/controlla-bitlocker.sh
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
CONTROLLO=$QUI/../installazione/controlla-bitlocker
FINTO=$(mktemp -d)
trap 'rm -rf "$FINTO"' EXIT
errori=0
prove=0

# prova DESCRIZIONE CONTENUTO-DELLO-STATO BITLOCKER ATTESO(rilancia|niente)
prova() {
	prove=$((prove + 1))
	rm -f "$FINTO/rilanciato" "$FINTO/accanto"
	[ -n "$2" ] && printf '%s\n' "$2" >"$FINTO/accanto"
	ACCANTO=$FINTO/accanto AVVIO="touch $FINTO/rilanciato" BITLOCKER=$3 sh "$CONTROLLO" >/dev/null
	if [ -f "$FINTO/rilanciato" ]; then ottenuto=rilancia; else ottenuto=niente; fi
	if [ "$ottenuto" != "$4" ]; then
		errori=$((errori + 1))
		echo "SBAGLIATO: $1 (ottenuto $ottenuto, atteso $4)"
	fi
}

prova "menu di Pixellino, Windows, BitLocker comparso" 'MENU=pixellino
NOMI="Windows"' si rilancia
prova "menu di Pixellino, Fedora e Windows, BitLocker comparso" 'MENU=pixellino
NOMI="Fedora Linux e Windows"' si rilancia
prova "menu di Pixellino, Windows, niente BitLocker" 'MENU=pixellino
NOMI="Windows"' no niente
prova "menu di Pixellino, solo Fedora" 'MENU=pixellino
NOMI="Fedora Linux"' si niente
prova "già il menu del PC" 'MENU=pc
NOMI="Windows"' si niente
prova "menu di Mint (Windows lo avvia il GRUB di Mint)" 'MENU=altro
NOMI="Linux Mint e Windows"' si niente
prova "nessun altro sistema" 'MENU=nessuno
NOMI=""' si niente
prova "prima della procedura guidata (niente stato)" '' si niente
prova "nomi con comandi dentro: non si eseguono" 'MENU=pixellino
NOMI="$(touch '"$FINTO"'/eseguito) Windows"' no niente
[ -f "$FINTO/eseguito" ] && { errori=$((errori + 1)); echo "SBAGLIATO: il file dello stato è stato eseguito"; }

echo "$prove prove, $errori sbagliate"
[ "$errori" = 0 ]
