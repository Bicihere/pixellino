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
    def test_alla_fine_togli_la_chiavetta_poi_invio(self):
        self.assertIn("fine-installazione", leggi("modules/finished.conf")["restartNowCommand"])
        script = (QUI / "fine-installazione").read_text()
        # dopo il passaggio a busybox in memoria niente deve venire dalla chiavetta: solo $B e i comandi della shell
        dopo = script.split("<<'FINE'")[1].split("\nFINE\n")[0]
        for riga in dopo.splitlines():
            parola = riga.strip().split(" ")[0] if riga.strip() and not riga.strip().startswith("#") else ""
            with self.subTest(riga=riga):
                self.assertTrue(parola in ("", "$B", "exec", "printf", "read") or
                                parola.startswith('B="/run/pixellino-fine/'))
        self.assertIn("reboot -f", dopo)
        self.assertIn("Togli la chiavetta, poi premi Invio", script)
        self.assertIn("Pixellino è stato tolto.", script)              # anche dopo togli-pixellino


class TestTraduzioneCalamares(unittest.TestCase):
    """La traduzione italiana corretta di Calamares (traduzione-calamares/, errori-prova-live.md 11, 16, 18-20)."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("correggi", QUI / "traduzione-calamares" / "correggi.py")
        self.correggi = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.correggi)

    def test_l_originale_e_quello_di_calamares_3_3_14(self):
        import hashlib
        impronta = hashlib.sha256(self.correggi.ORIGINALE.read_bytes()).hexdigest()
        self.assertEqual(impronta, "6fbacd603d4d31dc55add3df7b389516b6e181f55ff2b338d2e94e3993531fab")

    def test_ogni_correzione_trova_la_sua_frase(self):
        import tempfile
        import xml.etree.ElementTree as ET
        with tempfile.TemporaryDirectory() as cartella:
            uscita = Path(cartella) / "calamares_it_IT.ts"
            self.assertEqual(self.correggi.main([str(uscita)]), 0)
            frasi = {(f["contesto"], f["inglese"]) for f in self.correggi.leggi_correzioni()}
            corrette = set()
            for contesto in ET.parse(uscita).getroot().iter("context"):
                for messaggio in contesto.findall("message"):
                    chiave = (contesto.findtext("name"), messaggio.findtext("source"))
                    if chiave in frasi:
                        self.assertIsNone(messaggio.find("translation").get("type"))
                        corrette.add(chiave)
            self.assertEqual(corrette, frasi)

    def test_i_difetti_visti_sul_portatile(self):
        testi = " ".join(t for f in self.correggi.leggi_correzioni()
                         for t in (f["italiano"] if isinstance(f["italiano"], list) else [f["italiano"]]))
        for difetto in ("affianco", "nuova<strong>", "</ h1>", " .", "MiB</strong> partizione", "Installa%1"):
            self.assertNotIn(difetto, testi)
        self.assertIn("una scritta ti dice quando togliere la chiavetta", testi)

    def test_segnaposto_cambiati_o_frase_che_non_c_e(self):
        import tempfile
        originale = (QUI / "traduzione-calamares" / "correzioni.toml").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as cartella:
            file = Path(cartella) / "correzioni.toml"
            file.write_text(originale.replace('"%1 sarà ridotta a %2 MiB', '"%1 sarà ridotta a MiB', 1), encoding="utf-8")
            with self.assertRaises(self.correggi.Errore):
                self.correggi.leggi_correzioni(file)
        import xml.etree.ElementTree as ET
        with self.assertRaises(self.correggi.Errore):
            self.correggi.correggi(ET.parse(self.correggi.ORIGINALE),
                                   [{"contesto": "ChoicePage", "inglese": "Non esiste", "italiano": "x"}])

    @unittest.skipIf(not Path("/usr/lib/qt6/bin/lrelease").exists(), "manca lrelease (qt6-l10n-tools)")
    def test_si_compila(self):
        import tempfile
        with tempfile.TemporaryDirectory() as cartella:
            ts, qm = Path(cartella) / "it.ts", Path(cartella) / "calamares_it_IT.qm"
            self.correggi.main([str(ts)])
            r = subprocess.run(["/usr/lib/qt6/bin/lrelease", str(ts), "-qm", str(qm)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("0 unfinished", r.stdout)


class TestProtezioni(unittest.TestCase):
    """protezioni/: i limiti per Windows e per Linux, sfdisk e wipefs della chiavetta live (seconda prova sul
    portatile, errori 1 e 2; terza prova, 20 GB al massimo)."""

    LIMITI = str(QUI / "protezioni" / "limiti.sh")

    def setUp(self):
        import tempfile
        self.cartella = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.cartella)

    def programma(self, nome: str, testo: str) -> Path:
        file = self.cartella / nome
        file.write_text("#!/bin/sh\n" + testo, encoding="utf-8")
        file.chmod(0o755)
        return file

    def ntfsinfo(self, *argomenti: str, liberi: int = 4_000_000) -> str:
        vero = self.programma("ntfsinfo.vero", f"""echo "Volume Information"
