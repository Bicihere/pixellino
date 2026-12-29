#!/bin/sh
# Lanciato dall'installatore di Debian alla fine (preseed/late_command), prima del riavvio.
# Il sistema appena installato è in /target, la chiavetta in /cdrom. Copia i file dei giochi e attiva la
# procedura guidata, che partirà al primo avvio.
set -e
G=/cdrom/pixellino
T=/target

mkdir -p $T/var/lib/giochi $T/etc/giochi $T/usr/local/sbin
cp $G/sistema-bambini.bundle $T/var/lib/giochi/sistema-bambini.bundle
cp $G/procedura-guidata $T/usr/local/sbin/procedura-guidata
chmod 755 $T/usr/local/sbin/procedura-guidata
cp $G/giochi-primo-avvio.service $T/etc/systemd/system/giochi-primo-avvio.service
in-target systemctl enable giochi-primo-avvio.service
