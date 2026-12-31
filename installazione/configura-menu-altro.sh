#!/bin/sh
# Menu di avvio di un sistema della famiglia Debian/Ubuntu con GRUB (Linux Mint, Ubuntu, Zorin...) con la voce
# "Pixellino". Si esegue dentro quel sistema, come root:
# - lo lancia da solo Pixellino alla fine del primo avvio (avvio-accanto, con chroot nella sua partizione);
# - se lì non riesce (per esempio un sistema cifrato), lo si lancia a mano sull'altro sistema dalla cartella
#   "pixellino" della chiavetta:   sudo sh configura-menu-altro.sh
# NOMI (facoltativo): i nomi dei sistemi per il sottotitolo del menu ("Linux Mint e Windows"); se manca, il
# nome di questo sistema.
#
# Cosa fa:
# - voce "Pixellino" come prima riga, prima delle voci del sistema. Passa dal caricatore firmato di Debian nella
#   partizione EFI (shimx64.efi): funziona con il Secure Boot e resta valida quando Pixellino aggiorna il
#   kernel;
# - menu sempre visibile per 10 secondi, con il sistema (la seconda riga) già selezionato, con il tema
#   dell'accensione (tema-grub/theme-avvio.txt, nella cartella tema-grub accanto a questo script): fondo
#   scuro e neutro, perché è il menu di tutto il computer, e solo la riga di Pixellino colorata;
# - toglie la voce "Debian ... (su /dev/...)" che os-prober del sistema aggiunge da solo: avvierebbe il kernel
#   di Debian con il GRUB dell'altro sistema, che con il Secure Boot lo rifiuta ("bad shim lock signature").
# I file restano nel sistema: i suoi aggiornamenti li conservano e rigenerano il menu con loro.
# Si può rilanciare senza danni. Per togliere tutto:
#     sudo rm -rf /etc/grub.d/09_pixellino /etc/grub.d/15_pixellino /etc/default/grub.d/90_pixellino.cfg /boot/grub/themes/pixellino
#     sudo update-grub
set -eu

[ "$(id -u)" = 0 ] || { echo "Va lanciato con sudo:  sudo sh $0"; exit 1; }
[ -d /sys/firmware/efi ] || { echo "Questo computer non è avviato in modalità UEFI: lo script non serve."; exit 1; }
QUI=$(cd "$(dirname "$0")" && pwd)
NOMI=${NOMI:-$(. /etc/os-release && echo "$NAME")}
NOMI=$(printf '%s' "$NOMI" | tr -d '|&\\"$`')       # per sed e per le virgolette del tema

caricatore=""
for file in shimx64.efi grubx64.efi; do
	if [ -e "/boot/efi/EFI/debian/$file" ]; then
		caricatore="/EFI/debian/$file"
		break
	fi
done
[ -n "$caricatore" ] || { echo "Non trovo Pixellino (/boot/efi/EFI/debian): è installato?"; exit 1; }
partizione=$(findmnt -n -o UUID /boot/efi)
[ -n "$partizione" ] || { echo "Non trovo la partizione EFI montata in /boot/efi."; exit 1; }

# La voce che os-prober creerebbe per Pixellino: GRUB la riconosce come UUID@dispositivo del suo disco di
# sistema. L'UUID è scritto nel grub.cfg di Debian nella partizione EFI.
salta=""
uuid=$(sed -n 's/^search\.fs_uuid \([^ ]*\) .*/\1/p' /boot/efi/EFI/debian/grub.cfg 2>/dev/null | head -1)
dispositivo=$( [ -n "$uuid" ] && blkid -U "$uuid" 2>/dev/null || true)
if [ -n "$dispositivo" ]; then
	# Le versioni recenti di GRUB vogliono solo l'UUID (la forma UUID@dispositivo la dicono "deprecated" e ne
	# ignorano la seconda parte); quelle meno recenti riconoscono solo UUID@dispositivo
	if grep -qs 'deprecated.*@/dev' /etc/grub.d/30_os-prober; then
		salta="$uuid"
	else
		salta="$uuid@$dispositivo"
	fi
