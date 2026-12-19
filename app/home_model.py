"""Local, read-only application discovery. Launch via GIO, never parse Exec as shell."""
from configparser import ConfigParser, Error
from dataclasses import dataclass
from pathlib import Path
import shutil

APPS = Path("/usr/share/applications")
WALL = Path("/usr/share/wallpapers/SanuOS/Afterglow.png")
FAVORITES = ("sanuos-workspace", "sanuos-pulse", "sanuos-info", "org.kde.konsole", "org.kde.dolphin",
             "firefox-esr", "systemsettings", "org.kde.kate")


@dataclass(frozen=True)
class Entry:
    name: str
    icon: str
    hint: str
    command: tuple
    tags: str = ""


def applications(root=APPS):
    items = []
    for path in sorted(root.glob("*.desktop")):
        if path.name == "sanuos-home.desktop" or not path.is_file():
            continue
        try:
            config = ConfigParser(interpolation=None, strict=False)
            config.read_string(path.read_text(encoding="utf-8"))
            row = config["Desktop Entry"]
            if row.get("Type") != "Application" or not row.get("Exec"):
                continue
            if row.getboolean("Hidden", False) or row.getboolean("NoDisplay", False):
                continue
            if row.get("OnlyShowIn") and "KDE" not in row["OnlyShowIn"].split(";"):
                continue
            if "KDE" in row.get("NotShowIn", "").split(";"):
                continue
            if row.get("TryExec") and not shutil.which(row["TryExec"]):
                continue
            hint = row.get("GenericName") or row.get("Comment") or "Application"
            entry = Entry(row["Name"], row.get("Icon", "application-x-executable"),
                          hint, ("/usr/bin/gio", "launch", str(path)),
                          row.get("Keywords", "") + " " + path.stem)
            items.append((FAVORITES.index(path.stem) if path.stem in FAVORITES else 99, entry))
        except (KeyError, Error, OSError, ValueError):
            continue
    return [item for _, item in sorted(items, key=lambda pair: (pair[0], pair[1].name.casefold()))]


def controls():
    return [
        Entry("Dark mode", "weather-clear-night", "Apply Breeze Dark to KDE",
              ("/usr/bin/plasma-apply-colorscheme", "BreezeDark")),
        Entry("Light mode", "weather-clear", "Apply Breeze Light to KDE",
              ("/usr/bin/plasma-apply-colorscheme", "BreezeLight")),
        Entry("Afterglow", "preferences-desktop-wallpaper", "Restore the mountain wallpaper",
              ("/usr/bin/plasma-apply-wallpaperimage", str(WALL))),
        Entry("Original wallpaper", "preferences-desktop-wallpaper", "Restore the first SanuOS design",
              ("/usr/bin/plasma-apply-wallpaperimage", str(WALL.with_name("wallpaper.svg")))),
        Entry("Display", "video-display", "Resolution and scaling", ("/usr/bin/systemsettings", "kcm_kscreen")),
        Entry("Sound", "audio-volume-high", "Volume, inputs and outputs", ("/usr/bin/systemsettings", "kcm_pulseaudio")),
        Entry("Network", "network-wired", "Connection settings", ("/usr/bin/systemsettings", "kcm_networkmanagement")),
        Entry("All settings", "preferences-system", "Open KDE System Settings", ("/usr/bin/systemsettings",)),
    ]


def search(entries, query):
    words = query.casefold().split()
    return [item for item in entries if all(word in " ".join(
        (item.name, item.hint, item.tags)).casefold() for word in words)]
