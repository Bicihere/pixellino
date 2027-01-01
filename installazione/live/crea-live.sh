#!/bin/sh
# Costruisce la chiavetta live di Pixellino (progetto-live.md): Debian 13 con Pixellino già installato, che
# parte dalla chiavetta (si prova senza installare) e si installa sul computer con Calamares. Senza i permessi
# di amministratore: mmdebstrap --mode=unshare costruisce il sistema in uno spazio isolato.
#
#     sh installazione/live/crea-live.sh versione-N     la chiavetta di una versione (etichetta git)
#     sh installazione/live/crea-live.sh --prova        di prova, con il commit attuale (HEAD)
#
# Servono mmdebstrap, uidmap, squashfs-tools-ng (tar2sqfs), debian-archive-keyring, xorriso e mtools, e
# internet (pacchetti di Debian, risorse di GCompris, voce di Pixellino).
#
# Lavora in $COSTRUZIONE (predefinita: costruzione-iso/ nella cartella del progetto, esclusa da git):
#   cache-apt/                       i pacchetti scaricati, riusati dalla costruzione successiva
#   pixellino-live-VERSIONE.iso      la chiavetta (VERSIONE = versione-N, oppure "prova")
set -eu
# La costruzione dura a lungo: gira da una copia, così si può modificare questo file nel frattempo (sh legge
# lo script un pezzo alla volta e si confonderebbe)
if [ -z "${CREA_LIVE_QUI:-}" ]; then
	CREA_LIVE_QUI=$(cd "$(dirname "$0")" && pwd)
	copia=$(mktemp)
	cp "$0" "$copia"
	export CREA_LIVE_QUI
	exec sh "$copia" "$@"
fi
rm -f "$0"

