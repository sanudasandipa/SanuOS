"""State shared by the Pulse UI and tests. Exports omit paths, filenames and hashes."""
from datetime import datetime, timezone
from worker import changes


def summary(result):
    elapsed, cpu = result["elapsed"], result["cpu"]
    return {"mode": result["mode"], "seconds": round(elapsed, 5),
            "cpu_seconds": round(cpu, 5),
            "core_percent": round(cpu * 100 / elapsed, 1) if elapsed >= .1 else None,
            "bytes": result["size"], "compressed_bytes": result["packed"],
            "items": len(result["files"])}


class Session:
    def __init__(self):
        self.previous = None
        self.runs = {}
        self.key = None
        self.history = []

    def record(self, result):
        if result["warnings"]:
            self.runs.clear()
            return "Partial scan", ["Baseline unchanged.", *result["warnings"][:10]]
        row = summary(result)
        files = result["files"]
        key = result["fingerprint"], result["size"], result["packed"]
        changed = self.key is not None and self.key != key
        if changed:
            self.runs.clear()
        self.key = key
        self.runs["Normal" if result["mode"] == "normal" else "Quiet"] = row
        self.history.append({"utc": datetime.now(timezone.utc).isoformat(), **row})
        self.history = self.history[-50:]
        if self.previous is None:
            report = ["Baseline saved in memory. Repeat the scan to compare."]
        else:
            diff = changes(self.previous, files)
            report = ["    ".join(f"{kind}  {len(names)}" for kind, names in diff.items())]
            for kind, names in diff.items():
                report.extend(f"{kind}  {name}" for name in names[:30])
                if len(names) > 30:
                    report.append(f"Plus {len(names)-30} more")
        self.previous = files
        if changed:
            report.append("Input or output changed. Old comparison cleared.")
        if len(self.runs) == 2:
            report.append("Both modes produced the same fingerprint and compressed size.")
        report.append(f"{len(files):,} items    {result['size']:,} bytes    {result['packed']:,} compressed")
        report.append("SHA-256    " + result["fingerprint"])
        return ("Same input" if len(self.runs) == 2 else "Finished"), report
