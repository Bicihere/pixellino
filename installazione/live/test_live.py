"""Test della chiavetta live (progetto-live.md): le impostazioni di Calamares e i pezzi che la preparano.

Dalla cartella installazione/live:  python3 -m unittest -v test_live
(serve PyYAML; senza, i test di Calamares si saltano)
"""

import shutil
import subprocess
import unittest
from pathlib import Path

QUI = Path(__file__).resolve().parent
PROGETTO = QUI.parent.parent
CALAMARES = QUI / "calamares"

try:
    import yaml
except ImportError:
    yaml = None


def leggi(nome: str) -> dict:
    return yaml.safe_load((CALAMARES / nome).read_text(encoding="utf-8"))


@unittest.skipIf(yaml is None, "manca PyYAML")
class TestCalamares(unittest.TestCase):
    def test_ogni_file_si_legge(self):
        for file in CALAMARES.rglob("*.conf"):
            with self.subTest(file=file.name):
                self.assertIsInstance(yaml.safe_load(file.read_text(encoding="utf-8")), dict)
        self.assertIsInstance(leggi("branding/pixellino/branding.desc"), dict)

    def test_le_pagine_e_i_passi(self):
        impostazioni = leggi("settings.conf")
        mostra = [p["show"] for p in impostazioni["sequence"] if "show" in p]
        esegui = next(p["exec"] for p in impostazioni["sequence"] if "exec" in p)
        self.assertEqual(mostra[0], ["welcome", "notesqml@avviso", "partition", "users", "summary"])
        self.assertEqual(mostra[1], ["finished"])
        # l'ordine che conta: dischi, copia, utenti, caricatore, il nostro passo finale, smontare
        for prima, dopo in [("partition", "unpackfs"), ("unpackfs", "users"), ("users", "bootloader"),
                            ("bootloader", "shellprocess@dopo"), ("shellprocess@dopo", "umount")]:
            self.assertLess(esegui.index(prima), esegui.index(dopo), (prima, dopo))
        self.assertEqual(impostazioni["branding"], "pixellino")
        # ogni istanza ha il suo file
        for istanza in impostazioni["instances"]:
            self.assertTrue((CALAMARES / "modules" / istanza["config"]).is_file(), istanza)

    def test_genitore_fisso_e_niente_root(self):
        utenti = leggi("modules/users.conf")
        self.assertEqual(utenti["presets"]["loginName"], {"value": "genitore", "editable": False})
        self.assertFalse(utenti["setRootPassword"])
        self.assertFalse(utenti["doAutologin"])
        self.assertIn("sudo", utenti["defaultGroups"])
        self.assertEqual(utenti["hostname"]["location"], "None")

    def test_dischi_senza_manuale(self):
        dischi = leggi("modules/partition.conf")
        self.assertFalse(dischi["allowManualPartitioning"])
        self.assertEqual(dischi["initialPartitioningChoice"], "alongside")
        self.assertFalse(dischi["enableLuksAutomatedPartitioning"])
        self.assertEqual([(p["name"], p["mountPoint"], p["size"]) for p in dischi["partitionLayout"]],
                         [("Pixellino", "/", "100%")])

    def test_passo_finale_con_tempo(self):
        # rifare l'initrd senza KVM ha richiesto 11 minuti: il limite deve lasciare margine
        self.assertGreaterEqual(leggi("modules/shellprocess_dopo.conf")["timeout"], 1800)
        comandi = [r.strip() for r in (QUI / "dopo-calamares.sh").read_text(encoding="utf-8").splitlines()]
        self.assertFalse([r for r in comandi if r.startswith("update-initramfs")])  # lo fa già apt

    def test_caricatore_nella_cartella_debian(self):
        caricatore = leggi("modules/bootloader.conf")
        self.assertEqual(caricatore["efiBootloaderId"], "debian")
        self.assertFalse(caricatore["installEFIFallback"])

    def test_copia_dalla_chiavetta(self):
        copia = leggi("modules/unpackfs.conf")
        self.assertEqual(copia["unpack"][0]["source"], "/run/live/medium/live/filesystem.squashfs")

    def test_grafica(self):
        marchio = leggi("branding/pixellino/branding.desc")
        cartella = CALAMARES / "branding" / "pixellino"
        self.assertTrue((cartella / marchio["slideshow"]).is_file())
        self.assertTrue((cartella / "notesqml@avviso.qml").is_file())
        # le immagini le copia crea-live.sh da grafica/: devono esserci tutte quelle nominate
        crea = (QUI / "crea-live.sh").read_text(encoding="utf-8")
        for immagine in set(marchio["images"].values()) | {"pixellino.png"}:
            self.assertIn(f"/etc/calamares/branding/pixellino/{immagine}", crea)


