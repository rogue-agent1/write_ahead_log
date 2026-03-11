#!/usr/bin/env python3
"""Write-Ahead Log — crash recovery for databases."""
import json, os, time

class WAL:
    def __init__(self, path="/tmp/wal.log"):
        self.path = path; self.lsn = 0; self.committed = set()
    def begin(self):
        self.lsn += 1; txn_id = self.lsn
        self._append({"type": "BEGIN", "txn": txn_id, "lsn": self.lsn})
        return txn_id
    def write(self, txn_id, key, old_val, new_val):
        self.lsn += 1
        self._append({"type": "WRITE", "txn": txn_id, "key": key, "old": old_val, "new": new_val, "lsn": self.lsn})
    def commit(self, txn_id):
        self.lsn += 1
        self._append({"type": "COMMIT", "txn": txn_id, "lsn": self.lsn})
        self.committed.add(txn_id)
    def abort(self, txn_id):
        self.lsn += 1
        self._append({"type": "ABORT", "txn": txn_id, "lsn": self.lsn})
    def _append(self, record):
        with open(self.path, 'a') as f: f.write(json.dumps(record) + '\n')
    def recover(self):
        if not os.path.exists(self.path): return {}, []
        committed = set(); writes = {}; all_txns = set()
        with open(self.path) as f:
            for line in f:
                rec = json.loads(line.strip())
                txn = rec["txn"]; all_txns.add(txn)
                if rec["type"] == "COMMIT": committed.add(txn)
                elif rec["type"] == "WRITE": writes.setdefault(txn, []).append(rec)
        redo = {t: writes.get(t, []) for t in committed}
        undo = [t for t in all_txns if t not in committed]
        return redo, undo
    def close(self):
        if os.path.exists(self.path): os.unlink(self.path)

if __name__ == "__main__":
    wal = WAL("/tmp/test_wal.log")
    t1 = wal.begin(); wal.write(t1, "x", None, 10); wal.write(t1, "y", None, 20); wal.commit(t1)
    t2 = wal.begin(); wal.write(t2, "z", None, 30)  # uncommitted
    redo, undo = wal.recover()
    print(f"Redo (committed): {list(redo.keys())}")
    print(f"Undo (uncommitted): {undo}")
    wal.close()
