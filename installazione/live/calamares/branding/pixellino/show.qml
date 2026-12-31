/* Durante l'installazione (Calamares, slideshowAPI 2): Pixellino e poche frasi, una ogni 6 secondi. */
import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation {
    id: presentation

    Timer {
        interval: 6000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Image {
            id: pixellino0
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino0.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Sto copiando i giochi sul computer: ci vuole qualche minuto."
        }
    }

    Slide {
        Image {
            id: pixellino1
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino1.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Ogni bambino avrà il suo nome, il suo tempo di gioco e i suoi progressi."
        }
    }

    Slide {
        Image {
            id: pixellino2
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino2.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Nei giochi non c'è internet e non c'è pubblicità."
        }
    }

    Slide {
        Image {
            id: pixellino3
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino3.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Il genitore entra con Ctrl+Alt+G e la sua password."
        }
    }

    Slide {
        Image {
            id: pixellino4
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino4.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Al primo avvio ti farò poche domande: chi gioca, quanto tempo, a che ora."
        }
    }

    Slide {
        Image {
            id: pixellino5
            source: "pixellino.png"
            height: parent.height * 0.6
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: 20
        }
        Text {
            anchors.top: pixellino5.bottom
            anchors.topMargin: 20
            width: parent.width * 0.8
            anchors.horizontalCenter: parent.horizontalCenter
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            font.pointSize: 18
            color: "#2b2d42"
            text: "Alla fine tocca «Fatto»: una scritta ti dice di togliere la chiavetta; poi premi Invio e il computer si riavvia."
        }
    }

    function onActivate() { presentation.currentSlide = 0; }
    function onLeave() { }
}
