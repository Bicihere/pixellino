#!/bin/sh
# Prima di aprire Calamares (lo esegue installa-pixellino, come root, dalla chiavetta live): i controlli della
# chiavetta di oggi (installazione/prima-delle-partizioni.sh) che Calamares non fa. Non cambia niente sui
# dischi, tranne il tipo della partizione EFI quando manca.
# - Chiavetta partita in modalità BIOS su un computer UEFI (c'è la partizione EFI di un altro sistema):
#   non si installa (GRUB finirebbe nel posto sbagliato e l'altro sistema sparirebbe dal menu).
# - Un altro Debian, o un derivato che usa EFI/debian (LMDE, MX...): Pixellino userebbe la sua stessa
#   cartella EFI, quindi non si installa.
# - La partizione EFI dell'altro sistema senza il suo tipo: glielo mette, così Calamares la riusa invece di
#   crearne una seconda.
# Esito 0: si può installare. Esito 10: non si può, e il perché è scritto sull'uscita (per la finestra).
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
. "$QUI/../riconosci.sh"
registra() { logger -t pixellino "$*" 2>/dev/null || true; }

efi_si="" efi_senza=""
for disco in $(dischi_interni); do
	for p in $(partizioni "$disco"); do
		case $(tipo_efi "$p") in
			si) efi_si="$efi_si $p" ;;
			senza) efi_senza="$efi_senza $p" ;;
		esac
	done
done
registra "partizioni EFI:$efi_si; senza il tipo:$efi_senza"

if [ ! -d /sys/firmware/efi ]; then
	if [ -n "$efi_si$efi_senza" ]; then
		echo "La chiavetta è partita nel modo sbagliato (\"BIOS\" o \"Legacy\"), ma questo computer si accende in modalità UEFI." \
			"Spegni il computer, riaccendilo dal menu di avvio del PC (F12, F11, F8 o Esc) e scegli la voce della chiavetta con \"UEFI\" nel nome."
		exit 10
	fi
	exit 0          # un computer vecchio, solo BIOS, senza altri sistemi UEFI: si va avanti
fi

scelta="" sistemi=""
c=$(mktemp -d)
for p in $efi_si $efi_senza; do
	monta "$p" "$c" || continue
	trovati=$(altri_sistemi "$c" "$(proprieta "$p" ID_FS_UUID)")
	smonta "$c"
	if [ -n "$trovati" ]; then
		scelta=$p
		sistemi=$trovati
		break
	fi
done
rmdir "$c"
[ -n "$scelta" ] || exit 0
registra "partizione EFI $scelta, sistemi: $(echo "$sistemi" | tr '\n' ';')"

altro_debian=$(echo "$sistemi" | sed -n 's/^debian|\([^|]*\)|.*/\1/p' | head -n 1)
if [ -n "$altro_debian" ]; then
	echo "Su questo computer c'è già $altro_debian, della famiglia di Debian come Pixellino: i due sistemi" \
		"userebbero la stessa cartella di avvio, quindi Pixellino non si può installare accanto. Non è cambiato nulla."
	exit 10
fi

case " $efi_senza " in *" $scelta "*)
	disco=$(disco_di "$scelta")
	numero=$(numero_partizione "$scelta")
	if [ "$(proprieta "$scelta" ID_PART_ENTRY_SCHEME)" = dos ]; then tipo=ef; else tipo=$ESP_GPT; fi
	if sfdisk --part-type "$disco" "$numero" "$tipo" >/dev/null 2>&1; then
		registra "messo il tipo EFI a $scelta"
		udevadm settle 2>/dev/null
	else
		registra "non sono riuscito a mettere il tipo EFI a $scelta"
	fi ;;
esac
exit 0