case "${1:-}" in
versione-[0-9]*) VERSIONE=$1; RIF=$1 ;;
--prova) VERSIONE=prova; RIF=HEAD ;;
*) sed -n '2,15p' "$CREA_LIVE_QUI/crea-live.sh" >&2; exit 2 ;;
esac
QUI=$CREA_LIVE_QUI
REPO=$(git -C "$QUI" rev-parse --show-toplevel)
COSTRUZIONE=${COSTRUZIONE:-$REPO/costruzione-iso}
USCITA=$COSTRUZIONE/pixellino-live-$VERSIONE.iso
CACHE=$COSTRUZIONE/cache-apt
SPECCHIO=${SPECCHIO:-http://deb.debian.org/debian}
REMOTO=https://github.com/Bicihere/pixellino.git

git -C "$REPO" rev-parse -q --verify "$RIF^{commit}" >/dev/null || { echo "Manca $RIF nel repository" >&2; exit 1; }
for programma in mmdebstrap tar2sqfs xorriso mkfs.fat mcopy; do
	command -v "$programma" >/dev/null || { echo "Manca il programma $programma" >&2; exit 1; }
done
mkdir -p "$COSTRUZIONE" "$CACHE"

LAVORO=$(mktemp -d)
trap 'chmod -R u+w "$LAVORO" 2>/dev/null; rm -rf "$LAVORO"' EXIT
ISO=$LAVORO/iso          # quello che finisce sulla chiavetta
FUORI=$LAVORO/fuori      # i file copiati fuori dall'immagine (kernel, avvio)
mkdir -p "$ISO/live" "$FUORI"

# --- Il progetto, alla versione indicata ------------------------------------------------------------
# Nell'immagine va il repository (per "Aggiorna il sistema"), come lo prepara la procedura guidata della
# chiavetta di oggi: clonato dal pacchetto, con l'indirizzo pubblico e l'etichetta della versione.
git -C "$REPO" bundle create -q "$LAVORO/sistema-bambini.bundle" "$RIF" $([ "$RIF" = HEAD ] && echo "--tags")
git -C "$REPO" archive "$RIF" installazione/live grafica/tema-grub grafica/splash.png | tar -x -C "$LAVORO"
L=$LAVORO/installazione/live
COMMIT=$(git -C "$REPO" rev-parse "$RIF^{commit}")

# --- Il sistema: Debian 13 con Pixellino ----------------------------------------------------------------
# I pacchetti in più rispetto a quelli che installa installa.sh: il kernel e l'avvio dalla chiavetta
# (live-boot), il firmware delle schede Wi-Fi, audio e video più comuni, l'italiano, quello che serve a
# Calamares per installare il caricatore (GRUB firmato per il Secure Boot, anche per i PC senza UEFI) e i
# file per avviare la chiavetta (isolinux).
PACCHETTI="linux-image-amd64 live-boot systemd-sysv sudo locales console-setup keyboard-configuration tzdata
ca-certificates git curl whiptail wpasupplicant network-manager
firmware-linux-free firmware-misc-nonfree firmware-iwlwifi firmware-realtek firmware-atheros firmware-brcm80211
firmware-sof-signed firmware-intel-graphics firmware-amd-graphics intel-microcode amd64-microcode
grub-efi-amd64-signed shim-signed grub-efi-amd64-bin grub-pc-bin grub2-common ucf efibootmgr
calamares rsync squashfs-tools util-linux-extra ntfs-3g dosfstools btrfs-progs zstd
isolinux syslinux-common"

# Nell'immagine: italiano, fuso orario, nome del computer, il repository e installa.sh. Poi si tolgono le
# cose che devono essere diverse su ogni computer (chiavi SSH, machine-id): le rifà il primo avvio.
cat >"$LAVORO/prepara-immagine.sh" <<FINE
set -eu
echo 'it_IT.UTF-8 UTF-8' >/etc/locale.gen
locale-gen
echo 'LANG=it_IT.UTF-8' >/etc/default/locale
ln -sf /usr/share/zoneinfo/Europe/Rome /etc/localtime
echo Europe/Rome >/etc/timezone
sed -i 's/^XKBLAYOUT=.*/XKBLAYOUT="it"/' /etc/default/keyboard
echo pixellino >/etc/hostname
printf '127.0.0.1\tlocalhost\n127.0.1.1\tpixellino\n::1\t\tlocalhost ip6-localhost ip6-loopback\n' >/etc/hosts
git clone -q /tmp/sistema-bambini.bundle /opt/sistema-bambini
git -C /opt/sistema-bambini remote set-url origin $REMOTO
git -C /opt/sistema-bambini checkout -q $COMMIT
rm /tmp/sistema-bambini.bundle
PIXELLINO_IMMAGINE=1 LANG=it_IT.UTF-8 sh /opt/sistema-bambini/sistema/installa.sh
# Calamares: le impostazioni e la grafica di Pixellino
mkdir -p /etc/calamares
cp -r /opt/sistema-bambini/installazione/live/calamares/. /etc/calamares/
# con i margini: allargato da Calamares, il logo senza margini toccava il bordo (prove sul portatile)
cp /opt/sistema-bambini/grafica/pixellino-logo-margini.png /etc/calamares/branding/pixellino/logo.png
cp /opt/sistema-bambini/grafica/pixellino-testa.png /etc/calamares/branding/pixellino/testa.png
cp /opt/sistema-bambini/grafica/pixellino.png /etc/calamares/branding/pixellino/pixellino.png
# La traduzione italiana di Calamares corretta (traduzione-calamares/: frasi mancanti in inglese, spazi
# sbagliati, quando togliere la chiavetta): Calamares la cerca in /usr/share/calamares/lang prima di usare
# quella che ha al suo interno. lrelease (qt6-l10n-tools) serve solo qui: poi si tolgono lui e quello che si è
# portato dietro (libclang, 73 MB).
dpkg-query -W -f '\${Package}\n' | sort >/tmp/pacchetti-prima
apt-get install -y -q --no-install-recommends qt6-l10n-tools
python3 /opt/sistema-bambini/installazione/live/traduzione-calamares/correggi.py /tmp/calamares_it_IT.ts
mkdir -p /usr/share/calamares/lang
/usr/lib/qt6/bin/lrelease -silent /tmp/calamares_it_IT.ts -qm /usr/share/calamares/lang/calamares_it_IT.qm
rm /tmp/calamares_it_IT.ts
dpkg-query -W -f '\${Package}\n' | sort | comm -13 /tmp/pacchetti-prima - | xargs apt-get purge -y -q
rm /tmp/pacchetti-prima
# Il pacchetto di GRUB giusto per il computer (UEFI o BIOS) lo installa dopo-calamares.sh, senza internet:
# i due si escludono a vicenda, quindi nell'immagine ci sono solo i loro file .deb
mkdir -p /var/cache/pixellino/grub
cd /var/cache/pixellino/grub && apt-get download -q grub-efi-amd64 grub-pc && cd /
rm -f /etc/ssh/ssh_host_*
: >/etc/machine-id
rm -f /var/lib/dbus/machine-id
# Il segno "già aggiornato" di systemd (ConditionNeedsUpdate): senza, a ogni avvio della chiavetta (e al primo
# dopo l'installazione) si rifanno la cache delle librerie, l'elenco dei dispositivi e il catalogo del
# registro, leggendo tutto dalla chiavetta compressa: più di due minuti con la schermata ferma (prove in QEMU
# con KVM, 30 dicembre). Qui sono già aggiornati.
ldconfig
systemd-hwdb update
journalctl --update-catalog
touch /etc/.updated /var/.updated
# Per la ISO, fuori dall'immagine (crea-live.sh li prende da /tmp/fuori): kernel, initrd e i file di avvio
mkdir -p /tmp/fuori
cp /boot/vmlinuz-* /tmp/fuori/vmlinuz
cp /boot/initrd.img-* /tmp/fuori/initrd.img
cp /usr/lib/shim/shimx64.efi.signed /usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed \
	/usr/lib/ISOLINUX/isolinux.bin /usr/lib/ISOLINUX/isohdpfx.bin /usr/share/grub/unicode.pf2 /tmp/fuori/
for f in ldlinux.c32 libcom32.c32 libutil.c32 vesamenu.c32; do cp /usr/lib/syslinux/modules/bios/\$f /tmp/fuori/; done
FINE

echo "Costruisco il sistema (la prima volta scarica circa 2 GB di pacchetti)..."
# shellcheck disable=SC2016 # $1 lo espande mmdebstrap, è la cartella dell'immagine
mmdebstrap --mode=unshare --variant=important \
	--keyring=/usr/share/keyrings/debian-archive-keyring.gpg \
	--components="main non-free-firmware" \
	--include="$(echo $PACCHETTI | tr ' ' ',')" \
	--skip=download/empty --skip=essential/unlink \
	--setup-hook='mkdir -p "$1"/var/cache/apt/archives/' \
	--setup-hook="sync-in $CACHE /var/cache/apt/archives/" \
	--customize-hook="copy-in $LAVORO/sistema-bambini.bundle $LAVORO/prepara-immagine.sh /tmp/" \
	--customize-hook='chroot "$1" sh /tmp/prepara-immagine.sh' \
	--customize-hook='rm "$1"/tmp/prepara-immagine.sh' \
	--customize-hook="sync-out /var/cache/apt/archives $CACHE" \
	--customize-hook="sync-out /tmp/fuori $FUORI" \
	--customize-hook='rm -rf "$1"/tmp/fuori' \
	trixie "$ISO/live/filesystem.squashfs" \
	"deb $SPECCHIO trixie main non-free-firmware" \
	"deb $SPECCHIO trixie-updates main non-free-firmware" \
	"deb http://security.debian.org/debian-security trixie-security main non-free-firmware"

mv "$FUORI/vmlinuz" "$ISO/live/vmlinuz"
mv "$FUORI/initrd.img" "$ISO/live/initrd.img"

# --- L'avvio della chiavetta: UEFI (shim e GRUB firmati da Debian) e BIOS (isolinux) -------------------
# Come la chiavetta di Debian: GRUB cerca la chiavetta con il file /.disk/id/IDENTITÀ e legge il menu in
# /boot/grub/grub.cfg; il tema è quello della chiavetta di oggi (grafica/tema-grub).
ID=$(cat /proc/sys/kernel/random/uuid)
mkdir -p "$ISO/.disk/id" "$ISO/boot/grub/x86_64-efi" "$ISO/boot/grub/theme/pixellino" "$ISO/isolinux"
: >"$ISO/.disk/id/$ID"
echo "Pixellino $VERSIONE (live) $(date +%Y-%m-%d)" >"$ISO/.disk/info"
cp "$L/grub.cfg" "$ISO/boot/grub/grub.cfg"
echo 'source /boot/grub/grub.cfg' >"$ISO/boot/grub/x86_64-efi/grub.cfg"
cp "$FUORI/unicode.pf2" "$ISO/boot/grub/font.pf2"
TEMA=$LAVORO/grafica/tema-grub
# Il menu della chiavetta live ha quattro voci (anche «Togli Pixellino dal computer»): nel riquadro del tema
# comune, pensato per tre, la quarta restava nascosta e si vedeva solo scorrendo (prova nella VM, 1° gennaio).
# Qui il riquadro parte un po' più in alto ed è più alto, fino al conto alla rovescia (70%).
sed -e '/^+ boot_menu {/,/^}/{s/^  top = 34%/  top = 29%/;s/^  height = 34%/  height = 40%/}' "$TEMA/theme-comune.txt" |
	cat - "$L/theme-live.txt" >"$ISO/boot/grub/theme/pixellino/theme.txt"
cp "$TEMA"/*.png "$TEMA"/*.pf2 "$ISO/boot/grub/theme/pixellino/"

# La partizione EFI dentro la ISO (efi.img): shim, GRUB e il segno per trovare la chiavetta
mkdir -p "$LAVORO/efi/EFI/boot" "$LAVORO/efi/EFI/debian"
cp "$FUORI/shimx64.efi.signed" "$LAVORO/efi/EFI/boot/bootx64.efi"
cp "$FUORI/gcdx64.efi.signed" "$LAVORO/efi/EFI/boot/grubx64.efi"
printf 'search --file --set=root /.disk/id/%s\nset prefix=($root)/boot/grub\nsource $prefix/${grub_cpu}-efi/grub.cfg\n' \
	"$ID" >"$LAVORO/efi/EFI/debian/grub.cfg"
EFI_IMG=$ISO/boot/grub/efi.img
mkfs.fat -C -n PIXELLINO "$EFI_IMG" 8192 >/dev/null      # 8 MB: shim e GRUB ne occupano meno di 4
mcopy -s -i "$EFI_IMG" "$LAVORO/efi/EFI" ::/

for f in isolinux.bin ldlinux.c32 libcom32.c32 libutil.c32 vesamenu.c32; do cp "$FUORI/$f" "$ISO/isolinux/"; done
cp "$L/isolinux.cfg" "$ISO/isolinux/isolinux.cfg"
cp "$LAVORO/grafica/splash.png" "$ISO/isolinux/splash.png"

# --- La cartella /pixellino, che si vede aprendo la chiavetta da un altro sistema: configura-menu-altro.sh
# con il tema accanto (il messaggio "Fatto, manca un passo!" della procedura guidata dice di lanciarlo da lì,
# sull'altro sistema, quando Pixellino non è riuscito ad aggiungersi al suo menu) e la guida
mkdir -p "$ISO/pixellino"
for f in configura-menu-altro.sh GUIDA.md; do
	git -C "$REPO" show "$RIF:installazione/$f" >"$ISO/pixellino/$f"
done
cp -r "$TEMA" "$ISO/pixellino/tema-grub"

# --- La ISO ibrida: si scrive così com'è su una chiavetta, parte con UEFI e con il BIOS ----------------
rm -f "$USCITA"
xorriso -as mkisofs -quiet -r -J -joliet-long -V PIXELLINO -o "$USCITA" \
	-isohybrid-mbr "$FUORI/isohdpfx.bin" \
	-b isolinux/isolinux.bin -c isolinux/boot.cat -no-emul-boot -boot-load-size 4 -boot-info-table \
	-eltorito-alt-boot -e boot/grub/efi.img -no-emul-boot -isohybrid-gpt-basdat \
	"$ISO"

echo
echo "Creata: $USCITA ($(du -h "$USCITA" | cut -f1))"
[ "$(stat -c %s "$USCITA")" -lt 2147483648 ] || echo "ATTENZIONE: più di 2 GiB, GitHub non la accetta in una release" >&2
sha256sum "$USCITA"
