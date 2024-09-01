from dataclasses import asdict, dataclass, field
from datetime import date

from .dates import REPEATS, next_due, parse_day

PRIORITIES = ("high", "med", "low")


@dataclass
class Todo:
    id: int
    text: str
    done: bool = False
    priority: str = "med"
    project: str = ""
    tags: list = field(default_factory=list)
    due: str = ""
    repeat: str = ""
    created: str = ""
    finished: str = ""

    @property
    def due_day(self):
        return date.fromisoformat(self.due) if self.due else None

    def late(self, today):
        return bool(not self.done and self.due and self.due_day < today)

    def to_dict(self):
        return asdict(self)


def parse_text(raw, today=None):
    """split 'buy milk #home +shopping !high @fri *weekly' into parts"""
    parts = {"tags": []}
    words = []
    for word in raw.split():
        mark, rest = word[0], word[1:]
        if mark == "#" and rest:
            if rest.lower() not in parts["tags"]:
                parts["tags"].append(rest.lower())
        elif mark == "+" and rest and not rest[0].isdigit():
            parts["project"] = rest.lower()
        elif mark == "!" and rest.lower() in PRIORITIES:
            parts["priority"] = rest.lower()
        elif mark == "*" and rest.lower() in REPEATS:
            parts["repeat"] = rest.lower()
        elif mark == "@" and rest:
            parts["due"] = parse_day(rest, today).isoformat()
        else:
            words.append(word)
    parts["text"] = " ".join(words)
    if not parts["text"]:
        raise ValueError("need a todo text")
    return parts


class TodoList:
    def __init__(self, items=None, archive=None):
        self.items = items or []
        self.archive = archive or []

    def _next_id(self):
        return max((t.id for t in self.items + self.archive), default=0) + 1

    def get(self, todo_id):
        for todo in self.items:
            if todo.id == todo_id:
                return todo
        raise ValueError(f"no todo with id {todo_id}")

    def add(self, raw, today=None):
        today = today or date.today()
        parts = parse_text(raw, today)
        if parts.get("repeat") and not parts.get("due"):
            parts["due"] = today.isoformat()
        todo = Todo(id=self._next_id(), created=today.isoformat(), **parts)
        self.items.append(todo)
        return todo

    def edit(self, todo_id, raw, today=None):
        todo = self.get(todo_id)
        marks = parse_text(f"{raw} _", today)
        text = marks.pop("text").removesuffix("_").strip()
        tags = marks.pop("tags")
        if text:
            todo.text = text
        if tags:
            todo.tags = tags
        for name, value in marks.items():
            setattr(todo, name, value)
        if todo.repeat and not todo.due:
            todo.due = (today or date.today()).isoformat()
        return todo

    def finish(self, todo_id, today=None):
        today = today or date.today()
        todo = self.get(todo_id)
        if todo.done:
            return None
        todo.done = True
        todo.finished = today.isoformat()
        if not todo.repeat:
            return None
        # skip missed repeats in one go
        day = next_due(todo.due_day, todo.repeat)
        while day <= today:
            day = next_due(day, todo.repeat)
        copy = Todo(**{**todo.to_dict(), "id": self._next_id(), "done": False, "finished": ""})
        copy.tags = list(todo.tags)
        copy.due, copy.created = day.isoformat(), today.isoformat()
        self.items.append(copy)
        return copy

    def reopen(self, todo_id):
        todo = self.get(todo_id)
        todo.done, todo.finished = False, ""
        return todo

    def remove(self, todo_id):
        todo = self.get(todo_id)
        self.items.remove(todo)
        return todo

    def clear_done(self):
        done = [t for t in self.items if t.done]
        self.items = [t for t in self.items if not t.done]
        self.archive.extend(done)
        return len(done)
