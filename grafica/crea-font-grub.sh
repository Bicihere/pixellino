#!/bin/sh
# Caratteri del menu di avvio (GRUB vuole i suoi file .pf2): DejaVu Sans, solo i caratteri latini.
# Da rilanciare solo se cambiano caratteri o grandezze; i file ottenuti sono nel repository.
#     sh grafica/crea-font-grub.sh
set -eu
cd "$(dirname "$0")/tema-grub"
DEJAVU=/usr/share/fonts/truetype/dejavu
# -r: solo ASCII e lettere accentate (Latin-1 e Latin esteso A): file piccoli
for grandezza in 18 28; do
	grub-mkfont -s "$grandezza" -r 0x20-0x7e,0xa0-0x17f,0x2026-0x2026 -o "dejavu-$grandezza.pf2" "$DEJAVU/DejaVuSans.ttf"
	grub-mkfont -s "$grandezza" -r 0x20-0x7e,0xa0-0x17f,0x2026-0x2026 -o "dejavu-grassetto-$grandezza.pf2" "$DEJAVU/DejaVuSans-Bold.ttf"
done
ls -l ./*.pf2
# Nel tema i caratteri si chiamano "DejaVu Sans Regular 18", "DejaVu Sans Bold 28" e così via.
