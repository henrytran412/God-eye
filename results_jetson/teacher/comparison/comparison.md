# Comparison table

Cells: all / day / night. Changes: 10 s blocks, 95%. Bold: the same side of zero with 2, 5 and 10 s blocks.

## Steps. Common evaluator, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.3 / 2.0 / 0.0 | 4.7 / 6.0 / 0.0 | 7.4 / 10.1 / 0.0 | 22.9 / 26.9 / 5.2 | 18.3 / 19.3 / 7.4 | 32 / 26 / 3 |
| V2XFusion unchanged, north LiDAR | 0.2 / 0.3 / 0.0 | 3.0 / 3.2 / 0.0 | 11.0 / 13.2 / 1.4 | 29.6 / 32.3 / 14.6 | 21.6 / 20.1 / 12.1 | 27 / 23 / 4 |
| V2XFusion unchanged, both LiDARs | 1.1 / 1.7 / 0.0 | 7.0 / 9.7 / 0.3 | 15.7 / 18.5 / 4.2 | 35.4 / 38.2 / 20.5 | 25.6 / 24.7 / 16.2 | 25 / 22 / 2 |
| PointPillars from DAIR, south LiDAR | 0.5 / 0.6 / 0.5 | 15.8 / 18.8 / 7.0 | 30.9 / 34.3 / 24.7 | 48.5 / 47.5 / 53.6 | 33.2 / 31.2 / 42.7 | 18 / 16 / 1 |
| PointPillars from DAIR, north LiDAR | 3.1 / 2.2 / 9.0 | 11.3 / 11.0 / 16.7 | 27.1 / 30.2 / 21.0 | 46.4 / 48.6 / 36.6 | 29.0 / 27.8 / 29.2 | 30 / 25 / 3 |
| PointPillars from DAIR, both LiDARs | 5.4 / 3.8 / 16.4 | 26.5 / 25.3 / 33.6 | 38.4 / 40.3 / 34.0 | 55.8 / 56.1 / 55.7 | 37.2 / 35.7 / 43.4 | 23 / 19 / 1 |
| Ours: 2D boxes and south LiDAR | 25.3 / 23.2 / 32.2 | 39.7 / 39.9 / 32.4 | 48.6 / 52.9 / 26.8 | 65.3 / 72.9 / 35.0 | 50.5 / 54.0 / 28.9 | 27 / 19 / 5 |
| Ours: + north LiDAR | 29.7 / 30.1 / 32.3 | 47.5 / 51.0 / 32.5 | 49.7 / 55.2 / 26.9 | 67.2 / 75.3 / 35.0 | 53.3 / 57.4 / 28.9 | 26 / 18 / 5 |
| Ours: + PointPillars proposals | 30.1 / 28.9 / 42.7 | 52.7 / 52.9 / 60.7 | 55.7 / 56.7 / 58.2 | 74.6 / 77.5 / 65.8 | 57.1 / 58.9 / 51.5 | 22 / 17 / 2 |
| Ours: the same, each recording made alone | 30.1 / 28.9 / 42.7 | 52.7 / 52.9 / 60.7 | 55.7 / 56.7 / 58.2 | 74.5 / 77.5 / 65.8 | 57.0 / 58.9 / 51.5 | 22 / 17 / 2 |
| Ours: final, offline | 29.9 / 29.1 / 42.1 | 53.3 / 53.3 / 62.2 | 56.7 / 57.4 / 61.2 | 74.8 / 77.4 / 69.3 | 55.3 / 58.0 / 52.8 | 25 / 19 / 2 |
| Ours: final, live | 20.5 / 19.3 / 31.9 | 46.7 / 45.2 / 57.2 | 53.9 / 54.4 / 55.0 | 71.0 / 73.5 / 62.0 | 52.8 / 53.9 / 44.8 | 19 / 17 / 1 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| V2XFusion unchanged, north LiDAR | unchanged | **-1.1 (-3.1 to -0.2)** | -1.7 (-5.4 to +0.5) | **+3.7 (+1.5 to +6.1)** | **+6.7 (+3.5 to +10.2)** | **+9.4 (+1.3 to +16.2)** |
| V2XFusion unchanged, both LiDARs | unchanged | -0.3 (-1.3 to +0.5) | **+2.3 (+0.9 to +3.9)** | **+8.3 (+6.0 to +11.0)** | **+12.5 (+9.6 to +15.6)** | **+15.4 (+4.2 to +24.4)** |
| V2XFusion unchanged, both LiDARs | row before | **+0.8 (+0.3 to +2.1)** | **+4.0 (+1.8 to +7.7)** | **+4.7 (+2.4 to +7.1)** | **+5.8 (+3.2 to +8.4)** | **+5.9 (+2.6 to +9.4)** |
| PointPillars from DAIR, south LiDAR | unchanged | -0.8 (-2.8 to +0.1) | **+11.1 (+6.2 to +15.1)** | **+23.5 (+19.3 to +27.9)** | **+25.6 (+19.8 to +31.6)** | **+48.5 (+38.6 to +56.9)** |
| PointPillars from DAIR, south LiDAR | row before | -0.5 (-2.0 to +0.1) | **+8.8 (+4.1 to +12.4)** | **+15.2 (+11.1 to +19.1)** | **+13.1 (+8.2 to +18.4)** | **+33.1 (+22.4 to +44.2)** |
| PointPillars from DAIR, north LiDAR | unchanged | +1.7 (-1.6 to +5.7) | +6.6 (-0.2 to +12.7) | **+19.7 (+14.6 to +24.8)** | **+23.5 (+16.6 to +30.5)** | **+31.4 (+17.0 to +41.4)** |
| PointPillars from DAIR, north LiDAR | row before | **+2.5 (+0.5 to +6.6)** | -4.5 (-10.0 to +1.0) | **-3.8 (-7.3 to -0.2)** | -2.1 (-6.0 to +1.7) | **-17.0 (-27.3 to -8.1)** |
| PointPillars from DAIR, both LiDARs | unchanged | +4.1 (-0.3 to +10.0) | **+21.8 (+15.9 to +27.1)** | **+31.0 (+25.7 to +36.5)** | **+32.9 (+25.4 to +40.7)** | **+50.5 (+38.4 to +60.8)** |
| PointPillars from DAIR, both LiDARs | row before | **+2.3 (+0.8 to +4.8)** | **+15.2 (+10.9 to +19.4)** | **+11.3 (+8.3 to +14.4)** | **+9.4 (+6.8 to +11.8)** | **+19.1 (+11.7 to +27.6)** |
| Ours: 2D boxes and south LiDAR | unchanged | **+24.0 (+15.6 to +31.6)** | **+35.0 (+26.9 to +42.6)** | **+41.2 (+34.3 to +48.7)** | **+42.4 (+32.3 to +53.3)** | **+29.8 (+12.5 to +41.5)** |
| Ours: 2D boxes and south LiDAR | row before | **+19.9 (+13.9 to +25.5)** | **+13.3 (+6.6 to +20.6)** | **+10.2 (+5.6 to +15.1)** | **+9.5 (+2.4 to +17.5)** | **-20.7 (-32.3 to -11.5)** |
| Ours: + north LiDAR | unchanged | **+28.3 (+19.5 to +36.7)** | **+42.8 (+33.6 to +51.5)** | **+42.4 (+34.2 to +50.6)** | **+44.3 (+34.6 to +55.1)** | **+29.8 (+12.5 to +41.8)** |
| Ours: + north LiDAR | row before | +4.3 (-1.6 to +11.5) | **+7.8 (+1.7 to +15.9)** | +1.1 (-1.6 to +3.7) | **+1.9 (+0.8 to +3.6)** | +0.0 (+0.0 to +2.9) |
| Ours: + PointPillars proposals | unchanged | **+28.8 (+20.5 to +37.7)** | **+48.0 (+38.4 to +58.0)** | **+48.4 (+39.8 to +57.2)** | **+51.7 (+41.2 to +62.4)** | **+60.7 (+49.0 to +71.9)** |
| Ours: + PointPillars proposals | row before | +0.5 (-0.8 to +2.8) | **+5.2 (+3.1 to +7.9)** | **+6.0 (+3.3 to +8.7)** | **+7.4 (+3.7 to +10.1)** | **+30.8 (+17.9 to +43.4)** |
| Ours: the same, each recording made alone | unchanged | **+28.8 (+20.4 to +37.6)** | **+48.1 (+38.4 to +58.0)** | **+48.4 (+39.8 to +57.2)** | **+51.6 (+41.2 to +62.4)** | **+60.7 (+49.0 to +71.9)** |
| Ours: the same, each recording made alone | row before | -0.0 (-0.3 to +0.1) | +0.0 (-0.1 to +0.3) | +0.0 (-0.1 to +0.0) | -0.0 (-0.3 to +0.4) | +0.0 (+0.0 to +0.0) |
| Ours: final, offline | unchanged | **+28.5 (+20.3 to +37.5)** | **+48.6 (+39.4 to +58.9)** | **+49.4 (+40.5 to +58.9)** | **+51.9 (+41.7 to +63.1)** | **+64.1 (+51.0 to +75.9)** |
| Ours: final, offline | row before | -0.2 (-1.8 to +1.3) | +0.6 (-0.2 to +2.4) | **+1.0 (+0.2 to +2.3)** | +0.3 (-0.3 to +1.5) | **+3.5 (+0.4 to +8.6)** |
| Ours: final, live | unchanged | **+19.1 (+12.7 to +26.6)** | **+42.0 (+33.8 to +49.4)** | **+46.5 (+37.8 to +55.4)** | **+48.0 (+37.8 to +58.6)** | **+56.9 (+41.2 to +70.4)** |
| Ours: final, live | row before | **-9.4 (-14.1 to -5.1)** | **-6.6 (-11.2 to -3.7)** | **-2.9 (-5.4 to -0.5)** | **-3.9 (-6.3 to -2.0)** | **-7.2 (-13.6 to -3.2)** |

