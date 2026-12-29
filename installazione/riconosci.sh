# Riconosce i sistemi già presenti sul computer, per installare Pixellino accanto a loro (versione 1.1).
# Si legge con "." da:
# - prima-delle-partizioni.sh, nell'installatore di Debian (shell ridotta: busybox, senza lsblk né findmnt);
# - avvio-accanto, nel sistema installato, alla fine della procedura guidata.
# Per questo usa solo comandi che ci sono in tutti e due: sh, sed, grep, cat, dd, mount, udevadm.
#
# Le prove (prove/riconosci.sh) sostituiscono proprieta, monta e smonta con funzioni finte e SYS con una
# cartella finta.

ESP_GPT=c12a7328-f81f-11d2-ba4b-00a0c93ec93b      # tipo della partizione EFI nei dischi GPT
SYS=${SYS:-/sys}

# proprieta DISPOSITIVO NOME: una proprietà di udev del dispositivo (ID_FS_TYPE, ID_FS_UUID, ID_BUS,
# ID_PART_ENTRY_TYPE, ID_PART_ENTRY_SCHEME...)
proprieta() {
	udevadm info --query=property --name="$1" 2>/dev/null | sed -n "s/^$2=//p" | head -n 1
}

# monta DISPOSITIVO CARTELLA / smonta CARTELLA: sempre in sola lettura
monta() { mount -o ro "$1" "$2" 2>/dev/null; }
smonta() { umount "$1" 2>/dev/null; }

# dischi_interni: i dischi del computer, uno per riga (/dev/sda, /dev/nvme0n1...). Non le chiavette e i
# dischi USB (lo spazio libero più grande era sulla chiavetta Ventoy, PC fisso del 24 dicembre), non i
# lettori di DVD, non i dischi virtuali del sistema.
dischi_interni() {
	for d in "$SYS"/block/*; do
		[ -d "$d" ] || continue
		n=${d##*/}
		case $n in loop* | ram* | sr* | fd* | zram* | dm-* | md* | nbd*) continue ;; esac
		[ "$(cat "$d/removable" 2>/dev/null)" = 1 ] && continue
		[ "$(cat "$d/size" 2>/dev/null || echo 0)" -gt 0 ] 2>/dev/null || continue
		[ "$(proprieta "/dev/$n" ID_BUS)" = usb ] && continue
		echo "/dev/$n"
	done
}

# partizioni DISCO: le partizioni del disco, una per riga (/dev/sda1, /dev/nvme0n1p1...)
partizioni() {
	d=${1#/dev/}
	for p in "$SYS/block/$d/$d"*; do
		[ -f "$p/partition" ] && echo "/dev/${p##*/}"
	done
}

# numero_partizione PARTIZIONE: 1, 2... (da /sys)
numero_partizione() {
	for p in "$SYS"/block/*/"${1#/dev/}"; do
		[ -f "$p/partition" ] && cat "$p/partition" && return 0
	done
	return 1
}

# disco_di PARTIZIONE: /dev/sda per /dev/sda1 (da /sys)
disco_di() {
	for p in "$SYS"/block/*/"${1#/dev/}"; do
		[ -f "$p/partition" ] || continue
		p=${p%/*}
		echo "/dev/${p##*/}"
		return 0
	done
	return 1
}

# tipo_efi PARTIZIONE: "si" se è una partizione EFI con il suo tipo, "senza" se è FAT ma non ha il tipo
# giusto (si guarda dentro se ha la cartella EFI), "no" se non è una partizione EFI.
# Su Mint, al PC fisso, la partizione si chiamava "EFI System Partition" ma non aveva il tipo: l'installatore
# non la riconosceva e ne avrebbe creata una seconda.
tipo_efi() {
	tipo=$(proprieta "$1" ID_PART_ENTRY_TYPE)
	case $tipo in "$ESP_GPT" | 0xef) echo si; return 0 ;; esac
	case $(proprieta "$1" ID_FS_TYPE) in vfat | msdos) ;; *) echo no; return 0 ;; esac
	c=$(mktemp -d)
	if monta "$1" "$c"; then
		if [ -d "$c/EFI" ] || [ -d "$c/efi" ]; then echo senza; else echo no; fi
		smonta "$c"
	else
		echo no
	fi
	rmdir "$c"
}

# nome_da_cartella CARTELLA: il nome del sistema che di solito mette quella cartella in EFI/ (o niente)
nome_da_cartella() {
	case $(echo "$1" | tr 'A-Z' 'a-z') in
		microsoft) echo Windows ;;
		ubuntu) echo Ubuntu ;;
		debian) echo Debian ;;
		fedora) echo Fedora ;;
		opensuse | opensuse-secureboot) echo openSUSE ;;
		sles) echo "SUSE Linux" ;;
		centos) echo CentOS ;;
		redhat) echo "Red Hat" ;;
		rocky) echo "Rocky Linux" ;;
		almalinux) echo AlmaLinux ;;
		manjaro) echo Manjaro ;;
		endeavouros) echo EndeavourOS ;;
		arch) echo "Arch Linux" ;;
		pop | pop_os) echo "Pop!_OS" ;;
		neon) echo "KDE neon" ;;
		elementary) echo elementary ;;
		zorin) echo "Zorin OS" ;;
		mx) echo "MX Linux" ;;
		grub | systemd | refind) echo Linux ;;
		boot | tools | dell | hp | lenovo | asus | acer | msi | oem) ;;      # non sono sistemi
		pop_os-*) ;;                                                         # i kernel di Pop!_OS
		*) echo "$1" ;;
	esac
}

