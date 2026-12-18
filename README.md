# practice-log

One commit per exercise solved on [Codewars](https://www.codewars.com/users/Ludocius) and
[HackerRank](https://www.hackerrank.com/profile/Ludocius), dated when it was solved, so the practice
shows on the GitHub contribution graph.

A workflow runs `sync_practice.py`, which reads both sites' public data and records what it has already
committed in `log.json`. Practice before 2026-12-08 is not imported.

The workflow is scheduled every 15 minutes, but GitHub delays or drops many scheduled runs. To avoid the
wait, `install_trigger.ps1` registers a Windows task that runs `trigger_sync.py` every 15 minutes: when
there is new practice it runs this workflow and then the profile cards one, using the signed-in `gh` CLI.
Its log is `%LOCALAPPDATA%\practice-log\trigger.log`.

<!-- stats:start -->
Codewars and HackerRank practice mirrored as dated commits: 2 katas and 1 challenge solved since 2026-12-08.
<!-- stats:end -->

The block above and the repository description are rebuilt from `log.json` on each sync. The
description needs a `DESCRIPTION_TOKEN` secret (fine-grained token, this repo, Administration: write);
without it, or if GitHub rejects the call, the sync only logs a warning.
