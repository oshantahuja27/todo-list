import argparse
import os
import sys
from datetime import date
from pathlib import Path

from .models import PRIORITIES
from .store import Store
from .views import SORTS, Paint, pick, sort_items, stats, table, to_csv, to_markdown


def build_parser():
    parser = argparse.ArgumentParser(prog="todo", description="simple todo list")
    parser.add_argument("--file", help="use another json file")
    parser.add_argument("--no-color", action="store_true")
    subs = parser.add_subparsers(dest="cmd")

    add = subs.add_parser("add", help="add a todo, marks: #tag +project !high @fri *weekly")
    add.add_argument("text", nargs="+")

    show = subs.add_parser("list", help="show todos")
    show.add_argument("when", nargs="?", choices=["today", "week", "late"])
    show.add_argument("--status", choices=["open", "done", "all"], default="open")
    show.add_argument("--project")
    show.add_argument("--tag")
    show.add_argument("--priority", choices=PRIORITIES)
    show.add_argument("--sort", choices=SORTS, default="smart")
    show.add_argument("--flat", action="store_true", help="dont group by project")

    find = subs.add_parser("find", help="search all todos")
    find.add_argument("text", nargs="+")

    edit = subs.add_parser("edit", help="change text or marks")
    edit.add_argument("id", type=int)
    edit.add_argument("text", nargs="+")

    for name, note in (("done", "finish todos"), ("reopen", "undo a finish"), ("remove", "delete todos")):
        sub = subs.add_parser(name, help=note)
        sub.add_argument("ids", type=int, nargs="+")

    subs.add_parser("clear", help="move done todos to the archive")
    subs.add_parser("undo", help="undo the last change")
    subs.add_parser("stats", help="show some numbers")

    export = subs.add_parser("export", help="write markdown or csv")
    export.add_argument("kind", choices=["md", "csv"])
    export.add_argument("--out", help="file to write, default prints")
    return parser


def run(args, store, today, paint):
    todos = store.load()
    cmd = args.cmd or "list"

    if cmd == "add":
        todo = todos.add(" ".join(args.text), today)
        store.save(todos, f"add {todo.text}")
        return table([todo], today, paint)

    if cmd == "list":
        if args.cmd is None:
            return table(sort_items(pick(todos.items, today)), today, paint)
        found = pick(todos.items, today, args.status, args.project, args.tag, args.priority, when=args.when)
        return table(sort_items(found, args.sort), today, paint, not args.flat)

    if cmd == "find":
        found = pick(todos.items + todos.archive, today, "all", search=" ".join(args.text))
        return table(sort_items(found), today, paint, False)

    if cmd == "edit":
        todo = todos.edit(args.id, " ".join(args.text), today)
        store.save(todos, f"edit {todo.text}")
        return table([todo], today, paint)

    if cmd in ("done", "reopen", "remove"):
        out = []
        # check all ids before changing
        texts = [todos.get(todo_id).text for todo_id in dict.fromkeys(args.ids)]
        for todo_id, text in zip(dict.fromkeys(args.ids), texts):
            if cmd == "done":
                again = todos.finish(todo_id, today)
                out.append(f"done: {text}" + (f", next one {again.due}" if again else ""))
            elif cmd == "reopen":
                todos.reopen(todo_id)
                out.append(f"open again: {text}")
            else:
                todos.remove(todo_id)
                out.append(f"removed: {text}")
        store.save(todos, f"{cmd} {', '.join(texts)}")
        return "\n".join(out)

    if cmd == "clear":
        count = todos.clear_done()
        if count:
            store.save(todos, "clear")
        return f"archived {count}"

    if cmd == "undo":
        action = store.undo()
        return f"undid {action}" if action else "nothing to undo"

    if cmd == "stats":
        return stats(todos, today)

    items = sort_items(todos.items)
    text = to_markdown(items) if args.kind == "md" else to_csv(items)
    if not args.out:
        return text.rstrip("\n")
    Path(args.out).write_text(text, encoding="utf-8")
    return f"wrote {len(items)} todos to {args.out}"


def main(argv=None):
    args = build_parser().parse_args(argv)
    color = sys.stdout.isatty() and not args.no_color and "NO_COLOR" not in os.environ
    try:
        print(run(args, Store(args.file), date.today(), Paint(color)))
    except (ValueError, OSError) as err:
        print(err, file=sys.stderr)
        return 1
    return 0
