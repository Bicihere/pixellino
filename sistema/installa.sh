#!/bin/sh
# Installa il sistema dei giochi su Debian 13 minimo, oppure lo aggiorna. Da eseguire come root.
# Si può rieseguire quante volte si vuole: è anche il modo in cui si applica un aggiornamento.
# Non tocca le scelte del genitore (nome della bambina, limiti di tempo, password di Esercizi):
# quelle le imposta una volta sola la procedura guidata (../installazione/procedura-guidata).
# Serve la rete (pacchetti di Debian e risorse di GCompris).
#
# Con PIXELLINO_IMMAGINE=1 prepara invece l'immagine della chiavetta live (installazione/live/crea-live.sh),
# dentro la sua cartella (chroot): tutto come in un'installazione, tranne quello che vuole un computer acceso
# (avviare servizi, caricare le regole della rete, il menu di accensione). Quelle cose le fanno l'avvio della
# chiavetta e, dopo l'installazione con Calamares, il primo avvio.
set -eu
cd "$(dirname "$0")"
export DEBIAN_FRONTEND=noninteractive
IMMAGINE=${PIXELLINO_IMMAGINE:-}
# systemctl: nell'immagine i servizi si abilitano soltanto (partono all'avvio della chiavetta)
ricarica() { [ -n "$IMMAGINE" ] || systemctl daemon-reload; }
abilita() { if [ -n "$IMMAGINE" ]; then systemctl enable "$1"; else systemctl enable --now "$1"; fi; }

# --- Pacchetti di Debian ----------------------------------------------------------------------------
PACCHETTI="
lightdm plymouth openbox xserver-xorg-core xserver-xorg-video-all xserver-xorg-input-libinput xinit x11-xserver-utils
python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 fonts-noto-color-emoji
gcompris-qt tuxpaint tuxpaint-stamps-default tuxmath pysiogame kgeography blinken
pipewire-audio alsa-utils
timekpr-next espeak-ng
nftables gettext curl git
network-manager wpasupplicant
python3-venv
lxterminal openssh-server
unattended-upgrades
"
# Al primo avvio questo script gira dentro l'avvio del computer (giochi-primo-avvio.service), che finisce
# solo quando finisce lui. I pacchetti che avviano un loro servizio ordinato dopo la fine dell'avvio
# (timekpr: After=multi-user.target) aspetterebbero per sempre. Finché il computer si sta avviando,
# policy-rc.d dice ai pacchetti di non avviare i servizi: partono al riavvio che chiude la procedura.
# Così, a metà procedura, non parte nemmeno la schermata di accesso.
# Il file porta una marca: se un giro precedente è stato interrotto (computer spento a metà), il file
# rimasto si riconosce e si toglie. Un policy-rc.d messo da altri non si tocca.
POLICY=/usr/sbin/policy-rc.d
MARCA="messo da installa.sh dei giochi"
togli_policy() { if grep -qs "$MARCA" "$POLICY"; then rm -f "$POLICY"; fi; }
togli_policy
IN_AVVIO=
case "$(systemctl is-system-running 2>/dev/null || true)" in
initializing | starting) IN_AVVIO=1 ;;
esac
if [ -n "$IN_AVVIO$IMMAGINE" ] && [ ! -e "$POLICY" ]; then
	printf '#!/bin/sh\n# %s, durante il primo avvio: nessun servizio parte con apt\nexit 101\n' "$MARCA" >"$POLICY"
	chmod 755 "$POLICY"
	trap togli_policy EXIT
fi