echo "	Cluster Size: 4096"
echo "	Volume Size in Clusters: 20000000"
echo "	Free Clusters: {liberi} (20,0%)"
echo "argomenti: $*"
""")
        r = subprocess.run([str(QUI / "protezioni" / "ntfsinfo"), *argomenti], capture_output=True, text=True,
                           env={"PIXELLINO_NTFSINFO_VERO": str(vero), "PIXELLINO_RISERVA_GIB": "10",
                                "PIXELLINO_LIMITI": self.LIMITI})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_ntfsinfo_toglie_dieci_giga_ai_cluster_liberi(self):
        uscita = self.ntfsinfo("--mft", "--force", "/dev/sda3")
        # 10 GiB = 2621440 cluster da 4096 byte
        self.assertIn("Free Clusters: 1378560 (20,0%)", uscita)
        self.assertIn("Cluster Size: 4096", uscita)
        self.assertIn("argomenti: --mft --force /dev/sda3", uscita)

    def test_ntfsinfo_con_poco_spazio_libero_arriva_a_zero(self):
        self.assertIn("Free Clusters: 0 (20,0%)", self.ntfsinfo("--mft", "--force", "/dev/sda3", liberi=1000))

    def test_ntfsinfo_a_pixellino_al_massimo_venti_giga(self):
        # 20 milioni di cluster da 4096 (76 GiB), 15 milioni liberi: senza il massimo Windows potrebbe scendere molto
        uscita = self.ntfsinfo("--mft", "--force", "/dev/sda3", liberi=15_000_000)
        liberi = int(uscita.split("Free Clusters: ")[1].split()[0])
        minimo_windows = round((20_000_000 - liberi) * 4096 * 1.1)          # come lo calcola Calamares
        a_pixellino = 20_000_000 * 4096 - minimo_windows
        self.assertLessEqual(a_pixellino, 20 * 2**30)
        self.assertGreater(a_pixellino, 20 * 2**30 - 2**20)

    def ntfsresize(self, *argomenti: str) -> subprocess.CompletedProcess:
        info = self.programma("ntfsinfo.vero", """echo "	Cluster Size: 4096"
echo "	Volume Size in Clusters: 20000000"
echo "	Free Clusters: 15000000 (75,0%)"
""")
        vero = self.programma("ntfsresize.vero", 'echo "VERO $*"\n')
        return subprocess.run([str(QUI / "protezioni" / "ntfsresize"), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_NTFSINFO_VERO": str(info), "PIXELLINO_NTFSRESIZE_VERO": str(vero),
                                   "PIXELLINO_LIMITI": self.LIMITI})

    def test_ntfsresize_ai_limiti_passa(self):
        totale = 20_000_000 * 4096
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(totale - 20 * 2**30),
                            "--no-action")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VERO --no-progress-bar --force /dev/sda3 --size", r.stdout)

    def test_ntfsresize_barra_lasciata_a_meta_si_ferma(self):
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(20_000_000 * 4096 // 2),
                            "--no-action")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("VERO", r.stdout)
        self.assertIn("a Pixellino andrebbero 38 GB", r.stderr)

    def test_ntfsresize_windows_con_poco_spazio_si_ferma(self):
        usati = 5_000_000 * 4096
        r = self.ntfsresize("--no-progress-bar", "--force", "/dev/sda3", "--size", str(usati + 5 * 2**30))
        self.assertEqual(r.returncode, 1)
        self.assertIn("a Windows resterebbero solo 5 GB liberi", r.stderr)

    def test_ntfsresize_senza_size_passa(self):
        r = self.ntfsresize("--info", "--force", "/dev/sda3")
        self.assertEqual(r.stdout.strip(), "VERO --info --force /dev/sda3")

    def test_ntfsinfo_senza_mft_non_cambia_niente(self):
        self.assertIn("Free Clusters: 4000000 ", self.ntfsinfo("--force", "/dev/sda3"))

    # --- Linux (ext2/3/4): dumpe2fs e resize2fs, con l'uscita di "dumpe2fs -h" vera ---------------------------
    def info_ext4(self, liberi: int) -> Path:
        return self.programma("dumpe2fs.vero", f"""case " $* " in *" -h "*) ;; *) echo "TUTTO $*"; exit 0 ;; esac
