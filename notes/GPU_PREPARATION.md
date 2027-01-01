# Getting ready for training on a bigger GPU

**Goal.** On 1 February the first training run can start the same day. Until then nothing is trained. January is for deciding, preparing and testing on small samples.

**Why train at all.** Our method builds boxes without labels, but it is a chain of steps and too slow for live use. A network trained on our boxes could be faster, and could find cars that the camera misses. The full reasons and settings are in the [bigger GPU plan](BIGGER_GPU_PLAN.md).

**What changed.** The earlier plan started training in March, after the paper. Starting in February means training and writing overlap. The paper must not depend on it: a training result goes in only if it is finished and checked by 14 February.

## What must be ready by 1 February

| | Needed | Ready when | Who |
|---|---|---|---|
| 1 | **A GPU** | Card, memory, hours, storage and rules are known. Best is one card with 24 GB. 12–16 GB is enough for runs 1 and 3 | **You**, with Prof. Liu |
| 2 | **Permission for the data** | DAIR-V2X, TUMTraf and RESOLVE may be stored on that machine | **You**, with Prof. Liu |
| 3 | **Software that runs** | The original detector gives the same boxes there as on the Jetson, on 20 frames | Claude, needs 1 |
| 4 | **Final training boxes** | The method is frozen (17 January). Its boxes are saved with a version number and a score for how sure we are of each box | Claude |
| 5 | **A fixed split** | Lists of frames for training and for checking, cut by time so that no car is in both. Frames 0–539 are in neither | Claude |
| 6 | **The training script** | Learns 20 frames by heart, saves and resumes, and stops itself when the number of boxes explodes | Claude |
| 7 | **"What is not a car"** | Places the LiDAR saw as empty count as background. This was the likely fault of the December pilot, which put out 83 cars per frame | Claude |
| 8 | **Pass marks** | Written down before the first run | Claude, **you** approve |

## Week by week

**Until 3 January**

- [ ] **You:** ask Prof. Liu which GPU we can use, for how many hours, and from which day.
- [ ] **You:** ask whether the datasets may be copied there.
- [ ] Collect what recent papers do to train on one GPU (Codex, running).

**4–10 January**

- [ ] Fix the frame lists and write the pass marks.
- [ ] Write the "empty space is background" rule and test it on stored scans.

**11–17 January**

- [ ] Finish the training script and test it on 20 frames on the Jetson's CPU or GPU. This checks the code and is not a result.
- [ ] Freeze the method and save its boxes as training labels.

**18–24 January**

- [ ] Set up the software on the GPU machine and repeat the 20-frame comparison.
- [ ] Measure memory and time for 50 steps, then work out how many hours each run needs.

**25–31 January**

- [ ] Copy the data, check it with checksums, and do one full rehearsal of 100 steps that is thrown away.
- [ ] **You, 1 February:** give the go.

## The runs in February, in order

Each run answers one question. The next one starts only when the answer makes it useful.

| | Run | Question | Go on if |
|---|---|---|---|
| 1 | Last layers, trained with real labels | How good can this detector get here at best? | It clearly beats the original detector. If not, its frozen part is the limit, and run 3 must train more layers |
| 2 | ST3D self-training | How far does the standard label-free method get? | Always needed: reviewers will ask for it |
| 3 | Same detector, trained on our boxes | Do our boxes teach better than the detector's own? | It beats run 2 and keeps its score on DAIR |
| 4 | A LiDAR network trained on simulated scans | Does synthetic data beat our boxes? | Only if time is left. The DriveX challenge on the same data opens its test on 15 April |

**Pass mark for run 3** (to be approved): at least 5 points more cars found at one false alarm per frame than run 2, strict 3D not lower, no more than 1 point lost on DAIR, three repeats with different random starts, and the interval of the gain above zero.

**Estimates from the bigger GPU plan:** runs 1 and 3 need 2–6 GB of memory and 0.5–3 hours per repeat. Run 2 needs 10–16 GB and 12–36 hours. We replace these with measured numbers in the week of 18 January.

## Rules

- Real labels are used only in run 1, which is a ceiling and not part of our method.
- Frames 0–539 and all RESOLVE recordings chosen for testing are never trained on.
- When to stop training is decided by DAIR scores or a fixed number of steps, never by the TUMTraf score.
- Every run saves its code version, settings, frame list and random seed.

## What could go wrong

| Risk | What we do |
|---|---|
| No GPU by February | Runs 1 and 3 fit a small 12 GB card, so ask for that first |
| NVIDIA's old software does not install | Try it in the week of 18 January, not on the first day |
| Our boxes contain errors and the network copies them | Train only on sure boxes, ignore doubtful ones, compare with run 2 |
| Training eats the time for the paper | The paper stands without it. 14 February is the cut-off |
