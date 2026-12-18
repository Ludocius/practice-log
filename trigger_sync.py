"""Run the GitHub workflows when there is new practice, because GitHub delays or drops scheduled runs.

Meant for a local scheduled task (see install_trigger.ps1); it uses the signed-in gh CLI, so it needs no token.
"""
import contextlib
import datetime
import json
import os
import pathlib
import subprocess
import traceback

import sync_practice

PRACTICE_REPO, PROFILE_REPO = "Ludocius/practice-log", "Ludocius/Ludocius"
STATE_DIR = pathlib.Path(os.environ.get("LOCALAPPDATA", pathlib.Path.home())) / "practice-log"
MAX_LOG_BYTES = 200_000
# Without this flag every gh call flashes a console window when the task runs under pythonw.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def gh(*args):
    result = subprocess.run(["gh", *args], capture_output=True, encoding="utf-8", timeout=600,
                            creationflags=NO_WINDOW)
    if result.returncode:
        raise RuntimeError(f"gh {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def recorded_practice():
    return json.loads(gh("api", f"repos/{PRACTICE_REPO}/contents/log.json",
                         "-H", "Accept: application/vnd.github.raw+json"))


def run_workflow(repo, workflow):
    run_id = gh("workflow", "run", workflow, "-R", repo).strip().rsplit("/", 1)[-1]
    gh("run", "watch", run_id, "-R", repo, "--exit-status")
    print(f"{repo} {workflow}: run {run_id} succeeded")


def refresh(state_file):
    log = recorded_practice()
    entries = sync_practice.collect(log)
    if entries:
        print("new: " + "; ".join(entry["message"] for entry in entries))
        run_workflow(PRACTICE_REPO, "sync.yml")
        log = recorded_practice()
    # Comparing with the last refresh also covers solves GitHub's own schedule recorded, and failed refreshes.
    shown = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else None
    if log != shown:
        run_workflow(PROFILE_REPO, "stats-card.yml")
        state_file.write_text(json.dumps(log), encoding="utf-8")


def main():
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    log_file = STATE_DIR / "trigger.log"
    if log_file.exists() and log_file.stat().st_size > MAX_LOG_BYTES:
        log_file.replace(STATE_DIR / "trigger.old.log")
    with open(log_file, "a", encoding="utf-8") as output, contextlib.redirect_stdout(output):
        try:
            refresh(STATE_DIR / "shown.json")
        except Exception:  # the next run retries; the traceback is the only trace under pythonw
            print(datetime.datetime.now().isoformat(timespec="seconds"))
            traceback.print_exc(file=output)
            raise SystemExit(1)


if __name__ == "__main__":
    main()
