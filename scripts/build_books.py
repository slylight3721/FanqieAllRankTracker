"""Build one small cross-list history per book in the Pages artifact only."""
import json
import re
from pathlib import Path


LISTS = ("male_new", "male_read", "female_new", "female_read")
WINDOW = 30


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(root):
    data = root / "data"
    output = root / "api" / "books"
    dates = json.loads((data / "dates.json").read_text(encoding="utf-8-sig"))["lists"]
    histories = {}
    titles = {}
    for key in LISTS:
        # Use the last 30 available snapshots of EACH list, even if a day is missing.
        for day in sorted(dates[key]["dates"])[-WINDOW:]:
            path = data / f"fanqie_{key}_ranks_{day.replace('-', '')}.json"
            snapshot = json.loads(path.read_text(encoding="utf-8-sig"))
            for category in snapshot["categories"]:
                for rank, book in enumerate(category["books"], start=1):
                    match = re.search(r"/page/([0-9]+)", book.get("url") or "")
                    if not match:
                        continue
                    book_id = match.group(1)
                    title = book["title"]
                    titles.setdefault(title, set()).add(book_id)
                    history = histories.setdefault(book_id, {"profiles": {}, "rows": []})
                    # Keep the latest profile per list and title, including renamed books.
                    profile_key = (key, title)
                    profiles = history["profiles"]
                    if profile_key not in profiles:
                        profiles[profile_key] = {"index": len(profiles)}
                    profile = profiles[profile_key]
                    profile["book"] = {k: book.get(k) for k in
                                       ("title", "author", "intro", "cover", "url", "keywords")}
                    history["rows"].append([day, key, category["name"], rank,
                                            book.get("reads"), profile["index"]])
    if not histories:
        raise ValueError("No book IDs found in the ranking snapshots")
    for book_id, history in histories.items():
        profiles = [p["book"] for p in history["profiles"].values()]
        write(output / book_id[-2:] / f"{book_id}.json",
              {"profiles": profiles, "rows": sorted(history["rows"], key=lambda row: row[0])})
    write(output / "titles.json", {name: sorted(ids) for name, ids in titles.items()})
    print(f"Built {len(histories)} book histories")


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1])