echo "dumpe2fs 1.47.2 (1-Jan-2025)" >&2
echo "Filesystem volume name:   <none>"
echo "Block count:              20000000"
echo "Reserved block count:     1000000"
echo "Overhead clusters:        300000"
echo "Free blocks:              {liberi}"
echo "Free inodes:              5000000"
echo "Block size:               4096"
""")

    def dumpe2fs(self, *argomenti: str, liberi: int = 4_000_000) -> str:
        r = subprocess.run([str(QUI / "protezioni" / "dumpe2fs"), *argomenti], capture_output=True, text=True,
                           env={"PIXELLINO_DUMPE2FS_VERO": str(self.info_ext4(liberi)), "PIXELLINO_LIMITI": self.LIMITI})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_dumpe2fs_toglie_dieci_giga_ai_blocchi_liberi(self):
        uscita = self.dumpe2fs("-h", "/dev/sda4")
        self.assertIn("Free blocks:              1378560\n", uscita)
        self.assertIn("Free inodes:              5000000", uscita)
        self.assertIn("Block count:              20000000", uscita)

    def test_dumpe2fs_a_pixellino_al_massimo_venti_giga(self):
        uscita = self.dumpe2fs("-h", "/dev/sda4", liberi=15_000_000)
        liberi = int(uscita.split("Free blocks:")[1].split()[0])
        minimo_linux = round((20_000_000 - liberi) * 4096 * 1.1)            # come lo calcola Calamares
        a_pixellino = 20_000_000 * 4096 - minimo_linux
        self.assertLessEqual(a_pixellino, 20 * 2**30)
        self.assertGreater(a_pixellino, 20 * 2**30 - 2**20)

    def test_dumpe2fs_con_poco_spazio_libero_arriva_a_zero(self):
        self.assertIn("Free blocks:              0\n", self.dumpe2fs("-h", "/dev/sda4", liberi=1000))

    def test_dumpe2fs_senza_h_non_cambia_niente(self):
        self.assertEqual(self.dumpe2fs("/dev/sda4").strip(), "TUTTO /dev/sda4")

    def resize2fs(self, *argomenti: str) -> subprocess.CompletedProcess:
        vero = self.programma("resize2fs.vero", 'echo "VERO $*"\n')
        return subprocess.run([str(QUI / "protezioni" / "resize2fs"), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_DUMPE2FS_VERO": str(self.info_ext4(15_000_000)),
                                   "PIXELLINO_RESIZE2FS_VERO": str(vero), "PIXELLINO_LIMITI": self.LIMITI})

    def test_resize2fs_ai_limiti_passa(self):
        totale = 20_000_000 * 4096
        r = self.resize2fs("/dev/sda4", f"{(totale - 20 * 2**30) // 512}s")      # come lo chiama kpmcore
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("VERO /dev/sda4", r.stdout)

    def test_resize2fs_barra_lasciata_a_meta_si_ferma(self):
        r = self.resize2fs("/dev/sda4", f"{20_000_000 * 4096 // 2 // 512}s")
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("VERO", r.stdout)
        self.assertIn("a Pixellino andrebbero 38 GB", r.stderr)

    def test_resize2fs_linux_con_poco_spazio_si_ferma(self):
        usati = 5_000_000 * 4096
        for misura in (f"{(usati + 5 * 2**30) // 1024}K", str((usati + 5 * 2**30) // 4096)):
            with self.subTest(misura=misura):
                r = self.resize2fs("-f", "/dev/sda4", misura)
                self.assertEqual(r.returncode, 1)
                self.assertIn("all'altro sistema resterebbero solo 5 GB liberi", r.stderr)

    def test_resize2fs_ingrandire_o_misura_minima_passa(self):
        for argomenti in (("/dev/sda4",), ("-P", "/dev/sda4"), ("/dev/sda4", f"{20_000_000 * 8}s")):
            with self.subTest(argomenti=argomenti):
                r = self.resize2fs(*argomenti)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), "VERO " + " ".join(argomenti))

    def test_le_protezioni_si_installano_e_sono_sh_valido(self):
        testo = (QUI / "prima-di-calamares.sh").read_text(encoding="utf-8")
        for programma in ("/usr/bin/ntfsinfo", "/usr/sbin/ntfsresize", "/usr/sbin/dumpe2fs", "/usr/sbin/resize2fs",
                          "/usr/sbin/sfdisk", "/usr/sbin/wipefs"):
            with self.subTest(programma=programma):
                self.assertIn(f"proteggi {programma}\n", testo)
                subprocess.run(["sh", "-n", str(QUI / "protezioni" / programma.rsplit("/", 1)[1])], check=True)
        subprocess.run(["sh", "-n", self.LIMITI], check=True)

    def sfdisk(self, *argomenti: str) -> subprocess.CompletedProcess:
        # dischi finti: /sys con sda (1 EFI, 2 riservata, 3 Windows, 4 Mint, 5 Pixellino vecchio, 6 vuota)
        sys_finto = self.cartella / "sys"
        for n in range(1, 7):
            (sys_finto / "block" / "sda" / f"sda{n}").mkdir(parents=True, exist_ok=True)
            (sys_finto / "block" / "sda" / f"sda{n}" / "partition").write_text(f"{n}\n")
        dentro = self.cartella / "dentro"
        for n, rilascio, pixellino in ((4, 'NAME="Linux Mint"', False), (5, 'NAME="Debian GNU/Linux"', True)):
            (dentro / f"sda{n}" / "etc").mkdir(parents=True, exist_ok=True)
            (dentro / f"sda{n}" / "etc" / "os-release").write_text(rilascio + "\n")
            if pixellino:
                (dentro / f"sda{n}" / "opt" / "sistema-bambini").mkdir(parents=True, exist_ok=True)
        (dentro / "sda6").mkdir(parents=True, exist_ok=True)
        tipi = {"sda1": "vfat", "sda2": "", "sda3": "ntfs", "sda4": "ext4", "sda5": "ext4", "sda6": "ext4"}
        riconosci = self.programma("riconosci-finto.sh", f"""SYS={sys_finto}