## Steps. Common evaluator, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.3 / 2.0 / 0.0 | 4.2 / 5.4 / 0.0 | 6.4 / 8.8 / 0.0 | 22.9 / 26.9 / 5.2 | 18.3 / 19.3 / 7.4 | 32 / 26 / 3 |
| V2XFusion unchanged, north LiDAR | 0.2 / 0.3 / 0.0 | 2.7 / 2.9 / 0.0 | 9.6 / 11.2 / 1.4 | 29.6 / 32.3 / 14.6 | 21.6 / 20.1 / 12.1 | 27 / 23 / 4 |
| V2XFusion unchanged, both LiDARs | 1.0 / 1.7 / 0.0 | 6.3 / 8.7 / 0.3 | 13.8 / 16.0 / 4.1 | 35.4 / 38.2 / 20.5 | 25.6 / 24.7 / 16.2 | 25 / 22 / 2 |
| PointPillars from DAIR, south LiDAR | 0.5 / 0.6 / 0.5 | 15.5 / 18.5 / 7.0 | 29.1 / 31.7 / 24.6 | 47.6 / 46.9 / 52.0 | 32.3 / 30.7 / 41.2 | 19 / 17 / 1 |
| PointPillars from DAIR, north LiDAR | 3.0 / 2.1 / 9.0 | 10.7 / 10.2 / 16.6 | 24.1 / 26.1 / 20.9 | 44.6 / 46.6 / 35.8 | 28.1 / 27.0 / 28.5 | 30 / 25 / 3 |
| PointPillars from DAIR, both LiDARs | 5.2 / 3.7 / 16.4 | 25.1 / 23.7 / 33.6 | 35.1 / 36.0 / 33.7 | 54.6 / 55.0 / 53.5 | 36.3 / 34.9 / 41.7 | 24 / 20 / 1 |
| Ours: 2D boxes and south LiDAR | 24.4 / 22.1 / 32.1 | 36.7 / 36.4 / 32.4 | 42.5 / 45.0 / 26.7 | 63.4 / 71.7 / 33.5 | 45.6 / 51.6 / 24.8 | 32 / 21 / 6 |
| Ours: + north LiDAR | 27.9 / 28.2 / 32.2 | 42.9 / 46.2 / 32.5 | 43.0 / 47.0 / 26.8 | 66.5 / 74.6 / 35.0 | 50.6 / 55.6 / 28.9 | 29 / 20 / 5 |
| Ours: + PointPillars proposals | 28.3 / 27.2 / 42.7 | 48.0 / 47.9 / 60.6 | 48.6 / 48.6 / 58.1 | 73.4 / 76.8 / 64.0 | 53.7 / 57.0 / 46.2 | 27 / 20 / 3 |
| Ours: the same, each recording made alone | 28.3 / 27.2 / 42.7 | 48.0 / 47.9 / 60.6 | 48.6 / 48.6 / 58.1 | 73.5 / 76.9 / 64.0 | 53.7 / 57.1 / 46.2 | 27 / 20 / 3 |
| Ours: final, offline | 28.1 / 27.3 / 42.1 | 48.4 / 48.4 / 62.1 | 49.4 / 49.2 / 61.1 | 74.0 / 76.7 / 67.6 | 53.5 / 56.4 / 47.9 | 28 / 21 / 3 |
| Ours: final, live | 19.9 / 18.7 / 31.8 | 42.4 / 40.8 / 57.0 | 48.0 / 47.7 / 54.6 | 69.5 / 72.5 / 59.3 | 50.3 / 52.5 / 41.5 | 22 / 17 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| V2XFusion unchanged, north LiDAR | unchanged | **-1.1 (-3.1 to -0.2)** | -1.5 (-5.1 to +0.3) | **+3.1 (+1.2 to +5.4)** | **+6.7 (+3.5 to +10.2)** | **+9.4 (+1.3 to +16.2)** |
| V2XFusion unchanged, both LiDARs | unchanged | -0.3 (-1.3 to +0.4) | **+2.0 (+0.8 to +3.5)** | **+7.3 (+4.9 to +10.3)** | **+12.5 (+9.6 to +15.6)** | **+15.4 (+4.2 to +24.4)** |
| V2XFusion unchanged, both LiDARs | row before | **+0.8 (+0.3 to +2.0)** | **+3.6 (+1.5 to +7.1)** | **+4.2 (+2.0 to +6.7)** | **+5.8 (+3.2 to +8.4)** | **+5.9 (+2.6 to +9.4)** |
| PointPillars from DAIR, south LiDAR | unchanged | -0.8 (-2.8 to +0.1) | **+11.3 (+6.4 to +15.1)** | **+22.6 (+18.4 to +27.2)** | **+24.7 (+19.1 to +30.5)** | **+46.9 (+37.5 to +55.2)** |
| PointPillars from DAIR, south LiDAR | row before | -0.5 (-2.0 to +0.1) | **+9.3 (+4.6 to +12.8)** | **+15.3 (+11.4 to +19.1)** | **+12.2 (+7.5 to +17.0)** | **+31.5 (+21.2 to +42.7)** |
| PointPillars from DAIR, north LiDAR | unchanged | +1.7 (-1.6 to +5.4) | +6.5 (-0.0 to +12.2) | **+17.6 (+13.1 to +22.4)** | **+21.7 (+14.5 to +28.7)** | **+30.6 (+15.2 to +40.7)** |
| PointPillars from DAIR, north LiDAR | row before | **+2.4 (+0.4 to +6.4)** | -4.8 (-10.2 to +0.5) | **-5.0 (-8.2 to -1.7)** | -3.0 (-7.5 to +0.9) | **-16.3 (-28.0 to -7.6)** |
| PointPillars from DAIR, both LiDARs | unchanged | +3.9 (-0.4 to +9.5) | **+20.9 (+15.3 to +25.9)** | **+28.7 (+23.1 to +34.3)** | **+31.7 (+24.0 to +39.4)** | **+48.4 (+36.4 to +58.3)** |
| PointPillars from DAIR, both LiDARs | row before | **+2.3 (+0.8 to +4.6)** | **+14.4 (+10.2 to +18.9)** | **+11.0 (+8.0 to +14.1)** | **+10.0 (+7.6 to +12.5)** | **+17.7 (+10.9 to +27.4)** |
| Ours: 2D boxes and south LiDAR | unchanged | **+23.1 (+15.2 to +30.2)** | **+32.5 (+24.5 to +40.3)** | **+36.0 (+28.9 to +44.3)** | **+40.5 (+30.8 to +51.7)** | **+28.3 (+11.9 to +39.8)** |
| Ours: 2D boxes and south LiDAR | row before | **+19.2 (+13.4 to +24.6)** | **+11.6 (+5.5 to +18.9)** | **+7.3 (+2.9 to +12.5)** | **+8.8 (+2.3 to +17.2)** | **-20.0 (-30.5 to -12.6)** |
| Ours: + north LiDAR | unchanged | **+26.6 (+18.5 to +34.1)** | **+38.7 (+28.4 to +49.2)** | **+36.6 (+26.3 to +46.9)** | **+43.5 (+33.1 to +54.0)** | **+29.8 (+12.4 to +41.3)** |
| Ours: + north LiDAR | row before | +3.5 (-2.7 to +10.9) | +6.2 (-0.9 to +15.1) | +0.6 (-4.2 to +5.3) | **+3.1 (+0.7 to +4.3)** | +1.5 (+0.0 to +4.1) |
| Ours: + PointPillars proposals | unchanged | **+27.0 (+19.5 to +35.2)** | **+43.8 (+32.9 to +55.4)** | **+42.2 (+31.2 to +53.4)** | **+50.5 (+36.2 to +61.4)** | **+58.9 (+30.0 to +71.0)** |
| Ours: + PointPillars proposals | row before | +0.4 (-0.7 to +2.7) | **+5.1 (+2.9 to +7.6)** | **+5.6 (+3.1 to +8.2)** | **+7.0 (+1.4 to +9.9)** | **+29.0 (+1.4 to +41.3)** |
| Ours: the same, each recording made alone | unchanged | **+27.0 (+19.5 to +35.1)** | **+43.8 (+33.0 to +55.4)** | **+42.2 (+31.2 to +53.4)** | **+50.5 (+36.2 to +61.4)** | **+58.9 (+30.1 to +71.0)** |
| Ours: the same, each recording made alone | row before | -0.0 (-0.2 to +0.1) | +0.0 (-0.1 to +0.2) | -0.0 (-0.1 to +0.0) | +0.0 (-0.1 to +0.2) | +0.0 (+0.0 to +0.0) |
| Ours: final, offline | unchanged | **+26.8 (+19.3 to +35.1)** | **+44.2 (+33.7 to +56.2)** | **+43.0 (+31.8 to +54.7)** | **+51.1 (+35.5 to +62.1)** | **+62.4 (+25.3 to +75.2)** |
| Ours: final, offline | row before | -0.2 (-1.7 to +1.2) | +0.4 (-0.3 to +2.2) | **+0.8 (+0.2 to +1.9)** | +0.6 (-1.2 to +1.7) | +3.6 (-6.8 to +10.0) |
| Ours: final, live | unchanged | **+18.6 (+12.5 to +25.5)** | **+38.2 (+29.4 to +47.1)** | **+41.6 (+32.7 to +51.0)** | **+46.5 (+34.8 to +56.9)** | **+54.1 (+34.4 to +69.1)** |
| Ours: final, live | row before | **-8.2 (-13.3 to -3.8)** | **-5.9 (-11.1 to -1.9)** | -1.4 (-4.9 to +1.8) | -4.6 (-7.9 to +2.2) | -8.3 (-15.7 to +23.6) |

