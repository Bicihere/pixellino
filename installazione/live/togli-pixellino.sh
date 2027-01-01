#!/bin/sh
# Toglie Pixellino dal computer e rimette l'avvio di prima (versione-43). Si usa dalla chiavetta live, come
# root: lo lancia sistema/togli-pixellino (le finestre con le domande), con la voce «Togli Pixellino dal
# computer» del menu della chiavetta o dalla domanda «Pixellino è già installato» dell'installazione.
#
#     sh togli-pixellino.sh controlla     che cosa farebbe, senza cambiare niente
#     sh togli-pixellino.sh togli         lo fa
#
# Esito 0: sull'uscita, con "controlla" la spiegazione per la domanda, con "togli" quella finale (e nell'ultima
# riga "primo=NOME", il sistema che partirà). Esito 10: non si può togliere, il perché è sull'uscita, e non è
# cambiato nulla. Esito 1: un passo non è andato, che cosa è sull'uscita.
#
# Che cosa fa, in quest'ordine: dopo ogni passo il computer parte comunque, anche se il successivo non va.
# 1. Menu di avvio del PC (NVRAM, efibootmgr): via le voci che avviano EFI/debian (quella «Pixellino» e una
#    «debian» rimasta), e il sistema di sempre torna il primo: Windows, o il Linux con GRUB (Mint, Ubuntu...)
#    che aveva la riga «Pixellino» nel suo menu. Se la sua voce non c'è più (qualche firmware la perde), la
#    rifà. Il boot manager di Windows non si tocca: Pixellino non lo cambia.
# 2. La cartella EFI/debian nella partizione EFI (il GRUB di Pixellino), solo se è di Pixellino: il suo
#    grub.cfg cerca la partizione di Pixellino.
# 3. La partizione di Pixellino, e quella di swap delle installazioni prima della 42 se nessun altro sistema la
#    usa: cancellate, lo spazio resta libero (non partizionato). Prima la firma (wipefs), poi la partizione
#    (sfdisk), come Calamares: sulla chiavetta passano dalle protezioni (protezioni/), che non cancellano mai
#    Windows o un altro Linux.
# 4. Accanto a Mint, Ubuntu...: dal loro menu si tolgono i file di configura-menu-altro.sh e si rifà il menu
#    (update-grub dentro quel sistema, come avvio-accanto). Dopo il passo 3: con Pixellino ancora sul disco,
#    os-prober ci aggiungerebbe una voce «Debian».
# Non toglie niente se Pixellino è l'unico sistema (il computer non partirebbe più), se la chiavetta è partita
# in modalità BIOS o se Pixellino è installato in modalità BIOS (l'avvio andrebbe rifatto a mano: GUIDA.md).
#
# Le prove (test_live.py) sostituiscono riconosci.sh (PIXELLINO_RICONOSCI), efibootmgr e gli altri programmi
# (PATH), /sys (SYS) e il segno della chiavetta (PIXELLINO_LIVE).
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
. "${PIXELLINO_RICONOSCI:-$QUI/../riconosci.sh}"
LIVE=${PIXELLINO_LIVE:-/run/pixellino/live}
GIB=1073741824

registra() { logger -t pixellino "togli: $*" 2>/dev/null || true; echo "togli-pixellino: $*" >&2; }
minuscolo() { printf '%s' "$1" | tr 'A-Z' 'a-z'; }
# non_si_puo PERCHÉ: esito 10, niente è cambiato
non_si_puo() { registra "non si toglie: $*"; echo "$*"; exit 10; }

# partizione_con_uuid UUID: la partizione dei dischi interni con quell'UUID del filesystem
partizione_con_uuid() {
	[ -n "$1" ] || return 1
	for disco in $(dischi_interni); do
		for p in $(partizioni "$disco"); do
			if [ "$(minuscolo "$(proprieta "$p" ID_FS_UUID)")" = "$(minuscolo "$1")" ]; then
				echo "$p"
				return 0
			fi
		done
	done
	return 1
}