. {QUI.parent / "riconosci.sh"}
proprieta() {{ case "$1:$2" in {" ".join(f"/dev/{p}:ID_FS_TYPE) echo {t} ;;" for p, t in tipi.items())} esac; }}
bitlocker() {{ return 1; }}
monta() {{ [ -d "{dentro}/${{1#/dev/}}" ] || return 1; rmdir "$2" && ln -s "{dentro}/${{1#/dev/}}" "$2"; }}
smonta() {{ rm "$1" && mkdir "$1"; }}
""")
        vero = self.programma("vero", 'echo "VERO $*"\n')
        programma = "wipefs" if argomenti[:1] == ("wipefs",) else "sfdisk"
        argomenti = argomenti[1:] if programma == "wipefs" else argomenti
        return subprocess.run([str(QUI / "protezioni" / programma), *argomenti], capture_output=True, text=True,
                              env={"PIXELLINO_SFDISK_VERO": str(vero), "PIXELLINO_WIPEFS_VERO": str(vero),
                                   "PIXELLINO_RICONOSCI": str(riconosci),
                                   "PIXELLINO_PROTETTE": str(QUI / "protezioni" / "protette.sh")})

    def test_sfdisk_non_cancella_windows_ne_mint(self):
        for numero, cosa in (("3", "Windows"), ("4", "Linux Mint")):
            with self.subTest(numero=numero):
                r = self.sfdisk("--force", "--delete", "/dev/sda", numero)
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("VERO", r.stdout)
                self.assertIn(f"/dev/sda{numero} contiene {cosa}", r.stderr)

    def test_sfdisk_cancella_un_pixellino_vecchio_o_una_partizione_vuota(self):
        for numero in ("5", "6"):
            with self.subTest(numero=numero):
                r = self.sfdisk("--force", "--delete", "/dev/sda", numero)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), f"VERO --force --delete /dev/sda {numero}")

    def test_wipefs_non_cancella_la_firma_di_windows_ne_di_mint(self):
        for numero, cosa in (("3", "Windows"), ("4", "Linux Mint")):
            with self.subTest(numero=numero):
                r = self.sfdisk("wipefs", "--all", f"/dev/sda{numero}")
                self.assertEqual(r.returncode, 1)
                self.assertNotIn("VERO", r.stdout)
                self.assertIn(f"/dev/sda{numero} contiene {cosa}", r.stderr)

    def test_wipefs_su_pixellino_vecchio_partizione_vuota_o_disco_intero(self):
        for dispositivo in ("/dev/sda5", "/dev/sda6", "/dev/sda"):
            with self.subTest(dispositivo=dispositivo):
                r = self.sfdisk("wipefs", "--all", dispositivo)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout.strip(), f"VERO --all {dispositivo}")

    def test_sfdisk_senza_delete_passa_tutto(self):
        r = self.sfdisk("--force", "--part-type", "/dev/sda", "3", "ef")
        self.assertEqual(r.stdout.strip(), "VERO --force --part-type /dev/sda 3 ef")


class TestTogliPixellino(unittest.TestCase):
    """togli-pixellino.sh (versione-43): toglie Pixellino e rimette l'avvio di prima. Dischi, partizione EFI e menu
    di avvio del PC finti: i programmi che cambiano qualcosa (efibootmgr, wipefs, sfdisk, mount, chroot) sono
    finti e scrivono nel registro quello che farebbero."""

    SCRIPT = QUI / "togli-pixellino.sh"
    ESP = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"

    def setUp(self):
        import tempfile
        self.cartella = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.cartella)
        self.sys = self.cartella / "sys"
        (self.sys / "firmware" / "efi").mkdir(parents=True)
        self.dentro = self.cartella / "dentro"
        self.registro = self.cartella / "registro"
        self.registro.write_text("")
        self.prop: dict[str, dict[str, str]] = {}
        self.efi = {"ordine": [], "voci": {}}
        (self.cartella / "tmp").mkdir()
        (self.cartella / "live").write_text("")
        self.bin = self.cartella / "bin"
        self.bin.mkdir()

    # --- il computer finto ---

    def partizione(self, n: int, tipo: str, uuid: str, gib: int = 20, esp: bool = False) -> Path:
        d = self.sys / "block" / "sda"
        (d / f"sda{n}").mkdir(parents=True, exist_ok=True)
        (d / "removable").write_text("0\n")
        (d / "size").write_text("167772160\n")
        (d / f"sda{n}" / "partition").write_text(f"{n}\n")
        (d / f"sda{n}" / "size").write_text(f"{gib * 2097152}\n")
        self.prop[f"/dev/sda{n}"] = {"ID_FS_TYPE": tipo, "ID_FS_UUID": uuid, "ID_PART_ENTRY_UUID": f"pp{n}",
                                     "ID_PART_ENTRY_TYPE": self.ESP if esp else ""}
        cartella = self.dentro / f"sda{n}"
        cartella.mkdir(parents=True, exist_ok=True)
        return cartella

    def scrivi(self, base: Path, percorso: str, testo: str = "") -> None:
        file = base / percorso
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(testo)

    def voce(self, numero: str, nome: str, partizione: int, percorso: str) -> None:
        self.efi["voci"][numero] = [nome, f"HD({partizione},GPT,PP{partizione},0x800,0x32000)/{percorso}"]
        self.efi["ordine"].append(numero)

    def pixellino(self, n: int = 4, efi: str = "AAAA-BBBB", swap: str = "") -> Path:
        p = self.partizione(n, "ext4", f"u{n}")
        self.scrivi(p, "etc/os-release", 'NAME="Debian GNU/Linux"\nID=debian\n')
        (p / "opt" / "sistema-bambini").mkdir(parents=True)
        fstab = f"UUID=u{n} / ext4 errors=remount-ro 0 1\nUUID={efi} /boot/efi vfat umask=0077 0 1\n"
        if swap:
            fstab += f"# swap was on /dev/sda5 during installation\nUUID={swap} none            swap    sw              0       0\n"
        self.scrivi(p, "etc/fstab", fstab)
        return p

    def efi_con(self, *cartelle: str, debian_cerca: str = "u4") -> Path:
        e = self.partizione(1, "vfat", "AAAA-BBBB", 1, esp=True)
        for c in cartelle:
            self.scrivi(e, c)
        if debian_cerca:
            self.scrivi(e, "EFI/debian/shimx64.efi")
            self.scrivi(e, "EFI/debian/grub.cfg", f"search.fs_uuid {debian_cerca} root hd0,gpt4\nset prefix=($root)'/boot/grub'\n")
        return e

    def windows(self) -> Path:
        self.efi_con("EFI/Microsoft/Boot/bootmgfw.efi")
        self.partizione(2, "", "")
        return self.partizione(3, "ntfs", "W3", 40)

    def mint(self, n: int = 2) -> Path:
        m = self.partizione(n, "ext4", f"m{n}", 40)
        self.scrivi(m, "etc/os-release", 'NAME="Linux Mint"\nID=linuxmint\nID_LIKE="ubuntu debian"\n')
        self.scrivi(m, "etc/fstab", f"UUID=m{n} / ext4 errors=remount-ro 0 1\nUUID=AAAA-BBBB /boot/efi vfat umask=0077 0 1\n")
        self.scrivi(m, "usr/sbin/update-grub")
        self.scrivi(m, "etc/grub.d/10_linux")
        return m

    def esegui(self, azione: str, live: bool = True) -> subprocess.CompletedProcess:
        import json
        stato = self.cartella / "efi.json"
        stato.write_text(json.dumps(self.efi))
        casi = " ".join(f'"{p}:{k}") echo "{v}" ;;' for p, d in self.prop.items() for k, v in d.items())
        riconosci = self.cartella / "riconosci-finto.sh"
        riconosci.write_text(f"""SYS={self.sys}
