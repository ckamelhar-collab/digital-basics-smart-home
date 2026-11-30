"""Write the book list in plugin/README.md from books.json.

The list sits between the markers <!-- books:start --> and <!-- books:end -->.
Run from the repository root:  python tools/render_books.py   (add --check to only report a difference)
Exit code: 0 = README matches (or was updated), 1 = --check found a difference, 2 = error.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "plugin", "README.md")
BOOKS = os.path.join(ROOT, "books.json")
START, END = "<!-- books:start -->", "<!-- books:end -->"
ORDER = ["beginners", "recipes", "energy-nl"]


def link(entry):
    store = entry["store"].lower()
    url = entry.get("url") or f"https://www.{store}/dp/{entry['asin']}"
    label = "Amazon." + store.split(".", 1)[1]  # amazon.de -> Amazon.de
    return f"[{label}]({url})"


def render(data):
    titles = data["titles"]
    groups = {}
    for b in data["books"]:
        groups.setdefault(b["book"], []).append(b)
    keys = [k for k in ORDER if k in groups] + sorted(k for k in groups if k not in ORDER)
    lines = []
    for key in keys:
        entries = groups[key]
        first = next((e for e in entries if e["lang"] == "English"), entries[0])
        rest = [e for e in entries if e is not first]
        title = titles.get(key, key)
        lead = f"- *{title}*"
        if first["lang"] != "English":
            lead += f" ({first['lang']})"
        lead += f" ({link(first)})"
        if rest:
            parts = []
            for e in rest:
                fmt = " paperback" if e.get("format") == "paperback" else ""
                parts.append(f"{e['lang']}{fmt} ({link(e)})")
            if len(parts) == 1:
                joined = parts[0]
            else:
                joined = ", ".join(parts[:-1]) + " and " + parts[-1]
            lead += f"; also in {joined}"
        lines.append(lead + ".")
    return "\n".join(lines)


def main():
    check = "--check" in sys.argv
    try:
        data = json.load(open(BOOKS, encoding="utf-8"))
        text = open(README, encoding="utf-8").read()
    except Exception as e:  # noqa: BLE001
        print(f"ERROR reading files: {e}")
        return 2
    if START not in text or END not in text:
        print("ERROR: book markers not found in plugin/README.md")
        return 2
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new = head + START + "\n" + render(data) + "\n" + END + tail
    if new == text:
        print("README book list is up to date")
        return 0
    if check:
        print("README book list differs from books.json")
        return 1
    with open(README, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)
    print("README book list updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
