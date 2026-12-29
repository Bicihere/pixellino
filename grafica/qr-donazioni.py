#!/usr/bin/env python3
"""Il codice QR della pagina delle donazioni (Ko-fi), con la testa di Pixellino al centro.

Lo mostra la finestra "Sostieni Pixellino" della scrivania del genitore (sistema/sostieni-pixellino): sul
sistema installato non c'è un browser, il genitore lo inquadra con il telefono. Da rifare solo se cambia
l'indirizzo. Serve il modulo qrcode (pacchetto python3-qrcode):

    python3 grafica/qr-donazioni.py

Scrive grafica/qr-donazioni.png. La correzione d'errore è la più alta (H, fino al 30% del codice illeggibile):
la testa ne copre meno del 10%, e il codice resta leggibile anche senza.
"""
import math
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw

import pixellino as px

INDIRIZZO = "https://ko-fi.com/pixellino"
MODULO = 8           # pixel per quadratino del codice
MARGINE = 4          # quadratini bianchi intorno, come vuole lo standard
SCALA_TESTA = 3      # pixel per pixel della testa di Pixellino (22 x 18)


def codice() -> Image.Image:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=0)
    qr.add_data(INDIRIZZO)
    qr.make(fit=True)
    matrice = qr.get_matrix()
    n = len(matrice)
    # lo spazio libero al centro, in quadratini interi e centrato (n è dispari: anche il buco lo è)
    testa = px.pulisci(px.testa("crema"))
    larga, alta = testa.l * SCALA_TESTA, testa.a * SCALA_TESTA
    buco_l = math.ceil((larga + MODULO) / MODULO) | 1
    buco_a = math.ceil((alta + MODULO) / MODULO) | 1
    x0, y0 = (n - buco_l) // 2, (n - buco_a) // 2
    lato = (n + 2 * MARGINE) * MODULO
    img = Image.new("RGB", (lato, lato), px.BIANCO)
    d = ImageDraw.Draw(img)
    for y, riga in enumerate(matrice):
        for x, nero in enumerate(riga):
            if nero and not (x0 <= x < x0 + buco_l and y0 <= y < y0 + buco_a):
                a, b = (x + MARGINE) * MODULO, (y + MARGINE) * MODULO
                d.rectangle([a, b, a + MODULO - 1, b + MODULO - 1], fill=px.CONTORNO)
    disegno = px.immagine(testa, SCALA_TESTA)
    img.paste(disegno, ((lato - larga) // 2, (lato - alta) // 2), disegno)
    return img


if __name__ == "__main__":
    uscita = Path(__file__).resolve().parent / "qr-donazioni.png"
    codice().save(uscita)
    print(f"Scritto {uscita}")