else
	echo "Attenzione: non trovo il disco di Pixellino; il menu potrebbe mostrare anche una voce \"Debian\"" >&2
	echo "che non parte: usa sempre \"Pixellino\"." >&2
fi

# Tema dell'accensione: la riga di Pixellino, le cornici e i caratteri
TEMA=/boot/grub/themes/pixellino
if [ -f "$QUI/tema-grub/theme-avvio.txt" ]; then
	rm -rf /boot/grub/themes/pixellino   # i file delle versioni precedenti (lo sfondo con il paesaggio)
	install -d -m 755 "$TEMA"
	sed "s|Linux Mint: il computer di sempre|$NOMI: il computer di sempre|" "$QUI/tema-grub/theme-avvio.txt" >"$TEMA/theme.txt"
	chmod 644 "$TEMA/theme.txt"
	install -m 644 "$QUI"/tema-grub/riga-pixellino.png "$QUI"/tema-grub/cornice_*.png "$QUI"/tema-grub/scelta_*.png \
		"$QUI"/tema-grub/*.pf2 "$TEMA/"
	riga_tema="GRUB_THEME=$TEMA/theme.txt"
else
	echo "Attenzione: manca la cartella tema-grub accanto allo script: menu senza il tema di Pixellino" >&2
	riga_tema=""
fi

# Versioni precedenti: voce "Giochi", poi "Pixellino" dopo le voci del sistema
rm -f /etc/grub.d/45_giochi /etc/grub.d/15_giochi /etc/default/grub.d/90_giochi.cfg /etc/grub.d/15_pixellino

# 09: prima di 10_linux (le voci del sistema). Il tema mette la riga colorata dietro la prima voce.
cat >/etc/grub.d/09_pixellino <<FINE
#!/bin/sh
exec tail -n +3 \$0
# Voce aggiunta da configura-menu-altro.sh (Pixellino): avvia il caricatore di Pixellino (Debian).
# Il fondo della console è quello del tema (theme-avvio.txt): quando parte un sistema niente riquadro nero.
background_color "#1b1c22"
menuentry "Pixellino" {
	insmod part_gpt
	insmod fat
	insmod chain
	search --no-floppy --fs-uuid --set=root $partizione
	chainloader $caricatore
}
FINE
chmod 755 /etc/grub.d/09_pixellino

install -d -m 755 /etc/default/grub.d
cat >/etc/default/grub.d/90_pixellino.cfg <<FINE
# Aggiunto da configura-menu-altro.sh (Pixellino): menu di avvio sempre visibile per 10 secondi, con il
# tema dell'accensione, e niente voce di os-prober per Pixellino (con il Secure Boot non parte: si usa la
# voce "Pixellino"). GRUB_TERMINAL vuoto: se fosse "console" (le immagini cloud di Ubuntu) il menu sarebbe
# solo testo, senza tema. La prima voce è Pixellino: si parte dal sistema di sempre, la seconda (GRUB_DEFAULT
# conta da 0).
GRUB_DEFAULT=1
GRUB_TIMEOUT_STYLE=menu
GRUB_TIMEOUT=10
GRUB_TERMINAL=
GRUB_TERMINAL_OUTPUT=gfxterm
$riga_tema
GRUB_OS_PROBER_SKIP_LIST="\${GRUB_OS_PROBER_SKIP_LIST:-} $salta"
FINE

update-grub
# Mint rimette il suo nome nelle voci del menu dopo update-grub (all'avvio lo fa da solo comunque)
titolo=/usr/share/ubuntu-system-adjustments/systemd/adjust-grub-title
if [ -x "$(command -v python3)" ] && [ -f "$titolo" ]; then
	python3 "$titolo" || true
fi
echo
echo "Fatto: al prossimo avvio il menu mostrerà \"Pixellino\" come prima riga, prima di $NOMI."
