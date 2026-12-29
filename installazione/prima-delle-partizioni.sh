#!/bin/sh
# Lanciato dall'installatore di Debian subito prima delle partizioni (partman/early_command, nel preseed),
# prima che l'installatore legga i dischi. La chiavetta è in /cdrom. Guarda cosa c'è già sul computer e:
# - se la chiavetta è partita in modalità BIOS su un computer UEFI: si ferma, con un messaggio chiaro
#   (altrimenti la ricetta delle partizioni fallisce con "Nessun file system di root", che non dice perché);
# - se c'è già un altro Debian (non Pixellino), o un derivato che usa EFI/debian (LMDE, MX...): si ferma
#   (Pixellino userebbe la sua stessa cartella EFI);
# - mostra l'avviso sui rischi dell'installazione e consiglia una copia dei dati (solo Continua);
# - se la partizione EFI dell'altro sistema non ha il suo tipo: glielo mette, così l'installatore la riusa
#   invece di crearne una seconda (PC fisso, 24 dicembre);
# - nel menu "Metodo di partizionamento" mette per prima la voce "Installa Pixellino accanto a ...", che usa
#   lo spazio libero più grande del disco dell'altro sistema (mai una chiavetta), e toglie le voci che
#   cancellerebbero l'altro sistema ("usa l'intero disco", anche con LVM) o sceglierebbero lo spazio sulla
#   chiavetta.
# Le scelte per il menu sono in /var/lib/pixellino (le legge partman-pixellino/choices).
# Su un computer senza altri sistemi non cambia nulla.
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
STATO=/var/lib/pixellino
. "$QUI/riconosci.sh"

registra() { logger -t pixellino "$*" 2>/dev/null || echo "pixellino: $*" >&2; }

# Le finestre dell'installatore: i testi sono in messaggi.templates
debconf-loadtemplate pixellino "$QUI/messaggi.templates"
. /usr/share/debconf/confmodule

# ferma MESSAGGIO [NOME]: mostra il messaggio e spegne il computer (o lo riavvia, per la modalità BIOS)
ferma() {
	registra "mi fermo: $1 ${2:-}"
	db_subst "pixellino/$1" NOME "${2:-}"
	db_fset "pixellino/$1" seen false
	db_input critical "pixellino/$1" || true
	db_go || true
	if [ "$1" = avvio-bios ]; then reboot; else poweroff; fi
	exit 1
}

for m in vfat nls_cp437 nls_ascii nls_utf8 ext4 btrfs xfs; do modprobe -q "$m" 2>/dev/null; done
mkdir -p "$STATO"

# --- Le partizioni EFI dei dischi interni -------------------------------------------------------------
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
	# Un computer con la partizione EFI di un altro sistema si avvia in UEFI: la chiavetta è partita nel
	# modo sbagliato. Senza partizioni EFI (un computer vecchio, solo BIOS) si va avanti come prima.
	[ -n "$efi_si$efi_senza" ] && ferma avvio-bios
	exit 0
fi

# --- La partizione EFI da usare: quella con altri sistemi -----------------------------------------------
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
[ -n "$scelta" ] || { registra "nessun altro sistema: menu delle partizioni normale"; exit 0; }
registra "partizione EFI $scelta, sistemi: $(echo "$sistemi" | tr '\n' ';')"

altro_debian=$(echo "$sistemi" | sed -n 's/^debian|\([^|]*\)|.*/\1/p' | head -n 1)
[ -n "$altro_debian" ] && ferma altro-debian "$altro_debian"

disco=$(disco_di "$scelta")
nomi=$(echo "$sistemi" | elenco_nomi)

# --- L'avviso sui rischi, prima di cambiare qualsiasi cosa sul disco (solo Continua, non ferma nulla) ------
db_subst pixellino/avviso NOME "$nomi"
db_fset pixellino/avviso seen false
db_input critical pixellino/avviso || true
db_go || true
registra "avviso sui rischi mostrato"

# --- Il tipo della partizione EFI, se manca ------------------------------------------------------------
case " $efi_senza " in *" $scelta "*)
	numero=$(numero_partizione "$scelta")
	anna-install fdisk-udeb 2>/dev/null
	if [ "$(proprieta "$scelta" ID_PART_ENTRY_SCHEME)" = dos ]; then tipo=ef; else tipo=$ESP_GPT; fi
	if sfdisk --part-type "$disco" "$numero" "$tipo"; then
		registra "messo il tipo EFI a $scelta"
		udevadm settle 2>/dev/null
	else
		registra "non sono riuscito a mettere il tipo EFI a $scelta"
	fi ;;
esac

# --- Il menu delle partizioni ----------------------------------------------------------------------------
echo "$disco" >"$STATO/disco"
echo "$nomi" >"$STATO/nomi"
MENU=/lib/partman/automatically_partition
if [ -d "$MENU" ]; then
	# Restano solo la voce di Pixellino e "Manuale": le altre (anche quelle con LVM) usano l'intero disco o lo
	# spazio libero più grande, che può essere su una chiavetta
	for voce in "$MENU"/*; do
		[ -d "$voce" ] || continue
		case ${voce##*/} in *custom) ;; *) rm -rf "$voce" ;; esac
	done
	mkdir "$MENU/10pixellino"
	install -m 755 "$QUI/partman-pixellino/choices" "$QUI/partman-pixellino/do_option" "$MENU/10pixellino/"
	registra "menu delle partizioni: accanto a $nomi sul disco $disco"
else
	registra "manca $MENU: menu delle partizioni normale"
fi
exit 0
