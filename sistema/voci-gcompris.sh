#!/bin/sh
# Risorse di GCompris che Debian non contiene: voci italiane (lettere, colori, geografia, poche frasi),
# immagini delle parole, musica di sottofondo. Le scarica da cdn.kde.org, controlla le impronte e le mette
# nella cache di un account dei giochi, dove GCompris le cerca senza rete
# (https://gcompris.net/faq-en.html, "manually download and install").
#
#     sh voci-gcompris.sh [ACCOUNT]          (predefinito: bambina)
#
# Da eseguire con sudo. Salta le risorse già installate; quelle che ha già un altro account dei giochi le
# copia da lì (con l'impronta controllata), senza scaricarle di nuovo: serve la rete solo la prima volta.
set -eu

BASE=https://cdn.kde.org/gcompris/data3
ACCOUNT=${1:-bambina}
CASA=$(getent passwd "$ACCOUNT" | cut -d: -f6)
[ -n "$CASA" ] || { echo "Account $ACCOUNT inesistente" >&2; exit 1; }
DATA3=$CASA/.cache/KDE/gcompris-qt/data3
# Le cache degli altri account dei giochi, dove una risorsa potrebbe esserci già
ALTRE=""
for a in $(getent group giochi | cut -d: -f4 | tr ',' ' ') bambina; do
	c=$(getent passwd "$a" | cut -d: -f6)
	[ -n "$c" ] && [ "$c" != "$CASA" ] && ALTRE="$ALTRE $c/.cache/KDE/gcompris-qt/data3"
done

# cartella sul server (e nella cache) | file | md5 dal file Contents del server, 19 dicembre 2026
RISORSE="
voices-ogg      voices-it-2017-05-31-22-01-24.rcc           f7211310bd2ca0688bdc2d1eadac7c46
words           words-webp-2022-04-10-21-14-15.rcc          d8bd7a3f2f24971a86f484f5751f46e1
backgroundMusic backgroundMusic-ogg-2024-03-19-11-10-30.rcc 121469ac175a40d5f13cecceceb8549e
"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# Le cartelle intermedie sono dell'account (è la sua cache); quelle delle risorse sono di root, così
# GCompris non può cancellare o sostituire i file.
for d in "$CASA/.cache" "$CASA/.cache/KDE" "$CASA/.cache/KDE/gcompris-qt" "$DATA3"; do
	install -d -o "$ACCOUNT" -g "$ACCOUNT" -m 755 "$d"
done

echo "$RISORSE" | while read -r dir file md5; do
	[ -n "$dir" ] || continue
	if echo "$md5  $DATA3/$dir/$file" | md5sum -c --quiet 2>/dev/null; then
		echo "Già presente: $dir/$file"
		continue
	fi
	mkdir -p "$TMP/$dir"
	da=""
	for altra in $ALTRE; do
		if echo "$md5  $altra/$dir/$file" | md5sum -c --quiet 2>/dev/null && [ -f "$altra/$dir/Contents" ]; then
			da=$altra
			break
		fi
	done
	if [ -n "$da" ]; then
		echo "Copio $dir/$file da $da"
		cp "$da/$dir/$file" "$da/$dir/Contents" "$TMP/$dir/"
	else
		echo "Scarico $dir/$file"
		curl -fsSL -o "$TMP/$dir/$file" "$BASE/$dir/$file"
		curl -fsSL -o "$TMP/$dir/Contents" "$BASE/$dir/Contents"
	fi
	echo "$md5  $TMP/$dir/$file" | md5sum -c --quiet
	grep -q "^$md5  $file\$" "$TMP/$dir/Contents"
	install -d -o root -g root -m 755 "$DATA3/$dir"
	install -o root -g root -m 644 "$TMP/$dir/$file" "$TMP/$dir/Contents" "$DATA3/$dir/"
done
echo "Risorse di GCompris installate in $DATA3"
