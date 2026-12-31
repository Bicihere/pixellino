#!/bin/sh
# Alla fine dell'installazione dalla chiavetta live: lo esegue Calamares (modulo shellprocess, "dentro" il
# sistema appena copiato sul disco, come root). Toglie quello che serviva solo alla chiavetta, rende unico
# questo computer e prepara il primo avvio (progetto-live.md).
#
# Prima i passi di Pixellino (procedura del primo avvio, genitore, orologio), poi quelli di GRUB: se un
# passo di GRUB non riesce, il sistema è comunque pronto e il registro dice quale passo si è fermato.
set -eu
REPO=/opt/sistema-bambini
passo() { echo "dopo-calamares: $*"; }
export DEBIAN_FRONTEND=noninteractive

# --- Quello che serviva solo alla chiavetta ------------------------------------------------------------------
# L'avvio dalla chiavetta (live-boot, anche dentro l'initrd), Calamares, i file di isolinux. Funziona senza
# internet: si tolgono soltanto pacchetti. Togliere live-boot-initramfs-tools rifà già l'initrd senza
# live-boot (una volta sola: è il passo lento, più di 10 minuti in una macchina virtuale senza KVM).
# (niente autoremove: toglierebbe anche i pacchetti che nell'immagine risultano installati solo come
# dipendenza; le librerie rimaste di Calamares occupano poco)
passo "tolgo la parte della chiavetta"
apt-get purge -y -q calamares live-boot live-boot-initramfs-tools isolinux syslinux-common >/dev/null

# --- Questo computer ---------------------------------------------------------------------------------------
# Le chiavi SSH di questo computer (nell'immagine non ci sono: sarebbero uguali su tutti)
passo "chiavi SSH"
ssh-keygen -A

# Accanto a Windows l'orologio del PC è in ora locale: va letto così fin dal primo avvio. Altrimenti
# Pixellino lo crede UTC, ha l'ora sbagliata (e timekpr conta male) e la riscrive sbagliata anche per
# Windows (prove sul portatile, 30 dicembre). avvio-accanto lo conferma alla fine della procedura.
if [ -f /boot/efi/EFI/Microsoft/Boot/bootmgfw.efi ]; then
	passo "c'è Windows: orologio del PC in ora locale"
	printf '0.0 0 0.0\n0\nLOCAL\n' >/etc/adjtime
fi

# Il genitore appena creato da Calamares: menu, scrivania, Tempo di gioco
passo "genitore"
sh "$REPO/sistema/prepara-genitore" genitore

# La procedura guidata al primo avvio: le domande sul bambino. Non scarica niente: è già tutto installato.
passo "procedura del primo avvio"
mkdir -p /etc/giochi
: >/etc/giochi/installato-dalla-live
install -D -m 755 "$REPO/installazione/procedura-guidata" /usr/local/sbin/procedura-guidata
# le stesse domande in una finestra di Pixellino (la grafica qui c'è già): la apre procedura-guidata
install -D -m 755 "$REPO/installazione/procedura-grafica" /usr/local/sbin/procedura-grafica
install -D -m 644 "$REPO/installazione/giochi-primo-avvio.service" /etc/systemd/system/giochi-primo-avvio.service
systemctl enable giochi-primo-avvio.service

# --- GRUB ----------------------------------------------------------------------------------------------------
# Il caricatore l'ha già installato Calamares. Qui si mette il pacchetto di GRUB di questo computer
# (crea-live.sh ne mette nell'immagine i due file), così gli aggiornamenti di GRUB lo reinstallano da soli.
if [ -d /sys/firmware/efi ]; then
	passo "pacchetto di GRUB (UEFI)"
	dpkg -i /var/cache/pixellino/grub/grub-efi-amd64_*.deb
else
	# In BIOS il pacchetto reinstalla GRUB nel settore di avvio del disco scritto in debconf: senza, si
	# ferma con "You must correct your GRUB install devices" (prove sul portatile, 30 dicembre). È il disco
	# della partizione di Pixellino, con il nome stabile di /dev/disk/by-id se c'è (come fa Debian).
	radice=$(findmnt -n -f -o SOURCE / 2>/dev/null || grub-probe --target=device /)
	disco=/dev/$(lsblk -n -o PKNAME "$radice" | head -n 1)
	for nome in /dev/disk/by-id/*; do
		case $nome in *-part[0-9]* | */wwn-* | */nvme-eui.*) continue ;; esac
		if [ "$(readlink -f "$nome")" = "$disco" ]; then disco=$nome; break; fi
	done
	passo "pacchetto di GRUB (BIOS), sul disco $disco"
	echo "grub-pc grub-pc/install_devices multiselect $disco" | debconf-set-selections
	echo "grub-pc grub-pc/install_devices_empty boolean false" | debconf-set-selections
	dpkg -i /var/cache/pixellino/grub/grub-pc_*.deb
fi
rm -rf /var/cache/pixellino/grub
passo "menu di avvio"
# Al primo avvio il menu blu "Debian GNU/Linux" non si mostra: le domande arrivano subito. Il menu vero
# (accanto a Windows o a Linux, oppure nascosto con solo Pixellino) lo scrive avvio-accanto alla fine della
# procedura del primo avvio, nello stesso file. (Il nome "Debian" nel menu resta: GRUB_DISTRIBUTOR
# cambierebbe anche la cartella \EFI\debian agli aggiornamenti di GRUB.)
cat >/etc/default/grub.d/50-pixellino.cfg <<'FINE'
# Primo avvio di Pixellino (installazione/live/dopo-calamares.sh): menu nascosto, Esc per vederlo.
# Lo riscrive installazione/avvio-accanto alla fine della procedura del primo avvio.
GRUB_TIMEOUT_STYLE=hidden
GRUB_TIMEOUT=2
FINE
update-grub
passo "finito"