## Steps. Checked scoring, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.9 / 2.6 / 0.0 | 4.3 / 5.6 / 0.0 | 7.4 / 10.1 / 0.0 | 22.9 / 26.9 / 5.2 | 18.3 / 19.3 / 7.4 | 32 / 26 / 3 |
| V2XFusion unchanged, north LiDAR | 0.4 / 0.5 / 0.0 | 2.0 / 2.9 / 0.3 | 11.0 / 13.2 / 1.4 | 29.6 / 32.3 / 14.6 | 21.6 / 20.1 / 12.1 | 27 / 23 / 4 |
| V2XFusion unchanged, both LiDARs | 1.5 / 2.1 / 0.0 | 6.5 / 8.1 / 0.2 | 15.7 / 18.5 / 4.2 | 35.4 / 38.2 / 20.5 | 25.6 / 24.7 / 16.2 | 25 / 22 / 2 |
| PointPillars from DAIR, south LiDAR | 0.3 / 0.3 / 0.2 | 26.7 / 30.4 / 24.2 | 30.9 / 34.3 / 24.7 | 48.5 / 47.5 / 53.6 | 33.2 / 31.2 / 42.7 | 18 / 16 / 1 |
| PointPillars from DAIR, north LiDAR | 1.5 / 1.7 / 3.6 | 21.9 / 19.0 / 44.0 | 27.1 / 30.2 / 21.0 | 46.4 / 48.6 / 36.6 | 29.0 / 27.8 / 29.2 | 30 / 25 / 3 |
| PointPillars from DAIR, both LiDARs | 3.0 / 2.9 / 6.0 | 45.7 / 43.2 / 54.3 | 38.4 / 40.3 / 34.0 | 55.8 / 56.1 / 55.7 | 37.2 / 35.7 / 43.4 | 23 / 19 / 1 |
| Ours: 2D boxes and south LiDAR | 27.4 / 22.8 / 54.6 | 49.4 / 47.5 / 57.4 | 48.7 / 52.9 / 26.8 | 65.3 / 72.9 / 35.0 | 50.5 / 54.0 / 28.9 | 27 / 19 / 5 |
| Ours: + north LiDAR | 35.6 / 32.8 / 57.3 | 60.6 / 61.8 / 60.0 | 49.8 / 55.2 / 26.9 | 67.3 / 75.3 / 35.0 | 53.4 / 57.4 / 28.9 | 26 / 18 / 5 |
| Ours: + PointPillars proposals | 35.7 / 33.7 / 54.5 | 62.9 / 63.4 / 66.4 | 55.8 / 56.8 / 58.2 | 74.6 / 77.6 / 65.8 | 57.2 / 58.9 / 51.5 | 22 / 17 / 2 |
| Ours: the same, each recording made alone | 34.7 / 33.9 / 54.5 | 62.9 / 63.4 / 66.4 | 55.8 / 56.7 / 58.2 | 74.6 / 77.5 / 65.8 | 57.1 / 58.9 / 51.5 | 22 / 17 / 2 |
| Ours: final, offline | 35.6 / 34.0 / 55.4 | 62.9 / 63.5 / 68.7 | 56.8 / 57.4 / 61.2 | 74.8 / 77.4 / 69.3 | 55.3 / 58.0 / 52.8 | 25 / 19 / 2 |
| Ours: final, live | 28.4 / 26.7 / 51.0 | 57.6 / 57.1 / 61.9 | 53.9 / 54.4 / 55.0 | 71.0 / 73.5 / 62.0 | 52.8 / 53.9 / 44.8 | 19 / 17 / 1 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| V2XFusion unchanged, north LiDAR | unchanged | **-1.4 (-4.1 to -0.1)** | -2.4 (-6.2 to +0.6) | **+3.7 (+1.5 to +6.1)** | **+6.7 (+3.5 to +10.2)** | **+9.4 (+1.3 to +16.2)** |
| V2XFusion unchanged, both LiDARs | unchanged | -0.4 (-1.8 to +0.4) | +2.1 (-0.1 to +4.0) | **+8.3 (+6.0 to +11.0)** | **+12.5 (+9.6 to +15.6)** | **+15.4 (+4.2 to +24.4)** |
| V2XFusion unchanged, both LiDARs | row before | **+1.0 (+0.2 to +2.7)** | **+4.5 (+1.5 to +7.4)** | **+4.7 (+2.4 to +7.1)** | **+5.8 (+3.2 to +8.4)** | **+5.9 (+2.6 to +9.4)** |
| PointPillars from DAIR, south LiDAR | unchanged | **-1.6 (-4.1 to -0.3)** | **+22.3 (+15.2 to +30.7)** | **+23.5 (+19.3 to +27.9)** | **+25.6 (+19.8 to +31.6)** | **+48.5 (+38.6 to +56.9)** |
| PointPillars from DAIR, south LiDAR | row before | **-1.2 (-2.9 to -0.2)** | **+20.2 (+14.1 to +28.2)** | **+15.2 (+11.1 to +19.1)** | **+13.1 (+8.2 to +18.4)** | **+33.1 (+22.4 to +44.2)** |
| PointPillars from DAIR, north LiDAR | unchanged | -0.4 (-3.5 to +3.4) | **+17.6 (+7.8 to +28.1)** | **+19.7 (+14.6 to +24.8)** | **+23.5 (+16.6 to +30.5)** | **+31.4 (+17.0 to +41.4)** |
| PointPillars from DAIR, north LiDAR | row before | **+1.2 (+0.2 to +4.9)** | -4.8 (-13.5 to +2.8) | **-3.8 (-7.3 to -0.2)** | -2.1 (-6.0 to +1.7) | **-17.0 (-27.3 to -8.1)** |
| PointPillars from DAIR, both LiDARs | unchanged | +1.1 (-3.1 to +6.7) | **+41.4 (+32.0 to +48.3)** | **+31.0 (+25.7 to +36.5)** | **+32.9 (+25.4 to +40.7)** | **+50.5 (+38.4 to +60.8)** |
| PointPillars from DAIR, both LiDARs | row before | **+1.5 (+0.2 to +3.7)** | **+23.8 (+14.6 to +30.7)** | **+11.3 (+8.3 to +14.4)** | **+9.4 (+6.8 to +11.8)** | **+19.1 (+11.7 to +27.6)** |
| Ours: 2D boxes and south LiDAR | unchanged | **+25.6 (+13.5 to +40.0)** | **+45.0 (+32.3 to +55.4)** | **+41.3 (+34.3 to +48.8)** | **+42.4 (+32.4 to +53.5)** | **+29.8 (+12.5 to +41.6)** |
| Ours: 2D boxes and south LiDAR | row before | **+24.5 (+14.5 to +35.6)** | +3.6 (-3.8 to +11.8) | **+10.3 (+5.7 to +15.1)** | **+9.5 (+2.5 to +17.8)** | **-20.7 (-32.2 to -11.3)** |
| Ours: + north LiDAR | unchanged | **+33.7 (+21.4 to +45.6)** | **+56.2 (+43.3 to +66.9)** | **+42.4 (+34.2 to +50.6)** | **+44.3 (+34.6 to +55.2)** | **+29.8 (+12.5 to +41.8)** |
| Ours: + north LiDAR | row before | +8.1 (-2.3 to +17.0) | **+11.2 (+2.3 to +22.4)** | +1.1 (-1.6 to +3.7) | **+2.0 (+0.8 to +3.4)** | +0.0 (+0.0 to +2.5) |
| Ours: + PointPillars proposals | unchanged | **+33.8 (+21.9 to +46.7)** | **+58.5 (+46.2 to +69.6)** | **+48.4 (+39.9 to +57.2)** | **+51.7 (+41.3 to +62.4)** | **+60.7 (+49.0 to +71.9)** |
| Ours: + PointPillars proposals | row before | +0.1 (-0.9 to +2.5) | **+2.3 (+0.1 to +5.6)** | **+6.0 (+3.3 to +8.7)** | **+7.3 (+3.7 to +10.1)** | **+30.8 (+17.9 to +43.4)** |
| Ours: the same, each recording made alone | unchanged | **+32.8 (+21.9 to +46.7)** | **+58.6 (+46.3 to +69.7)** | **+48.4 (+39.8 to +57.2)** | **+51.6 (+41.2 to +62.5)** | **+60.7 (+49.0 to +71.9)** |
| Ours: the same, each recording made alone | row before | -1.0 (-0.9 to +0.2) | +0.1 (-0.1 to +0.3) | +0.0 (-0.1 to +0.0) | -0.0 (-0.3 to +0.4) | +0.0 (+0.0 to +0.0) |
| Ours: final, offline | unchanged | **+33.7 (+21.9 to +46.3)** | **+58.5 (+46.8 to +69.7)** | **+49.4 (+40.5 to +58.9)** | **+51.9 (+41.7 to +63.3)** | **+64.1 (+51.0 to +75.9)** |
| Ours: final, offline | row before | +0.9 (-0.9 to +1.2) | -0.1 (-0.7 to +1.9) | **+1.0 (+0.2 to +2.3)** | +0.3 (-0.3 to +1.5) | **+3.5 (+0.3 to +8.7)** |
| Ours: final, live | unchanged | **+26.5 (+17.7 to +38.3)** | **+53.3 (+43.2 to +63.4)** | **+46.5 (+37.8 to +55.4)** | **+48.0 (+37.8 to +58.6)** | **+56.9 (+41.3 to +70.4)** |
| Ours: final, live | row before | **-7.2 (-10.9 to -1.6)** | **-5.2 (-9.1 to -1.3)** | **-2.9 (-5.4 to -0.6)** | **-3.9 (-6.4 to -2.1)** | **-7.2 (-13.6 to -3.2)** |

