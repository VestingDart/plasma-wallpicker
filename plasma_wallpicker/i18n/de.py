"""German translations: English source text -> German."""

DE = {
    # core / command line
    "Local folder": "Lokaler Ordner",
    "Neither plasma-apply-wallpaperimage nor qdbus was found.":
        "Weder plasma-apply-wallpaperimage noch qdbus gefunden.",
    "plasma-apply-wallpaperimage failed": "plasma-apply-wallpaperimage fehlgeschlagen",
    "qdbus failed": "qdbus fehlgeschlagen",
    "Local mode: no cloud storage configured, nothing to sync.":
        "Lokaler Modus: kein Cloud-Speicher eingerichtet, nichts zu synchronisieren.",
    "rclone is not installed (sudo pacman -S rclone).":
        "rclone ist nicht installiert (sudo pacman -S rclone).",
    "No wallpapers found in {path}": "Keine Wallpaper gefunden in {path}",
    "Wallpaper picker for KDE Plasma": "Wallpaper-Auswahl für KDE Plasma",
    "set a random wallpaper (no GUI)": "zufälliges Wallpaper setzen (ohne GUI)",
    "sync the folder with the cloud storage (rclone)":
        "Ordner mit dem Cloud-Speicher abgleichen (rclone)",
    # grid
    "● ACTIVE": "● AKTIV",
    "Loading …": "Wird geladen …",
    "Cannot be loaded": "Kann nicht geladen werden",
    # welcome dialog
    "Welcome": "Willkommen",
    "Welcome to Wallpicker 👋": "Willkommen beim Wallpicker 👋",
    "Where should your wallpapers come from? You can change this any time under ⚙ Settings.":
        "Woher sollen deine Wallpaper kommen? Das kannst du später jederzeit unter "
        "⚙ Einstellungen ändern.",
    "From this computer": "Von diesem Computer",
    "Use images from a folder on this PC": "Bilder aus einem Ordner auf diesem PC verwenden",
    "From a cloud storage": "Aus einem Cloud-Speicher",
    "Skip": "Überspringen",
    "Folder on this computer": "Ordner auf diesem Computer",
    "Enter the path to the folder that contains your wallpapers. Subfolders become "
    "categories in the picker.":
        "Gib den Pfad zu dem Ordner ein, in dem deine Wallpaper liegen. Unterordner werden "
        "im Picker zu Kategorien.",
    "Browse …": "Durchsuchen …",
    "Back": "Zurück",
    "Done": "Fertig",
    "Choose wallpaper folder": "Wallpaper-Ordner wählen",
    "Please enter a path or pick one with “Browse …”.":
        "Bitte einen Pfad eingeben oder über „Durchsuchen …“ wählen.",
    "Please enter a full path, e.g. {path}": "Bitte einen vollständigen Pfad angeben, z. B. {path}",
    "That is a file, not a folder.": "Das ist eine Datei, kein Ordner.",
    "Create folder?": "Ordner anlegen?",
    "The folder\n{path}\ndoes not exist yet. Create it now?":
        "Den Ordner\n{path}\ngibt es noch nicht. Jetzt anlegen?",
    "Could not create the folder: {error}": "Konnte den Ordner nicht anlegen: {error}",
    # settings
    "Settings": "Einstellungen",
    "Where should the wallpapers come from?": "Woher sollen die Wallpaper kommen?",
    "Language": "Sprache",
    "Source": "Quelle",
    "Local folder only": "Nur lokaler Ordner",
    "Cloud storage via rclone": "Cloud-Speicher über rclone",
    "Choose …": "Wählen …",
    "Remote": "Remote",
    "Folder in the cloud": "Ordner in der Cloud",
    "Folder in the cloud storage, e.g. Wallpapers": "Ordner im Cloud-Speicher, z. B. Wallpapers",
    "Sync": "Abgleich",
    "Mirror (local = cloud)": "Spiegeln (lokal = Cloud)",
    "Add only (never delete locally)": "Nur hinzufügen (lokal nie löschen)",
    "Whatever you delete in the cloud is removed locally too.":
        "Was du in der Cloud löschst, verschwindet auch lokal.",
    "New images are added, nothing is ever deleted locally.":
        "Neue Bilder kommen dazu, lokal wird nie etwas gelöscht.",
    "Test connection": "Verbindung testen",
    "Testing …": "Teste …",
    "✓  Connected – {n} images found": "✓  Verbunden – {n} Bilder gefunden",
    "not configured": "nicht eingerichtet",
    "Please choose a remote first.": "Bitte zuerst ein Remote angeben.",
    "To connect a new cloud storage (Proton Drive, Google Drive, Nextcloud, SFTP, …) run "
    "<b>rclone config</b> in a terminal, then reopen this dialog. See DEPLOY.md for details.":
        "Neuen Cloud-Speicher verbinden (Proton Drive, Google Drive, Nextcloud, SFTP, …): im "
        "Terminal <b>rclone config</b> ausführen, danach diesen Dialog neu öffnen. Details "
        "stehen in DEPLOY.de.md.",
    "No cloud storage configured yet. Run <b>rclone config</b> in a terminal (Proton Drive, "
    "Google Drive, Nextcloud, SFTP, …), then reopen this dialog.":
        "Noch kein Cloud-Speicher eingerichtet. Im Terminal <b>rclone config</b> ausführen "
        "(Proton Drive, Google Drive, Nextcloud, SFTP, …), danach diesen Dialog neu öffnen.",
    "Folder missing": "Ordner fehlt",
    "Please enter a local folder.": "Bitte einen lokalen Ordner angeben.",
    "Remote missing": "Remote fehlt",
    "Please choose an rclone remote.": "Bitte ein rclone-Remote angeben.",
    "Save": "Speichern",
    "Cancel": "Abbrechen",
    # main window
    "Lock screen too": "Auch Sperrbildschirm",
    "Close after choosing": "Nach Auswahl schließen",
    "Sync now": "Jetzt synchronisieren",
    "Syncing …": "Sync läuft …",
    "Open folder": "Ordner öffnen",
    "Language, source, folder and cloud storage (Ctrl+,)":
        "Sprache, Quelle, Ordner und Cloud-Speicher (Strg+,)",
    "All": "Alle",
    "Search …": "Suchen …",
    "Name": "Name",
    "Newest first": "Neueste zuerst",
    "Random": "Zufällig",
    "Rescan folder (F5)": "Ordner neu einlesen (F5)",
    "Set a random wallpaper from this view (Ctrl+R)":
        "Zufälliges Wallpaper aus dieser Ansicht setzen (Strg+R)",
    "Click  set   ·   Right-click  more   ·   Ctrl+D  favorite   ·   Esc  close":
        "Klick  setzen   ·   Rechtsklick  mehr   ·   Strg+D  Favorit   ·   Esc  schließen",
    "LIBRARY": "BIBLIOTHEK",
    "FOLDERS": "ORDNER",
    "Favorites": "Favoriten",
    "Recently used": "Zuletzt benutzt",
    "Top level": "Hauptordner",
    "{n} wallpapers": "{n} Wallpaper",
    "of {total}": "von {total}",
    "✓  Settings saved": "✓  Einstellungen gespeichert",
    "Folder missing: {path}": "Ordner fehlt: {path}",
    "click “Sync now”": "„Jetzt synchronisieren“ klicken",
    "choose a folder in the settings": "in den Einstellungen einen Ordner wählen",
    "No images in {path}": "Keine Bilder in {path}",
    "Error": "Fehler",
    "✓  Set: {name}": "✓  Gesetzt: {name}",
    "(+ lock screen)": "(+ Sperrbildschirm)",
    "Set as wallpaper": "Als Hintergrund setzen",
    "Set as wallpaper + lock screen": "Hintergrund + Sperrbildschirm",
    "Add to favorites": "Zu Favoriten",
    "Remove from favorites": "Aus Favoriten entfernen",
    "Open in image viewer": "Im Bildbetrachter öffnen",
    "Show in file manager": "Im Dateimanager zeigen",
    "rclone missing": "rclone fehlt",
    "Syncing with {source} …": "Synchronisiere mit {source} …",
    "Sync failed": "Sync fehlgeschlagen",
    "rclone exited with code {code}.": "rclone beendete sich mit Code {code}.",
    "Test in a terminal:  rclone lsd {remote}": "Test im Terminal:  rclone lsd {remote}",
    "The folder “{path}” does not exist on “{name}”.\nFolder names are case-sensitive.":
        "Der Ordner „{path}“ existiert nicht auf „{name}“.\n"
        "Groß- und Kleinschreibung zählt.",
    "Folders in “{parent}”: {folders}": "Ordner in „{parent}“: {folders}",
    "“{parent}” contains no folders.": "„{parent}“ enthält keine Ordner.",
    "Create the folder in the cloud or fix the name under ⚙ Settings → Folder in the cloud.":
        "Lege den Ordner in der Cloud an oder korrigiere den Namen unter "
        "⚙ Einstellungen → Ordner in der Cloud.",
    "✓  Sync finished": "✓  Sync fertig",
}
