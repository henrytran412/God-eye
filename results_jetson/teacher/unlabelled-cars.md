# A tool to list the cars that have no label

31 December 2026. Many real cars in TUMTraf have no label and count as false alarms for every version. This tool lets a person list them without seeing what any version found. **No list exists yet:** the person still has to click.

## For the person

1. Open the folder `jetson_artifacts/out/unlabelled-cars` and double-click `START.bat`. A black window and a page in the browser open.
2. Press "Start or go on". The page explains the task in five sentences and shows how many of the 164 pictures are left.
3. Every click is saved at once. Close the page and the black window whenever you like; next time it goes on at the first open picture.

It takes about 1 to 1.5 hours (an estimate). **Do not look at any of our boxes, scores or earlier picture sheets before you finish.** A second person presses "Second person" and does every fifth picture (33).

## Why it is blind

- The pictures follow the clock: every 10th sweep of the development recordings (104 by day, 57 at night, 3 of s02). Frames 0-539 are not opened.
- Only the labels of both LiDARs are drawn. `prepare.py` reads pictures, label files and calibration, and no output of any version.
- The corrected calibration of the first camera draws the outlines. Nothing is drawn on the second camera's picture.

## From clicks to a list

`places.py` turns the clicks into places on the road, joins the same car from second to second and compares the two people.

| Test with made-up clicks on **labelled** cars, 5 pixels of hand jitter | Result |
|---|---:|
| Clicks | 410 |
| Distance from the true centre, median | 1.0 m |
| Within 3 m: all / nearer than 40 m / farther / night | 88% / 100% / 76% / 83% |
| Same car in the next second: joined right / joined wrong / left alone | 240 / 10 / 100 |

A first version joined 31 wrong pairs. Now two clicks are joined only if the next best partner is at least twice as far off. Doubtful ones stay alone.

## How to use the list in a score

Fixed now, before any click:

1. Match boxes and labels as always. Then a leftover box within 3 m of a listed car counts neither for nor against, for every version alike (`places.py: excused`).
2. Give every score with and without the list.
3. **Use the clicked sweeps (one per second) for the main comparison.** There, every place was clicked. In between, places are filled in, and 10 of 250 joined pairs in the test were wrong.
4. If the two people differ on more than one car in ten, the list is not used. `places.py` says so.
5. No version may be scored with the list before both people are finished.

## Tested

- In a real browser, with made-up clicks on empty road: clicks land in the right place, undo, next picture, going on after closing, a warning when the black window was closed, nothing lost after a restart, a separate file for the second person. 14 of 14 checks passed.
- The page is served to this computer only. Wrong input and other files are refused.
- `START.bat` works from a folder with spaces in its path.
- `places.py` has a self-check and ran from clicks to list on seven test pictures.

## Not checked

- Nobody has used it for an hour yet.
- A far car can be missed by more than 3 m. Such a car is not excused: one in four clicks beyond 40 m.
- Cars that are hidden in both pictures cannot be listed.
- The scorer does not read the list yet.

## Files

`code/edge/unlabelled/`: `prepare.py` makes the folder, `server.py` and `page.html` are the tool, `START.bat` starts it, `places.py` makes the list. The folder holds pictures of the dataset. It stays on the computer and out of git.