## Steps. Checked scoring, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| V2XFusion unchanged, south LiDAR | 1.9 / 2.6 / 0.0 | 3.8 / 4.8 / 0.0 | 6.4 / 8.8 / 0.0 | 22.9 / 26.9 / 5.2 | 18.3 / 19.3 / 7.4 | 32 / 26 / 3 |
| V2XFusion unchanged, north LiDAR | 0.4 / 0.5 / 0.0 | 1.7 / 2.5 / 0.3 | 9.6 / 11.2 / 1.4 | 29.6 / 32.3 / 14.6 | 21.6 / 20.1 / 12.1 | 27 / 23 / 4 |
| V2XFusion unchanged, both LiDARs | 1.4 / 2.0 / 0.0 | 5.6 / 7.0 / 0.2 | 13.8 / 16.0 / 4.1 | 35.4 / 38.2 / 20.5 | 25.6 / 24.7 / 16.2 | 25 / 22 / 2 |
| PointPillars from DAIR, south LiDAR | 0.3 / 0.3 / 0.2 | 25.7 / 29.2 / 24.2 | 29.1 / 31.7 / 24.6 | 47.6 / 46.9 / 52.0 | 32.3 / 30.7 / 41.2 | 19 / 17 / 1 |
| PointPillars from DAIR, north LiDAR | 1.5 / 1.7 / 3.6 | 20.1 / 16.8 / 43.9 | 24.1 / 26.1 / 20.9 | 44.6 / 46.6 / 35.8 | 28.1 / 27.0 / 28.5 | 30 / 25 / 3 |
| PointPillars from DAIR, both LiDARs | 2.9 / 2.9 / 6.0 | 42.5 / 39.4 / 54.2 | 35.1 / 36.0 / 33.7 | 54.6 / 55.0 / 53.5 | 36.3 / 34.9 / 41.7 | 24 / 20 / 1 |
| Ours: 2D boxes and south LiDAR | 26.5 / 21.7 / 54.6 | 45.5 / 43.0 / 57.4 | 42.5 / 45.0 / 26.7 | 63.9 / 72.3 / 33.5 | 46.6 / 52.9 / 24.8 | 31 / 20 / 6 |
| Ours: + north LiDAR | 33.5 / 30.8 / 57.3 | 54.1 / 55.1 / 60.0 | 43.0 / 47.0 / 26.8 | 66.5 / 74.7 / 35.0 | 50.7 / 55.7 / 28.9 | 29 / 20 / 5 |
| Ours: + PointPillars proposals | 33.6 / 31.8 / 54.5 | 56.3 / 56.9 / 66.4 | 48.6 / 48.7 / 58.1 | 73.4 / 76.8 / 64.0 | 53.7 / 57.0 / 46.2 | 27 / 20 / 3 |
| Ours: the same, each recording made alone | 32.6 / 32.0 / 54.5 | 56.3 / 56.9 / 66.4 | 48.6 / 48.6 / 58.1 | 73.5 / 76.9 / 64.0 | 53.7 / 57.1 / 46.2 | 27 / 20 / 3 |
| Ours: final, offline | 33.7 / 32.2 / 55.4 | 56.4 / 57.1 / 68.7 | 49.5 / 49.3 / 61.1 | 74.0 / 76.7 / 67.6 | 53.5 / 56.4 / 47.9 | 28 / 21 / 3 |
| Ours: final, live | 27.4 / 25.8 / 50.8 | 52.0 / 51.3 / 61.8 | 48.0 / 47.7 / 54.6 | 69.5 / 72.5 / 59.3 | 50.3 / 52.5 / 41.5 | 22 / 17 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| V2XFusion unchanged, north LiDAR | unchanged | **-1.4 (-4.1 to -0.1)** | -2.0 (-5.8 to +0.5) | **+3.1 (+1.2 to +5.4)** | **+6.7 (+3.5 to +10.2)** | **+9.4 (+1.3 to +16.2)** |
| V2XFusion unchanged, both LiDARs | unchanged | -0.5 (-1.8 to +0.4) | +1.8 (-0.0 to +3.3) | **+7.3 (+4.9 to +10.3)** | **+12.5 (+9.6 to +15.6)** | **+15.4 (+4.2 to +24.4)** |
| V2XFusion unchanged, both LiDARs | row before | **+1.0 (+0.2 to +2.6)** | **+3.9 (+1.2 to +6.6)** | **+4.2 (+2.0 to +6.7)** | **+5.8 (+3.2 to +8.4)** | **+5.9 (+2.6 to +9.4)** |
| PointPillars from DAIR, south LiDAR | unchanged | **-1.6 (-4.1 to -0.3)** | **+21.9 (+14.8 to +30.1)** | **+22.6 (+18.4 to +27.2)** | **+24.7 (+19.1 to +30.5)** | **+46.9 (+37.5 to +55.2)** |
| PointPillars from DAIR, south LiDAR | row before | **-1.1 (-2.8 to -0.2)** | **+20.1 (+14.0 to +28.1)** | **+15.3 (+11.4 to +19.1)** | **+12.2 (+7.5 to +17.0)** | **+31.5 (+21.2 to +42.7)** |
| PointPillars from DAIR, north LiDAR | unchanged | -0.4 (-3.4 to +3.4) | **+16.3 (+7.2 to +26.3)** | **+17.6 (+13.1 to +22.4)** | **+21.7 (+14.5 to +28.7)** | **+30.6 (+15.2 to +40.7)** |
| PointPillars from DAIR, north LiDAR | row before | **+1.2 (+0.2 to +4.8)** | -5.6 (-14.0 to +1.5) | **-5.0 (-8.2 to -1.7)** | -3.0 (-7.5 to +0.9) | **-16.3 (-28.0 to -7.6)** |
| PointPillars from DAIR, both LiDARs | unchanged | +1.0 (-3.1 to +6.6) | **+38.7 (+29.2 to +45.5)** | **+28.7 (+23.1 to +34.3)** | **+31.7 (+24.0 to +39.4)** | **+48.4 (+36.4 to +58.3)** |
| PointPillars from DAIR, both LiDARs | row before | **+1.4 (+0.2 to +3.6)** | **+22.4 (+13.3 to +29.7)** | **+11.0 (+8.0 to +14.1)** | **+10.0 (+7.6 to +12.5)** | **+17.7 (+10.9 to +27.4)** |
| Ours: 2D boxes and south LiDAR | unchanged | **+24.6 (+13.1 to +38.4)** | **+41.7 (+29.2 to +52.3)** | **+36.1 (+28.9 to +44.4)** | **+41.0 (+30.8 to +51.9)** | **+28.3 (+12.0 to +40.1)** |
| Ours: 2D boxes and south LiDAR | row before | **+23.5 (+14.0 to +34.0)** | +3.0 (-3.8 to +10.6) | **+7.4 (+3.0 to +12.5)** | **+9.3 (+2.4 to +17.4)** | **-20.0 (-30.5 to -12.3)** |
| Ours: + north LiDAR | unchanged | **+31.6 (+20.6 to +41.6)** | **+50.3 (+35.7 to +63.2)** | **+36.6 (+26.3 to +46.9)** | **+43.6 (+33.1 to +54.2)** | **+29.8 (+12.4 to +41.3)** |
| Ours: + north LiDAR | row before | +7.0 (-3.9 to +16.2) | +8.6 (-2.0 to +20.8) | +0.5 (-4.2 to +5.3) | **+2.6 (+0.7 to +4.3)** | +1.5 (+0.0 to +4.0) |
| Ours: + PointPillars proposals | unchanged | **+31.7 (+21.0 to +42.8)** | **+52.6 (+38.8 to +65.9)** | **+42.2 (+31.3 to +53.5)** | **+50.5 (+36.2 to +61.5)** | **+58.9 (+30.0 to +71.0)** |
| Ours: + PointPillars proposals | row before | +0.1 (-0.8 to +2.4) | **+2.2 (+0.2 to +5.5)** | **+5.6 (+3.1 to +8.2)** | **+6.9 (+1.4 to +9.9)** | **+29.0 (+1.4 to +41.4)** |
| Ours: the same, each recording made alone | unchanged | **+30.8 (+21.0 to +42.7)** | **+52.6 (+38.8 to +65.9)** | **+42.2 (+31.2 to +53.4)** | **+50.5 (+36.2 to +61.5)** | **+58.9 (+30.1 to +71.0)** |
| Ours: the same, each recording made alone | row before | -1.0 (-0.9 to +0.2) | +0.0 (-0.1 to +0.2) | -0.0 (-0.1 to +0.0) | +0.0 (-0.1 to +0.3) | +0.0 (+0.0 to +0.0) |
| Ours: final, offline | unchanged | **+31.8 (+21.1 to +42.7)** | **+52.6 (+38.9 to +65.8)** | **+43.0 (+31.8 to +54.8)** | **+51.1 (+35.5 to +62.1)** | **+62.4 (+25.3 to +75.2)** |
| Ours: final, offline | row before | +1.0 (-0.8 to +1.1) | +0.0 (-0.6 to +1.7) | **+0.8 (+0.2 to +1.9)** | +0.6 (-1.2 to +1.7) | +3.6 (-6.8 to +9.9) |
| Ours: final, live | unchanged | **+25.5 (+17.4 to +36.8)** | **+48.3 (+37.0 to +60.8)** | **+41.6 (+32.7 to +51.0)** | **+46.5 (+34.8 to +56.9)** | **+54.1 (+34.4 to +69.1)** |
| Ours: final, live | row before | **-6.2 (-10.0 to -0.4)** | -4.4 (-8.2 to +0.8) | -1.4 (-4.9 to +1.8) | -4.6 (-8.0 to +2.2) | -8.3 (-15.8 to +23.6) |