# gib PARTIZIONE...: quanto sono grandi in tutto, in GB (GiB, come Calamares), arrotondato
gib() {
	settori=0
	for p in "$@"; do
		s=$(cat "$SYS/block/$(basename "$(disco_di "$p")")/${p#/dev/}/size" 2>/dev/null || echo 0)
		settori=$((settori + s))
	done
	echo $(((settori * 512 + GIB / 2) / GIB))
}

# voci_che_puntano PARTUUID PERCORSO: i numeri delle voci del menu di avvio del PC che avviano un file sotto
# PERCORSO (in minuscolo, con \: "\efi\debian\") nella partizione EFI PARTUUID (una voce senza "HD(" vale per
# tutte). efibootmgr -v scrive "Boot0002* Pixellino	HD(1,GPT,362b...,0x800,0x32000)/\EFI\debian\shimx64.efi"
# (le versioni vecchie: ".../File(\EFI\debian\shimx64.efi)").
voci_che_puntano() {
	efibootmgr -v 2>/dev/null | tr 'A-Z' 'a-z' | grep '^boot[0-9a-f]\{4\}' | grep -F -- "$2" |
		while IFS= read -r riga; do
			case $riga in *"hd("*) case $riga in *",$1,"*) ;; *) continue ;; esac ;; esac
			echo "$riga" | cut -c5-8
		done
}

# nostra_debian PARTIZIONE-EFI: vero se la cartella EFI/debian è di Pixellino: il suo grub.cfg cerca una
# partizione di Pixellino, o una che non c'è più (rimasta da un Pixellino cancellato a mano)
nostra_debian() {
	c=$(mktemp -d)
	cerca=""
	if monta "$1" "$c"; then
		cerca=$(sed -n 's/^search\.fs_uuid \([^ ]*\) .*/\1/p' "$c/EFI/debian/grub.cfg" 2>/dev/null | head -n 1)
		smonta "$c"
	fi
	rmdir "$c"
	[ -n "$cerca" ] || return 1
	case " $(minuscolo "$PIX_UUID") " in *" $(minuscolo "$cerca") "*) return 0 ;; esac
	! partizione_con_uuid "$cerca" >/dev/null
}

# altri_nella_efi PARTIZIONE-EFI: i sistemi che hanno il caricatore in quella partizione EFI (altri_sistemi),
# con la partizione EFI in fondo: tipo|nome|cartella|caricatore|partizione|radice|partizione EFI
altri_nella_efi() {
	c=$(mktemp -d)
	if monta "$1" "$c"; then
		altri_sistemi "$c" "$(proprieta "$1" ID_FS_UUID)" | grep . | sed "s#\$#|$1#"
		smonta "$c"
	fi
	rmdir "$c"
}

# usata_da_altri UUID: vero se il fstab di un altro sistema Linux (non Pixellino) usa quell'UUID
usata_da_altri() {
	echo "$LINUX" | while IFS='|' read -r p sotto n id simili efi grub pix; do
		[ -n "$p" ] && [ "$pix" != si ] || continue
		c=$(mktemp -d)
		trovato=no
		if monta "$p" "$c"; then
			grep -qi "^UUID=$1[[:space:]]" "$c/$sotto/etc/fstab" 2>/dev/null && trovato=si
			smonta "$c"
		fi
		rmdir "$c"
		[ "$trovato" = si ] && echo si && break
	done | grep -q si
}

