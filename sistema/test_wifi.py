"""Test della rete Wi-Fi: wifi-genitore (la lettura di nmcli) e wifi-da-interfaces (il passaggio della rete
dell'installatore di Debian a NetworkManager).

Dalla cartella sistema:  python3 -m unittest -v test_wifi
"""

import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent


def carica(nome: str):
    caricatore = importlib.machinery.SourceFileLoader(nome.replace("-", "_"), str(QUI / nome))
    modulo = importlib.util.module_from_spec(importlib.util.spec_from_loader(caricatore.name, caricatore))
    sys.modules[caricatore.name] = modulo        # le dataclass lo cercano qui
    caricatore.exec_module(modulo)
    return modulo


wg = carica("wifi-genitore")
wi = carica("wifi-da-interfaces")


class TestNmcli(unittest.TestCase):
    def test_campi_con_due_punti_e_barre(self):
        self.assertEqual(wg.campi(r"*:Casa\: piano 1:80:WPA2"), ["*", "Casa: piano 1", "80", "WPA2"])
        self.assertEqual(wg.campi(r" :rete\\strana:5:"), [" ", "rete\\strana", "5", ""])

    def test_dispositivi(self):
        testo = "wlp2s0:wifi:disconnected\nenp1s0:ethernet:connected\nlo:loopback:connected (externally)\n"
        self.assertEqual(wg.leggi_dispositivi(testo), ("wlp2s0", True))
        self.assertEqual(wg.leggi_dispositivi("enp1s0:ethernet:unavailable\n"), (None, False))

    def test_reti_ordinate_e_senza_doppioni(self):
        testo = "\n".join([
            " :Vicino:40:WPA2",
            " :Casa:55:WPA2",
            "*:Casa:70:WPA2",           # la stessa rete da un'altra antenna
            " ::90:WPA2",               # nascosta: non compare
            " :Libera:20:--",
            " :Salvata:10:WPA1 WPA2",
        ])
        reti = wg.leggi_reti(testo, {"Salvata"})
        self.assertEqual([r.nome for r in reti], ["Casa", "Salvata", "Vicino", "Libera"])
        casa = reti[0]
        self.assertTrue(casa.in_uso and casa.protetta)
        self.assertEqual(casa.segnale, 70)
        self.assertFalse(reti[3].protetta)
        self.assertTrue(reti[1].salvata)

    def test_salvate(self):
        testo = "Casa:802-11-wireless\nConnessione via cavo 1:802-3-ethernet\nlo:loopback\n"
        self.assertEqual(wg.leggi_salvate(testo), {"Casa"})

    def test_tacche(self):
        self.assertEqual(wg.tacche(5), "▂···")
        self.assertEqual(wg.tacche(60), "▂▄▆·")
        self.assertEqual(wg.tacche(100), "▂▄▆█")

    def test_errori_in_parole_semplici(self):
        self.assertIn("password", wg.spiega_errore(
            "Error: Connection activation failed: Secrets were required, but not provided."))
        self.assertIn("non si trova", wg.spiega_errore("Error: No network with SSID 'Casa' found."))
        self.assertIn("permesso", wg.spiega_errore("Error: Not authorized to control networking."))
        self.assertTrue(wg.spiega_errore("Error: qualcos'altro").startswith("Non è andato"))


INTERFACES_WIFI = """\
# This file describes the network interfaces available on your system
source /etc/network/interfaces.d/*

# The loopback network interface
auto lo
iface lo inet loopback

# The primary network interface
allow-hotplug wlp2s0
iface wlp2s0 inet dhcp
\twpa-ssid Casa Rossi
\twpa-psk segretissima
"""


