#!/bin/sh
# Costruisce la chiavetta di installazione di Pixellino: l'installatore ufficiale di Debian 13 (netinst) con
# le risposte (preseed.cfg), la grafica di Pixellino (menu della chiavetta, striscia dell'installatore) e il
# repository alla versione indicata. Niente chiavi: giochi e aggiornamenti si scaricano dal repository pubblico.
#
#     sh installazione/crea-iso.sh versione-N
#
# Serve xorriso. Cerca in $COSTRUZIONE (predefinita: costruzione-iso/ nella cartella del progetto, esclusa da
# git con .gitignore):
#   debian-13.8.0-amd64-netinst.iso   l'installatore ufficiale (o un altro con ISO=...)
#
# Scrive $COSTRUZIONE/pixellino-versione-N.iso, da allegare alla release "versione-N" su GitHub (non va
# nel repository: è grande).
# Attenzione: "git clean -x" cancellerebbe anche costruzione-iso/ (è una cartella ignorata).
set -eu

VERSIONE=${1:-}
case "$VERSIONE" in versione-[0-9]*) ;; *) sed -n '2,13p' "$0" >&2; exit 2 ;; esac
REPO=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
COSTRUZIONE=${COSTRUZIONE:-$REPO/costruzione-iso}
ISO=${ISO:-$COSTRUZIONE/debian-13.8.0-amd64-netinst.iso}
USCITA=$COSTRUZIONE/pixellino-$VERSIONE.iso

git -C "$REPO" rev-parse -q --verify "refs/tags/$VERSIONE" >/dev/null || { echo "Manca l'etichetta git $VERSIONE" >&2; exit 1; }
[ -r "$ISO" ] || { echo "Manca $ISO" >&2; exit 1; }

LAVORO=$(mktemp -d)
trap 'chmod -R u+w "$LAVORO" 2>/dev/null; rm -rf "$LAVORO"' EXIT
estrai() { xorriso -osirrox on -indev "$ISO" -extract "$1" "$2" 2>/dev/null; chmod -R u+w "$2"; }
# Tutto quello che va nella chiavetta si prende dalla versione indicata, non dalla cartella di lavoro
git -C "$REPO" archive "$VERSIONE" grafica installazione/chiavetta | tar -x -C "$LAVORO"
TEMA=$LAVORO/grafica/tema-grub

# --- Cartella /pixellino della chiavetta --------------------------------------------------------------
G=$LAVORO/pixellino
mkdir "$G"
git -C "$REPO" bundle create -q "$G/sistema-bambini.bundle" "$VERSIONE"
for f in procedura-guidata giochi-primo-avvio.service dopo-installazione.sh configura-menu-altro.sh GUIDA.md \
	prima-delle-partizioni.sh riconosci.sh messaggi.templates partman-pixellino/choices partman-pixellino/do_option; do
	mkdir -p "$(dirname "$G/$f")"
	git -C "$REPO" show "$VERSIONE:installazione/$f" >"$G/$f"
done
cp -r "$TEMA" "$G/tema-grub"          # per configura-menu-altro.sh lanciato a mano sull'altro sistema

# --- Initrd: preseed in entrambi (letto prima della scelta della lingua); striscia di Pixellino in quello
# grafico (le immagini dell'installatore, sostituite aggiungendo in coda file con lo stesso nome) ---------
mkdir -p "$LAVORO/preseed" "$LAVORO/striscia/usr/share/graphics"
git -C "$REPO" show "$VERSIONE:installazione/preseed.cfg" >"$LAVORO/preseed/preseed.cfg"
for f in logo_debian.png logo_debian_dark.png logo_installer.png logo_installer_dark.png; do
	cp "$LAVORO/grafica/banner.png" "$LAVORO/striscia/usr/share/graphics/$f"
