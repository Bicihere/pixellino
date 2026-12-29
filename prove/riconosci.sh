#!/bin/sh
# Prove di installazione/riconosci.sh con dischi finti: ogni partizione è una cartella, le proprietà di udev
# una tabella. Si lancia sul PC di sviluppo (non serve root):
#     sh prove/riconosci.sh
# e con la shell dell'installatore di Debian, se c'è busybox:  busybox sh prove/riconosci.sh
set -u
QUI=$(cd "$(dirname "$0")" && pwd)
. "$QUI/../installazione/riconosci.sh"

FINTO=$(mktemp -d)
trap 'rm -rf "$FINTO"' EXIT
SYS=$FINTO/sys
errori=0
prove=0

# --- Il computer finto ----------------------------------------------------------------------------
# disco NOME [usb|rimovibile]
disco() {
	mkdir -p "$SYS/block/$1"
	echo 1000000 >"$SYS/block/$1/size"
	echo 0 >"$SYS/block/$1/removable"
	case ${2:-} in
		usb) echo "/dev/$1 ID_BUS=usb" >>"$FINTO/udev" ;;
		rimovibile) echo 1 >"$SYS/block/$1/removable" ;;
	esac
}
# partizione DISCO NOME NUMERO TIPO-FS [ID_PART_ENTRY_TYPE] [UUID]
partizione() {
	mkdir -p "$SYS/block/$1/$2" "$FINTO/part/$2"
	echo "$3" >"$SYS/block/$1/$2/partition"
	echo "/dev/$2 ID_FS_TYPE=$4" >>"$FINTO/udev"
	[ -n "${5:-}" ] && echo "/dev/$2 ID_PART_ENTRY_TYPE=$5" >>"$FINTO/udev"
	[ -n "${6:-}" ] && echo "/dev/$2 ID_FS_UUID=$6" >>"$FINTO/udev"
	return 0
}
# file PARTIZIONE PERCORSO [CONTENUTO]
file() {
	mkdir -p "$(dirname "$FINTO/part/$1/$2")"
	printf '%s\n' "${3:-}" >"$FINTO/part/$1/$2"
}
# sistema PARTIZIONE RADICE NOME ID ID_LIKE UUID-EFI [grub] [pixellino]
sistema() {
	r=$2
	file "$1" "$r/etc/os-release" "NAME=\"$3\"
ID=$4
ID_LIKE=\"$5\""
	[ -n "$6" ] && file "$1" "$r/etc/fstab" "UUID=$6  /boot/efi  vfat  umask=0077  0  1"
	case " ${7:-} ${8:-} " in *" grub "*) file "$1" "$r/usr/sbin/update-grub"; mkdir -p "$FINTO/part/$1/$r/etc/grub.d" ;; esac
	case " ${7:-} ${8:-} " in *" pixellino "*) mkdir -p "$FINTO/part/$1/$r/opt/sistema-bambini" ;; esac
	return 0
}
nuovo_computer() { rm -rf "$SYS" "$FINTO/part" "$FINTO/udev"; mkdir -p "$SYS/block" "$FINTO/part"; : >"$FINTO/udev"; }

proprieta() { sed -n "s|^$1 $2=||p" "$FINTO/udev" | head -n 1; }
monta() { [ -d "$FINTO/part/${1#/dev/}" ] || return 1; rmdir "$2" && ln -s "$FINTO/part/${1#/dev/}" "$2"; }
smonta() { rm -f "$1" && mkdir "$1"; }

uguale() {   # uguale DESCRIZIONE OTTENUTO ATTESO
	prove=$((prove + 1))
	if [ "$2" != "$3" ]; then
		errori=$((errori + 1))
		printf 'SBAGLIATO: %s\n  ottenuto: %s\n  atteso:   %s\n' "$1" "$2" "$3"
	fi
}
# con set -e, come in avvio-accanto: un comando che fallisce dentro le funzioni le fermerebbe
# (non dentro una lista con || o &&: lì la shell ignora set -e, anche nella sottoshell)
altri() {
	(set -e; altri_sistemi "$FINTO/part/$1" "$2" "${3:-}")
	esito=$?
	[ "$esito" = 0 ] || echo "FERMATO CON set -e"
}

EFI=c12a7328-f81f-11d2-ba4b-00a0c93ec93b
DATI=ebd0a0a2-b9e5-4433-87c0-68b6b72699c7