# caricatore CARTELLA-EFI CARTELLA: il programma che avvia il sistema, come percorso nella partizione EFI
# (/EFI/ubuntu/shimx64.efi). Prima quelli firmati (shim, Windows), che partono anche con il Secure Boot.
caricatore() {
	for f in shimx64.efi shim.efi Boot/bootmgfw.efi grubx64.efi systemd-bootx64.efi refind_x64.efi; do
		if [ -f "$1/$2/$f" ]; then
			echo "/EFI/$2/$f"
			return 0
		fi
	done
	for f in "$1/$2"/*.efi; do
		[ -f "$f" ] && echo "/EFI/$2/${f##*/}" && return 0
	done
	return 1
}

# sistemi_nella_efi CARTELLA: i sistemi che hanno un caricatore nella partizione EFI montata in CARTELLA,
# uno per riga: "cartella|nome|caricatore" (Microsoft|Windows|/EFI/Microsoft/Boot/bootmgfw.efi).
# Debian compreso: chi chiama decide (Pixellino stesso, o un altro Debian).
sistemi_nella_efi() {
	efi="$1/EFI"
	[ -d "$efi" ] || efi="$1/efi"
	[ -d "$efi" ] || return 0
	for d in "$efi"/*; do
		[ -d "$d" ] || continue
		cartella=${d##*/}
		nome=$(nome_da_cartella "$cartella")
		[ -n "$nome" ] || continue
		file=$(caricatore "$efi" "$cartella") || continue
		echo "$cartella|$nome|$file"
	done
}

# valore FILE CHIAVE: il valore in un file come os-release (CHIAVE="valore"), senza virgolette
valore() {
	sed -n "s/^$2=//p" "$1" 2>/dev/null | head -n 1 | sed 's/^"\(.*\)"$/\1/; s/^'"'"'\(.*\)'"'"'$/\1/'
}

# radice_in CARTELLA: dove sta il sistema dentro la partizione montata in CARTELLA ("." di solito; "@" o
# "root" per i sottovolumi btrfs di Ubuntu, openSUSE e Fedora), o niente se non c'è un sistema Linux
radice_in() {
	for sotto in . @ root @rootfs; do
		if [ -f "$1/$sotto/etc/os-release" ] || [ -f "$1/$sotto/usr/lib/os-release" ]; then
			echo "$sotto"
			return 0
		fi
	done
	return 1
}

# sistemi_linux ESCLUSA: i sistemi Linux sulle partizioni dei dischi interni (tranne ESCLUSA, cioè Pixellino
# stesso), uno per riga:
#   partizione|radice|nome|id|id_like|uuid della partizione EFI che usa|grub|pixellino
# radice: vedi radice_in; grub: "si" se il menu di avvio si fa con update-grub (famiglia Debian e Ubuntu:
# Mint, Ubuntu, Zorin...); pixellino: "si" se è un Pixellino installato prima.
sistemi_linux() {
	for disco in $(dischi_interni); do
		for p in $(partizioni "$disco"); do
			[ "$p" = "${1:-}" ] && continue
			case $(proprieta "$p" ID_FS_TYPE) in ext4 | ext3 | ext2 | btrfs | xfs | f2fs) ;; *) continue ;; esac
			c=$(mktemp -d)
			if monta "$p" "$c"; then
				if sotto=$(radice_in "$c"); then
					r="$c/$sotto"
					rilascio="$r/etc/os-release"
					[ -f "$rilascio" ] || rilascio="$r/usr/lib/os-release"
					nome=$(valore "$rilascio" NAME)
					id=$(valore "$rilascio" ID)
					simili=$(valore "$rilascio" ID_LIKE)
					efi=$(sed -n 's/^UUID=\([0-9A-Fa-f-]*\)[[:space:]][[:space:]]*\/boot\/efi[[:space:]].*/\1/p' "$r/etc/fstab" 2>/dev/null | head -n 1)
					grub=no
					case " $id $simili " in *" debian "* | *" ubuntu "*)
						if [ -d "$r/etc/grub.d" ] && { [ -e "$r/usr/sbin/update-grub" ] || [ -e "$r/sbin/update-grub" ]; }; then
							grub=si
						fi ;;
					esac
					pixellino=no
					[ -d "$r/opt/sistema-bambini" ] && pixellino=si
					echo "$p|$sotto|$nome|$id|$simili|$efi|$grub|$pixellino"
				fi
				smonta "$c"
			fi
			rmdir "$c"
		done
	done
}

