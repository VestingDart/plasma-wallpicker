# Plasma Wallpicker

[English](README.md) · **Deutsch**

![Plasma Wallpicker, Wechsler](docs/carousel.de.png)

![Plasma Wallpicker, Rasteransicht](docs/screenshot.de.png)

_Wallpaper-Auswahl für KDE Plasma: aus einem lokalen Ordner oder synchronisiert mit deinem Cloud-Speicher._

Per Tastenkürzel öffnet sich ein Fenster mit all deinen Wallpapern als Vorschau,
sortiert nach Ordnern. Ein Klick, und das Bild ist dein Hintergrund.

Woher die Bilder kommen, entscheidest du beim ersten Start:

- **Von diesem Computer**: ein beliebiger Ordner auf deinem PC (auch ein eingebundenes NAS
  oder ein Syncthing-Ordner). Neue Bilder einfach hineinkopieren, sie erscheinen sofort.
- **Aus einem Cloud-Speicher**: über [rclone](https://rclone.org) mit **Proton Drive,
  Google Drive, Nextcloud/WebDAV, OneDrive, Dropbox, SFTP, S3/MinIO, SMB** und
  [vielen weiteren](https://rclone.org/overview/). Bilder von überall hochladen,
  der PC holt sie automatisch.

```
Cloud: /Wallpapers/         ──rclone (alle 15 min)──►   ~/Bilder/Wallpapers/
   ├─ Natur/Berge/…                                               │   ◄── oder direkt lokal
   ├─ Anime/…                                                     ▼
   └─ Minimal/…                                   Meta+Alt+W → Wechsler → Klick
```

## Funktionen

- **Läuft wie ein normales Programm** aus dem Startmenü (das **Raster**, unten), und das
  Kürzel **Meta+Alt+W** öffnet zusätzlich einen **Wechsler** im Vollbild: schräge Karten,
  das gewählte Wallpaper groß in der Mitte und verschwommen als Hintergrund
- **Wallpaper Engine**-Live-Wallpaper aus Steam, dazu ein Knopf, um mehr aus dem Workshop zu holen
- Warnt, wenn ein Bild **kleiner als dein Bildschirm** ist (es würde unscharf wirken)
- **Willkommensfenster** beim ersten Start: lokaler Ordner, Cloud-Speicher oder überspringen
- **⚙ Einstellungen** im Picker: Sprache, Quelle, Ordner, Cloud-Verbindung testen
- Oberfläche auf **Englisch und Deutsch** (Standard: Englisch, umstellbar im Willkommensfenster
  oder in den Einstellungen)
- Dunkles, modernes Design: abgerundete Vorschaukarten, Markierung fürs aktive Wallpaper, Favoriten-Stern
- Seitenleiste: **Alle**, **★ Favoriten**, **Zuletzt benutzt** und jeder Unterordner
  (auch verschachtelt). Unterordner = Kategorien.
- Neue oder gelöschte Bilder im Ordner erscheinen **automatisch**, ohne Neuladen
- Suche, Sortierung (Name / Neueste / Zufällig), Knopf „Zufällig“
- Rechtsklick: Hintergrund + Sperrbildschirm, Favorit, im Dateimanager zeigen
- Kürzel nochmal drücken schließt das Fenster wieder
- Setzt das Bild auf **allen Bildschirmen**

Karussell: `←` `→` oder Mausrad blättern · `Enter` oder Klick setzt · `F` Favorit · `R` Zufällig · `L` auch Sperrbildschirm · `/` Suchen · `G` Raster · `Esc` Schließen

Raster: `Strg+F` Suchen · `Strg+D` Favorit · `Strg+R` Zufällig · `Strg+,` Einstellungen · `F5` Neu laden · `Esc` Schließen

## Erster Start

<table>
<tr>
<td width="50%"><img src="docs/welcome.de.png" alt="Willkommensfenster"></td>
<td width="50%"><img src="docs/settings.de.png" alt="Einstellungen"></td>
</tr>
<tr>
<td>Wähle, woher deine Wallpaper kommen, und oben rechts die Sprache.</td>
<td>Alles später in den Einstellungen änderbar, inklusive Verbindungstest für die Cloud.</td>
</tr>
</table>

## Wallpaper Engine (Live-Wallpaper)

Wenn du [Wallpaper Engine](https://store.steampowered.com/app/431960/Wallpaper_Engine/) in
Steam besitzt, zeigt der Picker auch diese Wallpaper: im Karussell im Tab **● Wallpaper Engine** (deine Bilder: **☁ Cloud**, ohne Cloud **▢ Bilder**), im
Hauptfenster im eigenen Abschnitt **Wallpaper Engine** in der Seitenleiste. Ein Klick, und es
läuft als Desktop-Hintergrund.

**In Ordner sortieren:** Am Ende des Abschnitts Wallpaper Engine auf **＋ Neuer Ordner …**
klicken (Rechtsklick auf einen Ordner für einen Unterordner), dann Live-Wallpaper darauf ziehen.
Oder Rechtsklick auf ein Wallpaper → **📁 In Ordner verschieben** (`Anime/Chill` macht einen
Unterordner; Strg/Umschalt+Klick wählt mehrere aus). Wie echte Ordner zeigt jeder nur seine eigenen Wallpaper: Was du einsortierst, verschwindet aus
**Nicht einsortiert** und aus dem Oberordner (alle zusammen: **Alle**, oder **● Wallpaper Engine** im
Wechsler). Rechtsklick auf einen Ordner benennt ihn um oder löst ihn auf. Die Dateien von Steam bleiben, wo sie sind; die Ordner merkt sich der
Picker nur in `state.json`.

**Was du brauchst**

1. **Wallpaper Engine in Steam installiert** (Steam für Linux reicht, es muss nicht laufen).
   Das KDE-Plugin braucht dessen Dateien.
2. **Das KDE-Plugin** [wallpaper-engine-kde-plugin](https://github.com/catsout/wallpaper-engine-kde-plugin),
   das die Wallpaper auf dem Desktop abspielt. Unter CachyOS / Arch gibt es das im AUR. Erst
   den genauen Paketnamen suchen, dann installieren und neu anmelden:

   ```bash
   paru -Ss wallpaper-engine
   ```

   (Der Autor zieht das Plugin gerade in ein neues Projekt namens „waywallen“ um. Schau dort
   nach, falls das AUR-Paket veraltet ist.)

**Absturzschutz:** Manche *Szenen* lassen das KDE-Plugin abstürzen und damit plasmashell
(Desktop und Taskleiste). Weil Plasma das Wallpaper speichert, würde es bei jedem Neustart
wieder abstürzen: schwarzer Bildschirm, keine Taskleiste. Der Picker schützt davor:

- Bevor er ein Live-Wallpaper setzt, merkt er sich, wie jeder Desktop aussieht, und beobachtet
  Plasma 15 Sekunden lang. Stürzt Plasma ab, stellt er das vorherige Wallpaper zurück (während
  Plasma gestoppt ist), startet Plasma neu und zeigt eine Benachrichtigung.
- Das Wallpaper wird dann **gesperrt**: Es bekommt ein rotes **⚠ LÄSST PLASMA ABSTÜRZEN** und
  landet im eigenen Bereich **Wallpaper Engine → ⚠ Lässt Plasma abstürzen** (Raster und Wechsler).
  Es wird nie wieder gesetzt, weder per Klick noch per **Zufall** noch mit `--random`. Sein Ordner
  bleibt gespeichert (die Karte zeigt ihn weiter an): Rechtsklick → **Freigeben …** legt es genau
  dorthin zurück, z. B. nach einem Plugin-Update. **⚙ Einstellungen → Wallpaper Engine → Alle
  freigeben** macht das für alle.
- Beim Anmelden prüft ein kleiner Autostart-Eintrag (`plasma-wallpicker --guard`), dass kein
  gesperrtes Wallpaper mehr gesetzt ist, und bricht eine Absturzschleife ab, bei der systemd
  aufgegeben hat.

Die Liste steht als `broken_scenes` in `config.json`.

⚙ **Einstellungen → Wallpaper Engine** zeigt, wie viele Live-Wallpaper gefunden wurden und ob
das Plugin fehlt. Dort kannst du sie auch ausblenden.

**Neue holen:** Auf **⬇ Workshop** klicken (Raster oder Karussell). Ein Suchfenster öffnet
sich: Suche nach Text, Art (Video / Szene / Web) und im Trend / beliebt / neu / am besten
bewertet. Ein Klick auf ein Ergebnis öffnet dessen Seite in Steam: dort **Abonnieren**
klicken. Sobald Steam es heruntergeladen hat, steht beim Ergebnis **✓ Installiert**, und ein
Klick setzt es als Hintergrund.

Die Suche braucht deinen eigenen, kostenlosen [Steam-Web-API-Schlüssel](https://steamcommunity.com/dev/apikey);
das Fenster erklärt, wie du ihn bekommst. Er wird nur in deiner `config.json` gespeichert
(nur für dich lesbar). Ohne Schlüssel sucht „In Steam öffnen“ direkt in Steam. Heruntergeladen
wird immer über dein eigenes Steam-Konto; der Picker lädt nichts von anderswo. Inhalte ab 18
und „Application“-Wallpaper werden in der Suche ausgeblendet.

**Cloud?** Dafür nicht nötig: Workshop-Abos gehören zu deinem Steam-Konto, jeder PC, auf dem
du in Steam angemeldet bist, lädt sie von selbst herunter.

Hinweise:
- Das Plugin spielt **Video**-, **Szenen**- und **Web**-Wallpaper. „Application“-Wallpaper
  (Windows-Programme) werden ausgelassen.
- Der **Sperrbildschirm** kann nur Bilder zeigen und behält sein Bild, wenn du ein
  Live-Wallpaper wählst.
- Steam-Bibliotheken auf anderen Laufwerken werden automatisch gefunden (aus
  `libraryfolders.vdf`), Flatpak-Steam ebenso.

## Installation (CachyOS / Arch)

**Ausführliche Schritt-für-Schritt-Anleitung inkl. Einrichtung der Cloud-Speicher: [DEPLOY.de.md](DEPLOY.de.md)**

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git
cd plasma-wallpicker
./install.sh
```

Das Skript installiert bei Bedarf `python-pyqt6` und `rclone`, legt einen Startmenü-Eintrag
an, legt das Kürzel **Meta+Alt+W** auf den Wechsler und richtet einen Sync-Timer ein, der nur läuft, wenn
du einen Cloud-Speicher nutzt. Anderes Kürzel: `SHORTCUT="Meta+Shift+W" ./install.sh`

Danach **Plasma Wallpicker** aus dem Startmenü starten. Beim ersten Start fragt es dich,
woher die Wallpaper kommen sollen. Ab dann öffnet **Meta+Alt+W** jederzeit den Wechsler
(nochmal drücken schließt ihn).

## Weitere Aufrufe

```bash
plasma-wallpicker --random   # zufälliges Wallpaper ohne Fenster (z. B. für ein zweites Kürzel)
plasma-wallpicker --sync     # sofort mit dem Cloud-Speicher abgleichen
plasma-wallpicker --shortcut       # das, was das Kürzel startet (standardmäßig den Wechsler)
plasma-wallpicker --rescue         # Desktop/Taskleiste weg? Zurück auf ein Bild, Plasma neu starten
plasma-wallpicker --guard          # beim Anmelden: gesperrtes Live-Wallpaper entfernen (macht der Autostart)
plasma-wallpicker --view carousel  # bestimmte Ansicht öffnen (grid oder carousel)
```

## Einstellungen

Am einfachsten über **⚙ Einstellungen** im Picker. Gespeichert wird alles in
`~/.config/plasma-wallpicker/config.json`:

| Schlüssel           | Bedeutung |
|---------------------|-----------|
| `language`          | `en` (Englisch) oder `de` (Deutsch) |
| `source`            | `local` = nur lokaler Ordner, `rclone` = Cloud-Speicher |
| `wallpaper_dir`     | lokaler Ordner mit den Bildern |
| `rclone_remote`     | Remote und Ordner, z. B. `proton:Wallpapers`, `gdrive:Wallpapers`, `nextcloud:Bilder/Wallpapers` |
| `sync_mode`         | `mirror` = Spiegel (lokal = Cloud), `copy` = nur hinzufügen, lokal nie löschen |
| `close_after_apply` | Fenster nach Auswahl schließen |
| `also_lockscreen`   | Sperrbildschirm immer mit ändern |
| `shortcut_view`     | was das Kürzel öffnet: `carousel` (Wechsler, Standard) oder `grid` (Hauptfenster) |
| `wallpaper_engine`  | `true` = auch Wallpaper-Engine-Wallpaper aus Steam anzeigen |
| `broken_scenes`     | Workshop-IDs von Live-Wallpapern, die Plasma abstürzen ließen; werden nie wieder gesetzt |
| `steam_api_key`     | dein Steam-Web-API-Schlüssel für die Workshop-Suche (im Workshop-Fenster eintragen) |

## Projektstruktur

```
plasma-wallpicker            Startskript (Symlink in ~/.local/bin)
plasma_wallpicker/
├── cli.py                   Kommandozeile: GUI, --random, --sync
├── config.py                Pfade, config.json und state.json
├── library.py               Bilder im Ordner finden
├── wallpaper.py             Hintergrund über Plasma setzen
├── plasma.py                spricht mit plasmashell: wartet beim Neustart, --rescue
├── guard.py                 Absturzschutz: Zurückstellen nach Absturz, Sperrliste, --guard
├── sync.py                  rclone-Sync und systemd-Timer
├── wallpaper_engine.py      Wallpaper-Engine-Unterstützung (Steam)
├── workshop.py              Workshop-Suche über die Steam-Web-API
├── i18n/                    Übersetzungen (Englisch als Quelle, de.py = Deutsch)
└── gui/                     PyQt6-Oberfläche
    ├── app.py               startet Qt, verbindet alles
    ├── instance.py          nur eine Instanz, Neustart
    ├── theme.py             Dark Theme: Farben, Palette, Stylesheet
    ├── main_window.py       Seitenleiste, Raster, Sync, Aktionen
    ├── carousel.py          Wechsler (Karussell) im Vollbild
    ├── quality.py           Warnung bei zu kleinen Bildern
    ├── workshop.py          Fenster für die Workshop-Suche
    ├── live_folders.py      Ordner für Wallpaper-Engine-Wallpaper
    ├── live_guard.py        gesperrte Live-Wallpaper: Markierung, nie setzen, freigeben
    ├── screens.py           erkennt deinen aktuellen Bildschirm (für den Wechsler)
    ├── welcome.py           Dialog beim ersten Start
    ├── settings.py          Einstellungsdialog
    ├── widgets.py           selbst gezeichnete Karten, Seitenleiste, Schalter
    ├── thumbnails.py        Vorschaubilder in Hintergrund-Threads + Cache
    └── roles.py             Daten-Rollen der Listeneinträge
tests/                       Tests ohne Qt (Scan, Config, Übersetzungen)
```

Programm direkt aus dem Repo starten und Tests laufen lassen:

```bash
python -m plasma_wallpicker
python -m unittest discover -s tests
```

## Deinstallieren

```bash
./uninstall.sh
```
