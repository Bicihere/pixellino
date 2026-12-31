/* Il promemoria prima dei dischi (Calamares, modulo notesqml; progetto-live.md). Breve e non allarmante. */
import io.calamares.ui 1.0
import QtQuick 2.7
import QtQuick.Controls 2.2

Item {
    width: 740
    height: 420

    Column {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 18

        Image {
            source: "testa.png"
            height: 90
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Text {
            width: parent.width
            wrapMode: Text.WordWrap
            font.pointSize: 14
            textFormat: Text.RichText
            color: "#2b2d42"
            text: "<h3>Un promemoria prima di continuare</h3>" +
                  "<p>Pixellino modifica l'avvio del computer: l'installazione è a tuo rischio (punto 6 della " +
                  "licenza). Se non l'hai già fatto, fai prima una copia dei documenti importanti.</p>" +
                  "<p>Per tenere il sistema che c'è già scegli <b>Installare a fianco</b>: tocca la sua " +
                  "partizione (Windows di solito è la partizione <b>NTFS</b> più grande) e <b>trascina la barra</b>: " +
                  "a Pixellino bastano 20 GB. Con Windows, Ubuntu, Mint e simili portala tutta a sinistra: " +
                  "all'altro sistema restano sempre almeno 10 GB liberi.</p>" +
                  "<p><b>Sostituire una partizione</b> serve solo per reinstallare Pixellino: cancella la " +
                  "partizione che tocchi.</p>" +
                  "<p>Solo se il disco è vuoto, o se il computer sarà soltanto per Pixellino, scegli " +
                  "<b>Cancellare disco</b>: quello che c'è sul disco si perde.</p>" +
                  "<p>Alla fine tocca <b>Fatto</b>: una scritta ti dice quando togliere la chiavetta, poi premi " +
                  "<b>Invio</b> e il computer si riavvia.</p>"
        }
    }
}
