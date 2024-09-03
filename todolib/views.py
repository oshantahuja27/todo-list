import csv
import io
from collections import Counter
from datetime import date, timedelta

from .dates import describe
from .models import PRIORITIES

COLORS = {"red": 31, "green": 32, "yellow": 33, "blue": 34, "dim": 2}
SORTS = ("smart", "due", "priority", "created", "text")


class Paint:
    def __init__(self, on):
        self.on = on

    def __call__(self, text, color):
        return f"\033[{COLORS[color]}m{text}\033[0m" if self.on else text


def pick(items, today, status="open", project=None, tag=None, priority=None, search=None, when=None):
    out = []
    for todo in items:
        if status != "all" and todo.done != (status == "done"):
            continue
        if project is not None and todo.project != project.lower():
            continue
        if tag and tag.lower() not in todo.tags:
            continue
        if priority and todo.priority != priority:
            continue
        if search and search.lower() not in f"{todo.text} {todo.project} {' '.join(todo.tags)}".lower():
            continue
        if when == "late" and not todo.late(today):
            continue
        if when == "today" and not (todo.due and todo.due_day <= today):
            continue
        if when == "week" and not (todo.due and todo.due_day <= today + timedelta(days=7)):
            continue
        out.append(todo)
    return out


def sort_items(items, by="smart"):
    # no due date goes last
    due = lambda t: t.due or "9999"
    rank = lambda t: PRIORITIES.index(t.priority)
    keys = {
        "smart": lambda t: (t.done, due(t), rank(t), t.id),
        "due": lambda t: (due(t), t.id),
        "priority": lambda t: (rank(t), due(t), t.id),
        "created": lambda t: t.id,
        "text": lambda t: t.text.lower(),
    }
    return sorted(items, key=keys[by])


def line(todo, today, paint):
    mark = paint("x", "green") if todo.done else " "
    flag = {"high": paint("!", "red"), "med": " ", "low": paint("-", "dim")}[todo.priority]
    text = paint(todo.text, "dim") if todo.done else todo.text
    extra = [paint(f"#{tag}", "blue") for tag in todo.tags]
    if todo.due and not todo.done:
        extra.append(paint(describe(todo.due_day, today), "red" if todo.late(today) else "yellow"))
    if todo.repeat:
        extra.append(paint(todo.repeat, "dim"))
    return " ".join([f"{todo.id:>3} [{mark}] {flag} {text}", *extra])


def table(items, today, paint, group=True):
    if not items:
        return "nothing here"
    if not group:
        return "\n".join(line(t, today, paint) for t in items)
    groups = {}
    for todo in items:
        groups.setdefault(todo.project, []).append(todo)
    blocks = []
    for name in sorted(groups):
        rows = [line(t, today, paint) for t in groups[name]]
        blocks.append("\n".join([paint(name or "inbox", "green"), *rows]))
    return "\n\n".join(blocks)


def stats(todos, today=None):
    today = today or date.today()
    everything = todos.items + todos.archive
    done = [t for t in everything if t.done]
    left = [t for t in everything if not t.done]
    lines = [
        f"open {len(left)}  done {len(done)}  late {sum(t.late(today) for t in left)}",
        f"finished {100 * len(done) // len(everything) if everything else 0}%",
        "",
        "last 7 days",
    ]
    per_day = Counter(t.finished for t in done)
    for back in range(6, -1, -1):
        day = today - timedelta(days=back)
        count = per_day[day.isoformat()]
        lines.append(f"{day.strftime('%a').lower()} {'#' * count} {count}")
    tags = Counter(tag for t in left for tag in t.tags)
    if tags:
        lines += ["", "open tags " + ", ".join(f"{tag} {n}" for tag, n in tags.most_common(5))]
    return "\n".join(lines)


def to_markdown(items):
    out = []
    for todo in items:
        extra = "".join(f" #{tag}" for tag in todo.tags) + (f" (due {todo.due})" if todo.due else "")
        out.append(f"- [{'x' if todo.done else ' '}] {todo.text}{extra}")
    return "\n".join(out) + "\n"


def to_csv(items):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    fields = ["id", "text", "done", "priority", "project", "tags", "due", "repeat", "created", "finished"]
    writer.writerow(fields)
    for todo in items:
        row = todo.to_dict()
        row["tags"] = " ".join(todo.tags)
        writer.writerow([row[name] for name in fields])
    return out.getvalue()
