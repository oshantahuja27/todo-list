# todo-list

command line todo list with tags, projects, priorities, due dates, repeats and undo.

```
python3 todo.py add "buy flour #home +shopping !high @fri"
python3 todo.py add "water plants *weekly @sun"
python3 todo.py list
python3 todo.py list today
python3 todo.py done 1
python3 todo.py edit 2 "@tmr"
python3 todo.py find flour
python3 todo.py undo
python3 todo.py stats
python3 todo.py export md --out list.md
python3 -m unittest
```

saves to `todos.json`, or set `TODO_FILE` to use another path.