done
for percorso in /install.amd/initrd.gz /install.amd/gtk/initrd.gz; do
	nome=$(echo "$percorso" | tr / _)
	estrai "$percorso" "$LAVORO/$nome"
	gunzip -c "$LAVORO/$nome" >"$LAVORO/initrd"
	(cd "$LAVORO/preseed" && echo preseed.cfg | cpio --quiet -H newc -o -A -F "$LAVORO/initrd")
	case "$percorso" in */gtk/*)
		(cd "$LAVORO/striscia" && find usr | cpio --quiet -H newc -o -A -F "$LAVORO/initrd") ;;
	esac
	gzip -9 -c "$LAVORO/initrd" >"$LAVORO/$nome"
	rm "$LAVORO/initrd"
done

# --- Menu della chiavetta: UEFI (GRUB, con il tema) e BIOS (isolinux) -------------------------------
mkdir "$LAVORO/tema-chiavetta"
cat "$TEMA/theme-comune.txt" "$TEMA/theme-chiavetta.txt" >"$LAVORO/tema-chiavetta/theme.txt"
cp "$TEMA"/*.png "$TEMA"/*.pf2 "$LAVORO/tema-chiavetta/"
estrai /isolinux/menu.cfg "$LAVORO/menu-originale.cfg"     # solo per controllare che esista ancora
cp "$LAVORO/installazione/chiavetta/isolinux-menu.cfg" "$LAVORO/isolinux-menu.cfg"

# --- Impronte (md5sum.txt, usato dal controllo del supporto dell'installatore) ---------------------
estrai /md5sum.txt "$LAVORO/md5sum.txt"
impronta() {   # impronta FILE PERCORSO-SULLA-CHIAVETTA: sostituisce la riga, o la aggiunge se non c'è
	i=$(md5sum <"$1" | cut -d' ' -f1)
	if grep -q "  \\.$2\$" "$LAVORO/md5sum.txt"; then
		sed -i "s|^[0-9a-f]*  \\.$2\$|$i  .$2|" "$LAVORO/md5sum.txt"
	else
		echo "$i  .$2" >>"$LAVORO/md5sum.txt"
	fi
}
impronta "$LAVORO/_install.amd_initrd.gz" /install.amd/initrd.gz
impronta "$LAVORO/_install.amd_gtk_initrd.gz" /install.amd/gtk/initrd.gz
impronta "$LAVORO/installazione/chiavetta/grub.cfg" /boot/grub/grub.cfg
impronta "$LAVORO/isolinux-menu.cfg" /isolinux/menu.cfg
impronta "$LAVORO/grafica/splash.png" /isolinux/splash.png
for f in "$LAVORO"/tema-chiavetta/*; do impronta "$f" "/boot/grub/theme/pixellino/$(basename "$f")"; done
for f in $(cd "$LAVORO" && find pixellino -type f | sort); do impronta "$LAVORO/$f" "/$f"; done

# --- Nuova immagine, con lo stesso avvio (BIOS e UEFI) dell'originale -------------------------------
rm -f "$USCITA"
xorriso -indev "$ISO" -outdev "$USCITA" -boot_image any replay -volid PIXELLINO \
	-map "$LAVORO/_install.amd_initrd.gz" /install.amd/initrd.gz \
	-map "$LAVORO/_install.amd_gtk_initrd.gz" /install.amd/gtk/initrd.gz \
	-map "$LAVORO/installazione/chiavetta/grub.cfg" /boot/grub/grub.cfg \
	-map "$LAVORO/tema-chiavetta" /boot/grub/theme/pixellino \
	-map "$LAVORO/isolinux-menu.cfg" /isolinux/menu.cfg \
	-map "$LAVORO/grafica/splash.png" /isolinux/splash.png \
	-map "$G" /pixellino \
	-map "$LAVORO/md5sum.txt" /md5sum.txt 2>&1 | grep -E -i 'error|warn|written|Writing' || true

echo
echo "Creato: $USCITA"
sha256sum "$USCITA"
