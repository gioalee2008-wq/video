# Phone readability: luminance at 360 px wide (V1 vs V2)

Measured by `v2/tools/luma_report.py` on every 3. frame. Y' = Rec.709 luma, 0-255.

Pass rules (per frame): mean 30-110, p95 >= 110, crushed(<8) <= 40 %, clipped(>250) <= 2 %, RMS contrast >= 0.30.

| | mean Y' | p95 Y' | crushed | clipped | RMS contrast | frames passing |
|---|---|---|---|---|---|---|
| V1 (anim1_540) | 32.4 | 121.0 | 39.1 % | 0.05 % | 1.34 | 13 % of 93 |
| V2 (animatic) | 50.8 | 142.2 | 16.8 % | 0.05 % | 0.99 | 66 % of 99 |

## V2 per shot

| shot | frames | mean | p95 | crushed | contrast | failing frames (rule) |
|---|---|---|---|---|---|---|
| hook | 1-30 | 38.0 | 141.8 | 2 % | 1.12 | none |
| clock | 31-50 | 29.6 | 66.1 | 20 % | 1.25 | 31(mean/p95), 34(mean/p95), 37(mean/p95), 40(mean/p95), 43(p95), 46(p95), 49(p95) |
| squeeze | 51-76 | 57.7 | 163.8 | 14 % | 0.94 | none |
| door | 77-118 | 28.8 | 89.9 | 26 % | 1.02 | 79(mean/p95), 82(mean/p95), 85(mean/p95), 88(mean/p95), 91(mean/p95), 94(p95), 97(p95), 100(p95), 103(p95), 106(p95), 109(p95), 112(p95), 115(p95) |
| approach | 119-152 | 29.5 | 87.9 | 22 % | 1.01 | 121(p95), 124(p95), 127(p95), 130(p95), 133(mean/p95), 136(mean/p95), 139(mean/p95), 142(mean/p95), 145(mean/p95), 148(mean/p95), 151(mean/p95) |
| hands | 153-174 | 44.4 | 142.1 | 9 % | 0.94 | none |
| face | 175-226 | 62.3 | 165.4 | 19 % | 0.91 | none |
| whisper | 227-284 | 71.7 | 202.1 | 19 % | 1.00 | none |
| eye | 285-296 | 101.2 | 171.6 | 2 % | 0.52 | 286(mean), 289(mean), 292(mean) |
