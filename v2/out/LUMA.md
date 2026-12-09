# Phone readability: luminance at 360 px wide (V1 vs V2)

Measured by `v2/tools/luma_report.py` on every 3. frame. Y' = Rec.709 luma, 0-255.

Pass rules (per frame): mean 30-110, p95 >= 110, crushed(<8) <= 40 %, clipped(>250) <= 2 %, RMS contrast >= 0.30.

| | mean Y' | p95 Y' | crushed | clipped | RMS contrast | frames passing |
|---|---|---|---|---|---|---|
| V1 (anim1_540) | 32.4 | 121.0 | 39.1 % | 0.05 % | 1.34 | 13 % of 93 |
| V2 (animatic) | 54.7 | 150.2 | 14.9 % | 0.06 % | 0.95 | 81 % of 99 |

## V2 per shot

| shot | frames | mean | p95 | crushed | contrast | failing frames (rule) |
|---|---|---|---|---|---|---|
| hook | 1-30 | 38.7 | 142.8 | 3 % | 1.10 | none |
| clock | 31-50 | 34.4 | 77.0 | 8 % | 1.12 | 31(p95), 34(p95), 37(p95), 40(p95), 43(p95), 46(p95), 49(p95) |
| squeeze | 51-76 | 54.9 | 162.6 | 15 % | 0.97 | none |
| door | 77-118 | 37.6 | 111.1 | 22 % | 0.93 | 79(mean/p95), 82(mean/p95), 85(mean/p95), 88(p95), 91(p95) |
| approach | 119-152 | 38.6 | 109.4 | 15 % | 0.90 | 133(p95), 145(p95), 148(p95), 151(p95) |
| hands | 153-174 | 81.4 | 175.5 | 8 % | 0.74 | none |
| face | 175-226 | 60.6 | 164.9 | 20 % | 0.93 | none |
| whisper | 227-284 | 67.2 | 199.8 | 20 % | 1.04 | none |
| eye | 285-296 | 101.2 | 171.6 | 2 % | 0.53 | 286(mean), 289(mean), 292(mean) |
