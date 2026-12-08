"""Mirror Codewars and HackerRank practice as dated commits, so it shows on the GitHub contribution graph."""
import json
import os
import subprocess
import urllib.request
from datetime import datetime, timezone

USER = "Ludocius"
# History before this day is deliberately not imported.
START_DAY = "2026-12-08"
LOG_FILE = "log.json"
HEADERS = {"User-Agent": "practice-log-sync"}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as response:
        return json.load(response)


def iso(stamp):
    # Git does not parse fractional seconds; the API sends "2026-12-08T21:08:49.267Z".
    return stamp[:19] + "Z"


def codewars_entries(log):
    # Page 0 holds the 200 newest katas, far more than one sync interval can produce.
    katas = get_json(f"https://www.codewars.com/api/v1/users/{USER}/code-challenges/completed?page=0")["data"]
    return [{"source": "codewars", "key": k["id"], "when": iso(k["completedAt"]),
             "message": f"codewars: {k['name']} ({', '.join(k['completedLanguages'])})"}
            for k in katas if k["completedAt"][:10] >= START_DAY and k["id"] not in log["codewars"]]


def hackerrank_when(day, challenges):
    # submission_histories only gives a day; use the challenge's time when known, never a future time.
    if challenges:
        return iso(challenges[0]["created_at"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return min(f"{day}T23:59:59Z", now)


def hackerrank_entries(log):
    base = f"https://www.hackerrank.com/rest/hackers/{USER}"
    history = get_json(f"{base}/submission_histories")
    recent = get_json(f"{base}/recent_challenges?limit=20&response_version=v2")["models"]
    entries = []
    for day, count in sorted(history.items()):
        if day < START_DAY:
            continue
        challenges = [c for c in recent if c["created_at"][:10] == day]
        name = challenges[0]["name"] if challenges else "submission"
        for number in range(log["hackerrank"].get(day, 0) + 1, int(count) + 1):
            entries.append({"source": "hackerrank", "key": day, "number": number,
                            "when": hackerrank_when(day, challenges), "message": f"hackerrank: {name}"})
    return entries


def noreply_email():
    user_id = get_json(f"https://api.github.com/users/{USER}")["id"]
    return f"{user_id}+{USER}@users.noreply.github.com"


def record(log, entry):
    if entry["source"] == "codewars":
        log["codewars"].append(entry["key"])
    else:
        log["hackerrank"][entry["key"]] = entry["number"]


def commit(entry, email):
    # The contribution graph places a commit by its author date and author email.
    env = {**os.environ, "GIT_AUTHOR_NAME": USER, "GIT_AUTHOR_EMAIL": email, "GIT_AUTHOR_DATE": entry["when"]}
    subprocess.run(["git", "add", LOG_FILE], check=True)
    subprocess.run(["git", "commit", "-q", "-m", entry["message"]], check=True, env=env)


def collect(log):
    entries = []
    for source in (codewars_entries, hackerrank_entries):
        try:
            entries += source(log)
        except Exception as error:  # one failing site must not block the other
            print(f"::warning::{source.__name__} skipped: {error}")
    return sorted(entries, key=lambda e: e["when"])


def main():
    with open(LOG_FILE, encoding="utf-8") as file:
        log = json.load(file)
    entries = collect(log)
    email = noreply_email() if entries else None
    for entry in entries:
        record(log, entry)
        with open(LOG_FILE, "w", encoding="utf-8", newline="\n") as file:
            json.dump(log, file, indent=2)
            file.write("\n")
        commit(entry, email)
        print(f"{entry['when']} {entry['message']}")
    print(f"{len(entries)} new practice commit(s)")


if __name__ == "__main__":
    main()
