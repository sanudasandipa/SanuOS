"""Local project catalog. No project scripts or Git hooks are executed."""
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

MAX_BYTES = 1024 * 1024
TEMPLATES = {
    "Python": {"main.py": 'def main():\n    print("Hello from SanuOS!")\n\n\nif __name__ == "__main__":\n    main()\n'},
    "Web": {"index.html": ('<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
                          '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                          '<title>My project</title><link rel="stylesheet" href="style.css">\n'
                          '<main><h1>Hello from SanuOS!</h1><p>Open index.html to start editing.</p></main></html>\n'),
            "style.css": ("body { font: 1.2rem system-ui; color: #a4efcd; background: #092327; }\n"
                          "main { max-width: 40rem; margin: 20vh auto; padding: 2rem; }\n")},
    "Empty": {},
}


def database_path():
    base = os.getenv("XDG_DATA_HOME") if sys.platform != "win32" else os.getenv("LOCALAPPDATA")
    root = Path(base) if base and Path(base).is_absolute() else Path.home()/".local/share"
    return root/"sanuos"/"workspaces.sqlite3"


def create(parent, name, template):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_. -]{0,63}", name) or name.endswith((" ", ".")):
        raise ValueError("Use 1–64 letters, numbers, spaces, dots, hyphens or underscores. Start with a letter or number.")
    files = TEMPLATES[template]
    folder = Path(parent).resolve(strict=True) / name
    folder.mkdir(mode=0o700)
    for filename, text in files.items():
        with (folder / filename).open("x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return folder


def identify(folder):
    markers = (("Git", ".git"), ("Python", "pyproject.toml"), ("Python", "main.py"),
               ("Python", "requirements.txt"), ("Node.js", "package.json"), ("Web", "index.html"),
               ("Rust", "Cargo.toml"), ("Go", "go.mod"), ("PHP", "composer.json"),
               ("Java", "pom.xml"), ("CMake", "CMakeLists.txt"))
    return list(dict.fromkeys(kind for kind, filename in markers if (folder / filename).exists()))


def actions(folder):
    if not folder.is_dir():
        raise FileNotFoundError("This folder is unavailable. Reconnect it or use Locate.")
    result = {"Pulse": [sys.executable, str(Path(__file__).with_name("pulse.py")),
                        "--folder", str(folder)]}
    if sys.platform == "linux":
        result["Files"] = ["/usr/bin/dolphin", str(folder)]
        result["Terminal"] = ["/usr/bin/konsole", "--workdir", str(folder)]
        for name in ("main.py", "index.html", "README.md", "package.json", "pyproject.toml"):
            entry = folder / name
            if entry.is_file() and not entry.is_symlink():
                result["Edit"] = ["/usr/bin/kate", str(entry)]
                break
    return result


def validate(data):
    if type(data) is not dict or set(data) != {"notes", "tasks", "pinned"}:
        raise ValueError("Invalid workspace fields.")
    if (not isinstance(data["notes"], str) or len(data["notes"]) > 20000
            or type(data["pinned"]) is not bool or type(data["tasks"]) is not list
            or len(data["tasks"]) > 200):
        raise ValueError("Limit each workspace to 20,000 note characters and 200 tasks.")
    for task in data["tasks"]:
        if (type(task) is not dict or set(task) != {"text", "done"}
                or type(task["done"]) is not bool or not isinstance(task["text"], str)
                or not task["text"].strip() or len(task["text"]) > 240):
            raise ValueError("Invalid task. Use 1–240 characters.")
    json.dumps(data, ensure_ascii=False).encode("utf-8")
    return data


def restore(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Workspace file is larger than 1 MiB.")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except RecursionError as exc:
        raise ValueError("Invalid workspace file.") from exc
    if not isinstance(payload, dict) or payload.get("schema") != "sanuos.workspace.v1":
        raise ValueError("Choose a SanuOS workspace export.")
    return validate(payload.get("board"))


class Catalog:
    def __init__(self, path):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), timeout=2)
        self.db.execute("""CREATE TABLE IF NOT EXISTS projects(
            id INTEGER PRIMARY KEY AUTOINCREMENT, folder TEXT UNIQUE NOT NULL,
            board TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1)""")

    def entries(self):
        rows = [(i, Path(folder), validate(json.loads(board)), revision) for i, folder, board, revision
                in self.db.execute("SELECT id,folder,board,revision FROM projects ORDER BY id DESC")]
        return sorted(rows, key=lambda r: not r[2]["pinned"])

    @staticmethod
    def location(folder):
        folder = Path(folder).resolve(strict=True)
        if not folder.is_dir():
            raise ValueError("Select a directory.")
        return str(folder)

    def add(self, folder, board=None):
        if board is None:
            board = {"notes": "", "tasks": [], "pinned": False}
        with self.db:
            return self.db.execute("INSERT INTO projects(folder,board) VALUES(?,?)",
                (self.location(folder), json.dumps(validate(board)))).lastrowid

    def update(self, key, rev, board, folder=None):
        path = self.location(folder) if folder is not None else None
        with self.db:
            changed = self.db.execute("""UPDATE projects SET board=?, folder=coalesce(?,folder),
                revision=revision+1 WHERE id=? AND revision=?""",
                (json.dumps(validate(board)), path, key, rev))
            if changed.rowcount != 1:
                raise ValueError("Workspace changed in another window. Export your notes before reopening.")
        return rev + 1

    def forget(self, key, rev):
        with self.db:
            if self.db.execute("DELETE FROM projects WHERE id=? AND revision=?", (key, rev)).rowcount != 1:
                raise ValueError("Workspace changed in another window. Reopen it before removing.")
