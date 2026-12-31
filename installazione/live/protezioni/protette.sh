# Il controllo comune a sfdisk e wipefs della chiavetta (protezioni/): si legge con "." dopo riconosci.sh.
#
# protetta PARTIZIONE: scrive che cosa contiene, se non si deve cancellare
protetta() {
	case $(proprieta "$1" ID_FS_TYPE) in
		ntfs) echo "Windows (o i suoi dati)"; return 0 ;;
		BitLocker) echo "Windows con BitLocker"; return 0 ;;
	esac
	bitlocker "$1" && { echo "Windows con BitLocker"; return 0; }
	c=$(mktemp -d)
	trovato=""
	if monta "$1" "$c"; then
		if sotto=$(radice_in "$c"); then
			r="$c/$sotto"
			if [ ! -d "$r/opt/sistema-bambini" ]; then
				rilascio="$r/etc/os-release"
				[ -f "$rilascio" ] || rilascio="$r/usr/lib/os-release"
				trovato=$(valore "$rilascio" NAME)
				[ -n "$trovato" ] || trovato="un altro sistema"
			fi
		fi
		smonta "$c"
	fi
	rmdir "$c"
	[ -n "$trovato" ] && echo "$trovato"
	[ -n "$trovato" ]
}

# rifiuta PARTIZIONE PROGRAMMA: se la partizione è protetta lo scrive e chiude il programma con errore
rifiuta() {
	if cosa=$(protetta "$1"); then
		echo "Pixellino: la partizione $1 contiene $cosa e non la cancello. Il disco non è cambiato." >&2
		logger -t pixellino "$2 rifiutato: $1 ($cosa)" 2>/dev/null || true
		exit 1
	fi
}