class TestScript(unittest.TestCase):
    def test_sintassi(self):
        sistema = PROGETTO / "sistema"
        for script in [QUI / "crea-live.sh", QUI / "dopo-calamares.sh", QUI / "prima-di-calamares.sh",
                       sistema / "pixellino-live", sistema / "installa-pixellino", sistema / "installa.sh",
                       PROGETTO / "installazione" / "procedura-guidata"]:
            with self.subTest(script=script.name):
                subprocess.run(["sh", "-n", str(script)], check=True)

    def test_il_servizio_parte_solo_dalla_chiavetta(self):
        servizio = (PROGETTO / "sistema" / "pixellino-live.service").read_text()
        self.assertIn("ConditionKernelCommandLine=boot=live", servizio)
        installa = (PROGETTO / "sistema" / "installa.sh").read_text()
        for pezzo in ("pixellino-live.service", "installa-pixellino", "net.pixellino.installa.policy"):
            self.assertIn(pezzo, installa)

    def test_la_regola_della_chiavetta_e_solo_in_memoria(self):
        """La regola che apre l'installatore senza password la scrive pixellino-live all'avvio della
        chiavetta: non deve stare fra i file che installa.sh mette nell'immagine (e quindi sul disco)."""
        installa = (PROGETTO / "sistema" / "installa.sh").read_text()
        self.assertNotIn("49-pixellino-live", installa)
        live = (PROGETTO / "sistema" / "pixellino-live").read_text()
        self.assertIn("/etc/polkit-1/rules.d/49-pixellino-live.rules", live)

    def test_procedura_dalla_live_senza_internet(self):
        procedura = (PROGETTO / "installazione" / "procedura-guidata").read_text()
        self.assertIn("/etc/giochi/installato-dalla-live", procedura)
        self.assertIn("/etc/giochi/installato-dalla-live", (QUI / "dopo-calamares.sh").read_text())

    def test_immagine_senza_cose_uniche(self):
        crea = (QUI / "crea-live.sh").read_text()
        self.assertIn("rm -f /etc/ssh/ssh_host_*", crea)
        self.assertIn(": >/etc/machine-id", crea)
        self.assertIn("ssh-keygen -A", (QUI / "dopo-calamares.sh").read_text())


class TestProveSulPortatile(unittest.TestCase):
    """Gli errori trovati nelle prove sul portatile (30 dicembre): che non tornino."""

    def test_primo_avvio_senza_stallo_con_plymouth(self):
        servizio = (PROGETTO / "installazione" / "giochi-primo-avvio.service").read_text()
        dopo = next(r for r in servizio.splitlines() if r.startswith("After="))
        self.assertNotIn("plymouth-quit-wait", dopo)
        self.assertIn("timeout 10 plymouth quit || pkill -KILL -x plymouthd", servizio)
        self.assertIn("display-manager.service", servizio)

    def test_grub_pc_sa_su_quale_disco(self):
        script = (QUI / "dopo-calamares.sh").read_text()
        self.assertLess(script.index("grub-pc/install_devices"), script.index("grub-pc_*.deb"))
        # i passi di Pixellino prima di quelli di GRUB
        self.assertLess(script.index("giochi-primo-avvio.service"), script.index("dpkg -i"))

    def test_orologio_di_windows(self):
        self.assertIn("LOCAL", (QUI / "dopo-calamares.sh").read_text())
        self.assertIn("set-local-rtc 1 --adjust-system-clock",
                      (PROGETTO / "installazione" / "avvio-accanto").read_text())

    def test_menu_uefi_con_il_carattere_del_grub_firmato(self):
        self.assertIn("loadfont unicode", (QUI / "grub.cfg").read_text())

    @unittest.skipIf(shutil.which("grub-script-check") is None, "manca grub-script-check (grub-common)")
    def test_grub_cfg_senza_errori_di_sintassi(self):
        # Un "||" nel grub.cfg faceva saltare tutto il blocco dei caratteri e della grafica (31 dicembre)
        esito = subprocess.run(["grub-script-check", str(QUI / "grub.cfg")], capture_output=True, text=True)
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)

    def test_menu_bios_in_italiano(self):
        self.assertIn("menu autoboot", (QUI / "isolinux.cfg").read_text())

    @unittest.skipIf(yaml is None, "manca PyYAML")
    def test_riavvio_subito_alla_fine(self):
        self.assertIn("--force --force", leggi("modules/finished.conf")["restartNowCommand"])


if __name__ == "__main__":
    unittest.main()