# --- Linux Mint (il PC fisso), con una chiavetta Ventoy e Pixellino già installato ------------------
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI 1A2B-3C4D
file sda1 EFI/ubuntu/shimx64.efi
file sda1 EFI/ubuntu/grubx64.efi
file sda1 EFI/BOOT/BOOTX64.EFI
file sda1 EFI/debian/shimx64.efi
partizione sda sda2 2 ext4
sistema sda2 . "Linux Mint" linuxmint "ubuntu debian" 1A2B-3C4D grub
partizione sda sda3 3 ext4
sistema sda3 . "Debian GNU/Linux" debian "" 1a2b-3c4d grub pixellino
disco sdb usb
partizione sdb sdb1 1 exfat
uguale "dischi interni (non la chiavetta)" "$(dischi_interni)" "/dev/sda"
uguale "partizioni" "$(partizioni /dev/sda | tr '\n' ' ')" "/dev/sda1 /dev/sda2 /dev/sda3 "
uguale "numero della partizione" "$(numero_partizione /dev/sda2)" "2"
uguale "disco della partizione" "$(disco_di /dev/sda3)" "/dev/sda"
uguale "partizione EFI" "$(tipo_efi /dev/sda1)" "si"
uguale "non EFI" "$(tipo_efi /dev/sda2)" "no"
uguale "Mint accanto (da Pixellino)" "$(altri sda1 1A2B-3C4D /dev/sda3)" "grub|Linux Mint|ubuntu|/EFI/ubuntu/shimx64.efi|/dev/sda2|."
uguale "Mint accanto (dall'installatore)" "$(altri sda1 1A2B-3C4D)" "grub|Linux Mint|ubuntu|/EFI/ubuntu/shimx64.efi|/dev/sda2|."
uguale "nome" "$(altri sda1 1A2B-3C4D | elenco_nomi)" "Linux Mint"
uguale "niente BitLocker" "$(windows_con_bitlocker && echo si || echo no)" "no"

# --- Windows 11 su NVMe, con e senza BitLocker ----------------------------------------------------
nuovo_computer
disco nvme0n1
partizione nvme0n1 nvme0n1p1 1 vfat $EFI 0E1F-2A3B
file nvme0n1p1 EFI/Microsoft/Boot/bootmgfw.efi
file nvme0n1p1 EFI/Boot/bootx64.efi
partizione nvme0n1 nvme0n1p2 2 "" e3c9e316-0b5c-4db8-817d-f92df00215ae
partizione nvme0n1 nvme0n1p3 3 ntfs $DATI
partizione nvme0n1 nvme0n1p4 4 ntfs de94bba4-06d1-4d40-a16a-bfd50179d6ac
uguale "Windows" "$(altri nvme0n1p1 0E1F-2A3B)" "windows|Windows|Microsoft|/EFI/Microsoft/Boot/bootmgfw.efi||"
uguale "Windows senza BitLocker" "$(windows_con_bitlocker && echo si || echo no)" "no"
sed -i 's|^/dev/nvme0n1p3 ID_FS_TYPE=ntfs|/dev/nvme0n1p3 ID_FS_TYPE=BitLocker|' "$FINTO/udev"
uguale "Windows con BitLocker" "$(windows_con_bitlocker && echo si || echo no)" "si"

# --- Fedora su btrfs (sottovolume "root"), /boot separata, e Windows ------------------------------
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI AAAA-BBBB
file sda1 EFI/fedora/shimx64.efi
file sda1 EFI/fedora/grubx64.efi
file sda1 EFI/Microsoft/Boot/bootmgfw.efi
partizione sda sda2 2 ext4
file sda2 grub2/grub.cfg
partizione sda sda3 3 btrfs
sistema sda3 root "Fedora Linux" fedora "" AAAA-BBBB
mkdir -p "$FINTO/part/sda3/home"
uguale "Fedora e Windows" "$(altri sda1 AAAA-BBBB)" "linux|Fedora Linux|fedora|/EFI/fedora/shimx64.efi|/dev/sda3|root
windows|Windows|Microsoft|/EFI/Microsoft/Boot/bootmgfw.efi||"
uguale "nomi" "$(altri sda1 AAAA-BBBB | elenco_nomi)" "Fedora Linux e Windows"

# --- Un altro Debian: non si può stare accanto ------------------------------------------------------
nuovo_computer
disco vda
partizione vda vda1 1 vfat $EFI 1111-2222
file vda1 EFI/debian/shimx64.efi
partizione vda vda2 2 ext4
sistema vda2 . "Debian GNU/Linux" debian "" 1111-2222 grub
uguale "altro Debian" "$(altri vda1 1111-2222)" "debian|Debian GNU/Linux|debian|/EFI/debian/shimx64.efi|/dev/vda2|."