# Debian fa da solo i suoi aggiornamenti (apt-daily, unattended-upgrades), spesso poco dopo l'accensione, proprio
# quando il genitore tocca "Aggiorna il sistema": apt si fermava con "Impossibile impostare il blocco" e
# l'aggiornamento risultava non riuscito (prova dell'aggiornamento alla versione-44). Si aspetta che finiscano,
# al massimo 10 minuti (sono servizi oneshot: mentre lavorano sono "activating"); in più apt aspetta il blocco.
aspetta_apt() {
	[ -z "$IMMAGINE" ] || return 0
	n=0
	while [ "$n" -lt 120 ] && systemctl show -p ActiveState --value apt-daily.service apt-daily-upgrade.service \
		2>/dev/null | grep -q -x -e activating -e active -e deactivating; do
		[ "$n" -gt 0 ] || echo "Aspetto che finiscano gli aggiornamenti automatici di Debian..."
		n=$((n + 1))
		sleep 5
	done
}
APT_ATTESA="-o DPkg::Lock::Timeout=600"

aspetta_apt
apt-get update
# shellcheck disable=SC2086 # l'elenco va diviso in parole
apt-get $APT_ATTESA install -y $PACCHETTI
# Voce femminile italiana; i pacchetti raccomandati non servono
# shellcheck disable=SC2086
apt-get $APT_ATTESA install -y --no-install-recommends festival festvox-italp16k

if [ -n "$IN_AVVIO" ]; then
	togli_policy
	trap - EXIT
	# La procedura guidata imposta subito i limiti con timekpra, che parla con il servizio: lo si avvia
	# adesso, senza aspettare la fine dell'avvio del computer (ordinamento ignorato solo per lui).
	systemctl is-active --quiet timekpr.service ||
		systemctl start --job-mode=ignore-dependencies timekpr.service
fi

# Aggiornamenti di Debian automatici, ogni giorno (configurazione standard di unattended-upgrades)
install -m 644 aggiornamenti-automatici.conf /etc/apt/apt.conf.d/52giochi-aggiornamenti-automatici

# --- Account dei giochi ------------------------------------------------------------------------------
# Il primo account dei giochi, "bambina": senza password (bloccata), entra solo con l'accesso automatico. Il
# nome vero e il genere li mette la procedura guidata. Tutti gli account dei giochi stanno nel gruppo
# "giochi" (progetto-multi-account.md): lo usano il blocco della rete, le regole polkit e
# account_giochi.py. Il resto della preparazione di ogni account è più sotto (prepara-account).
# "bambina" si crea solo se non c'è nessun account dei giochi: il genitore può averla cancellata (finestra
# "Bambini") lasciando gli altri, e un aggiornamento non deve rimetterla.
getent group giochi >/dev/null || addgroup --quiet giochi
if ! id bambina >/dev/null 2>&1 && [ -z "$(getent group giochi | cut -d: -f4)" ]; then
	adduser --disabled-password --comment "" bambina
fi
if id bambina >/dev/null 2>&1; then
	id -nG bambina | tr ' ' '\n' | grep -qx giochi || adduser --quiet bambina giochi
fi
install -D -m 644 account_giochi.py /usr/local/lib/pixellino/account_giochi.py