## Steps that failed. Common evaluator, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| Positions averaged with PointPillars | 18.2 / 14.0 / 38.6 | 49.2 / 47.9 / 52.6 | 58.2 / 59.7 / 53.0 | 73.9 / 75.9 / 66.7 | 54.9 / 55.5 / 50.5 | 20 / 16 / 2 |
| Ours: + north LiDAR + second camera | 32.0 / 31.1 / 51.7 | 56.1 / 56.5 / 60.6 | 58.7 / 61.5 / 59.8 | 71.5 / 79.6 / 39.6 | 67.8 / 73.8 / 39.0 | 10 / 4 / 3 |
| Ours: + PointPillars proposals + uncut points | 31.4 / 29.9 / 46.6 | 55.6 / 54.8 / 65.3 | 58.6 / 58.8 / 60.9 | 77.0 / 79.4 / 72.2 | 59.1 / 61.8 / 57.1 | 18 / 13 / 1 |
| Ours: + PointPillars proposals + second camera | 31.1 / 29.8 / 46.1 | 56.9 / 56.9 / 64.7 | 60.1 / 61.3 / 62.3 | 76.3 / 79.2 / 67.9 | 62.2 / 64.7 / 55.1 | 12 / 7 / 2 |
| Ours: + PointPillars proposals + beam score | 28.9 / 27.0 / 43.0 | 53.8 / 53.7 / 61.2 | 56.6 / 57.0 / 58.7 | 71.5 / 73.6 / 66.3 | 48.6 / 49.5 / 51.9 | 29 / 23 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| Positions averaged with PointPillars | unchanged | **+16.9 (+7.5 to +28.0)** | **+44.5 (+35.9 to +52.0)** | **+50.8 (+43.9 to +58.0)** | **+50.9 (+41.2 to +61.3)** | **+61.5 (+48.7 to +73.8)** |
| Positions averaged with PointPillars | its start, k01_no_seeds | **-7.1 (-12.4 to -0.9)** | **+9.4 (+5.1 to +13.3)** | **+9.6 (+5.9 to +12.8)** | **+8.6 (+5.0 to +11.9)** | **+31.7 (+18.6 to +46.7)** |
| Ours: + north LiDAR + second camera | unchanged | **+30.7 (+21.7 to +39.3)** | **+51.4 (+40.3 to +60.7)** | **+51.3 (+43.5 to +59.0)** | **+48.6 (+37.7 to +61.8)** | **+34.5 (+24.4 to +55.5)** |
| Ours: + north LiDAR + second camera | its start, t1_both | **+2.3 (+0.8 to +4.5)** | **+8.6 (+4.8 to +11.6)** | **+8.9 (+6.1 to +11.9)** | **+4.3 (+0.9 to +9.6)** | +4.7 (+0.0 to +27.7) |
| Ours: + PointPillars proposals + uncut points | unchanged | **+30.1 (+21.4 to +38.9)** | **+50.9 (+40.6 to +60.7)** | **+51.2 (+42.4 to +60.4)** | **+54.1 (+44.1 to +64.6)** | **+67.0 (+55.0 to +77.0)** |
| Ours: + PointPillars proposals + uncut points | its start, t4b | +1.3 (-0.4 to +2.7) | **+2.8 (+0.6 to +4.7)** | **+2.8 (+1.3 to +4.5)** | **+2.4 (+0.8 to +4.1)** | **+6.3 (+0.4 to +13.5)** |
| Ours: + PointPillars proposals + second camera | unchanged | **+29.8 (+21.0 to +38.2)** | **+52.2 (+41.7 to +62.3)** | **+52.7 (+44.6 to +60.9)** | **+53.4 (+42.4 to +64.5)** | **+62.7 (+52.2 to +73.0)** |
| Ours: + PointPillars proposals + second camera | its start, t4b | +1.0 (-0.2 to +1.3) | **+4.2 (+1.6 to +6.5)** | **+4.4 (+2.5 to +5.8)** | **+1.7 (+0.5 to +3.3)** | +2.1 (+0.0 to +6.4) |
| Ours: + PointPillars proposals + beam score | unchanged | **+27.5 (+18.8 to +37.7)** | **+49.1 (+38.2 to +59.6)** | **+49.2 (+40.3 to +59.0)** | **+48.6 (+37.9 to +60.6)** | **+61.1 (+49.5 to +73.0)** |
| Ours: + PointPillars proposals + beam score | its start, t4b | -1.3 (-3.0 to +0.7) | +1.1 (-1.0 to +2.5) | +0.8 (-0.8 to +2.6) | **-3.0 (-5.6 to -0.3)** | +0.5 (-0.3 to +4.6) |