# trova: che cosa c'è sul computer. Se non si può togliere, esce con 10 (non_si_puo).
#   PIX: le partizioni di Pixellino; PIX_UUID: i loro UUID; SWAP: le partizioni di swap da togliere;
#   ESP: la partizione EFI di Pixellino; NOSTRA_DEBIAN: "si" se EFI/debian è di Pixellino;
#   ALTRI: gli altri sistemi (altri_nella_efi); PRIMO: quello che torna il primo all'accensione.
trova() {
	[ -e "$LIVE" ] || non_si_puo "Pixellino si toglie solo dalla sua chiavetta: riavvia il computer dalla chiavetta e scegli «Togli Pixellino dal computer»."
	if pgrep -x calamares >/dev/null 2>&1; then
		non_si_puo "L'installazione è aperta: chiudila, poi riprova."
	fi
	LINUX=$(sistemi_linux)
	PIX="" PIX_UUID="" ESP_UUID="" SWAP_UUID=""
	for riga in $(echo "$LINUX" | awk -F'|' '$8 == "si" { print $1 "|" $2 "|" $6 }'); do
		p=${riga%%|*}
		resto=${riga#*|}
		sotto=${resto%%|*}
		efi=${resto#*|}
		PIX="$PIX $p"
		PIX_UUID="$PIX_UUID $(proprieta "$p" ID_FS_UUID)"
		[ -n "$ESP_UUID" ] || ESP_UUID=$efi
		c=$(mktemp -d)
		if monta "$p" "$c"; then
			SWAP_UUID="$SWAP_UUID $(sed -n 's/^UUID=\([^[:space:]]*\)[[:space:]][[:space:]]*[^[:space:]]*[[:space:]][[:space:]]*swap[[:space:]].*/\1/p' "$c/$sotto/etc/fstab" 2>/dev/null | tr '\n' ' ')"
			smonta "$c"
		fi
		rmdir "$c"
	done
	PIX=${PIX# }
	[ -n "$PIX" ] || non_si_puo "Pixellino non è installato su questo computer: non l'ho trovato sui suoi dischi. Non è cambiato nulla."
	registra "Pixellino in: $PIX"

	SWAP=""
	for u in $SWAP_UUID; do
		s=$(partizione_con_uuid "$u") || continue
		[ "$(proprieta "$s" ID_FS_TYPE)" = swap ] || continue
		if usata_da_altri "$u"; then
			registra "swap $s usata anche da un altro sistema: resta"
			continue
		fi
		SWAP="$SWAP $s"
	done
	SWAP=${SWAP# }

	ESP=$(partizione_con_uuid "$ESP_UUID") || ESP=""
	if [ ! -d "$SYS/firmware/efi" ]; then
		[ -n "$ESP" ] && non_si_puo "La chiavetta è partita nel modo sbagliato («BIOS» o «Legacy»), ma Pixellino è installato in modalità UEFI. Spegni il computer, riaccendilo dal menu di avvio del PC (F12, F11, F8 o Esc) e scegli la voce della chiavetta con «UEFI» nel nome."
		non_si_puo "Su questo computer Pixellino si avvia in modalità BIOS (un computer di qualche anno fa): qui l'avvio va rimesso a posto a mano, quindi non lo tolgo da solo. La guida di Pixellino spiega come fare (Togliere Pixellino). Non è cambiato nulla."
	fi
	efibootmgr >/dev/null 2>&1 || non_si_puo "Non riesco a leggere il menu di avvio del computer (efibootmgr), quindi non tolgo niente. Non è cambiato nulla."

	NOSTRA_DEBIAN=no
	[ -n "$ESP" ] && nostra_debian "$ESP" && NOSTRA_DEBIAN=si
	ALTRI=""
	[ -n "$ESP" ] && ALTRI=$(altri_nella_efi "$ESP")
	if [ -z "$ALTRI" ]; then
		# Pixellino da solo sul suo disco (Calamares: «Cancellare disco»), l'altro sistema su un altro disco
		for disco in $(dischi_interni); do
			for p in $(partizioni "$disco"); do
				[ "$p" != "$ESP" ] || continue
				case $(tipo_efi "$p") in si | senza) ;; *) continue ;; esac
				ALTRI=$(altri_nella_efi "$p")
				[ -z "$ALTRI" ] || break 2
			done
		done
	fi
	[ -n "$ALTRI" ] || non_si_puo "Pixellino è l'unico sistema di questo computer: se lo togliessi, il computer non partirebbe più. Per mettere un altro sistema al posto di Pixellino basta installarlo scegliendo di usare tutto il disco. Non è cambiato nulla."
	PRIMO=$(echo "$ALTRI" | grep '^grub|' | head -n 1)
	[ -n "$PRIMO" ] || PRIMO=$(echo "$ALTRI" | grep '^windows|' | head -n 1)
	[ -n "$PRIMO" ] || PRIMO=$(echo "$ALTRI" | head -n 1)
	registra "partizione EFI ${ESP:-?} (EFI/debian di Pixellino: $NOSTRA_DEBIAN), swap: ${SWAP:--}, primo: $PRIMO"
	echo "$ALTRI" | sed 's/^/togli-pixellino:   /' >&2
}

campo() { echo "$1" | cut -d'|' -f"$2"; }

# spiega: la spiegazione per la domanda (con "controlla")
spiega() {
	nomi=$(echo "$ALTRI" | elenco_nomi)
	primo=$(campo "$PRIMO" 2)
	gb=$(gib $PIX $SWAP)
	quale="sulla partizione $(echo "$PIX" | sed 's/ /, /g')"
	[ -z "$SWAP" ] || quale="$quale (e la sua partizione di swap, $(echo "$SWAP" | sed 's/ /, /g'))"
	echo "Pixellino è $quale, $gb GB. Sul computer c'è anche $nomi."
	echo
	echo "Togliendolo:"
	echo "• si cancella la partizione di Pixellino, con i giochi salvati, i tempi e le password: non si può tornare indietro;"
	if [ "$(campo "$PRIMO" 1)" = grub ]; then
		echo "• all'accensione torna il menu di $primo, senza la riga «Pixellino»;"
	else
		echo "• all'accensione parte di nuovo $primo, come prima di Pixellino;"
	fi
	echo "• i $gb GB diventano spazio libero sul disco, che puoi ridare a $primo."
	echo
	case $nomi in
		*" e "*) echo "$nomi restano come sono, con i loro file." ;;
		*) echo "$nomi e i suoi file restano come sono." ;;
	esac
}