. {QUI.parent / "riconosci.sh"}
proprieta() {{ case "$1:$2" in {casi} esac; }}
bitlocker() {{ return 1; }}
monta() {{ [ -d "{self.dentro}/${{1#/dev/}}" ] || return 1; rmdir "$2" && ln -s "{self.dentro}/${{1#/dev/}}" "$2"; }}
smonta() {{ rm "$1" && mkdir "$1"; }}
""")
        registra = f'echo "$(basename "$0") $*" >>{self.registro}\n'
        finti = {
            "mount": registra + f'case "$1" in -*) exit 0 ;; esac\nd="{self.dentro}/${{1#/dev/}}"\n'
                              '[ -d "$d" ] || exit 1\nrmdir "$2" && ln -s "$d" "$2"\n',
            "umount": registra + 'for a; do u=$a; done\nif [ -L "$u" ]; then rm "$u" && mkdir "$u"; fi\n',
            "wipefs": registra, "sfdisk": registra, "chroot": registra, "swapoff": "", "udevadm": "",
            "logger": "", "pgrep": "exit 1\n",
        }
        for nome, testo in finti.items():
            file = self.bin / nome
            file.write_text("#!/bin/sh\n" + testo)
            file.chmod(0o755)
        efibootmgr = self.bin / "efibootmgr"
        efibootmgr.write_text(f"""#!/usr/bin/env python3
