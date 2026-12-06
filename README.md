# Sunday 6 December 2026: 48 dated stories, 13 regions, 16 drawn scenes, map key, UTC strip, date check — F-16 down off Hormuz, Reko Diq 8 dead, Fujian tunnel 26

[![make.fun bounty](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206)
[![Live rank](https://make.fun/badge/news-image-20261206/didinska21/world-news-6-dec-2026/rank.svg)](https://make.fun/bounty/news-image-20261206)
[![Live reward](https://make.fun/badge/news-image-20261206/didinska21/world-news-6-dec-2026/reward.svg)](https://make.fun/bounty/news-image-20261206)

An original illustrated digest for **Sunday 6 December 2026**: 48 numbered stories, 16 drawn lead scenes and 13 colour-coded regions in one 1024 × 1024 PNG. The first scene shows the reported F-16 incident and drone-boat rescue off Hormuz. A schematic map, complete region key and six UTC reading slots support navigation.

![The world in one day — Sunday 6 December 2026](entry.png)

## Source and date disclosure

This image transcribes the **user-supplied digest**, with cutoff approximately **05:30 UTC on 6 December 2026**. Original reports were **not directly opened**. First-publication dates are as the named dated digests report them, **not independently verified**. The image is an attributed digest, not a claim of independent reporting or fact-checking. No source links or timestamps have been invented.

The supplied digest names Apprised Daily Digest, SimpleLife Daily News, Jist Feed, mins.news, The Germany Eye, ewsinsurance Global News, AI News Breaking, NC Airways Strategic Dispatch, PiQ Markets, Hindustan Times and Australian news digests. Each story's `source` in `stories.json` preserves the outlet or digest attribution supplied in the task; where that attribution names an original outlet, it does not imply we opened it. Sources without supplied article URLs have no article URLs here. `first_report_date: "2026-12-06"` records the digest's claim, not an independently checked publication date. A December report can describe an earlier event: the China satellite-interception item explicitly describes a **late-October test**.

The UTC strip is a set of **reading slots only**, not event times or publication timestamps. The map is schematic; region assignments follow the task's editorial taxonomy (including Finland in WE).

## Run

Node 22.23.4 is the grader's runtime; the program uses Node standard-library modules only. It copies the committed image without network access. Python and Pillow are only needed to rebuild the artwork.

```sh
MAKEFUN_OUTPUT_DIR=out1 node main.ts
MAKEFUN_OUTPUT_DIR=out2 node main.ts
sha256sum entry.png out1/entry.png out2/entry.png
cmp out1/entry.png out2/entry.png
```

The default destination is `/output/entry.png`. The runner writes gate-limit diagnostics to stderr if the image exceeds the kit's limits.

## Build and audit

`draw_frontpage.py` is authored fresh for this entry. It draws all 16 scenes from geometric primitives at 3072 × 3072, measures every text box with the actual DejaVu font, then downsamples to 1024 × 1024. `stories.json` is the complete numbered source ledger. Build with Python 3, Pillow 10.2 and the installed DejaVu fonts:

```sh
python3 draw_frontpage.py
```

The build checks story IDs, date fields, scene count, region coverage, text bounds and PNG decoding. Its machine-readable measurements are recorded in `text-audit.json`; the human and runtime checks are documented in `VERIFICATION.md`. The 300px preview is `preview-300.png`.

## Verified artifacts and viewing size

The audited PNG is **675,494 bytes**, below the 1,048,576-byte cap. It decodes as a whole 1024 × 1024 RGB PNG. SHA-256:

```text
19db4998c9bfdeedc438f8aadc47b71a37ea980cf95c08775f6fcdd844a8a9d5
```

Two executions using **Node 22.23.5** produced exactly these bytes. The independent `verify_entry.py` reopens the PNG, verifies every PNG chunk CRC, remeasures all **271 text boxes**, checks all 48 story labels and source attributions, and confirms zero overflow, clipping, overlapping text bounds or missing glyphs. Run it with:

```sh
python3 verify_entry.py
```

I inspected the final full-size image and the actual 300 × 300 preview. **At 300px the date, main Hormuz headline and leading scenes are clear; the briefs, sources and footer require full resolution.** The smallest type is 6.5px at the original 1024px width, about 1.9px after reduction. All 48 items cannot honestly be called readable at 300px. No garbled text or missing-glyph boxes were seen. All scenes are schematic illustrations, not photographs or reconstructions verified against original reporting.

The first README draft is preserved in commit `bcf6c6c`; this later revision adds the measured output and the viewing-size limitation. The runner and renderer also received substantive edits in separate assistant messages. The kit is installed here under `../news-image-20261206-kit/news-image-20261206-kit/`. See `VERIFICATION.md` for the exact commands and checks. Transcript bundling and submission are left to the parent session; this repository contains no invented transcripts.

MIT licensed. The public wallet claim in `.makefun/owner.json` is an address only.