# --- Il lavoro ---------------------------------------------------------------------------------------------

MONTATE=""
pulisci() {
	for m in $MONTATE; do
		umount -R "$m" 2>/dev/null || umount -l "$m" 2>/dev/null
		rmdir "$m" 2>/dev/null
	done
}
trap pulisci EXIT
# ferma COSA: esito 1, con quello che è già stato fatto e che cosa resta da fare
FATTO=""
ferma() {
	registra "fermato: $1"
	echo "Mi sono fermato: $1"
	[ -z "$FATTO" ] || echo "Già fatto:$FATTO."
	exit 1
}

# 1. Il menu di avvio del PC
avvio() {
	if [ -n "$ESP" ]; then
		pu=$(minuscolo "$(proprieta "$ESP" ID_PART_ENTRY_UUID)")
		for n in $(voci_che_puntano "$pu" '\efi\debian\'); do
			registra "tolgo la voce Boot$n del menu di avvio del PC"
			efibootmgr -q -b "$n" -B || ferma "non riesco a togliere la voce di Pixellino dal menu di avvio del computer. Non è cambiato nulla."
		done
	fi
	nome=$(campo "$PRIMO" 2)
	file=$(campo "$PRIMO" 4)
	sua=$(campo "$PRIMO" 7)
	percorso=$(printf '%s' "$file" | tr '/' '\\')
	pu=$(minuscolo "$(proprieta "$sua" ID_PART_ENTRY_UUID)")
	voce=$(voci_che_puntano "$pu" "$(minuscolo "$percorso")" | head -n 1)
	[ -n "$voce" ] || voce=$(voci_che_puntano "$pu" "$(minuscolo "\\EFI\\$(campo "$PRIMO" 3)\\")" | head -n 1)
	if [ -z "$voce" ]; then
		registra "$nome non ha una voce nel menu di avvio del PC: la rifaccio ($percorso)"
		efibootmgr -q -c -d "$(disco_di "$sua")" -p "$(numero_partizione "$sua")" -L "$nome" -l "$percorso" ||
			ferma "non riesco a rimettere $nome nel menu di avvio del computer."
		voce=$(voci_che_puntano "$pu" "$(minuscolo "$percorso")" | head -n 1)
	fi
	[ -n "$voce" ] || ferma "non trovo $nome nel menu di avvio del computer."
	ordine=$(efibootmgr | sed -n 's/^BootOrder: //p')
	# senza le voci tolte (se il firmware le avesse lasciate nell'ordine)
	esistenti=$(efibootmgr | sed -n 's/^Boot\([0-9A-Fa-f]\{4\}\).*/\1/p' | tr 'a-f' 'A-F')
	resto=$(echo "$ordine" | tr , '\n' | tr 'a-f' 'A-F' | grep -v -i -x "$voce" | grep -x -F "$esistenti" | paste -s -d , -)
	efibootmgr -q -o "$voce${resto:+,$resto}" || ferma "non riesco a mettere $nome per primo nel menu di avvio del computer."
	registra "ordine di avvio: $ordine -> $voce${resto:+,$resto}"
	FATTO="$FATTO all'accensione parte $nome"
}

# 2. La cartella EFI/debian
cartella_efi() {
	[ -n "$ESP" ] && [ "$NOSTRA_DEBIAN" = si ] || { registra "EFI/debian: non è di Pixellino, resta"; return 0; }
	E=$(mktemp -d)
	MONTATE="$E $MONTATE"
	mount "$ESP" "$E" || ferma "non riesco ad aprire la partizione EFI ($ESP)."
	if [ -d "$E/EFI/debian" ]; then
		rm -rf "$E/EFI/debian" || ferma "non riesco a togliere la cartella di avvio di Pixellino (EFI/debian)."
		registra "tolta EFI/debian da $ESP"
	fi
	sync
	umount "$E" || umount -l "$E"
	rmdir "$E"
	MONTATE=${MONTATE#"$E "}
}

# 3. Le partizioni: dalla più alta (con le partizioni logiche dei dischi MBR i numeri dopo scalerebbero)
partizioni_via() {
	for p in $PIX $SWAP; do
		echo "$(numero_partizione "$p") $p"
	done | sort -rn | while read -r n p; do
		d=$(disco_di "$p")
		swapoff "$p" 2>/dev/null
		umount "$p" 2>/dev/null
		case " $PIX " in
			*" $p "*)   # di nuovo: dentro c'è Pixellino?
				c=$(mktemp -d)
				ok=no
				if monta "$p" "$c"; then
					s=$(radice_in "$c") && [ -d "$c/$s/opt/sistema-bambini" ] && ok=si
					smonta "$c"
				fi
				rmdir "$c"
				[ "$ok" = si ] || { echo "$p non sembra più Pixellino"; exit 1; } ;;
			*) [ "$(proprieta "$p" ID_FS_TYPE)" = swap ] || { echo "$p non è più una partizione di swap"; exit 1; } ;;
		esac
		wipefs -q -a "$p" >&2 || { echo "wipefs $p"; exit 1; }
		sfdisk -q --force --delete "$d" "$n" >&2 || { echo "sfdisk --delete $d $n"; exit 1; }
		registra "cancellata $p"
	done
}
# 4. Il menu di Mint, Ubuntu...: via la riga «Pixellino»
MENU_NON_FATTO=""
menu_altro() {
	echo "$ALTRI" | grep '^grub|' | while IFS='|' read -r tipo nome cartella file p sotto esp; do
		[ -n "$p" ] || continue
		M=$(mktemp -d)
		if ! mount "$p" "$M"; then
			rmdir "$M"
			echo "$nome"
			continue
		fi
		R="$M/$sotto"
		if [ -e "$R/etc/grub.d/09_pixellino" ] || [ -e "$R/etc/default/grub.d/90_pixellino.cfg" ] ||
			[ -e "$R/etc/grub.d/15_pixellino" ] || [ -e "$R/etc/grub.d/45_giochi" ] || [ -e "$R/etc/grub.d/15_giochi" ]; then
			rm -f "$R/etc/grub.d/09_pixellino" "$R/etc/grub.d/15_pixellino" "$R/etc/default/grub.d/90_pixellino.cfg" \
				"$R/etc/grub.d/45_giochi" "$R/etc/grub.d/15_giochi" "$R/etc/default/grub.d/90_giochi.cfg"
			ok=si
			for d in dev proc sys run; do mount --rbind "/$d" "$R/$d" && mount --make-rslave "$R/$d" || ok=no; done
			if awk '$2 == "/boot" {f=1} END {exit !f}' "$R/etc/fstab"; then chroot "$R" mount /boot || ok=no; fi
			if [ "$ok" = si ]; then
				rm -rf "$R/boot/grub/themes/pixellino"
				lingua=$(sed -n 's/^LANG=//p' "$R/etc/default/locale" 2>/dev/null | tr -d '"' | head -n 1)
				chroot "$R" env LANG="${lingua:-C.UTF-8}" update-grub >&2 || ok=no
				titolo=/usr/share/ubuntu-system-adjustments/systemd/adjust-grub-title
				if [ -f "$R$titolo" ] && [ -x "$R/usr/bin/python3" ]; then chroot "$R" python3 "$titolo" >&2 || true; fi
			fi
			umount "$R/boot" 2>/dev/null
			for d in run sys proc dev; do umount -R "$R/$d" 2>/dev/null; done
			if [ "$ok" = si ]; then registra "menu di $nome senza Pixellino"; else echo "$nome"; fi
		fi
		umount "$M" || umount -l "$M"
		rmdir "$M"
	done
}