# --- Derivati di Debian che usano anche loro EFI/debian: non si può stare accanto --------------------
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI 3333-4444
file sda1 EFI/debian/shimx64.efi
partizione sda sda2 2 ext4
sistema sda2 . "LMDE 6 (faye)" linuxmint "debian" 3333-4444 grub
uguale "LMDE in EFI/debian" "$(altri sda1 3333-4444)" "debian|LMDE 6 (faye)|debian|/EFI/debian/shimx64.efi|/dev/sda2|."
sistema sda2 . "MX" mx "debian" 3333-4444 grub
uguale "MX in EFI/debian" "$(altri sda1 3333-4444)" "debian|MX|debian|/EFI/debian/shimx64.efi|/dev/sda2|."
# Kali con la sua cartella: nessun conflitto, il suo menu con Pixellino
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI 3333-4444
file sda1 EFI/kali/grubx64.efi
partizione sda sda2 2 ext4
sistema sda2 . "Kali GNU/Linux" kali "debian" 3333-4444 grub
uguale "Kali in EFI/kali" "$(altri sda1 3333-4444)" "grub|Kali GNU/Linux|kali|/EFI/kali/grubx64.efi|/dev/sda2|."
# Ubuntu con una cartella debian rimasta da un Debian cancellato: conta solo Ubuntu
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI 3333-4444
file sda1 EFI/debian/shimx64.efi
file sda1 EFI/ubuntu/shimx64.efi
partizione sda sda2 2 ext4
sistema sda2 . "Ubuntu" ubuntu "debian" 3333-4444 grub
uguale "Ubuntu e cartella debian vecchia" "$(altri sda1 3333-4444)" "grub|Ubuntu|ubuntu|/EFI/ubuntu/shimx64.efi|/dev/sda2|."

# --- Un Pixellino installato prima, Windows, e la cartella debian rimasta di un Debian cancellato ----
nuovo_computer
disco vda
partizione vda vda1 1 vfat $EFI 1111-2222
file vda1 EFI/debian/shimx64.efi
file vda1 EFI/Microsoft/Boot/bootmgfw.efi
partizione vda vda2 2 ext4
sistema vda2 . "Debian GNU/Linux" debian "" 1111-2222 grub pixellino
uguale "Pixellino vecchio non conta" "$(altri vda1 1111-2222)" "windows|Windows|Microsoft|/EFI/Microsoft/Boot/bootmgfw.efi||"
rm -rf "$FINTO/part/vda2/etc"
uguale "cartella debian senza sistema" "$(altri vda1 1111-2222)" "windows|Windows|Microsoft|/EFI/Microsoft/Boot/bootmgfw.efi||"

# --- Partizione EFI senza il suo tipo (il PC fisso), Ubuntu su btrfs "@" ----------------------------
nuovo_computer
disco sda
partizione sda sda1 1 vfat $DATI 5555-6666
file sda1 EFI/ubuntu/shimx64.efi
partizione sda sda2 2 btrfs
sistema sda2 @ "Ubuntu" ubuntu "debian" 5555-6666 grub
partizione sda sda3 3 vfat $DATI
file sda3 foto/mare.jpg
uguale "EFI senza tipo" "$(tipo_efi /dev/sda1)" "senza"
uguale "FAT qualsiasi" "$(tipo_efi /dev/sda3)" "no"
uguale "Ubuntu su btrfs" "$(altri sda1 5555-6666)" "grub|Ubuntu|ubuntu|/EFI/ubuntu/shimx64.efi|/dev/sda2|@"

# --- Linux con un'altra partizione EFI (su un altro disco): non conta; Pop!_OS con systemd-boot ------
nuovo_computer
disco sda
partizione sda sda1 1 vfat $EFI 7777-8888
file sda1 EFI/systemd/systemd-bootx64.efi
file sda1 EFI/Pop_OS-1234/vmlinuz.efi
partizione sda sda2 2 ext4
sistema sda2 . "Pop!_OS" pop "ubuntu debian" 7777-8888
disco sdb
partizione sdb sdb1 1 ext4
sistema sdb1 . "Arch Linux" arch "" 9999-0000
uguale "Pop!_OS" "$(altri sda1 7777-8888)" "linux|Pop!_OS|systemd|/EFI/systemd/systemd-bootx64.efi|/dev/sda2|."
uguale "dischi interni" "$(dischi_interni | tr '\n' ' ')" "/dev/sda /dev/sdb "

# --- Valori di os-release e nomi ---------------------------------------------------------------------
printf 'NAME="Linux Mint"\nVERSION_ID=22.3\nID_LIKE='"'"'ubuntu debian'"'"'\n' >"$FINTO/os"
uguale "virgolette doppie" "$(valore "$FINTO/os" NAME)" "Linux Mint"
uguale "virgolette semplici" "$(valore "$FINTO/os" ID_LIKE)" "ubuntu debian"
uguale "senza virgolette" "$(valore "$FINTO/os" VERSION_ID)" "22.3"
uguale "tre nomi" "$(printf 'a|Fedora\nb|Ubuntu\nc|Windows\nd|Windows\n' | elenco_nomi)" "Fedora, Ubuntu e Windows"
uguale "cartelle non di sistemi" "$(nome_da_cartella BOOT)$(nome_da_cartella Dell)" ""

echo "$prove prove, $errori sbagliate"
[ "$errori" = 0 ]