# bitlocker PARTIZIONE: vero se la partizione è cifrata con BitLocker (la firma "-FVE-FS-" all'inizio).
# Avviare un Windows con BitLocker dal menu di Pixellino farebbe chiedere la chiave di ripristino.
bitlocker() {
	[ "$(proprieta "$1" ID_FS_TYPE)" = BitLocker ] && return 0
	[ "$(dd if="$1" bs=1 skip=3 count=8 2>/dev/null)" = "-FVE-FS-" ]
}

# windows_con_bitlocker: vero se sui dischi interni c'è una partizione con BitLocker
windows_con_bitlocker() {
	for disco in $(dischi_interni); do
		for p in $(partizioni "$disco"); do
			bitlocker "$p" && return 0
		done
	done
	return 1
}

# altri_sistemi EFI UUID ESCLUSA: i sistemi accanto a cui si installa, uno per riga:
#   tipo|nome|cartella|caricatore|partizione|radice
# EFI: dove è montata la partizione EFI; UUID: il suo UUID; ESCLUSA: la partizione di Pixellino (o niente).
# tipo: "grub" (famiglia Debian/Ubuntu con update-grub: Pixellino si aggiunge al suo menu), "linux" (un altro
# Linux), "windows", "debian" (un sistema della famiglia Debian che usa la cartella EFI/debian, come
# Pixellino: Debian stesso o un derivato come LMDE, MX, Kali; non si può stare accanto, vedi il piano).
# Un sistema Linux trovato su una partizione si abbina alla sua cartella nella partizione EFI: con il nome
# vero ("Linux Mint" invece di "Ubuntu", che è la cartella di Mint). Sistemi Linux che usano un'altra
# partizione EFI non contano; Pixellino installato prima neanche.
altri_sistemi() {
	tutti=$(_altri_sistemi "$@")
	# prima i Linux, poi Windows: l'ordine dei testi. "|| true": grep senza righe esce con 1, e chi usa
	# set -e (avvio-accanto) si fermerebbe
	echo "$tutti" | grep -v -e '^windows|' -e '^$' || true
	echo "$tutti" | grep '^windows|' || true
}
_altri_sistemi() {
	linux=$(sistemi_linux "${3:-}")
	uuid=$(echo "$2" | tr 'a-z' 'A-Z')
	sistemi_nella_efi "$1" | while IFS='|' read -r cartella nome file; do
		case $(echo "$cartella" | tr 'A-Z' 'a-z') in
			microsoft) echo "windows|Windows|$cartella|$file||"; continue ;;
		esac
		trovato=""
		# i sistemi Linux che usano questa partizione EFI (o non lo dicono)
		echo "$linux" | while IFS='|' read -r p sotto n id simili efi grub pix; do
			[ -n "$p" ] || continue
			[ "$pix" = si ] && continue
			[ -z "$efi" ] || [ "$(echo "$efi" | tr 'a-z' 'A-Z')" = "$uuid" ] || continue
			case $(echo "$cartella" | tr 'A-Z' 'a-z') in
				# EFI/debian: Debian o un suo derivato con un altro nome (LMDE, MX...); non la famiglia
				# Ubuntu, che usa EFI/ubuntu (una cartella debian rimasta lì non è sua)
				debian) case " $id $simili " in *" ubuntu "*) continue ;; *" debian "*) ;; *) continue ;; esac ;;
				ubuntu) case " $id $simili " in *" ubuntu "*) ;; *) continue ;; esac ;;
				grub | systemd | refind) ;;              # caricatori generici: un Linux qualsiasi
				*) case " $id $simili " in *" $(echo "$cartella" | tr 'A-Z' 'a-z') "*) ;; *) continue ;; esac ;;
			esac
			t=linux
			[ "$grub" = si ] && t=grub
			[ "$(echo "$cartella" | tr 'A-Z' 'a-z')" = debian ] && t=debian
			echo "$t|${n:-$nome}|$cartella|$file|$p|$sotto"
		done | head -n 1 | grep . && continue
		# senza la sua partizione: la cartella di un Debian o di un Pixellino cancellati (si ignora)
		case $(echo "$cartella" | tr 'A-Z' 'a-z') in debian) continue ;; esac
		echo "linux|$nome|$cartella|$file||"
	done
}

# elenco_nomi: dai sistemi di altri_sistemi (sullo standard input) i nomi per i testi, una riga sola:
# "Windows", "Linux Mint e Windows", "Fedora, Ubuntu e Windows"
elenco_nomi() {
	cut -d'|' -f2 | awk '!visto[$0]++' | awk '
		{ n[NR] = $0 }
		END {
			for (i = 1; i <= NR; i++) {
				printf "%s", n[i]
				if (i == NR - 1) printf " e "
				else if (i < NR) printf ", "
			}
			printf "\n"
		}'
}