# finale: la spiegazione dopo (con "togli")
finale() {
	primo=$(campo "$PRIMO" 2)
	echo "Pixellino è stato tolto: all'accensione parte $primo."
	echo
	echo "I $GB GB di Pixellino ora sono spazio libero sul disco."
	if [ "$(campo "$PRIMO" 1)" = windows ]; then
		echo "Per ridarli a Windows: in Windows tocca con il tasto destro il pulsante Start, scegli «Gestione disco», poi tocca con il tasto destro il disco (C:) e scegli «Estendi volume»."
	else
		echo "Per ridarli a $primo allarga la sua partizione nello spazio libero, per esempio con il programma GParted."
	fi
	if [ -n "$MENU_NON_FATTO" ]; then
		echo
		echo "Nel menu di $MENU_NON_FATTO può essere rimasta la riga «Pixellino», che non parte più. Per toglierla, su $MENU_NON_FATTO apri il terminale e scrivi:"
		echo "sudo rm -f /etc/grub.d/09_pixellino /etc/default/grub.d/90_pixellino.cfg && sudo update-grub"
	fi
	echo "primo=$primo"
}

case "${1:-}" in
controlla)
	trova
	spiega ;;
togli)
	trova
	GB=$(gib $PIX $SWAP)
	avvio
	cartella_efi
	FATTO="$FATTO, la cartella di avvio di Pixellino è tolta"
	errore=$(partizioni_via) || ferma "non riesco a cancellare la partizione di Pixellino ($errore). Puoi cancellarla da $(campo "$PRIMO" 2)."
	udevadm settle 2>/dev/null
	FATTO="$FATTO, la partizione di Pixellino è cancellata"
	MENU_NON_FATTO=$(menu_altro | head -n 1)
	registra "fatto"
	finale ;;
*)
	sed -n '5,6p' "$0" >&2
	exit 2 ;;
esac
