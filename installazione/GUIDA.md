# Guida: installare Pixellino accanto al sistema di sempre

Pixellino è il computer dei giochi dei bambini. Si installa sullo stesso disco del sistema che c'è già
(Linux Mint, Ubuntu, Windows, Fedora...), in uno spazio libero: l'altro sistema resta com'è e parte come
sempre; Pixellino si sceglie all'accensione. Non si può installare accanto a Debian o a un sistema derivato
che si avvia dalla stessa cartella (per esempio LMDE o MX Linux): l'installazione se ne accorge e si ferma
senza cambiare nulla.

> [!NOTE]
> Pixellino modifica l'avvio del computer: l'installazione è a tuo rischio (punto 6 della [licenza](../LICENZA.md)).
> Come prima di ogni intervento sul disco, è una buona idea fare una copia dei documenti importanti.

Servono:

- il computer, acceso almeno una volta con il suo sistema di sempre;
- una chiavetta USB da almeno 4 GB (verrà cancellata) e il file `pixellino-versione-N.iso` (circa 1,4 GB),
  che si scarica dalla pagina [Releases](https://github.com/Bicihere/pixellino/releases/latest) di Pixellino,
  nella sezione "Assets" (non "Source code", che è il codice);
- circa mezz'ora. **Internet non serve:** sulla chiavetta c'è già tutto, giochi compresi.

Preferisci guardare? Nel [video tutorial dell'installazione](https://youtu.be/jaT1afmN6QE) (4 minuti) Pixellino fa vedere tutti i
passaggi di questa guida, uno per uno.

## 1. Prima di cominciare

Pixellino si fa spazio da solo, durante l'installazione: riduce la partizione del sistema che c'è già e si
prende **20 GB** (non di più). All'altro sistema restano sempre almeno **10 GB liberi**: se non li ha,
l'installazione non lo riduce e si ferma senza cambiare nulla. In tutto servono quindi almeno **30 GB
liberi** nel sistema di sempre. Non serve preparare lo spazio prima.

Fai una copia dei documenti importanti: ridurre una partizione è sicuro, ma non a rischio zero.

**Accanto a Windows**, due cose da fare in Windows, una volta sola:

1. **BitLocker:** se Windows è cifrato con BitLocker (succede da solo su molti portatili con Windows 11),
   l'installazione non può ridurlo. Procurati la **chiave di ripristino** (è nel tuo account Microsoft,
   alla pagina `https://aka.ms/myrecoverykey`: scrivila su un foglio), poi togli la cifratura:
   Impostazioni → Privacy e sicurezza → **Crittografia dispositivo** → disattiva (oppure "Gestisci
   BitLocker" nel Pannello di controllo → Disattiva BitLocker) e aspetta che finisca.
2. **Avvio rapido:** spegnilo, perché con l'avvio rapido Windows non si spegne davvero e lascia il disco
   occupato. Pannello di controllo → Opzioni risparmio energia → "Specifica comportamento dei pulsanti di
   alimentazione" → "Modifica le impostazioni attualmente non disponibili" → togli la spunta a
   **Attiva avvio rapido** → Salva. Poi spegni Windows normalmente.

**Accanto a Linux** (Mint, Ubuntu e simili) non c'è niente da preparare. Con i sistemi che usano `btrfs`
(per esempio Fedora) i limiti dei 20 GB e dei 10 GB liberi non valgono: la barra va regolata a occhio,
lasciando all'altro sistema un buon margine.

## 2. Preparare la chiavetta di Pixellino

Il file `pixellino-versione-N.iso` va scritto **così com'è** sulla chiavetta (non copiato come un file):

- **da Windows:** con il programma gratuito **Rufus**: scegli la chiavetta e il file, clicca **Avvia** e,
  se lo chiede, scegli **Scrivi in modalità immagine DD**;
- **da Mac o da Linux:** con il programma gratuito **Balena Etcher**: scegli il file, la chiavetta e
  **Flash**; da Linux Mint va bene anche il tasto destro sul file → **Apri con "Scrittura immagine USB"**.

Non usare chiavette **Ventoy**: con il Secure Boot acceso chiedono di registrare una chiave e spesso non
partono. La chiavetta scritta così parte anche con il Secure Boot acceso: non serve spegnerlo.

## 3. Provare e installare Pixellino

1. Con la chiavetta inserita, accendi il computer e apri il **menu di avvio del PC** (di solito si preme
   F12, F11, F8 o Esc subito all'accensione: dipende dalla marca). Scegli la chiavetta, **quella con "UEFI"
   nel nome** se compare due volte.
2. Compare il menu di Pixellino:
   - **Prova Pixellino** apre i giochi dalla chiavetta, senza installare niente: il bambino può provarli
     subito (niente viene salvato). In alto a destra c'è il pulsante **Installa Pixellino**;
   - **Installa Pixellino** apre subito l'installazione;
   - la voce "grafica semplice" serve solo se lo schermo non si vede bene.
3. L'installazione ha poche pagine; si va avanti con **Avanti**:
   - **Benvenuto** e un breve **promemoria**.
   - **Partizioni:** per tenere il sistema di sempre scegli **Installare a fianco**. Nella barra
     **Corrente** tocca la partizione del sistema (con Windows è la più grande, con la scritta **NTFS**).
     Compare la barra **Dopo**: trascina la linea che divide i due colori **tutta a sinistra**, finché
     non si ferma: a Pixellino vanno 20 GB, il resto resta all'altro sistema. Se premi Avanti senza
     trascinarla, l'installazione si ferma prima di cambiare il disco, e si riprova.
     **Sostituire una partizione** serve solo per reinstallare Pixellino (le partizioni di Windows e degli
     altri sistemi non si possono cancellare). **Cancellare disco** solo se il computer sarà soltanto per
     Pixellino: quello che c'è sul disco si perde.
   - **La password del genitore**, due volte. Il nome del genitore è già scritto.
   - **Riepilogo:** controlla che la partizione del tuo sistema venga solo ridotta, poi **Installa** e
     **Installa ora**. La copia dura circa un quarto d'ora.
4. Alla fine compare **"Tutto fatto."**: tocca **Fatto**. Quando lo schermo lo dice, **togli la
   chiavetta**, poi premi **Invio**: il computer si riavvia.

## 4. Primo avvio: le domande di Pixellino

Al riavvio parte Pixellino con alcune domande. Si risponde con il mouse:

1. chi giocherà (un bambino o una bambina: Pixellino userà le parole giuste) e il suo nome;
2. quanti minuti al giorno può giocare, dal lunedì al venerdì e nel fine settimana;
3. da che ora a che ora;
4. una password per le impostazioni di "Esercizi" (serve a te, non a chi gioca);
5. il riepilogo: **Prepara Pixellino** (basta un minuto, senza internet);
6. il **codice di recupero** (serve se dimentichi la password: vedi "Uso di tutti i giorni"): scrivilo su
   un foglio, spunta la casella e premi **Avanti**; poi **Riavvia il computer**.

Da quel momento, a ogni accensione compare il **menu dei sistemi**: è il menu di tutto il computer, su
fondo scuro, e solo la prima riga, **Pixellino**, è colorata con il suo disegno. Se non tocchi niente, dopo
10 secondi parte l'altro sistema (la seconda riga, già scelta) come sempre; per i giochi sali su
**Pixellino** con le frecce e premi Invio. Accanto a Linux Mint e Ubuntu è il loro menu, con Pixellino in
più; accanto a Windows, Fedora e agli altri è il menu di Pixellino.

**Windows con BitLocker** fa eccezione: avviato dal menu di Pixellino chiederebbe la chiave di ripristino.
Se BitLocker è acceso (per esempio riacceso dopo l'installazione), all'accensione parte Windows come prima,
e per i giochi si apre il menu di avvio del PC (F12, F11, F8 o Esc subito all'accensione) e si sceglie
**Pixellino**. Per avere di nuovo il menu a ogni accensione: in Windows togli la cifratura (vedi sopra) e
aspetta che finisca; poi entra in Pixellino come genitore, apri il Terminale e scrivi
`sudo sh /opt/sistema-bambini/installazione/avvio-accanto`.

> **Attenzione se accendi BitLocker dopo aver installato Pixellino.** Pixellino controlla BitLocker a ogni
> sua accensione: se lo trova, da quel momento lascia partire Windows da solo e Pixellino si sceglie dal
> menu di avvio del PC, come sopra. Ma se dopo aver acceso BitLocker la prima cosa che avvii è Windows dal
> menu di Pixellino, quella volta Windows chiede la **chiave di ripristino**. Per evitarlo: dopo aver acceso
> BitLocker (o se Windows te lo propone), alla prima accensione scegli **Pixellino**, aspetta la schermata
> dei giochi e spegni; da lì in poi Windows parte da solo. Tieni comunque la chiave a portata di mano (è
> nel tuo account Microsoft, `https://aka.ms/myrecoverykey`).

Se qualcosa va storto Pixellino lo dice: alla prossima accensione le domande ripartono da capo.

## Uso di tutti i giorni

- **Accensione:** nel menu scegli **Pixellino** (con BitLocker: dal menu di avvio del PC). Si apre da sola la schermata dei giochi,
  senza password, con Pixellino che saluta.
- **Il tempo:** in alto c'è quanto tempo resta; mentre gioca, in alto a destra sopra il gioco, un piccolo
  orologio con lo spicchio colorato mostra il tempo che resta (verde, poi arancione negli ultimi 10 minuti
  e rosso negli ultimi 5). Negli ultimi minuti Pixellino è stanco; quando il tempo
  finisce, o fuori dall'orario permesso, il gioco aperto si chiude e resta la buonanotte (Pixellino che
  dorme) con il tasto **Spegni il computer**.
- **Entrare durante i giochi:** premi **Ctrl+Alt+G**. Compare la domanda "Vuoi entrare come
  genitore?" con "No, continua a giocare" già selezionato: scegli **Sì, entra**. I giochi aperti si chiudono e il tempo di gioco
  si ferma; con "Torna ai giochi" ricominciano da capo.
- **Il genitore:** nella schermata di accesso **Genitore** è già scelto: scrivi la tua password. Sulla **scrivania**
  ci sono le icone delle tue funzioni (un clic per aprirle); le stesse voci sono anche nel menu del **tasto
  destro**:
  - **Tempo di gioco:** a sinistra **Oggi**: quanto può ancora giocare, i pulsanti per aggiungere o
    togliere minuti, "Porta il tempo rimasto a…", "Oggi può giocare fino alle…", **Senza limiti per oggi**,
    **Basta per oggi** e **Torna alle regole normali per oggi**. Quello che cambi qui vale solo per oggi:
    domani tornano le regole. Il tempo aggiunto si usa solo dentro l'orario: se l'orario lo taglia (per
    esempio 15 minuti aggiunti alle 19:55 con l'orario fino alle 20) compare un avviso con il pulsante per
    allungare l'orario di oggi. A destra le **Regole di tutti i giorni**: minuti, dalle e alle per ogni giorno,
    anche a mezze ore, da confermare con **Salva le regole**. Con più bambini, in alto **Per chi:** sceglie il
    bambino, e **Applica a tutti i bambini** salva le stesse regole per tutti. **Impostazioni avanzate** apre il
    pannello completo di timekpr, per i casi rari;
  - **Torna ai giochi:** chiude la tua sessione e fa ripartire i giochi da capo;
  - **Progressi dei giochi:** a che punto è chi gioca in ogni gioco di "Gioca con Pixellino"
    (livello, stelline, sfida), con il tasto **Cancella** per far ripartire un gioco dal livello 1 (per
    esempio dopo averlo provato voi); con più bambini, in alto **Per chi:**;
  - **Musica dei giochi:** la musica di "Gioca con Pixellino" (il tema di Pixellino, leggero sotto i giochi):
    accenderla o spegnerla e sceglierne il volume da 1 a 10; **Fai sentire** la suona al volume scelto. Nei
    giochi di parole e di numeri è più bassa e quando Pixellino parla si abbassa ancora. Vale per tutti i
    bambini;
  - **Bambini:** un account per ogni bambino, ognuno con il suo nome, il suo tempo di gioco e i suoi
    progressi. **Aggiungi un bambino** chiede il nome e se è un bambino o una bambina (tempo e orari partono
    da quelli del primo); **Cambia** corregge nome e bambino/bambina; **Cancella** toglie l'account con i suoi
    progressi (non si può annullare; l'ultimo account resta). Con più bambini, all'accensione la schermata
    dei giochi chiede **"Chi gioca?"**: ognuno tocca il suo nome. Il pulsante **👥 Chi gioca?** in alto (e
    nella buonanotte, quando un bambino ha finito il suo tempo) fa giocare un altro;
  - **Wi-Fi:** le reti qui vicino; **Collega** e la password per sceglierne una, **Dimentica** per non
    ricollegarsi più. Il computer ricorda la rete e si ricollega da solo; i bambini restano comunque senza
    internet;
  - **Aggiorna il sistema:** scarica e installa la nuova versione di Pixellino, se c'è (mostra prima le
    novità e chiede conferma);
  - **Terminale:** per dare comandi, per esempio se un aggiornamento non riesce;
  - **Codice di recupero:** crea un codice nuovo per quando dimentichi la password (vedi sotto); quello di
    prima non vale più;
  - **Esci.**

  In alto a destra, staccata dalle altre, c'è l'icona **Sostieni Pixellino**: Pixellino è gratuito per
  le famiglie; se vuoi lasciare una donazione libera, lì trovi il codice QR da inquadrare con il telefono e
  l'indirizzo della pagina (ko-fi.com/pixellino).
- **Il codice di recupero:** alla fine della procedura guidata Pixellino mostra un codice come
  `K7QM-3XRA-PZ9D`. Scrivilo su un foglio o fotografalo, e conservalo con i documenti, lontano dai bambini.
  Se un giorno **dimentichi la password**: dalla schermata dei giochi premi **Ctrl+Alt+G**, poi **Ho dimenticato
  la password**, scrivi il codice e la password nuova (con la casella spuntata vale anche per "Esercizi").
  Il codice usato non vale più: compare quello nuovo, da conservare al posto del vecchio. Dopo tre codici
  sbagliati bisogna aspettare un po' prima di riprovare.
- Gli aggiornamenti di sicurezza si installano da soli ogni giorno.
- **Da un altro computer:** Pixellino accetta collegamenti SSH, solo per il genitore:
  `ssh genitore@INDIRIZZO` (l'indirizzo IP si legge nella pagina del router).

## Se qualcosa non va

| Cosa succede | Cosa fare |
|---|---|
| Alla fine della procedura compare "Fatto, manca un passo!" | Pixellino non è riuscito ad aggiungersi al menu dell'altro sistema (succede se è cifrato). Sull'altro sistema: inserisci la chiavetta, entra nella cartella `pixellino`, tasto destro → "Apri nel terminale", scrivi `sudo sh configura-menu-altro.sh` e premi Invio |
| Nel menu c'è una voce "Debian … (su /dev/…)" che dà l'errore "bad shim lock signature" | Non usarla: usa **Pixellino**. Sull'altro sistema rilancia `configura-menu-altro.sh` come sopra: la voce sparisce |
| Accanto a Linux Mint o Ubuntu: all'accensione partono subito i giochi, senza il menu | Il PC ha rimesso Pixellino al primo posto (succede dopo un aggiornamento o un reset del BIOS). Riaccendi e premi **Esc** più volte subito dopo il logo del PC: compare un menu con l'altro sistema. Per sistemare per sempre: nelle impostazioni del BIOS, alla voce dell'ordine di avvio (Boot), metti l'altro sistema (per Mint si chiama "ubuntu") prima di "Pixellino" |
| Accanto a Windows: all'accensione parte subito Windows, senza il menu | Un grande aggiornamento di Windows si è rimesso al primo posto. Apri il menu di avvio del PC (F12, F11, F8 o Esc), scegli **Pixellino**, entra come genitore e nel Terminale scrivi `sudo sh /opt/sistema-bambini/installazione/avvio-accanto`: il menu torna |
| Windows chiede la chiave di ripristino di BitLocker | Succede se BitLocker è stato acceso dopo Pixellino e Windows è partito dal menu di Pixellino. Scrivi la chiave (è nel tuo account Microsoft, `https://aka.ms/myrecoverykey`): Windows riparte. Poi riaccendi e scegli **Pixellino**: si accorge da solo di BitLocker e da lì in poi Windows parte senza menu (Pixellino dal menu di avvio del PC) |
| L'ora di Windows è sbagliata di un'ora o due | Da Pixellino, come genitore, nel Terminale: `sudo timedatectl set-local-rtc 1`; poi in Windows correggi l'ora una volta |
| L'installazione dice "La chiavetta è partita nel modo sbagliato" | Spegni, riaccendi e nel menu di avvio del PC scegli la voce della chiavetta con "UEFI" nel nome |
| Nella pagina Partizioni la partizione di Windows non si può ridurre, o l'installazione si ferma dicendo "non è stata ridotta" | La barra non era tutta a sinistra: chiudi, riapri l'installazione e trascinala fino in fondo. Se succede ancora: Windows ha meno di 10 GB liberi (libera spazio in Windows), è cifrato con BitLocker o ha l'avvio rapido acceso (vedi "Prima di cominciare"). Il disco non è cambiato |
| L'installazione dice "c'è Windows o un altro sistema: Pixellino non lo cancella" | Hai scelto "Sostituire una partizione" su Windows o su un altro sistema: riapri l'installazione e scegli **Installare a fianco**. Il disco non è cambiato |
| L'installazione dice "C'è già un sistema della famiglia Debian" | Pixellino non può stare accanto a Debian o ai derivati che si avviano dalla sua stessa cartella (LMDE, MX Linux...): non è cambiato nulla |
| Dopo l'installazione riparte la chiavetta ("Pixellino è già installato") | La chiavetta è ancora inserita: scegli **No**, spegni, togli la chiavetta e riaccendi |
| Le domande del primo avvio si fermano con un errore | Riaccendi il computer: le domande ripartono da capo |
| Ho dimenticato la password del genitore | Dalla schermata dei giochi premi **Ctrl+Alt+G** → **Ho dimenticato la password** e usa il codice di recupero (vedi "Uso di tutti i giorni"). Se sei già nella schermata di accesso: in alto a destra il simbolo di spegnimento → **Riavvia**, e ripartono i giochi |
| Ho dimenticato la password e ho perso anche il codice di recupero | Serve un altro sistema Linux: quello che c'è accanto a Pixellino (Mint, Ubuntu...) o una chiavetta "live" di Linux Mint (scegli "Prova Linux Mint"). Apri il Terminale e scrivi `lsblk -f`: la partizione di Pixellino è quella `ext4` di circa 20 GB creata con l'installazione (per esempio `/dev/sda5`). Poi `sudo mount /dev/sda5 /mnt`, `sudo chroot /mnt passwd genitore` (scrivi due volte la password nuova), `sudo umount /mnt` e riavvia. Da Pixellino crea poi un codice di recupero nuovo |
| Voglio cambiare il nome o scegliere bambino/bambina | Entra come genitore e apri **Bambini**: **Cambia** accanto al nome. Pixellino usa il nome e le parole nuove dalla prossima volta che si apre la schermata dei giochi (**Torna ai giochi**) |
| L'audio non si sente, anche con le casse accese e collegate al jack verde dietro | Alcune schede audio non si accorgono di cosa è collegato e mandano l'audio all'uscita digitale. Entra come genitore, apri il Terminale e scrivi `sudo sh /opt/sistema-bambini/sistema/audio-senza-rilevamento-jack`, poi riavvia. Per tornare come prima: lo stesso comando con `--togli` alla fine |


## Togliere Pixellino

**Con la chiavetta di Pixellino** (dalla versione-43; una chiavetta più vecchia va rifatta, come al passo 2).
Gli stessi passaggi si vedono nel [video tutorial](https://youtu.be/unQNZvi2a8g) (3 minuti).

1. Accendi il computer dalla chiavetta, come per installare, e nel menu scegli **Togli Pixellino dal
   computer**.
2. Pixellino cerca dove è installato e spiega che cosa farà. Rispondi **Sì, togli Pixellino**, poi di nuovo
   **Sì** alla domanda «Sei sicuro?»: la partizione di Pixellino viene cancellata con i giochi salvati, i
   tempi e le password, e non si torna indietro.
3. Pixellino toglie la sua voce dal menu di avvio del PC e rimette al primo posto il sistema di sempre
   (Windows, oppure Linux Mint o Ubuntu, dal cui menu sparisce la riga «Pixellino»). Poi cancella la sua
   partizione: lo spazio resta libero sul disco. Il sistema di sempre e i suoi file non vengono toccati.
4. Tocca **Riavvia il computer**, togli la chiavetta e premi Invio: parte il sistema di sempre.
5. Per ridare lo spazio al sistema di sempre: in Windows, tasto destro sul pulsante Start → **Gestione
   disco** → tasto destro su `C:` → **Estendi volume**. In Linux, allarga la sua partizione con GParted.

Se Pixellino è l'unico sistema del computer non si toglie così: il computer non partirebbe più. Basta
installare l'altro sistema scegliendo di usare tutto il disco. Anche sui computer che si accendono in modalità
BIOS (di qualche anno fa) servono i passi a mano qui sotto.

### A mano

**Accanto a Linux Mint o Ubuntu:**

1. Sull'altro sistema: `sudo rm -rf /etc/grub.d/09_pixellino /etc/grub.d/15_pixellino /etc/default/grub.d/90_pixellino.cfg /boot/grub/themes/pixellino`
   e poi `sudo update-grub`.
2. Da una chiavetta live, con GParted: cancella la partizione di Pixellino (la `ext4` con il nome
   "Pixellino", e la `linux-swap` se c'è, nei Pixellino installati prima della versione-42) e, se vuoi,
   riallarga quella dell'altro sistema.
3. Sull'altro sistema: `sudo rm -r /boot/efi/EFI/debian`, poi `sudo efibootmgr` per vedere le voci di avvio
   e `sudo efibootmgr -b NUMERO -B` per cancellare quella che si chiama `Pixellino`.

**Accanto a Windows:**

1. Nelle impostazioni del BIOS, alla voce dell'ordine di avvio (Boot), metti "Windows Boot Manager" al primo
   posto.
2. In Windows, **Gestione disco**: tasto destro sulle partizioni di Pixellino (senza lettera, nello spazio
   che avevi liberato) → **Elimina volume**; poi tasto destro su `C:` → **Estendi volume**.
3. In Windows, apri il **Prompt dei comandi come amministratore** (menu Start, scrivi `cmd`, tasto destro →
   **Esegui come amministratore**) e togli la voce di avvio e la cartella di Pixellino:

   ```
   bcdedit /enum firmware
   ```
   cerca la voce con `description Pixellino`, copia il suo `identifier` (tra parentesi graffe `{…}`) e:
   ```
   bcdedit /delete {identifier}
   mountvol S: /s
   rmdir /s /q S:\EFI\debian
   mountvol S: /d
   ```

Se all'accensione compare una schermata nera con la scritta `grub>` (succedeva cancellando la partizione
senza i passi 1 e 3), scrivi `exit` e premi Invio: si passa al menu del PC, da cui parte Windows. I Pixellino
installati dal 31 dicembre 2026 in poi in quel caso avviano Windows da soli.