# --- Sessione "Giochi", schermata, protezioni --------------------------------------------------------
install -d -m 755 /opt/schermata
install -m 644 ../schermata/schermata.py ../schermata/app.toml ../schermata/stile.css /opt/schermata/
install -d -m 755 /opt/schermata/pixellino
install -m 644 ../grafica/schermata/*.png /opt/schermata/pixellino/      # i fotogrammi di Pixellino
install -m 644 ../voce/frasi.toml /opt/schermata/                          # le frasi di Pixellino
# Gioca con Pixellino: i giochi (python3-pygame c'è già: lo usa Esercizi) e le loro immagini
install -d -m 755 /opt/pixellino-gioca/grafica
install -m 644 ../gioca/comune.py ../gioca/musica_giochi.py ../gioca/gioca.py ../gioca/acchiappa.py ../gioca/lettere.py \
	../gioca/labirinto.py ../gioca/esplora.py ../gioca/arcobaleno.py ../gioca/progressi.py \
	../gioca/regali.py ../gioca/cartelle.py ../gioca/programma.py ../gioca/colonnina.py ../gioca/suoni.py ../gioca/avventura.py \
	../gioca/avventura.toml ../gioca/guardiano.py ../gioca/indovinelli.toml /opt/pixellino-gioca/
# Esplora l'Italia: la carta (preparata da gioca/dati/prepara-italia.py) e le parole di Pixellino
install -m 644 ../gioca/italia.json ../gioca/luoghi.toml ../gioca/cartoline.toml ../gioca/citta.toml \
	/opt/pixellino-gioca/
# le cartoline e le foto delle città: foto vere (preparate da gioca/dati/prepara-cartoline.py), con autore e
# licenza; la carta dal satellite (preparata da gioca/dati/prepara-satellite.py)
for cartella in cartoline citta satellite; do
	install -d -m 755 /opt/pixellino-gioca/$cartella
	rm -f /opt/pixellino-gioca/$cartella/*.jpg      # quelle tolte o cambiate nelle versioni nuove
	install -m 644 ../gioca/$cartella/*.jpg ../gioca/$cartella/*.json /opt/pixellino-gioca/$cartella/
done
rm -f /opt/pixellino-gioca/grafica/*.png          # le immagini delle versioni precedenti
install -m 644 ../grafica/gioca/*.png /opt/pixellino-gioca/grafica/
# la musica dei giochi (preparata da musica/musica.py): il tema di Pixellino, in giro sotto i giochi
install -d -m 755 /opt/pixellino-gioca/musica
install -m 644 ../musica/tema-giochi.ogg /opt/pixellino-gioca/musica/
install -D -m 755 gioca-con-pixellino /usr/local/bin/gioca-con-pixellino
install -D -m 755 sessione-giochi /usr/local/bin/sessione-giochi
install -D -m 755 accesso-genitore /usr/local/bin/accesso-genitore      # Ctrl+Alt+G
install -D -m 755 esercizi /usr/local/bin/esercizi
install -D -m 755 gcompris-giochi /usr/local/bin/gcompris-giochi
install -D -m 755 carte-geografiche /usr/local/bin/carte-geografiche
install -D -m 644 giochi.desktop /usr/share/xsessions/giochi.desktop
install -D -m 644 openbox.xml /etc/giochi/openbox.xml
# Dalla versione-38 il repository è pubblico e si scarica senza chiave: via quella in sola lettura del vecchio
# repository privato, sui PC installati prima (aggiorna-sistema corregge l'indirizzo).
rm -f /etc/giochi/chiave-github /etc/giochi/github-known-hosts
# timekpr si annota la console della schermata di accesso la prima volta che la vede e, a tempo finito,
# porta lì lo schermo. Le versioni fino alla 4 le facevano annotare la console 8 (Ctrl+Alt+G) invece della 7:
# negli aggiornamenti lo si riavvia perché la dimentichi (al primo avvio è appena partito).
if [ -z "$IN_AVVIO$IMMAGINE" ]; then systemctl try-restart timekpr.service; fi
# Menu di accensione (installazione/avvio-accanto): se è cambiato dall'installazione (VERSIONE_MENU), lo si rifà
# una volta. Solo dove la procedura guidata l'aveva già configurato. I computer installati con la versione 1
# hanno il segno in menu-mint.
VERSIONE_MENU=$(sed -n 's/^VERSIONE_MENU=//p' ../installazione/avvio-accanto)
MENU_FATTO=$(cat /var/lib/pixellino/menu-avvio 2>/dev/null || cat /var/lib/pixellino/menu-mint 2>/dev/null || echo 1)
if [ -z "$IN_AVVIO" ] && [ -f /etc/default/grub.d/50-pixellino.cfg ] && [ "$MENU_FATTO" -lt "$VERSIONE_MENU" ]; then
	echo "Aggiorno il menu di accensione..."
	sh ../installazione/avvio-accanto || echo "Il menu di accensione non è stato aggiornato: si può fare a mano" \
		"dall'altro sistema con  sudo sh configura-menu-altro.sh  (cartella pixellino della chiavetta)." >&2
fi
# Se su Windows compare BitLocker, Windows torna a partire da solo (installazione/controlla-bitlocker): il
# controllo gira a ogni accensione, dalla prossima.
install -D -m 644 pixellino-bitlocker.service /etc/systemd/system/pixellino-bitlocker.service
ricarica
systemctl enable pixellino-bitlocker.service
install -D -m 644 lightdm-bambina.conf /etc/lightdm/lightdm.conf.d/50-bambina.conf
# Più bambini: l'account che parte lo scrivono "Chi gioca?" e la finestra "Bambini" in 60-chi-gioca.conf (vale
# al posto di "bambina"). Se quell'account non c'è più, il file si toglie; se manca "bambina", parte il primo.
CHI_GIOCA=/etc/lightdm/lightdm.conf.d/60-chi-gioca.conf
membri=$(getent group giochi | cut -d: -f4 | tr ',' '\n')
if [ -f "$CHI_GIOCA" ] && ! echo "$membri" | grep -qx "$(sed -n 's/^autologin-user=//p' "$CHI_GIOCA")"; then
	rm -f "$CHI_GIOCA"
fi
if [ ! -f "$CHI_GIOCA" ] && ! id bambina >/dev/null 2>&1 && [ -n "$membri" ]; then
	printf '[Seat:*]\nautologin-user=%s\n' "$(echo "$membri" | head -n 1)" >"$CHI_GIOCA"
fi
install -D -m 644 xorg-niente-console.conf /etc/X11/xorg.conf.d/50-niente-console.conf
install -D -m 644 sysrq-bambini.conf /etc/sysctl.d/50-sysrq-bambini.conf
[ -n "$IMMAGINE" ] || sysctl -q -p /etc/sysctl.d/50-sysrq-bambini.conf
# Nessuna rete per gli account dei giochi: le regole le scrive blocco-rete con gli account del gruppo
# "giochi" (fino alla versione-40 erano in un file fisso, /etc/giochi/blocco-rete-bambina.nft)
install -D -m 755 blocco-rete /usr/local/sbin/blocco-rete
rm -f /etc/giochi/blocco-rete-bambina.nft
install -D -m 644 blocco-rete-bambina.service /etc/systemd/system/blocco-rete-bambina.service
ricarica
abilita blocco-rete-bambina.service
# Le regole nuove subito, in una transazione (un restart del servizio toglierebbe la tabella per un attimo)
[ -n "$IMMAGINE" ] || /usr/local/sbin/blocco-rete

# --- La chiavetta live (progetto-live.md) ---------------------------------------------------------------
# Il servizio parte solo dalla chiavetta ("boot=live"): pulsante "Installa Pixellino" nella schermata e
# permesso di aprire l'installatore. Sui computer installati c'è ma non fa niente.
install -D -m 755 pixellino-live /usr/local/sbin/pixellino-live
install -D -m 644 pixellino-live.service /etc/systemd/system/pixellino-live.service
install -D -m 755 installa-pixellino /usr/local/sbin/installa-pixellino
install -D -m 644 net.pixellino.installa.policy /usr/share/polkit-1/actions/net.pixellino.installa.policy
# "Togli Pixellino dal computer" (versione-43): anche questo solo dalla chiavetta
install -D -m 755 togli-pixellino /usr/local/sbin/togli-pixellino
install -D -m 644 net.pixellino.togli.policy /usr/share/polkit-1/actions/net.pixellino.togli.policy
ricarica
systemctl enable pixellino-live.service

# --- Pixellino: schermata di accensione e sfondo dell'accesso del genitore -----------------------------
install -d -m 755 /usr/share/pixellino
install -m 644 ../grafica/sfondo.png ../grafica/qr-donazioni.png /usr/share/pixellino/
install -D -m 644 lightdm-greeter-pixellino.conf /etc/xdg/lightdm/lightdm-gtk-greeter.conf.d/50-pixellino.conf
TEMA_ACCENSIONE=/usr/share/plymouth/themes/pixellino
install -d -m 755 "$TEMA_ACCENSIONE"
install -m 644 plymouth/pixellino.plymouth plymouth/pixellino.script ../grafica/accensione.png \
	../grafica/plymouth/*.png "$TEMA_ACCENSIONE/"
install -D -m 644 grub-pixellino.cfg /etc/default/grub.d/40-pixellino.cfg      # "quiet splash"
# Il tema finisce nell'initramfs: va rifatto (mezzo minuto) solo se il tema scelto cambia. Un aggiornamento
# delle immagini del tema, a tema uguale, arriva con il prossimo initramfs (per esempio un kernel nuovo).
if [ "$(plymouth-set-default-theme)" != pixellino ]; then
	plymouth-set-default-theme pixellino
	update-initramfs -u
fi
# Nell'immagine il menu di accensione non c'è ancora: lo scrive Calamares quando installa
[ -n "$IMMAGINE" ] || update-grub

# --- La voce di Pixellino: Piper con la voce Serena -------------------------------------------------
# Piper non è nei pacchetti di Debian: si installa con pip in un ambiente a parte, a una versione fissata.
# La voce si scarica da una revisione fissata dell'archivio delle voci e se ne controllano le impronte.
# Se qualcosa non va (per esempio manca la rete) l'installazione continua: la schermata usa Festival.
VOCE=/opt/pixellino-voce
PIPER_VERSIONE=1.9.2
VOCI=https://huggingface.co/rhasspy/piper-voices/resolve/97f2183611472245675bc257b5849a85ad0e853e/it/it_IT/serena/medium
VOCI_EN=https://huggingface.co/rhasspy/piper-voices/resolve/97f2183611472245675bc257b5849a85ad0e853e/en/en_GB/cori/medium
scarica_controllato() {   # URL FILE IMPRONTA: scarica solo se manca o è diverso
	if [ -f "$2" ] && echo "$3  $2" | sha256sum -c --quiet 2>/dev/null; then return 0; fi
	curl -fsSL --retry 3 -o "$2.nuovo" "$1" || return 1
	echo "$3  $2.nuovo" | sha256sum -c --quiet || { rm -f "$2.nuovo"; return 1; }
	mv "$2.nuovo" "$2"
}
installa_voce() {
	install -d -m 755 "$VOCE" || return 1
	if [ "$("$VOCE/venv/bin/python" -c 'import importlib.metadata as m; print(m.version("piper-tts"))' 2>/dev/null)" != "$PIPER_VERSIONE" ]; then
		python3 -m venv "$VOCE/venv" || return 1
		"$VOCE/venv/bin/pip" install -q --disable-pip-version-check "piper-tts==$PIPER_VERSIONE" || return 1
	fi
	scarica_controllato "$VOCI/it_IT-serena-medium.onnx" "$VOCE/it_IT-serena-medium.onnx" \
		fe4e26b2c1236e2a44d2e295cad564d94a0d8b0a9fca1ccdfd70dd4af3116eb5 || return 1
	scarica_controllato "$VOCI/it_IT-serena-medium.onnx.json" "$VOCE/it_IT-serena-medium.onnx.json" \
		14cb4995874138b2792ae07753b5540942124761af9ae6609f9b520f28837881 || return 1
	# La scheda della voce: licenza CC-BY-4.0, va citata la fonte (dati committa/serena-synthetic-it-27h)
	scarica_controllato "$VOCI/MODEL_CARD" "$VOCE/MODEL_CARD" \
		1d0dbdc0182d19f6510fd3dcd2893587912a65f8cafe6da57754863f168bbe7e || return 1
	# La voce inglese (Cori, inglese britannico) per gli indovinelli in inglese del guardiano dell'avventura.
	# Facoltativa: se non si scarica, i pezzi in inglese li dice la voce italiana. Licenza CC-BY-4.0, da citare
	# (dati Hi-Fi TTS di NVIDIA, voce di Cori Samuel per LibriVox): la sua scheda è MODEL_CARD-en_GB-cori.
	if ! { scarica_controllato "$VOCI_EN/en_GB-cori-medium.onnx" "$VOCE/en_GB-cori-medium.onnx" \
			2e0a55e140de672aa19b182602b407607bd2e6c35fc6020c0b1516053c02e995 &&
		scarica_controllato "$VOCI_EN/en_GB-cori-medium.onnx.json" "$VOCE/en_GB-cori-medium.onnx.json" \
			7204f5ead17759278419129290e51ebb414f09f7ac6cd0e567532592956bbbac &&
		scarica_controllato "$VOCI_EN/MODEL_CARD" "$VOCE/MODEL_CARD-en_GB-cori" \
			b1cdf93d1b0586941518677eb69c4ebd2db65573c57daeb7e45d3a658aae6cb8; }; then
		echo "Attenzione: voce inglese non installata: l'inglese lo dirà la voce italiana" >&2
		[ -f "$VOCE/en_GB-cori-medium.onnx.json" ] || rm -f "$VOCE/en_GB-cori-medium.onnx"   # senza .json non va
	fi
	install -m 644 ../voce/voce_pixellino.py ../voce/parla.py "$VOCE/" || return 1
	# Prova: la voce si carica e dice una parola (senza suonarla)
	"$VOCE/venv/bin/python" -c "import sys; sys.path.insert(0, '$VOCE'); from voce_pixellino import VocePixellino; VocePixellino(__import__('pathlib').Path('$VOCE/it_IT-serena-medium.onnx')).suono('Ciao')" || return 1
}
if installa_voce; then
	echo "Voce di Pixellino installata in $VOCE"
else
	echo "Attenzione: voce di Pixellino non installata (manca la rete?): la schermata userà Festival" >&2
fi

# --- Audio -------------------------------------------------------------------------------------------
# Volume iniziale di PipeWire all'80% (scala cubica: 0,8³ = 0,512; il predefinito è 0,064, cioè il 40%).
# Vale per le schede che PipeWire non ha ancora visto: non cambia un volume già scelto.
install -D -m 644 volume-giochi.conf /etc/wireplumber/wireplumber.conf.d/50-volume-giochi.conf
# Volume della scheda (ALSA) solo la prima volta: dopo, resta quello salvato. Non tutte le schede hanno
# il controllo "Master": in quel caso non si fa nulla.
if [ ! -e /var/lib/alsa/asound.state ]; then
	amixer -q sset Master 80% unmute 2>/dev/null && alsactl store || true
fi

# --- Impostazioni dei giochi in ogni account dei giochi ---------------------------------------------
# GCompris, KGeography, le risorse di GCompris e timekpr ("lock"): prepara-account, per ogni account del
# gruppo "giochi". Al primo avvio timekpr lo imposta la procedura guidata (IN_AVVIO).
# Nell'immagine timekpr non è acceso: anche lì lo imposta la procedura guidata, al primo avvio.
[ -z "$IMMAGINE" ] || IN_AVVIO=1
export IN_AVVIO
for account in $(getent group giochi | cut -d: -f4 | tr ',' ' '); do
	id "$account" >/dev/null 2>&1 && sh ./prepara-account "$account"
done

# --- Schermata di accesso del genitore ---------------------------------------------------------------
# Mostra l'elenco degli utenti (greeter-hide-users=false in 50-bambina.conf) con il genitore già scelto: basta
# scrivere la password. Gli account dei giochi si nascondono in /etc/lightdm/users.conf (account-giochi lo
# riscrive quando ne crea o toglie uno). Se una volta si è scelto "Altri...", la schermata lo ricorderebbe e
# ripartirebbe con la casella del nome vuota: lo si dimentica.
python3 -I /usr/local/lib/pixellino/account_giochi.py nascondi-all-accesso
sed -i '/^last-user=\*other$/d' /var/lib/lightdm/.cache/lightdm-gtk-greeter/state 2>/dev/null || true

# --- Traduzioni --------------------------------------------------------------------------------------
# Traduzioni italiane mancanti nei pacchetti (traduzioni/NOME.po per il catalogo NOME.mo).
# Il catalogo del pacchetto viene spostato da parte con dpkg-divert (gli aggiornamenti scrivono lì, in
# NOME.mo.distrib) e al suo posto va l'unione: le nostre traduzioni prima, poi quelle del pacchetto.
# Dopo un aggiornamento del gioco basta rilanciare questo script per rifare l'unione.
CATALOGHI=/usr/share/locale/it/LC_MESSAGES
TMP=$(mktemp -d)
for po in traduzioni/*.po; do
	nome=$(basename "$po" .po)
	dpkg-divert --local --rename --divert "$CATALOGHI/$nome.mo.distrib" --add "$CATALOGHI/$nome.mo"
	msgunfmt -o "$TMP/$nome-pacchetto.po" "$CATALOGHI/$nome.mo.distrib"
	msgcat --use-first -o "$TMP/$nome.po" "$po" "$TMP/$nome-pacchetto.po"
	msgfmt --check-format -o "$TMP/$nome.mo" "$TMP/$nome.po"
	install -m 644 "$TMP/$nome.mo" "$CATALOGHI/$nome.mo"
done
rm -rf "$TMP"

# --- Accesso SSH -----------------------------------------------------------------------------------
# Per intervenire da un altro computer. Solo gli amministratori (gruppo sudo), mai root.
install -D -m 644 ssh-giochi.conf /etc/ssh/sshd_config.d/50-giochi.conf
# sshd -t vuole /run/sshd, che esiste solo mentre il servizio è attivo (o appena installato il pacchetto)
install -d -m 755 /run/sshd
sshd -t
if [ -z "$IMMAGINE" ] && systemctl is-active --quiet ssh; then systemctl reload ssh; fi

# --- Amministratori ----------------------------------------------------------------------------------
# Amministratori (gruppo sudo): il gruppo timekpr apre loro "Tempo di gioco" e il pannello di timekpr senza password
# (vale dal prossimo accesso) e il loro menu di Openbox ha "Tempo di gioco", "Torna ai giochi",
# "Progressi dei giochi", "Musica dei giochi", "Aggiorna il sistema" e "Sostieni Pixellino"; le stesse voci sono icone sulla loro scrivania
# (scrivania-genitore, avviata da ~/.config/openbox/autostart).
# Un amministratore aggiunto più avanti ha bisogno di rieseguire questo script.
install -D -m 644 genitore-torna-ai-giochi.rules /etc/polkit-1/rules.d/50-genitore-torna-ai-giochi.rules
install -D -m 644 genitore-aggiornamenti.rules /etc/polkit-1/rules.d/50-genitore-aggiornamenti.rules
install -D -m 755 aggiorna-sistema /usr/local/sbin/aggiorna-sistema
install -D -m 755 aggiornamenti /usr/local/bin/aggiornamenti
install -D -m 644 genitore-progressi.rules /etc/polkit-1/rules.d/50-genitore-progressi.rules
# Il codice di recupero della password del genitore: lo crea la procedura guidata (o la finestra "Codice di
# recupero"), lo usa "Ho dimenticato la password" nella domanda di Ctrl+Alt+G. La regola polkit permette
# agli amministratori di crearlo e alla bambina solo di provare a usarlo.
install -D -m 755 codice-recupero /usr/local/sbin/codice-recupero
install -D -m 755 codice-recupero-genitore /usr/local/bin/codice-recupero-genitore
install -D -m 644 codice-recupero.rules /etc/polkit-1/rules.d/50-codice-recupero.rules
# Gli account dei giochi, uno per bambino (finestra "Bambini" del genitore; progetto-multi-account.md)
install -D -m 755 account-giochi /usr/local/sbin/account-giochi
install -D -m 644 account-giochi.rules /etc/polkit-1/rules.d/50-account-giochi.rules
install -D -m 755 bambini-genitore /usr/local/bin/bambini-genitore
install -D -m 755 cambia-giocatore /usr/local/sbin/cambia-giocatore
install -D -m 644 cambia-giocatore.rules /etc/polkit-1/rules.d/50-cambia-giocatore.rules
install -D -m 755 progressi-giochi /usr/local/sbin/progressi-giochi
install -D -m 755 progressi-bambina /usr/local/bin/progressi-bambina
install -D -m 755 tempo-bambina /usr/local/bin/tempo-bambina
install -D -m 755 scrivania-genitore /usr/local/bin/scrivania-genitore
# La rete, anche Wi-Fi (progetto-live.md): la gestisce NetworkManager e la sceglie il genitore dalla finestra
# "Wi-Fi"; la regola polkit lo permette agli amministratori e lo nega agli account dei giochi. La rete scelta
# nell'installatore di Debian (in /etc/network/interfaces, con ifupdown) passa a NetworkManager: vale dal
# prossimo riavvio, così un aggiornamento in corso non perde la connessione.
install -D -m 755 wifi-genitore /usr/local/bin/wifi-genitore
install -D -m 644 wifi-genitore.rules /etc/polkit-1/rules.d/50-wifi-genitore.rules
install -D -m 755 wifi-da-interfaces /usr/local/sbin/wifi-da-interfaces
/usr/local/sbin/wifi-da-interfaces
install -D -m 755 sostieni-pixellino /usr/local/bin/sostieni-pixellino
# "Musica dei giochi": accenderla, spegnerla, il volume. La scelta sta in /etc/giochi/musica, del gruppo sudo (gli
# amministratori la cambiano senza password, i bambini la leggono soltanto); in un aggiornamento resta quella del
# genitore.
install -D -m 755 musica-giochi /usr/local/bin/musica-giochi
install -d -m 755 /etc/giochi
[ -e /etc/giochi/musica ] || printf 'accesa = true\nvolume = 5\n' >/etc/giochi/musica
chgrp sudo /etc/giochi/musica
chmod 664 /etc/giochi/musica
# Il pannello annota qui l'orario normale del giorno cambiato "solo per oggi" (gruppo timekpr: tutti gli
# amministratori); tempo-bambina-ripristina lo rimette dopo la mezzanotte e all'accensione.
install -d -m 2775 -g timekpr /var/lib/tempo-bambina
install -D -m 644 tempo-bambina-ripristina.service /etc/systemd/system/tempo-bambina-ripristina.service
install -D -m 644 tempo-bambina-ripristina.timer /etc/systemd/system/tempo-bambina-ripristina.timer
ricarica
abilita tempo-bambina-ripristina.timer
# Ogni amministratore: prepara-genitore (lo usa anche Calamares per il genitore appena creato). Nell'immagine
# della chiavetta non ce n'è nessuno.
for utente in $(getent group sudo | cut -d: -f4 | tr , ' '); do
	sh ./prepara-genitore "$utente"
done

# Versione installata, per "Aggiorna il sistema": l'etichetta git "versione-N" della cartella da cui si
# installa; "sviluppo" se non è una versione segnata (per esempio nella VM di sviluppo).
versione=$(git -C .. describe --tags --exact-match --match 'versione-*' 2>/dev/null || echo sviluppo)
install -d -m 755 /etc/giochi
echo "$versione" >/etc/giochi/versione

# aggiorna-sistema, dopo questo script, fa "apt-get upgrade": quello delle versioni fino alla 43 non aspetta il
# blocco, quindi si aspetta qui che Debian abbia finito i suoi aggiornamenti
aspetta_apt
echo "Fatto. Per applicare: sudo systemctl restart lightdm (oppure riavvia)."
