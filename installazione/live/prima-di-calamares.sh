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
# - Le protezioni dei dischi (protezioni/): ntfsinfo e ntfsresize (Windows), dumpe2fs e resize2fs (Linux con
#   ext2/3/4) lasciano all'altro sistema almeno 10 GB liberi e danno a Pixellino al massimo 20 GB (limiti.sh);
#   wipefs e sfdisk non cancellano la partizione di un altro sistema. Solo nella chiavetta, in memoria:
#   Calamares copia sul disco l'immagine com'è, senza di loro.
# - Accanto a Windows, l'orologio del PC letto in ora locale (Windows lo tiene così).
# - Un Pixellino già installato (per esempio ripartiti dalla chiavetta dopo l'installazione, senza toglierla):
#   esito 11 e una spiegazione, così installa-pixellino chiede se reinstallare. Con PIXELLINO_REINSTALLA=1 (la
#   risposta è sì) si va avanti.
# Esito 0: si può installare. Esito 10: non si può, e il perché è scritto sull'uscita (per la finestra).
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
. "$QUI/../riconosci.sh"
registra() { logger -t pixellino "$*" 2>/dev/null || true; }

# proteggi PROGRAMMA: mette protezioni/NOME al posto del programma vero, che diventa PROGRAMMA.vero
proteggi() {
	[ -e "$1.vero" ] || mv "$1" "$1.vero" || return 1
	install -m 755 "$QUI/protezioni/${1##*/}" "$1" && registra "protezione: $1"
}
if [ -e /run/pixellino/live ]; then
	proteggi /usr/bin/ntfsinfo
	proteggi /usr/sbin/ntfsresize
	proteggi /usr/sbin/dumpe2fs
	proteggi /usr/sbin/resize2fs
	proteggi /usr/sbin/sfdisk
	proteggi /usr/sbin/wipefs
fi

if [ "${PIXELLINO_REINSTALLA:-}" != 1 ]; then
	gia=$(sistemi_linux | awk -F'|' '$8 == "si" { print $1; exit }')
	if [ -n "$gia" ]; then
		registra "Pixellino già installato in $gia"
		echo "Pixellino è già installato su questo computer (partizione $gia). Se il computer è ripartito dalla" \
			"chiavetta per sbaglio, toglila e riavvia: parte il Pixellino installato." \
			"Per installarlo di nuovo da capo, nella pagina «Partizioni» scegli «Sostituire una partizione» e tocca" \
			"$gia (Calamares la chiama «Debian GNU/Linux»): giochi, tempi e password ricominciano da zero."
		exit 11
	fi
fi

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

# Windows tiene l'orologio del PC in ora locale, la chiavetta lo leggeva come UTC: un'ora avanti, e date nel
# futuro nei registri del sistema installato (seconda prova sul portatile). Dopo l'installazione l'ora la
# sistema avvio-accanto (adjtime LOCAL).
# Senza hwclock: nelle VM (e in qualche PC) "hwclock --hctosys" si blocca aspettando l'orologio ("select() to
# /dev/rtc0 timed out"). L'ora del PC come l'ha letta il kernel (come se fosse UTC) è in since_epoch: quelle ore e
# quei minuti sono l'ora locale, e date -s li prende così. Rifarlo dà lo stesso risultato.
if echo "$sistemi" | grep -q '^windows|' && [ -e /run/pixellino/live ]; then
	pc=$(cat /sys/class/rtc/rtc0/since_epoch 2>/dev/null)
	if [ -n "$pc" ] && ora=$(date -u -d "@$pc" '+%Y-%m-%d %H:%M:%S') && date -s "$ora" >/dev/null 2>&1; then
		registra "orologio del PC letto in ora locale (Windows): $ora"
	fi
fi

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
