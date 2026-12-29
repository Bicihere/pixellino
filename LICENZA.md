# Licenza d'uso personale di Pixellino

Copyright © 2026 Bicihere (<https://github.com/Bicihere/pixellino>). **Tutti i diritti riservati.**

Il testo in inglese è nel file [LICENSE](LICENSE); in caso di differenze vale questo testo italiano.

## 1. Che cosa riguarda

Questa licenza riguarda tutto ciò che fa parte del progetto Pixellino e non proviene da altri (qui sotto,
"l'Opera"): il codice e gli script, i disegni, le immagini e la grafica, i testi, le frasi e le guide, il
personaggio di Pixellino (il suo aspetto, le sue pose, il suo modo di parlare), i giochi e il modo in cui sono
realizzati, i nomi "Pixellino" e dei giochi, i loghi e ogni altro segno distintivo.

Il materiale di altri elencato al punto 8 non fa parte dell'Opera: resta con la sua licenza.

## 2. Di chi è

L'Opera appartiene a Bicihere (qui sotto, "il Titolare"): tutti i diritti, compresi il diritto d'autore e i
diritti sui nomi, sui loghi e sul personaggio, restano al Titolare. Questa licenza non cede nessun diritto:
dà soltanto il permesso scritto al punto 3.

## 3. Che cosa è permesso

Il Titolare permette gratuitamente a una persona di installare e usare l'Opera sui propri computer, per sé e
per la propria famiglia, per scopi personali e non commerciali, e di fare le sole copie che servono a questo
uso (la chiavetta di installazione, le copie di sicurezza). Si possono cambiare le impostazioni che l'Opera
stessa prevede (per esempio il nome della bambina, i minuti e gli orari di gioco).

L'Opera è pubblicata su GitHub: le condizioni di GitHub permettono a chiunque di vederla e di farne una copia
("fork") dentro GitHub. Questo non dà nessun altro permesso oltre a quelli di questo punto.

## 4. Che cosa non è permesso

Ogni uso diverso da quello del punto 3 è vietato, se non c'è un permesso scritto del Titolare. In
particolare non si può:

1. usare l'Opera per scopi commerciali o professionali, anche se chi la riceve non paga: venderla, installarla
   a pagamento, venderla insieme a un computer, usarla in un'azienda, in un negozio o in un servizio;
2. usarla in scuole, associazioni, enti o altre organizzazioni;
3. dare, prestare, pubblicare o distribuire l'Opera o una sua parte ad altri, anche gratis e anche
   modificata;
4. modificare l'Opera, tradurla o farne lavori derivati, oltre alle impostazioni del punto 3;
5. usare il personaggio, i nomi, i loghi, i disegni o i testi dell'Opera in altri lavori, prodotti, siti,
   video o pubblicità;
6. usare l'Opera, o una sua parte, per addestrare programmi di intelligenza artificiale;
7. togliere o cambiare il nome del Titolare e questa licenza.

## 4 bis. Organizzazioni

Aziende, negozi, professionisti, scuole, associazioni, enti e ogni altra organizzazione possono usare l'Opera
solo con un permesso scritto del Titolare, alle condizioni concordate caso per caso, anche a pagamento. Chi è
interessato lo contatti come indicato al punto 9.

## 5. Se non si rispetta la licenza

Chi non rispetta queste condizioni perde subito il permesso del punto 3 e deve smettere di usare l'Opera e
cancellarne le copie. Il Titolare conserva ogni altro diritto previsto dalla legge.

## 6. Nessuna garanzia

L'Opera è data così com'è, senza nessuna garanzia, esplicita o implicita, di funzionamento, di idoneità a uno
scopo o di assenza di errori.

Per installare l'Opera si libera spazio sul disco del computer; l'installazione vi crea delle partizioni e
modifica l'avvio del computer. Chi installa l'Opera lo fa a proprio rischio e deve prima fare una copia dei
propri dati.

Nei limiti permessi dalla legge, il Titolare non risponde di nessun danno dovuto all'installazione, all'uso o
alla rimozione dell'Opera, compresi la perdita di dati, i danni ad altri sistemi o programmi e l'impossibilità
di usare il computer.

## 7. Legge

Questa licenza è regolata dalla legge italiana.

## 8. Materiale di altri, con la sua licenza

Questi file non sono del Titolare: restano con la licenza di chi li ha fatti, che vale al posto di questa
(alcune permettono anche usi che questa licenza vieta, per esempio i testi da Wikipedia).

| Che cosa | Dove | Licenza |
|---|---|---|
| Curiosità su città, regioni, laghi, fiumi e monti, adattate dalle voci di Wikipedia in italiano | `gioca/citta.toml`, `gioca/luoghi.toml` | CC BY-SA 4.0 (autori: i contributori di Wikipedia) |
| Foto delle città e delle cartoline, da Wikimedia Commons | `gioca/citta/`, `gioca/cartoline/` | quella di ogni foto, con autore e pagina in `crediti.json` nella stessa cartella (CC BY, CC BY-SA, CC0 o pubblico dominio) |
| Confini di regioni e province (ISTAT, tramite openpolis/geojson-italy) | `gioca/italia.json` | CC BY 4.0 |
| Immagini satellitari EOxCloudless 2025 di EOX (dati Copernicus Sentinel) | `gioca/satellite/` | CC BY-NC-SA 4.0 |
| Caratteri DejaVu, convertiti per il menu di accensione | `grafica/tema-grub/*.pf2` | licenza dei caratteri DejaVu (libera) |
| Traduzioni italiane aggiunte a Tux Paint e TuxMath (i testi originali sono di quei programmi) | `sistema/traduzioni/` | GPL, come i programmi: Tux Paint GPL 2 o successiva, TuxMath GPL 3 o successiva |

I programmi che Pixellino installa sul computer (Debian, GCompris, Tux Paint, la voce Piper e gli altri) non
fanno parte dell'Opera: ognuno ha la sua licenza.

Le voci di Pixellino si scaricano durante l'installazione, insieme alla loro scheda (`MODEL_CARD`):

- la voce italiana "Serena" (Piper, `it_IT-serena-medium`), CC BY 4.0, addestrata sui dati
  "serena-synthetic-it-27h" di Marco Baccarani, Committa (<https://committa.it>), CC BY 4.0:
  <https://huggingface.co/datasets/committa/serena-synthetic-it-27h>;
- la voce inglese "Cori" (Piper, `en_GB-cori-medium`), CC BY 4.0, addestrata sul "Hi-Fi Multi-Speaker
  English TTS Dataset" di NVIDIA Corporation, CC BY 4.0 (<https://www.openslr.org/109/>), con le
  registrazioni di Cori Samuel per LibriVox.

L'effetto che dà alla voce il suono di Pixellino fa parte dell'Opera.

Il file da scrivere sulla chiavetta (`pixellino-versione-N.iso`) è l'installatore ufficiale di Debian 13
("netinst"), con in più i file di Pixellino. I programmi di Debian che contiene restano con la loro licenza
(per lo più libera, come la GPL); i loro sorgenti si trovano su <https://www.debian.org/distrib/> e
<https://snapshot.debian.org>.

## 9. Contatti

Per l'uso da parte di organizzazioni e per ogni altro permesso si contatta il Titolare all'indirizzo
<imparaconpixellino@gmail.com> o tramite la pagina del progetto: <https://github.com/Bicihere/pixellino>.
