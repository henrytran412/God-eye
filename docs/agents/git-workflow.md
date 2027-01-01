# Git workflow for agents

One lead agent coordinates; worker agents each do one task. `main` changes only through a pull
request that the user merges.

1. **Split.** The lead gives each worker one task with its own files, so no two workers edit the
   same file. Harder tasks get a stronger model or higher effort; mechanical ones get less.
2. **Isolate.** Each worker works in its own Git worktree on its own branch, named after the task.
3. **Edit.** The worker edits and checks its files.
4. **Commit.** The worker commits on its task branch, staging files by name.
5. **Pull request.** The worker pushes the branch and runs
   `gh pr create --base main --head <branch> --title "..." --body-file <file>`. The body says what
   changed, why, and what was not checked. When the task builds on an unmerged branch, use that
   branch as `--base`. Then it reports the number to the lead.
6. **Review.** The lead reads the whole diff, reruns the checks that matter, and sends problems
   back to the worker or adds a commit.
7. **Merge.** The user merges. Agents never merge, force-push, or push to `main`.

The repo is public, so a pushed branch is published. Before each commit, check
`git diff --cached --stat` for anything from `proposal/private/`, datasets or credentials.
