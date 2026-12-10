# Plasma Wallpicker

![Plasma Wallpicker im Dark Mode](docs/screenshot.png)

_Wallpaper-Auswahl für KDE Plasma, synchronisiert mit Proton Drive._

Per Tastenkürzel öffnet sich ein Fenster mit all deinen Wallpapern als Vorschau,
sortiert nach Ordnern. Ein Klick, und das Bild ist dein Hintergrund. Die Bilder
liegen in **Proton Drive**: Du lädst sie von überall hoch (Handy, Browser), und
der PC holt sie automatisch.

```
Proton Drive: /Wallpapers/        ──rclone (alle 15 min)──►   ~/Bilder/Wallpapers/
   ├─ Natur/Berge/…                                                    │
   ├─ Anime/…                                                          ▼
   └─ Minimal/…                                          Meta+Alt+W → Picker → Klick
```

## Funktionen

- Dunkles, modernes Design: abgerundete Vorschaukarten, Markierung fürs aktive Wallpaper, Favoriten-Stern
- Raster passt sich der Fenstergröße an, Vorschaubilder werden in `~/.cache/plasma-wallpicker` zwischengespeichert
- Seitenleiste: **Alle**, **★ Favoriten**, **Zuletzt benutzt** und jeder Unterordner
  (auch verschachtelt). Ordner in Proton Drive = Kategorien.
- Suche, Sortierung (Name / Neueste / Zufällig), Knopf „Zufällig setzen“
- Rechtsklick: Hintergrund + Sperrbildschirm, Favorit, Im Dateimanager zeigen
- Kürzel nochmal drücken schließt das Fenster wieder
- Setzt das Bild auf **allen Bildschirmen**

Tasten im Fenster: `Strg+F` Suchen · `Strg+D` Favorit · `Strg+R` Zufällig · `F5` Neu laden · `Esc` Schließen

## Installation (CachyOS / Arch)

**Ausführliche Schritt-für-Schritt-Anleitung inkl. Proton-Drive-Verbindung: [DEPLOY.md](DEPLOY.md)**

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git
cd plasma-wallpicker
./install.sh
```

Das Skript installiert bei Bedarf `python-pyqt6` und `rclone`, legt einen Startmenü-Eintrag
an, setzt das Kürzel **Meta+Alt+W** und richtet einen Timer ein, der alle 15 Minuten
synchronisiert. Anderes Kürzel: `SHORTCUT="Meta+Shift+W" ./install.sh`

### Proton Drive mit rclone verbinden (einmalig)

```bash
rclone config
```

`n` (neues Remote) → Name `proton` → Typ `protondrive` → Proton-Benutzername und Passwort,
ggf. 2FA-Code. Danach prüfen:

```bash
rclone lsd proton:
```

Lege in Proton Drive einen Ordner `Wallpapers` an (Unterordner nach Lust und Laune),
dann:

```bash
systemctl --user enable --now plasma-wallpicker-sync.timer
```

```bash
plasma-wallpicker --sync
```

> Der Sync läuft **nur von Proton Drive zum PC** (Spiegel). Was du in Proton Drive löschst,
> verschwindet auch lokal. Bilder, die du nur lokal in den Ordner legst, werden beim
> nächsten Sync gelöscht. Neue Bilder also immer in Proton Drive hochladen.

## Weitere Aufrufe

```bash
plasma-wallpicker --random   # zufälliges Wallpaper ohne Fenster (z. B. für ein zweites Kürzel)
plasma-wallpicker --sync     # sofort synchronisieren
```

## Einstellungen

`~/.config/plasma-wallpicker/config.json`:

| Schlüssel           | Bedeutung                                   |
|---------------------|---------------------------------------------|
| `wallpaper_dir`     | lokaler Ordner mit den Bildern              |
| `rclone_remote`     | Quelle in Proton Drive, z. B. `proton:Wallpapers` |
| `close_after_apply` | Fenster nach Auswahl schließen              |
| `also_lockscreen`   | Sperrbildschirm immer mit ändern            |

## Deinstallieren

```bash
./uninstall.sh
```