## Steps that failed. Common evaluator, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| Positions averaged with PointPillars | 17.8 / 13.6 / 38.4 | 46.8 / 45.0 / 52.1 | 54.0 / 54.7 / 52.0 | 72.1 / 74.6 / 63.7 | 52.4 / 53.8 / 45.6 | 23 / 17 / 3 |
| Ours: + north LiDAR + second camera | 29.7 / 28.8 / 51.3 | 50.2 / 50.4 / 60.1 | 49.4 / 50.8 / 58.7 | 69.3 / 77.5 / 38.0 | 58.6 / 64.6 / 34.4 | 21 / 13 / 4 |
| Ours: + PointPillars proposals + uncut points | 29.5 / 28.1 / 46.6 | 50.7 / 49.5 / 65.2 | 51.3 / 50.4 / 60.8 | 76.0 / 78.7 / 69.7 | 57.4 / 60.3 / 52.1 | 21 / 15 / 2 |
| Ours: + PointPillars proposals + second camera | 28.9 / 27.7 / 46.0 | 51.1 / 50.6 / 64.6 | 51.0 / 51.0 / 62.1 | 74.3 / 77.7 / 64.6 | 56.3 / 60.2 / 45.7 | 21 / 14 / 3 |
| Ours: + PointPillars proposals + beam score | 26.2 / 24.0 / 43.0 | 48.2 / 47.7 / 61.1 | 48.3 / 47.2 / 58.6 | 70.3 / 72.7 / 65.7 | 46.6 / 48.7 / 51.3 | 32 / 25 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| Positions averaged with PointPillars | unchanged | **+16.5 (+7.4 to +27.0)** | **+42.6 (+34.2 to +49.5)** | **+47.6 (+40.5 to +54.2)** | **+49.2 (+38.1 to +60.0)** | **+58.6 (+35.6 to +73.2)** |
| Positions averaged with PointPillars | its start, k01_no_seeds | **-6.6 (-11.9 to -0.8)** | **+10.1 (+5.8 to +13.4)** | **+11.5 (+7.2 to +14.6)** | **+8.7 (+4.0 to +12.2)** | **+30.2 (+7.0 to +45.4)** |
| Ours: + north LiDAR + second camera | unchanged | **+28.4 (+20.5 to +36.3)** | **+46.0 (+33.8 to +57.0)** | **+43.0 (+32.2 to +54.0)** | **+46.4 (+28.3 to +56.8)** | **+32.8 (+23.2 to +41.4)** |
| Ours: + north LiDAR + second camera | its start, t1_both | **+1.8 (+0.5 to +3.8)** | **+7.3 (+3.5 to +10.2)** | **+6.4 (+3.4 to +9.8)** | +2.8 (-8.5 to +6.5) | +3.0 (-2.3 to +13.9) |
| Ours: + PointPillars proposals + uncut points | unchanged | **+28.2 (+20.5 to +36.3)** | **+46.5 (+35.2 to +57.9)** | **+44.8 (+33.6 to +56.4)** | **+53.1 (+41.5 to +63.5)** | **+64.5 (+51.5 to +76.2)** |
| Ours: + PointPillars proposals + uncut points | its start, t4b | +1.2 (-0.4 to +2.6) | **+2.7 (+0.6 to +4.5)** | **+2.7 (+1.2 to +4.4)** | **+2.6 (+0.7 to +7.5)** | +5.6 (-0.3 to +35.5) |
| Ours: + PointPillars proposals + second camera | unchanged | **+27.6 (+19.8 to +35.3)** | **+46.9 (+35.2 to +58.5)** | **+44.5 (+33.5 to +55.9)** | **+51.4 (+28.5 to +62.4)** | **+59.5 (+27.6 to +71.0)** |
| Ours: + PointPillars proposals + second camera | its start, t4b | +0.6 (-0.7 to +1.0) | **+3.1 (+0.3 to +5.6)** | +2.4 (-0.4 to +4.7) | +0.8 (-12.9 to +2.5) | +0.6 (-28.5 to +5.5) |
| Ours: + PointPillars proposals + beam score | unchanged | **+24.9 (+17.4 to +33.4)** | **+44.0 (+32.6 to +56.3)** | **+41.9 (+30.9 to +53.8)** | **+47.4 (+37.5 to +58.8)** | **+60.6 (+48.6 to +72.0)** |
| Ours: + PointPillars proposals + beam score | its start, t4b | **-2.1 (-4.1 to -0.3)** | +0.2 (-1.6 to +1.7) | -0.3 (-1.7 to +1.3) | -3.2 (-5.5 to +4.9) | +1.7 (-0.3 to +30.2) |

## Steps that failed. Checked scoring, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| Positions averaged with PointPillars | 18.9 / 13.2 / 54.6 | 68.3 / 67.2 / 64.5 | 58.2 / 59.8 / 53.0 | 73.9 / 75.9 / 66.7 | 54.9 / 55.5 / 50.5 | 20 / 16 / 2 |
| Ours: + north LiDAR + second camera | 35.4 / 32.6 / 57.2 | 60.3 / 62.9 / 60.0 | 58.7 / 61.5 / 59.8 | 71.5 / 79.6 / 39.6 | 67.8 / 73.8 / 39.0 | 10 / 4 / 3 |
| Ours: + PointPillars proposals + uncut points | 35.0 / 33.5 / 54.1 | 62.8 / 63.5 / 68.0 | 58.6 / 58.8 / 60.9 | 77.0 / 79.4 / 72.2 | 59.1 / 61.8 / 57.1 | 18 / 13 / 1 |
| Ours: + PointPillars proposals + second camera | 35.5 / 33.5 / 54.4 | 62.5 / 62.9 / 66.4 | 60.2 / 61.4 / 62.3 | 76.3 / 79.2 / 67.9 | 62.2 / 64.7 / 55.1 | 12 / 7 / 2 |
| Ours: + PointPillars proposals + beam score | 33.0 / 30.3 / 54.6 | 62.8 / 64.0 / 66.5 | 56.6 / 57.1 / 58.7 | 71.5 / 73.6 / 66.3 | 48.6 / 49.5 / 51.9 | 29 / 23 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| Positions averaged with PointPillars | unchanged | **+17.0 (+4.8 to +31.8)** | **+64.0 (+52.7 to +72.2)** | **+50.8 (+43.9 to +58.1)** | **+50.9 (+41.2 to +61.3)** | **+61.5 (+48.7 to +73.8)** |
| Positions averaged with PointPillars | its start, k01_no_seeds | **-8.6 (-15.9 to -2.7)** | **+18.9 (+11.7 to +25.6)** | **+9.5 (+5.8 to +12.8)** | **+8.6 (+4.8 to +11.7)** | **+31.7 (+18.4 to +46.7)** |
| Ours: + north LiDAR + second camera | unchanged | **+33.5 (+21.5 to +45.7)** | **+55.9 (+43.3 to +67.8)** | **+51.4 (+43.6 to +59.1)** | **+48.6 (+37.7 to +63.0)** | **+34.5 (+24.5 to +59.5)** |
| Ours: + north LiDAR + second camera | its start, t1_both | -0.2 (-0.4 to +1.3) | -0.3 (-0.9 to +2.0) | **+9.0 (+6.2 to +11.9)** | **+4.3 (+1.0 to +10.4)** | +4.7 (+0.0 to +30.2) |
| Ours: + PointPillars proposals + uncut points | unchanged | **+33.1 (+21.2 to +45.8)** | **+58.5 (+46.6 to +69.9)** | **+51.2 (+42.4 to +60.5)** | **+54.1 (+44.2 to +64.7)** | **+67.0 (+55.1 to +77.0)** |
| Ours: + PointPillars proposals + uncut points | its start, t4b | -0.7 (-2.0 to +0.2) | -0.0 (-0.9 to +2.1) | **+2.8 (+1.3 to +4.5)** | **+2.4 (+0.8 to +4.1)** | **+6.3 (+0.5 to +13.6)** |
| Ours: + PointPillars proposals + second camera | unchanged | **+33.6 (+21.6 to +46.6)** | **+58.1 (+45.6 to +69.6)** | **+52.8 (+44.7 to +60.9)** | **+53.4 (+42.5 to +64.7)** | **+62.7 (+52.3 to +73.1)** |
| Ours: + PointPillars proposals + second camera | its start, t4b | -0.2 (-0.3 to +0.1) | -0.4 (-0.9 to +1.3) | **+4.4 (+2.5 to +5.9)** | **+1.7 (+0.5 to +3.4)** | +2.1 (+0.0 to +6.4) |
| Ours: + PointPillars proposals + beam score | unchanged | **+31.1 (+18.1 to +45.8)** | **+58.5 (+44.5 to +70.9)** | **+49.3 (+40.4 to +59.1)** | **+48.6 (+37.9 to +61.1)** | **+61.1 (+49.7 to +73.2)** |
| Ours: + PointPillars proposals + beam score | its start, t4b | -2.7 (-5.2 to +0.3) | -0.0 (-3.0 to +3.3) | +0.9 (-0.8 to +2.6) | -3.1 (-5.4 to +0.1) | +0.5 (-0.3 to +5.0) |

