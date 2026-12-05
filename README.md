# One page, one day — Friday 4 December 2026

[![make.fun](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/YA0King/makefun-news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/YA0King/makefun-news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

A single 1024×1024 poster summing up the world news of Friday 4 December
2026: Kyiv mourns 13 and is struck again, Papua riots kill 62, and Iran
claims three tankers hit mines in the Strait of Hormuz — plus 28 more
stories, a UTC timeline, a world map with numbered pins, and a DATE CHECK
box that keeps 3 December out.

## How it is built

`main.py` is pure Python 3 standard library (no PIL, no network). It
decodes the flat illustrations in `assets/`, draws the masthead, number
row, UTC timeline, 3 hero cards, 10 medium cards, the world map with
numbered pins, the ALSO list, the DATE CHECK box and the footer, and
writes a deterministic PNG to `$MAKEFUN_OUTPUT_DIR/entry.png`.

Run it:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```

## Verification

Every story was checked against original reporting from 4 December 2026
(UTC). See [VERIFICATION_1204.md](VERIFICATION_1204.md) for the full
account: 25 stories verified by opening the original article, 6 by
multi-outlet search cross-check, the weakest items named, and the
3 December events deliberately left out. The Hormuz tanker story is
labelled UNCONFIRMED on the poster — Iran's claim, no ships named,
no independent verification.

## Illustrations

All 13 card illustrations are flat illustrations made for this poster
(3 heroes + 10 mediums), one distinct scene per card, in a single
muted palette. No photographs are used.

## Licence

MIT — see [LICENSE](LICENSE).
