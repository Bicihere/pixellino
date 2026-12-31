# I limiti di Pixellino quando "Installare a fianco" riduce un altro sistema, comuni a Windows (ntfsinfo,
# ntfsresize) e a Linux (dumpe2fs, resize2fs): all'altro sistema almeno RISERVA_GIB di spazio libero, a
# Pixellino al massimo MASSIMO_GIB (scelta del genitore, 31 dicembre: "non più di 20 giga"). Si legge con ".".
#
# Calamares non riduce una partizione sotto lo spazio usato + 10%, e lo spazio usato lo chiede a kpmcore, che lo
# calcola dai blocchi liberi (ntfsinfo --mft per NTFS, dumpe2fs -h per ext2/3/4). I programmi di protezione
# dichiarano meno blocchi liberi (liberi_dichiarati): così la barra si ferma ai limiti. Calamares però li fa
# rispettare solo trascinando (la barra parte sempre dalla metà): al momento di ridurre, motivo_rifiuto dice se
# la nuova misura va oltre, e il programma si rifiuta prima di toccare il disco.
RISERVA_GIB=${PIXELLINO_RISERVA_GIB:-10}
MASSIMO_GIB=${PIXELLINO_MASSIMO_GIB:-20}
GIB=$((1024 * 1024 * 1024))
TOLLERANZA=$((512 * 1024 * 1024))       # gli arrotondamenti di Calamares (allineamento delle partizioni)

# liberi_dichiarati BLOCCHI LIBERI DIMENSIONE: i blocchi liberi da far vedere a Calamares (tutti in blocchi da
# DIMENSIONE byte). RISERVA_GIB in meno, e lo spazio usato dichiarato almeno (totale - MASSIMO_GIB) / 1,1: il minimo
# che calcola Calamares (usato + 10%) lascia a Pixellino al massimo MASSIMO_GIB. Mai sotto zero.
liberi_dichiarati() {
	_liberi=$(($2 - RISERVA_GIB * GIB / $3))
	_pixellino=$((MASSIMO_GIB * GIB / $3))
	if [ "$1" -gt "$_pixellino" ]; then
		_usati=$(((($1 - _pixellino) * 10 + 10) / 11))       # arrotondato per eccesso
		[ "$_liberi" -gt $(($1 - _usati)) ] && _liberi=$(($1 - _usati))
	fi
	[ "$_liberi" -lt 0 ] && _liberi=0
	echo "$_liberi"
}

# motivo_rifiuto USATI TOTALE NUOVA "A_CHI": perché non ridurre a NUOVA byte una partizione di TOTALE byte con
# USATI byte occupati; niente se si può. A_CHI è "a Windows" o "all'altro sistema".
motivo_rifiuto() {
	_restano=$(($3 - $1))
	[ "$_restano" -lt 0 ] && _restano=0
	_a_pixellino=$(($2 - $3))
	if [ "$_restano" -lt $((RISERVA_GIB * GIB)) ]; then
		echo "$4 resterebbero solo $((_restano / GIB)) GB liberi (servono almeno $RISERVA_GIB)"
	elif [ "$_a_pixellino" -gt $((MASSIMO_GIB * GIB + TOLLERANZA)) ]; then
		echo "a Pixellino andrebbero $((_a_pixellino / GIB)) GB (al massimo $MASSIMO_GIB): la barra va trascinata tutta a sinistra"
	fi
}

# rifiuta_riduzione DISPOSITIVO PROGRAMMA MOTIVO: lo scrive e chiude il programma con errore
rifiuta_riduzione() {
	echo "Pixellino: non riduco $1, $3. Il disco non è cambiato." >&2
	logger -t pixellino "$2 rifiutato: $1, $3" 2>/dev/null || true
	exit 1
}