## Steps that failed. Checked scoring, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| Positions averaged with PointPillars | 18.5 / 12.8 / 54.5 | 64.8 / 62.8 / 64.2 | 54.0 / 54.7 / 52.0 | 72.1 / 74.6 / 63.7 | 52.4 / 53.8 / 45.6 | 23 / 17 / 3 |
| Ours: + north LiDAR + second camera | 33.0 / 30.4 / 57.2 | 52.7 / 54.7 / 60.0 | 49.5 / 50.8 / 58.7 | 69.3 / 77.5 / 38.0 | 58.6 / 64.6 / 34.4 | 21 / 13 / 4 |
| Ours: + PointPillars proposals + uncut points | 32.8 / 31.5 / 54.1 | 56.4 / 56.7 / 68.0 | 51.3 / 50.4 / 60.8 | 76.0 / 78.7 / 69.7 | 57.4 / 60.3 / 52.1 | 21 / 15 / 2 |
| Ours: + PointPillars proposals + second camera | 33.2 / 31.3 / 54.4 | 54.9 / 55.1 / 66.4 | 51.0 / 51.1 / 62.1 | 74.3 / 77.7 / 64.6 | 56.3 / 60.2 / 45.7 | 21 / 14 / 3 |
| Ours: + PointPillars proposals + beam score | 29.4 / 26.9 / 54.6 | 55.0 / 56.1 / 66.5 | 48.4 / 47.3 / 58.6 | 70.3 / 72.7 / 65.7 | 46.6 / 48.7 / 51.3 | 32 / 25 / 2 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| Positions averaged with PointPillars | unchanged | **+16.7 (+4.8 to +31.0)** | **+61.0 (+49.2 to +69.5)** | **+47.6 (+40.5 to +54.2)** | **+49.2 (+38.1 to +60.1)** | **+58.6 (+35.6 to +73.2)** |
| Positions averaged with PointPillars | its start, k01_no_seeds | **-7.9 (-15.2 to -2.4)** | **+19.3 (+12.4 to +25.5)** | **+11.5 (+7.1 to +14.5)** | **+8.2 (+3.9 to +12.0)** | **+30.2 (+7.0 to +45.3)** |
| Ours: + north LiDAR + second camera | unchanged | **+31.1 (+20.3 to +41.4)** | **+49.0 (+34.9 to +62.7)** | **+43.0 (+32.3 to +54.0)** | **+46.4 (+28.3 to +56.9)** | **+32.8 (+23.2 to +41.5)** |
| Ours: + north LiDAR + second camera | its start, t1_both | -0.5 (-1.0 to +0.9) | -1.4 (-2.8 to +1.2) | **+6.4 (+3.4 to +9.9)** | +2.8 (-8.5 to +6.5) | +3.0 (-2.3 to +13.9) |
| Ours: + PointPillars proposals + uncut points | unchanged | **+30.9 (+20.4 to +41.8)** | **+52.6 (+39.0 to +66.0)** | **+44.9 (+33.6 to +56.5)** | **+53.1 (+41.5 to +63.6)** | **+64.5 (+51.6 to +76.2)** |
| Ours: + PointPillars proposals + uncut points | its start, t4b | -0.8 (-1.9 to +0.2) | +0.0 (-0.8 to +1.9) | **+2.7 (+1.1 to +4.4)** | **+2.6 (+0.7 to +7.5)** | +5.6 (-0.4 to +35.5) |
| Ours: + PointPillars proposals + second camera | unchanged | **+31.3 (+20.6 to +42.4)** | **+51.2 (+37.3 to +64.6)** | **+44.6 (+33.6 to +55.9)** | **+51.4 (+28.5 to +62.5)** | **+59.5 (+27.6 to +71.0)** |
| Ours: + PointPillars proposals + second camera | its start, t4b | **-0.4 (-0.9 to -0.0)** | -1.4 (-3.0 to +0.0) | +2.4 (-0.4 to +4.7) | +0.8 (-12.9 to +2.5) | +0.6 (-28.5 to +5.5) |
| Ours: + PointPillars proposals + beam score | unchanged | **+27.5 (+16.8 to +39.9)** | **+51.2 (+37.0 to +66.4)** | **+42.0 (+31.0 to +53.9)** | **+47.4 (+37.5 to +59.0)** | **+60.6 (+48.7 to +72.1)** |
| Ours: + PointPillars proposals + beam score | its start, t4b | **-4.2 (-6.4 to -0.9)** | -1.4 (-3.3 to +1.9) | -0.2 (-1.7 to +1.3) | -3.2 (-5.5 to +4.9) | +1.7 (-0.3 to +30.2) |

## Published method without labels. Common evaluator, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| CPD, label generation only (no training), both LiDARs | 2.4 / 1.3 / 7.7 | 7.6 / 6.1 / 9.9 | 1.8 / 1.5 / 1.4 | 13.3 / 13.2 / 9.2 | 19.1 / 18.1 / 10.8 | 43 / 36 / 5 |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | 1.4 / 0.4 / 7.3 | 11.2 / 9.9 / 10.8 | 8.7 / 9.0 / 4.5 | 25.0 / 25.7 / 17.4 | 20.9 / 18.6 / 15.6 | 33 / 28 / 4 |
| CPD, label generation only (no training), south LiDAR | 0.0 / 0.0 / 0.0 | 1.8 / 1.9 / 0.0 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 11.7 / 10.5 / 5.3 | 58 / 48 / 6 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| CPD, label generation only (no training), both LiDARs | unchanged | +1.0 (-1.9 to +4.1) | +2.9 (-3.1 to +7.5) | **-5.6 (-9.9 to -1.0)** | **-9.6 (-15.0 to -4.6)** | +4.1 (-2.0 to +11.0) |
| CPD, label generation only (no training), both LiDARs | ours, t4b | **-27.8 (-36.0 to -20.3)** | **-45.2 (-58.4 to -33.9)** | **-53.9 (-62.2 to -44.6)** | **-61.3 (-71.6 to -50.6)** | **-56.6 (-67.8 to -47.5)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | unchanged | +0.1 (-2.5 to +2.0) | **+6.5 (+1.4 to +10.2)** | +1.4 (-3.7 to +7.2) | +2.1 (-11.0 to +8.8) | **+12.3 (+2.0 to +20.0)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | ours, t4b | **-28.7 (-37.9 to -20.7)** | **-41.5 (-53.6 to -31.5)** | **-47.0 (-55.1 to -38.4)** | **-49.6 (-60.5 to -41.9)** | **-48.4 (-56.7 to -42.2)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | CPD as published | -1.0 (-3.7 to +0.5) | +3.7 (-0.3 to +7.1) | **+7.0 (+1.7 to +11.7)** | +11.7 (-0.6 to +18.3) | **+8.2 (+2.7 to +13.7)** |
| CPD, label generation only (no training), south LiDAR | unchanged | **-1.3 (-3.4 to -0.4)** | -2.8 (-8.0 to +0.3) | **-7.4 (-11.2 to -3.4)** | **-16.2 (-21.6 to -10.9)** | -1.6 (-5.2 to +1.6) |
| CPD, label generation only (no training), south LiDAR | ours, k01_no_seeds | **-25.3 (-33.1 to -17.2)** | **-37.9 (-46.6 to -29.3)** | **-48.6 (-54.6 to -42.7)** | **-58.6 (-67.5 to -50.4)** | **-31.4 (-43.1 to -15.2)** |

