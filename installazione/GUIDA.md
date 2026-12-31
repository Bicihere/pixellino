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
- internet, con il cavo di rete o con il Wi-Fi (l'installazione scarica i giochi): il cavo, se c'è, è più
  semplice e veloce;
- una chiavetta USB da almeno 1 GB (verrà cancellata) e il file `pixellino-versione-N.iso`, che si scarica
  dalla pagina [Releases](https://github.com/Bicihere/pixellino/releases/latest) di Pixellino, nella sezione
  "Assets" (non "Source code", che è il codice);
- circa un'ora.

## 1. Fare spazio sul disco (una volta sola)

Servono **20 GB liberi** sul disco dell'altro sistema (bastano anche 15; sotto i 10 l'installazione si
ferma). Pixellino appena installato ne occupa circa 4: il resto è margine per gli aggiornamenti, i giochi
nuovi e i disegni. Lo spazio si ottiene riducendo la partizione dell'altro sistema.

Prima, fai una copia dei documenti importanti: ridurre una partizione è sicuro, ma non a rischio zero.
Non creare nessuna partizione nello spazio liberato: ci pensa l'installazione.

### Accanto a Windows

1. **BitLocker:** se Windows è cifrato con BitLocker (succede da solo su molti portatili con Windows 11),
   procurati prima la **chiave di ripristino**: si trova nel tuo account Microsoft, alla pagina
   `https://aka.ms/myrecoverykey`. Scrivila su un foglio. Pixellino non tocca Windows, ma è meglio averla.
2. **Avvio rapido:** spegnilo, perché con l'avvio rapido Windows non si spegne davvero e lascia il disco
   occupato. Pannello di controllo → Opzioni risparmio energia → "Specifica comportamento dei pulsanti di
   alimentazione" → "Modifica le impostazioni attualmente non disponibili" → togli la spunta a
   **Attiva avvio rapido** → Salva.
3. **Ridurre la partizione:** tasto destro sul pulsante Start → **Gestione disco**. Tasto destro sulla
   partizione `C:` → **Riduci volume**. Come "quantità di spazio da ridurre" scrivi `20480` (sono 20 GB) e
   clicca **Riduci**. Compare un pezzo nero "Non allocato": è lo spazio per Pixellino.

### Accanto a Linux (Mint, Ubuntu, Fedora...)

La partizione non si può ridurre mentre il sistema è in uso: si usa **GParted** da una chiavetta "live"
(per esempio quella di Linux Mint o di Ubuntu).

1. Avvia il computer dalla chiavetta live e scegli di provare il sistema senza installarlo.
2. Apri GParted e seleziona la partizione grande del sistema (di solito `ext4` o `btrfs`).
3. Tasto destro → **Ridimensiona/Sposta**. Riducila in modo da lasciare 20 GB liberi **dopo** di lei.
4. Clicca la ✓ verde per applicare e aspetta la fine.

## 2. Preparare la chiavetta di Pixellino

Il file `pixellino-versione-N.iso` va scritto **così com'è** sulla chiavetta (non copiato come un file):

- **da Linux Mint:** tasto destro sul file → **Apri con "Scrittura immagine USB"**, scegli la chiavetta e
  clicca **Scrivi**;
- **da Windows:** con il programma gratuito **Rufus**: scegli la chiavetta e il file, clicca **Avvia** e,
  alla domanda, scegli **Scrivi in modalità immagine DD**.

Non usare chiavette **Ventoy**: con il Secure Boot acceso chiedono di registrare una chiave e spesso non
partono. La chiavetta scritta così parte anche con il Secure Boot acceso: non serve spegnerlo.

## 3. Installare Pixellino

1. Con la chiavetta inserita, accendi il computer e apri il **menu di avvio del PC** (di solito si preme
   F12, F11, F8 o Esc subito all'accensione: dipende dalla marca). Scegli la chiavetta, **quella con "UEFI"
   nel nome** se compare due volte. Se scegli l'altra, l'installazione se ne accorge, lo dice e riavvia.
2. Compare il menu di Pixellino: scegli **Installa Pixellino** (la voce "solo testo" serve solo se la
   grafica non si vede bene).
3. Lingua, tastiera e programmi sono già impostati. Con il cavo la rete si imposta da sola; senza cavo
   l'installatore mostra le reti Wi-Fi: scegli la tua e scrivi la sua password (di solito è sotto il
   router). Prima delle partizioni compare un breve
   promemoria: premi **Continua**. Poi l'installatore chiede
   solo due cose:
   - **Metodo di partizionamento:** la prima voce è **"Installa Pixellino accanto a ..."**, con il nome del
     sistema che c'è già e lo spazio libero trovato: sceglila. Nel riepilogo controlla che le partizioni
     nuove siano nello spazio libero (circa 20 GB) e che quelle dell'altro sistema restino come sono, poi
     conferma. Se lo spazio libero non basta, la voce lo dice: sceglila e il computer si spegne senza
     cambiare nulla.
   - **La password del genitore**, due volte. Il nome utente è sempre **genitore**.
4. Alla fine compare **"Installazione completata"**: **togli la chiavetta**, poi premi **Continua**.

## 4. Primo avvio: la procedura guidata

Al riavvio parte da sola la procedura guidata, con finestre azzurre. Si usano le frecce, il tasto Tab e
Invio.

1. Benvenuto: premi Invio **una volta** e aspetta il controllo della connessione a internet.
2. Rispondi alle domande: chi giocherà (un bambino o una bambina: Pixellino userà le parole giuste) e il suo
   nome, minuti di gioco al giorno (feriali e fine settimana), da che ora a che ora può giocare, password per
   le impostazioni di "Esercizi" (serve a te, non a chi gioca).
3. Nel riepilogo scegli **Installa**. Servono circa mezz'ora e internet: non spegnere il computer.
4. Alla fine compare "Fatto!" e il computer si riavvia.

Da quel momento, a ogni accensione compare il **menu dei sistemi**: è il menu di tutto il computer, su
fondo scuro, e solo la prima riga, **Pixellino**, è colorata con il suo disegno. Se non tocchi niente, dopo
10 secondi parte l'altro sistema (la seconda riga, già scelta) come sempre; per i giochi sali su
**Pixellino** con le frecce e premi Invio. Accanto a Linux Mint e Ubuntu è il loro menu, con Pixellino in
più; accanto a Windows, Fedora e agli altri è il menu di Pixellino.

**Windows con BitLocker** fa eccezione: avviato dal menu di Pixellino chiederebbe la chiave di ripristino.
Per questo all'accensione parte Windows come prima, e per i giochi si apre il menu di avvio del PC (F12,
F11, F8 o Esc subito all'accensione) e si sceglie **Pixellino**. Per avere invece il menu a ogni accensione:
in Windows togli la cifratura (Impostazioni → Privacy e sicurezza → **Crittografia dispositivo**, oppure
"Gestisci BitLocker" nel Pannello di controllo → Disattiva) e aspetta che finisca; poi entra in Pixellino
come genitore, apri il Terminale e scrivi `sudo sh /opt/sistema-bambini/installazione/avvio-accanto`.

> **Attenzione se accendi BitLocker dopo aver installato Pixellino.** Pixellino controlla BitLocker a ogni
> sua accensione: se lo trova, da quel momento lascia partire Windows da solo e Pixellino si sceglie dal
> menu di avvio del PC, come sopra. Ma se dopo aver acceso BitLocker la prima cosa che avvii è Windows dal
> menu di Pixellino, quella volta Windows chiede la **chiave di ripristino**. Per evitarlo: dopo aver acceso
> BitLocker (o se Windows te lo propone), alla prima accensione scegli **Pixellino**, aspetta la schermata
> dei giochi e spegni; da lì in poi Windows parte da solo. Tieni comunque la chiave a portata di mano (è
> nel tuo account Microsoft, `https://aka.ms/myrecoverykey`).

Se qualcosa va storto la procedura lo dice e spegne il computer: alla prossima accensione riparte da capo.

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
| L'installazione dice "La chiavetta è partita nel modo sbagliato" | Al riavvio, nel menu di avvio del PC scegli la voce della chiavetta con "UEFI" nel nome |
| L'installazione dice "C'è già un sistema della famiglia Debian" | Pixellino non può stare accanto a Debian o ai derivati che si avviano dalla sua stessa cartella (LMDE, MX Linux...): non è cambiato nulla |
| Dopo l'installazione riparte l'installatore | La chiavetta è ancora inserita: spegni, togli la chiavetta, riaccendi |
| La procedura guidata dice che non c'è internet | Controlla il cavo di rete, o che il router del Wi-Fi scelto nell'installazione sia acceso, e scegli "Riprova" |
| La procedura guidata si ferma con un errore | Riaccendi il computer: la procedura riparte da capo |
| Ho dimenticato la password del genitore | Dalla schermata dei giochi premi **Ctrl+Alt+G** → **Ho dimenticato la password** e usa il codice di recupero (vedi "Uso di tutti i giorni"). Se sei già nella schermata di accesso: in alto a destra il simbolo di spegnimento → **Riavvia**, e ripartono i giochi |
| Ho dimenticato la password e ho perso anche il codice di recupero | Serve un altro sistema Linux: quello che c'è accanto a Pixellino (Mint, Ubuntu...) o una chiavetta "live" di Linux Mint (scegli "Prova Linux Mint"). Apri il Terminale e scrivi `lsblk -f`: la partizione di Pixellino è quella `ext4` di circa 20 GB creata con l'installazione (per esempio `/dev/sda5`). Poi `sudo mount /dev/sda5 /mnt`, `sudo chroot /mnt passwd genitore` (scrivi due volte la password nuova), `sudo umount /mnt` e riavvia. Da Pixellino crea poi un codice di recupero nuovo |
| Voglio cambiare il nome o scegliere bambino/bambina | Entra come genitore e apri **Bambini**: **Cambia** accanto al nome. Pixellino usa il nome e le parole nuove dalla prossima volta che si apre la schermata dei giochi (**Torna ai giochi**) |
| L'audio non si sente, anche con le casse accese e collegate al jack verde dietro | Alcune schede audio non si accorgono di cosa è collegato e mandano l'audio all'uscita digitale. Entra come genitore, apri il Terminale e scrivi `sudo sh /opt/sistema-bambini/sistema/audio-senza-rilevamento-jack`, poi riavvia. Per tornare come prima: lo stesso comando con `--togli` alla fine |


## Togliere Pixellino

**Accanto a Linux Mint o Ubuntu:**

1. Sull'altro sistema: `sudo rm -rf /etc/grub.d/09_pixellino /etc/grub.d/15_pixellino /etc/default/grub.d/90_pixellino.cfg /boot/grub/themes/pixellino`
   e poi `sudo update-grub`.
2. Da una chiavetta live, con GParted: cancella le partizioni di Pixellino (la `ext4` e la `linux-swap`
   create nello spazio liberato) e, se vuoi, riallarga quella dell'altro sistema.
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
