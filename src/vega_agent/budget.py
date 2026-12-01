import sqlite3
from pathlib import Path


class UsageLedger:
    """Single-host spending guard; unknown provider outcomes retain their reservation."""

    def __init__(self, path: Path, cap: float):
        self.db = sqlite3.connect(path)
        self.cap = cap
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, dollars REAL NOT NULL)"
        )
        self.db.commit()

    def reserve(self, call_id: str, dollars: float) -> bool:
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            spent = self.db.execute("SELECT coalesce(sum(dollars),0) FROM calls").fetchone()[0]
            if spent + dollars > self.cap:
                return False
            self.db.execute("INSERT INTO calls VALUES(?,?)", (call_id, dollars))
        return True

    def settle(self, call_id: str, dollars: float) -> None:
        with self.db:
            self.db.execute("UPDATE calls SET dollars=? WHERE id=?", (dollars, call_id))

    def total(self) -> float:
        return float(self.db.execute("SELECT coalesce(sum(dollars),0) FROM calls").fetchone()[0])

    def close(self) -> None:
        self.db.close()