class TestDaInterfaces(unittest.TestCase):
    def setUp(self):
        self.cartella = Path(tempfile.mkdtemp())
        self.interfaces = self.cartella / "interfaces"
        self.connessioni = self.cartella / "system-connections"

    def passa(self, testo: str) -> list[str]:
        self.interfaces.write_text(testo, encoding="utf-8")
        return wi.passa(self.interfaces, self.connessioni)

    def test_wifi(self):
        self.assertEqual(self.passa(INTERFACES_WIFI), ["Casa Rossi"])
        file = self.connessioni / "Casa Rossi.nmconnection"
        self.assertEqual(os.stat(file).st_mode & 0o777, 0o600)
        testo = file.read_text()
        self.assertIn("ssid=Casa Rossi\n", testo)
        self.assertIn("psk=segretissima\n", testo)
        self.assertIn("type=wifi\n", testo)
        nuovo = self.interfaces.read_text()
        self.assertIn("iface lo inet loopback", nuovo)
        self.assertIn("#allow-hotplug wlp2s0", nuovo)
        self.assertIn("#iface wlp2s0 inet dhcp", nuovo)
        self.assertNotIn("segretissima", nuovo)            # la password non resta nel file che tutti leggono
        self.assertEqual(os.stat(self.interfaces).st_mode & 0o777, 0o644)

    def test_due_volte_non_cambia(self):
        self.passa(INTERFACES_WIFI)
        dopo = self.interfaces.read_text()
        self.assertEqual(wi.passa(self.interfaces, self.connessioni), [])
        self.assertEqual(self.interfaces.read_text(), dopo)

    def test_cavo(self):
        testo = "auto lo\niface lo inet loopback\n\nallow-hotplug enp1s0\niface enp1s0 inet dhcp\n" \
                "iface enp1s0 inet6 auto\n"
        self.assertEqual(self.passa(testo), ["cavo"])
        nuovo = self.interfaces.read_text()
        self.assertIn("#iface enp1s0 inet dhcp", nuovo)
        self.assertIn("#iface enp1s0 inet6 auto", nuovo)
        self.assertTrue(nuovo.startswith("auto lo\niface lo inet loopback\n"))
        self.assertFalse(self.connessioni.exists())         # il cavo lo collega NetworkManager da solo

    def test_indirizzo_fisso_resta(self):
        testo = "auto enp1s0\niface enp1s0 inet static\n\taddress 192.168.1.10/24\n\tgateway 192.168.1.1\n"
        self.assertEqual(self.passa(testo), [])
        self.assertEqual(self.interfaces.read_text(), testo)

    def test_scheda_con_un_blocco_non_semplice_resta_tutta(self):
        testo = "allow-hotplug enp1s0\niface enp1s0 inet dhcp\niface enp1s0 inet6 static\n\taddress fd00::2/64\n"
        self.assertEqual(self.passa(testo), [])

    def test_wifi_e_cavo_insieme(self):
        testo = INTERFACES_WIFI + "\nallow-hotplug enp1s0\niface enp1s0 inet dhcp\n"
        self.assertEqual(sorted(self.passa(testo)), ["Casa Rossi", "cavo"])
        self.assertNotIn("\nallow-hotplug", self.interfaces.read_text())

    def test_nome_e_password_strani(self):
        testo = 'allow-hotplug wlan0\niface wlan0 inet dhcp\n\twpa-ssid "Ca;sa"\n\twpa-psk a\\b#c\n'
        self.passa(testo)
        file = next(self.connessioni.iterdir())
        contenuto = file.read_text()
        self.assertIn("ssid=67;97;59;115;97;\n", contenuto)  # byte per byte: il ';' sarebbe un separatore
        self.assertIn("psk=a\\\\b#c\n", contenuto)

    def test_manca_il_file(self):
        self.assertEqual(wi.passa(self.cartella / "non-c-e", self.connessioni), [])


class TestRegola(unittest.TestCase):
    def test_bambini_no_genitore_si(self):
        regola = (QUI / "wifi-genitore.rules").read_text()
        self.assertIn('subject.isInGroup("giochi")', regola)
        self.assertIn("polkit.Result.NO", regola)
        self.assertIn('subject.isInGroup("sudo") && subject.local && subject.active', regola)
        # il controllo sui bambini viene prima di quello sugli amministratori
        self.assertLess(regola.index('isInGroup("giochi")'), regola.index('isInGroup("sudo")'))

    def test_installa(self):
        installa = (QUI / "installa.sh").read_text()
        for pezzo in ("network-manager", "wifi-genitore.rules", "/usr/local/sbin/wifi-da-interfaces\n"):
            self.assertIn(pezzo, installa)


if __name__ == "__main__":
    unittest.main()
