# The freeze of the one-time test, as a dry run

1 January 2027. **Nothing is frozen yet.** One command shows what would be frozen and what is still missing:

    python code/edge/jetson_patches/one_time/freeze.py origin/one-time-v11

It takes about 20 seconds and runs on the laptop. It copies the program into a new folder on the Jetson, writes `FROZEN.sha256` there, and prints every file with its SHA-256. It also makes a copy of the protocol with our blanks filled in. It makes no box and no score, opens no label, and changes nothing that exists. The last line says `READY TO FREEZE: yes` or `no`. RESOLVE gets a report in the same form (#53).

## The dry run

| What | Files | How it is checked |
|---|---:|---|
| Version 11, version 12, the test program, the evaluator, unused files in the same folders | 90 | each one equals the commit, byte for byte |
| Maps (5), set-up files (8), weights (3), container | 17 | git does not hold them. Each one equals `inputs.sha256`, the hashes of the rehearsal of 1 January |
| Code around ours: V2XFusion, Python packages, model configs, container | 4 lines | worked out anew, equals `around.txt` |

**No file is missing and none is wrong.** What is missing is merging: the command names 15 open pull requests that this commit and the protocol (#51) stand on. It names only those whose newest commit is in here, so please merge all of them, not just these. In a trial with everything merged, the answer is yes.

## One decision first: which commit?

**I recommend to freeze the end of #52, not the newest `main`.** I put all pull requests together in a trial, in the planned order, without a conflict. After that, 22 files of the program folder are new or different from the end of #52. Six of them run in the test:

- **Version 11 and the LiDAR detector's row:** `detect.py` and `combine.py` get new switches, `refit.py` a faster way of comparing (#46).
- **Version 12:** `live_closer.py`, `live_step.py` and `boxfit.c` get the fast build (#46).

By reading, the boxes should stay the same, but nobody has checked that for the test. Version 11 was judged and rehearsed with the files of #52. After the merge these are in `main` too, as an older commit, so nothing is lost. RESOLVE should use the same `final/` and `lidar_det/`.

## The day, step by step

| | Who | What | Done when |
|---|---|---|---|
| 1 | User | **Merge.** Say "merge all". No squash, otherwise the command does not find the commits again | the list of open pull requests is empty, except #5 |
| 2 | User | **Decide** three rows without a claim (`LIVE_ROW`, `WAIT_ROW`, `BRIGHT_ROW`: yes or no) and read the first page of the protocol | three answers |
| 3 | Agent | **Freeze.** Run the command above with the last commit of #52 (the pull request shows its number, also when the branch is gone). Tag the commit, so that it has a name | the last line says yes |
| 4 | Agent | Write the SHA-256 of `FROZEN.sha256` into the protocol, by a pull request. From here on no file of the list changes. If one has to, steps 3 to 6 start again | merged |
| 5 | User | **Say yes to moving one marker:** `out/one_time/disguised/SCORING_STARTED` into the folder of its own run, with a note who, when and why. It blocks the next rehearsal. The marker of the real test is never moved | yes |
| 6 | Agent | **Last rehearsal** with the frozen folder, 62 minutes, on development recordings. Then compare all 11 box files with the rehearsal of 1 January, box by box (`same.py`) | every step OK, every box the same |
| 7 | User | **The yes to the test,** with its date. Best on the same day for RESOLVE | the last blank is filled |
| 8 | Agent | Put the filled protocol and `APPROVED` (its SHA-256) beside the program. Run `bash one_time.sh`, once, about 62 minutes, nothing else on the board | the table is there |
| 9 | All | **Publish the table as it is,** whatever it says. No version changes afterwards | pull request |

**If something stops:** before the marker of the real test a run can be repeated. After it only the scoring may be finished (`--score`). If the set-up check or the limits stop the run, no label has been opened, and the user decides. The protocol says how.

## Good to know

- **In step 6 compare boxes, not files.** The hash of a box file is another one in every run, because paths stand in it. On 1 January eight rows had the same boxes in both rehearsals, and all eight file hashes were different.
- **The rehearsal of 1 January used another list.** Since then `one_time.sh` and `table.py` changed (a rehearsal closes unknown rows by itself), and two files of this freeze are new.
- **Version 12 in the test is the scored one** with PyTorch, and with maps made from s03. The fast build (74 ms, #46) is a claim about speed and not in the test. Its commit is 4bbfe38. Its two engines are not in git and on no list: `yolo11m_raw_fp32.engine` 7437b3a4…, `grid_fp16.engine` ff2d6f9c….

## Checked

| Case | Answer |
|---|---|
| This branch today | no: nothing merged. All files right |
| Everything merged (trial) | yes, exit code 0 |
| One map changed by one byte, one map missing | no, both named. The blank `FROZEN` stays open |
| Wrong folder for the 12 files | no, all 12 named |
| Another list of the code around ours | no, the line is named |

Not tried: the stop when the marker of the real test exists, because nobody should make that marker. Whether the two engines are the ones of the timing runs: I went by their names in `T8_SPEED.md`. The trial merges are as of 1 January, 13:50.
