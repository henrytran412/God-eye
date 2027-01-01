# A published label-free method on our sensors

**"CPD, label generation only (no training)"**: the two steps before training of Wu et al., *Commonsense Prototype for Outdoor Unsupervised 3D Object Detection*, CVPR 2024 ([paper](https://arxiv.org/abs/2404.16493), [code](https://github.com/hailanyi/CPD)). The trained detector of that paper may be much better. It needs a GPU and is not part of this.

**The authors' permission is not settled.** Their repository has no licence file. So nothing of it is copied here, also no changed parts. This folder holds only our adapter. Clone the code yourself at commit `5bbf0d0`.

```bash
git clone https://github.com/hailanyi/CPD CPD && git -C CPD checkout 5bbf0d0
py -3.12 -m venv env                             # an environment of its own, with the NumPy it was written for
env/Scripts/pip install "numpy==1.26.4" "scipy<1.15" "scikit-learn<1.7" easydict pyyaml

python cpd_labels.py scene   CPD work_scene                                   # made-up road with known cars
python cpd_dair_check.py     CPD DAIR/single-infrastructure-side work_dair    # single DAIR training sweeps
python cpd_labels.py prepare RAW/TUMTraf north_to_south.json work both        # or south; then run s02, s03 and s04
python cpd_labels.py run     CPD work s03
python cpd_labels.py collect work $CHECKED_DATA cpd_both                      # needs PyTorch, so another environment
```

The second row, with settings chosen on DAIR training sweeps:

```bash
python cpd_tune.py   data DAIR/single-infrastructure-side tune                # 150 sweeps from five masts, thinned to our density
python cpd_tune.py   run  CPD tune                                            # 30 settings, about 25 minutes with 4 processes
python cpd_labels.py moving work work_moving                                  # our sweeps without the still background
python cpd_labels.py run    CPD work_moving s03 points=5 radius=1.2 noise=0.4
```

Run `prepare` and `run` with the same NumPy. Give every test a new work folder, because CPD uses again whatever it finds there.

## What the adapter does

1. **The sensor stands still:** every sweep gets the same pose.
2. **The road is put at height zero** under the south mast. CPD's height limits are meant from the road. The road is a plane through the lowest points, found without labels.
3. **"Vehicle" counts as car.** Other classes are not used.
4. **Only boxes inside the camera's picture are kept,** by the same rule as our labels.
5. **No sweep before frame 540 is read.**
6. **The point thinning is faster.** It returns exactly the same points as theirs, which `scene` tests.

The authors' code is not changed, and it gets no network access. Its settings are the published ones for Waymo, unless others are given to `run`.
