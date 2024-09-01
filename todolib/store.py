import json
import os
from pathlib import Path

from .models import Todo, TodoList

DEFAULT = Path(__file__).resolve().parent.parent / "todos.json"
MAX_UNDO = 20


class Store:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("TODO_FILE") or DEFAULT)
        self.undo_path = self.path.with_suffix(".undo.json")

    def _read(self, path, empty):
        if not path.exists():
            return empty
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            raise ValueError(f"{path.name} is not valid json") from None

    def _write(self, path, data):
        # swap file so crashes dont corrupt
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temp.replace(path)

    def load(self):
        data = self._read(self.path, {})
        return TodoList(
            [Todo(**item) for item in data.get("items", [])],
            [Todo(**item) for item in data.get("archive", [])],
        )

    def save(self, todos, action):
        before = self._read(self.path, {"items": [], "archive": []})
        steps = self._read(self.undo_path, [])
        steps.append({"action": action, "data": before})
        self._write(
            self.path,
            {
                "items": [t.to_dict() for t in todos.items],
                "archive": [t.to_dict() for t in todos.archive],
            },
        )
        self._write(self.undo_path, steps[-MAX_UNDO:])

    def undo(self):
        steps = self._read(self.undo_path, [])
        if not steps:
            return None
        step = steps.pop()
        self._write(self.path, step["data"])
        self._write(self.undo_path, steps)
        return step["action"]
