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
            height: 120
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
        }
        Text {
            width: parent.width
            wrapMode: Text.WordWrap
            font.pointSize: 15
            textFormat: Text.RichText
            color: "#2b2d42"
            text: "<h3>Un promemoria prima di continuare</h3>" +
                  "<p>Pixellino si installa accanto al sistema operativo che c'è già e modifica l'avvio del " +
                  "computer: l'installazione è a tuo rischio (punto 6 della licenza). Se non l'hai già fatto, " +
                  "è una buona idea fare prima una copia dei documenti importanti.</p>" +
                  "<p>Nella pagina dopo scegli <b>Installare a fianco</b>, tocca la partizione del sistema " +
                  "che c'è già e trascina la barra per decidere quanto spazio dare a Pixellino: almeno " +
                  "15 GB, meglio 20.</p>"
        }
    }
}