## Published method without labels. Common evaluator, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| CPD, label generation only (no training), both LiDARs | 2.3 / 1.2 / 7.7 | 7.4 / 5.9 / 9.9 | 1.7 / 1.4 / 1.4 | 13.3 / 13.2 / 9.2 | 19.1 / 18.1 / 10.8 | 43 / 36 / 5 |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | 1.3 / 0.3 / 7.3 | 10.4 / 9.0 / 10.8 | 7.8 / 7.8 / 4.5 | 25.0 / 25.7 / 17.4 | 20.9 / 18.6 / 15.6 | 33 / 28 / 4 |
| CPD, label generation only (no training), south LiDAR | 0.0 / 0.0 / 0.0 | 1.8 / 1.9 / 0.0 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 11.7 / 10.5 / 5.3 | 58 / 48 / 6 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| CPD, label generation only (no training), both LiDARs | unchanged | +1.0 (-1.9 to +4.1) | +3.2 (-2.7 to +7.6) | **-4.8 (-9.1 to -0.4)** | **-9.6 (-15.1 to -4.8)** | +4.1 (-2.0 to +10.9) |
| CPD, label generation only (no training), both LiDARs | ours, t4b | **-26.0 (-34.0 to -19.1)** | **-40.6 (-55.6 to -28.0)** | **-46.9 (-58.3 to -34.9)** | **-60.2 (-70.9 to -44.5)** | **-54.8 (-66.7 to -24.7)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | unchanged | +0.0 (-2.5 to +1.9) | **+6.2 (+1.5 to +9.6)** | +1.4 (-3.4 to +6.3) | +2.1 (-11.7 to +8.4) | **+12.3 (+1.9 to +19.6)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | ours, t4b | **-27.0 (-35.4 to -19.7)** | **-37.5 (-51.3 to -26.2)** | **-40.8 (-52.0 to -29.4)** | **-48.5 (-61.6 to -36.9)** | **-46.6 (-56.9 to -18.9)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | CPD as published | -1.0 (-3.7 to +0.5) | +3.1 (-0.7 to +6.5) | **+6.1 (+1.3 to +10.2)** | +11.7 (-1.2 to +18.0) | **+8.2 (+2.6 to +13.3)** |
| CPD, label generation only (no training), south LiDAR | unchanged | **-1.3 (-3.4 to -0.3)** | -2.4 (-7.4 to +0.5) | **-6.4 (-10.3 to -2.8)** | **-16.2 (-21.6 to -10.9)** | -1.6 (-5.2 to +1.6) |
| CPD, label generation only (no training), south LiDAR | ours, k01_no_seeds | **-24.4 (-31.7 to -16.7)** | **-34.9 (-43.8 to -26.6)** | **-42.5 (-50.6 to -35.8)** | **-56.7 (-66.2 to -48.8)** | **-29.9 (-41.4 to -14.6)** |

## Published method without labels. Checked scoring, north-only cars excused

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| CPD, label generation only (no training), both LiDARs | 2.6 / 1.9 / 9.4 | 6.7 / 6.1 / 10.7 | 1.8 / 1.5 / 1.4 | 13.6 / 13.3 / 9.2 | 19.8 / 18.1 / 10.8 | 43 / 36 / 5 |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | 1.9 / 0.8 / 8.7 | 9.1 / 6.7 / 17.4 | 8.7 / 9.0 / 4.5 | 25.0 / 25.7 / 17.4 | 20.9 / 18.6 / 15.6 | 33 / 28 / 4 |
| CPD, label generation only (no training), south LiDAR | 0.2 / 0.3 / 1.4 | 1.1 / 2.4 / 3.2 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 11.7 / 10.5 / 5.3 | 58 / 48 / 6 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| CPD, label generation only (no training), both LiDARs | unchanged | +0.7 (-3.0 to +6.6) | +2.3 (-4.7 to +9.4) | **-5.6 (-9.9 to -1.0)** | **-9.4 (-14.8 to -4.3)** | +4.1 (-2.0 to +12.8) |
| CPD, label generation only (no training), both LiDARs | ours, t4b | **-33.1 (-43.4 to -21.9)** | **-56.2 (-71.1 to -41.8)** | **-54.0 (-62.2 to -44.6)** | **-61.0 (-71.6 to -49.8)** | **-56.6 (-67.6 to -46.4)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | unchanged | +0.0 (-3.2 to +2.5) | +4.8 (-1.2 to +10.7) | +1.4 (-3.7 to +7.2) | +2.1 (-4.4 to +8.9) | **+12.3 (+2.2 to +20.3)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | ours, t4b | **-33.8 (-45.9 to -22.2)** | **-53.7 (-67.6 to -39.6)** | **-47.0 (-55.2 to -38.4)** | **-49.6 (-57.7 to -41.5)** | **-48.4 (-55.1 to -41.9)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | CPD as published | -0.7 (-5.3 to +1.0) | +2.4 (-1.5 to +5.6) | **+7.0 (+1.7 to +11.7)** | **+11.4 (+4.2 to +18.3)** | **+8.2 (+1.9 to +13.7)** |
| CPD, label generation only (no training), south LiDAR | unchanged | **-1.7 (-4.1 to -0.3)** | -3.2 (-7.8 to +0.3) | **-7.4 (-11.2 to -3.4)** | **-16.2 (-21.6 to -10.9)** | -1.6 (-5.2 to +1.6) |
| CPD, label generation only (no training), south LiDAR | ours, k01_no_seeds | **-27.2 (-41.6 to -15.6)** | **-48.3 (-59.3 to -34.7)** | **-48.7 (-54.7 to -42.7)** | **-58.6 (-67.5 to -50.5)** | **-31.4 (-43.2 to -15.3)** |

## Published method without labels. Checked scoring, without that rule

| | Strict 3D | BEV | Centre distance | Cars found, one limit | Every car equal | Cars never found |
|---|---:|---:|---:|---:|---:|---:|
| CPD, label generation only (no training), both LiDARs | 2.6 / 1.9 / 9.4 | 6.5 / 5.8 / 10.7 | 1.7 / 1.4 / 1.4 | 13.3 / 13.2 / 9.2 | 19.2 / 18.1 / 10.8 | 43 / 36 / 5 |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | 1.9 / 0.7 / 8.7 | 8.2 / 5.6 / 17.4 | 7.8 / 7.8 / 4.5 | 25.0 / 25.7 / 17.4 | 20.9 / 18.6 / 15.6 | 33 / 28 / 4 |
| CPD, label generation only (no training), south LiDAR | 0.2 / 0.3 / 1.4 | 1.1 / 2.4 / 3.2 | 0.0 / 0.0 / 0.0 | 6.7 / 6.5 / 3.6 | 11.7 / 10.5 / 5.3 | 58 / 48 / 6 |

| Change | Against | Strict 3D | BEV | Centre distance | Cars found, one limit | Cars found, night |
|---|---|---|---|---|---|---|
| CPD, label generation only (no training), both LiDARs | unchanged | +0.7 (-3.0 to +6.4) | +2.7 (-4.0 to +9.5) | **-4.8 (-9.1 to -0.4)** | **-9.6 (-14.9 to -4.6)** | +4.1 (-2.0 to +11.9) |
| CPD, label generation only (no training), both LiDARs | ours, t4b | **-31.0 (-40.7 to -20.8)** | **-49.9 (-67.5 to -33.5)** | **-47.0 (-58.3 to -34.9)** | **-60.1 (-70.9 to -43.9)** | **-54.8 (-66.7 to -24.2)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | unchanged | -0.0 (-3.2 to +2.4) | +4.5 (-0.9 to +9.9) | +1.4 (-3.4 to +6.3) | +2.1 (-4.4 to +8.8) | **+12.3 (+2.2 to +20.3)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | ours, t4b | **-31.8 (-42.6 to -21.3)** | **-48.1 (-64.6 to -32.3)** | **-40.8 (-52.0 to -29.4)** | **-48.5 (-57.0 to -35.0)** | **-46.6 (-54.1 to -17.6)** |
| CPD, label generation only, settings adapted on DAIR, both LiDARs | CPD as published | -0.7 (-5.2 to +0.9) | +1.8 (-2.1 to +4.9) | **+6.1 (+1.3 to +10.2)** | **+11.7 (+4.3 to +18.5)** | **+8.2 (+2.4 to +13.8)** |
| CPD, label generation only (no training), south LiDAR | unchanged | **-1.7 (-4.1 to -0.3)** | -2.7 (-7.0 to +0.6) | **-6.4 (-10.3 to -2.8)** | **-16.2 (-21.6 to -10.9)** | -1.6 (-5.2 to +1.6) |
| CPD, label generation only (no training), south LiDAR | ours, k01_no_seeds | **-26.3 (-39.8 to -15.2)** | **-44.4 (-55.8 to -31.0)** | **-42.5 (-50.7 to -35.8)** | **-57.2 (-66.5 to -48.9)** | **-29.9 (-41.6 to -14.7)** |
