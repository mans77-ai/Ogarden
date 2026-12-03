"""
"""
import json
import os
import threading
from datetime import datetime, timedelta

try:
    from tinydb import TinyDB, Query
except ImportError:
    TinyDB = None
    Query = None


class _JsonLogStore:
    """Repli JSON compatible avec le format TinyDB si tinydb n'est pas installé."""

    def __init__(self, path):
        self.path = path

    def _read_raw(self):
        if not os.path.exists(self.path):
            return {}
        with open(self.path, "r", encoding="utf-8") as fh:
            content = fh.read().strip()
        if not content:
            return {}
        data = json.loads(content)
        return data.get("_default", {})

    def _write(self, table):
        parent = os.path.dirname(os.path.abspath(self.path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump({"_default": table}, fh)

    def insert(self, obj):
        table = self._read_raw()
        next_id = max((int(k) for k in table.keys()), default=0) + 1
        table[str(next_id)] = dict(obj)
        self._write(table)
        return next_id

    def all(self):
        return list(self._read_raw().values())

    def __len__(self):
        return len(self._read_raw())

    def remove_where(self, predicate):
        table = self._read_raw()
        kept = {k: v for k, v in table.items() if not predicate(v)}
        if len(kept) != len(table):
            self._write(kept)

    def close(self):
        return None


class Log:
    """Creates and uses a database for log persistence 
    """

    def __init__(self, file):
        self._lock = threading.Lock()
        self._use_tinydb = TinyDB is not None
        self.db = TinyDB(file) if self._use_tinydb else _JsonLogStore(file)

    def close(self):
        with self._lock:
            self.db.close()


    def add(self, obj):
        """Add a log entry"""

        with self._lock:
            # add a timestamp
            obj["isodatetime"] = datetime.isoformat(datetime.now())

            self.db.insert(obj)

            self._clean_unlocked()


    def clean(self):
        """Keep only 1000 records from the last year. Delete others.
        """
        with self._lock:
            self._clean_unlocked()


    def _clean_unlocked(self):
        def older_than_days(d_isoformat, days):
            d = datetime.fromisoformat(d_isoformat)
            age = timedelta(days=days)
            now = datetime.now()
            return d < (now - age)

        if self._use_tinydb:
            self.db.remove(Query().isodatetime.test(older_than_days, 365))
        else:
            self.db.remove_where(
                lambda r: older_than_days(r["isodatetime"], 365)
            )

        max_length = 1000
        if len(self.db) > max_length:
            # sort in reverse order (oldest first)
            sorted_records = sorted(self.db.all(), 
                                    key=lambda k: k['isodatetime'],
                                    reverse=True)
            if self._use_tinydb:
                for r in sorted_records[max_length:]:
                    self.db.remove(Query().isodatetime == r['isodatetime'])
                    print(f"removed {r['isodatetime']}")
            else:
                to_remove = {r['isodatetime'] for r in sorted_records[max_length:]}
                self.db.remove_where(lambda r: r['isodatetime'] in to_remove)
                for ts in to_remove:
                    print(f"removed {ts}")


    def tail(self, n=1000):
        """Return the last n log entries
        """
        if n <= 0:
            return []
        with self._lock:
            # sort in forward order (oldest first, newest last)
            sorted_records = sorted(self.db.all(),
                                    key=lambda k: k['isodatetime'])
            return sorted_records[-n:]


if __name__ == "__main__":
    from pprint import pprint

    log = Log("log.db")
    #log.add({"testobject": True})
    pprint(log.db.all())

