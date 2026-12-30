#!/bin/sh
# Alla fine dell'installazione dalla chiavetta live: lo esegue Calamares (modulo shellprocess, "dentro" il
# sistema appena copiato sul disco, come root). Toglie quello che serviva solo alla chiavetta, rende unico
# questo computer e prepara il primo avvio (progetto-live.md).
set -eu
REPO=/opt/sistema-bambini

# Quello che serviva solo alla chiavetta: l'avvio dalla chiavetta (live-boot, anche dentro l'initrd),
# Calamares, i file di isolinux. Funziona senza internet (si tolgono soltanto pacchetti).
export DEBIAN_FRONTEND=noninteractive
# (niente autoremove: toglierebbe anche i pacchetti che nell'immagine risultano installati solo come
# dipendenza; le librerie rimaste di Calamares occupano poco)
# Togliere live-boot-initramfs-tools rifà già l'initrd senza live-boot (una volta sola: è il passo lento).
apt-get purge -y -q calamares live-boot live-boot-initramfs-tools isolinux syslinux-common >/dev/null

# Il pacchetto di GRUB di questo computer (crea-live.sh ne mette nell'immagine i due file): così gli
# aggiornamenti di GRUB lo reinstallano da soli. Calamares ha già installato il caricatore.
if [ -d /sys/firmware/efi ]; then
	dpkg -i /var/cache/pixellino/grub/grub-efi-amd64_*.deb
else
	dpkg -i /var/cache/pixellino/grub/grub-pc_*.deb
fi
rm -rf /var/cache/pixellino/grub
update-grub

# Le chiavi SSH di questo computer (nell'immagine non ci sono: sarebbero uguali su tutti)
ssh-keygen -A

# Il genitore appena creato da Calamares: menu, scrivania, Tempo di gioco
sh "$REPO/sistema/prepara-genitore" genitore

# La procedura guidata al primo avvio: le domande sul bambino. Non scarica niente: è già tutto installato.
mkdir -p /etc/giochi
: >/etc/giochi/installato-dalla-live
install -D -m 755 "$REPO/installazione/procedura-guidata" /usr/local/sbin/procedura-guidata
install -D -m 644 "$REPO/installazione/giochi-primo-avvio.service" /etc/systemd/system/giochi-primo-avvio.service
systemctl enable giochi-primo-avvio.service