import json, sys
s = json.load(open({str(stato)!r}))
a = sys.argv[1:]
if any(x in a for x in ("-B", "-o", "-c")):
    open({str(self.registro)!r}, "a").write("efibootmgr " + " ".join(a) + "\\n")
if "-B" in a:
    n = a[a.index("-b") + 1].upper()
    del s["voci"][n]
    s["ordine"] = [x for x in s["ordine"] if x != n]
elif "-o" in a:
    s["ordine"] = a[a.index("-o") + 1].upper().split(",")
elif "-c" in a:
    n = "%04X" % (max([int(x, 16) for x in s["voci"]] + [-1]) + 1)
    p = a[a.index("-p") + 1]
    s["voci"][n] = [a[a.index("-L") + 1], "HD(%s,GPT,PP%s,0x800,0x32000)/%s" % (p, p, a[a.index("-l") + 1])]
    s["ordine"].insert(0, n)
else:
    print("BootCurrent: 0001")
    print("BootOrder: " + ",".join(s["ordine"]))
    for n, (nome, percorso) in sorted(s["voci"].items()):
        print("Boot%s* %s\\t%s" % (n, nome, percorso))
json.dump(s, open({str(stato)!r}, "w"))
""")
        efibootmgr.chmod(0o755)
        import os
        r = subprocess.run(["sh", str(self.SCRIPT), azione], capture_output=True, text=True,
                           env={"PATH": f"{self.bin}:{os.environ['PATH']}", "TMPDIR": str(self.cartella / "tmp"),
                                "PIXELLINO_RICONOSCI": str(riconosci),
                                "PIXELLINO_LIVE": str(self.cartella / ("live" if live else "non-c-e"))})
        self.efi = json.loads(stato.read_text())
        return r

    def azioni(self) -> list[str]:
        return self.registro.read_text().splitlines()

    # --- le prove ---

    def test_accanto_a_windows(self):
        self.windows()
        self.pixellino()
        self.voce("0000", "Windows Boot Manager", 1, r"\EFI\Microsoft\Boot\bootmgfw.efi")
        self.voce("0001", "UEFI QEMU DVD-ROM", 9, "")
        self.voce("0002", "Pixellino", 1, r"\EFI\debian\shimx64.efi")
        self.efi["ordine"] = ["0002", "0000", "0001"]
        r = self.esegui("controlla")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Pixellino è sulla partizione /dev/sda4, 20 GB. Sul computer c'è anche Windows.", r.stdout)
        self.assertIn("all'accensione parte di nuovo Windows", r.stdout)
        self.assertEqual(self.azioni(), [])                                   # "controlla" non cambia niente
        self.assertTrue((self.dentro / "sda1" / "EFI" / "debian").exists())
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.efi["ordine"], ["0000", "0001"])
        self.assertNotIn("0002", self.efi["voci"])
        self.assertFalse((self.dentro / "sda1" / "EFI" / "debian").exists())
        self.assertTrue((self.dentro / "sda1" / "EFI" / "Microsoft" / "Boot" / "bootmgfw.efi").exists())
        azioni = self.azioni()
        self.assertIn("wipefs -q -a /dev/sda4", azioni)
        self.assertIn("sfdisk -q --force --delete /dev/sda 4", azioni)
        self.assertLess(azioni.index("efibootmgr -q -b 0002 -B"), azioni.index("wipefs -q -a /dev/sda4"))
        self.assertFalse([a for a in azioni if "sda3" in a or "sda1" in a.split()[-1:]])
        self.assertIn("Estendi volume", r.stdout)
        self.assertTrue(r.stdout.strip().endswith("primo=Windows"))

    def test_accanto_a_mint_toglie_la_riga_dal_suo_menu(self):
        self.efi_con("EFI/ubuntu/shimx64.efi", debian_cerca="u3")
        m = self.mint()
        self.scrivi(m, "etc/grub.d/09_pixellino")
        self.scrivi(m, "etc/default/grub.d/90_pixellino.cfg")
        self.scrivi(m, "boot/grub/themes/pixellino/theme.txt")
        self.pixellino(3)
        self.voce("0000", "ubuntu", 1, r"\EFI\ubuntu\shimx64.efi")
        self.voce("0001", "Pixellino", 1, r"\EFI\debian\shimx64.efi")
        r = self.esegui("controlla")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("torna il menu di Linux Mint, senza la riga «Pixellino»", r.stdout)
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.efi["ordine"], ["0000"])
        for resta_no in ("etc/grub.d/09_pixellino", "etc/default/grub.d/90_pixellino.cfg", "boot/grub/themes/pixellino"):
            self.assertFalse((m / resta_no).exists(), resta_no)
        self.assertTrue((m / "etc" / "grub.d" / "10_linux").exists())
        azioni = self.azioni()
        aggiorna = [i for i, a in enumerate(azioni) if a.startswith("chroot ") and "update-grub" in a]
        self.assertTrue(aggiorna, azioni)
        # dopo la cancellazione: prima os-prober di Mint avrebbe trovato Pixellino
        self.assertGreater(aggiorna[0], azioni.index("sfdisk -q --force --delete /dev/sda 3"))
        self.assertIn("GParted", r.stdout)
        self.assertNotIn("può essere rimasta", r.stdout)

    def test_la_voce_di_windows_persa_si_rifa(self):
        self.windows()
        self.pixellino()
        self.voce("0002", "Pixellino", 1, r"\EFI\debian\shimx64.efi")
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(r"efibootmgr -q -c -d /dev/sda -p 1 -L Windows -l \EFI\Microsoft\Boot\bootmgfw.efi", self.azioni())
        self.assertEqual([self.efi["voci"][n][0] for n in self.efi["ordine"]], ["Windows"])

    def test_la_swap_delle_versioni_vecchie_e_la_voce_debian(self):
        self.windows()
        self.pixellino(swap="s5")
        self.partizione(5, "swap", "s5", 1)
        self.voce("0000", "Windows Boot Manager", 1, r"\EFI\Microsoft\Boot\bootmgfw.efi")
        self.voce("0003", "debian", 1, r"\EFI\debian\grubx64.efi")
        r = self.esegui("controlla")
        self.assertIn("(e la sua partizione di swap, /dev/sda5), 21 GB", r.stdout)
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        azioni = [a for a in self.azioni() if a.startswith("sfdisk")]
        self.assertEqual(azioni, ["sfdisk -q --force --delete /dev/sda 5", "sfdisk -q --force --delete /dev/sda 4"])
        self.assertEqual(self.efi["ordine"], ["0000"])

    def test_la_swap_usata_anche_da_mint_resta(self):
        self.efi_con("EFI/ubuntu/shimx64.efi", debian_cerca="u3")
        m = self.mint()
        self.scrivi(m, "etc/fstab", "UUID=m2 / ext4 defaults 0 1\nUUID=s5 none swap sw 0 0\n")
        self.pixellino(3, swap="s5")
        self.partizione(5, "swap", "s5", 1)
        self.voce("0000", "ubuntu", 1, r"\EFI\ubuntu\shimx64.efi")
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse([a for a in self.azioni() if "sda5" in a or "/dev/sda 5" in a])

    def test_efi_debian_di_un_altro_sistema_resta(self):
        self.windows()
        self.pixellino()
        altro = self.partizione(6, "ext4", "d6")           # una partizione che esiste, senza Pixellino
        self.scrivi(altro, "dati")
        self.efi_con("EFI/Microsoft/Boot/bootmgfw.efi", debian_cerca="d6")
        self.voce("0000", "Windows Boot Manager", 1, r"\EFI\Microsoft\Boot\bootmgfw.efi")
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.dentro / "sda1" / "EFI" / "debian" / "grub.cfg").exists())

    def test_pixellino_da_solo_non_si_toglie(self):
        self.efi_con()
        self.pixellino()
        self.voce("0002", "Pixellino", 1, r"\EFI\debian\shimx64.efi")
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 10)
        self.assertIn("l'unico sistema", r.stdout)
        self.assertEqual(self.azioni(), [])

    def test_senza_pixellino_o_fuori_dalla_chiavetta(self):
        self.windows()
        r = self.esegui("controlla")
        self.assertEqual(r.returncode, 10)
        self.assertIn("non è installato", r.stdout)
        self.pixellino()
        r = self.esegui("togli", live=False)
        self.assertEqual(r.returncode, 10)
        self.assertIn("solo dalla sua chiavetta", r.stdout)
        self.assertEqual(self.azioni(), [])

    def test_chiavetta_partita_in_modalita_bios(self):
        self.windows()
        self.pixellino()
        (self.sys / "firmware" / "efi").rmdir()
        r = self.esegui("togli")
        self.assertEqual(r.returncode, 10)
        self.assertIn("UEFI", r.stdout)
        self.assertEqual(self.azioni(), [])

    def test_i_pezzi_della_chiavetta(self):
        self.assertIn("pixellino.togli", (QUI / "grub.cfg").read_text())
        self.assertIn("pixellino.togli", (QUI / "isolinux.cfg").read_text())
        self.assertIn("menu rows 4", (QUI / "isolinux.cfg").read_text())
        live = (PROGETTO / "sistema" / "pixellino-live").read_text()
        self.assertIn("togli-subito", live)
        self.assertIn('"net.pixellino.togli"', live)
        installa = (PROGETTO / "sistema" / "installa.sh").read_text()
        self.assertIn("install -D -m 755 togli-pixellino /usr/local/sbin/togli-pixellino", installa)
        self.assertIn("net.pixellino.togli.policy", installa)
        subprocess.run(["sh", "-n", str(self.SCRIPT)], check=True)
        subprocess.run(["python3", "-m", "py_compile", str(PROGETTO / "sistema" / "togli-pixellino")], check=True)

    def test_nel_menu_della_chiavetta_si_vedono_tutte_e_quattro_le_voci(self):
        # crea-live.sh allarga il riquadro del menu del tema comune (pensato per tre voci): la riga sed deve
        # trovare davvero le due misure
        riga = next(r for r in (QUI / "crea-live.sh").read_text().splitlines() if r.startswith("sed -e '/^+ boot_menu"))
        espressione = riga.split("'")[1]
        tema = subprocess.run(["sed", "-e", espressione, str(PROGETTO / "grafica" / "tema-grub" / "theme-comune.txt")],
                              capture_output=True, text=True, check=True).stdout
        menu = tema.split("+ boot_menu {")[1].split("}")[0]
        self.assertIn("  top = 29%", menu)
        self.assertIn("  height = 40%", menu)
        self.assertEqual((QUI / "grub.cfg").read_text().count("menuentry "), 4)


if __name__ == "__main__":
    unittest.main()
