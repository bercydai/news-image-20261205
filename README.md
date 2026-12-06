# The World Dispatch — Saturday, 5 December 2026

[![make.fun news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![Rank](https://make.fun/badge/news-image-20261205/bercydai/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![Reward](https://make.fun/badge/news-image-20261205/bercydai/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

Entry for the [make.fun `news-image-20261205` competition](https://make.fun/bounty/news-image-20261205): **"Sum up 5 December's world news in one image"**.

## Overview

- **`entry.png`** — Deterministic `1024×1024` PNG (`<= 1 MiB`) presenting 33 date-verified world news stories from Saturday, 5 December 2026 (3 illustrated hero stories, 10 illustrated grid cards, 20 single-line briefs, a flat tan-landmass world map with 13 numbered pins, a numbers strip, and a `DATE CHECK` exclusion box).
- **`main.py`** — Pure Python standard-library entrypoint that copies `entry.png` to `$MAKEFUN_OUTPUT_DIR/entry.png` (or `/output/entry.png`) with zero external dependencies or system font requirements.
- **`render.py`** & **`world_map_data.py`** — Full 2× (`2048×2048` → `1024×1024` LANCZOS) renderer with built-in layout, typography, story-count, map-pin, and determinism assertions.
