# Verification — Sunday 6 December 2026

## Committed image

| Check | Result |
|---|---|
| Format / decoded size / colour | Whole PNG / 1024 × 1024 / RGB |
| Bytes | 675,494 (cap 1,048,576; 373,082 bytes spare) |
| SHA-256 | `19db4998c9bfdeedc438f8aadc47b71a37ea980cf95c08775f6fcdd844a8a9d5` |
| Rendering | Original geometric artwork, 3072 × 3072, downsampled with Lanczos |
| Build environment | Python 3.12.3; Pillow 10.2.0; installed DejaVu Sans / Sans Bold / Serif Bold |
| Grader runtime | Node 22.23.4; compatibility runs completed using Node 22.23.5 |
| Runtime dependencies | Node standard library only; committed PNG; no Python, fonts or network |

`draw_frontpage.py` and `verify_entry.py` both reopen the PNG with Pillow. `verify_entry.py` also walks all **13 PNG chunks**, verifies each CRC, checks IEND and rejects trailing bytes. The preview decodes at exactly 300 × 300.

## Complete content and typography audit

The machine-readable `text-audit.json` records **every one of the 271 text boxes**, including its full text, line breaks, font filename, chosen point-equivalent pixel size, allocated rectangle and actual glyph-ink bounds. It uses the actual installed TrueType fonts at 3× size and `FreeTypeFont.getbbox`. The independent verifier reloads those fonts and recomputes each line's bounds; it also verifies wrapping preserved every word.

- **48 story IDs, 1–48, exactly once each** in the image's numbered-label ledger and source JSON.
- **16 illustrated leads + 32 briefs.** Each lead has its own scene, headline, deck and source. Each brief has a headline, detail line, number, region chip and source.
- **13 region keys**, all represented by at least one story. Coverage totals sum to 48.
- **48/48 first_report_date values are `2026-12-06`.** Python's calendar confirms 6 December 2026 is Sunday. These are digest-reported dates, not independently verified publication dates.
- **48/48 source names** appear within the corresponding story's image text boxes as well as `stories.json`.
- **0 text overflows; 0 clipped text boxes; 0 overlapping text-ink bounding rectangles.** Placement rounding tolerance is one supersampled pixel (one third of a final pixel).
- **0 missing glyphs**, checking 160 distinct font/character pairs against the fonts' missing-glyph masks.
- **Smallest type: 6.5px at 1024px width.** All text fits at native resolution; fitting is not a claim that every detail remains readable when reduced.
- The prominent date, counts line, complete disclosure footer and six **00 / 04 / 08 / 12 / 16 / 20 UTC reading slots** are present. The strip explicitly says the slots make no event-time claims.

| Region | NA | CC | SA | WE | EE | ME | NF | AF | SI | EA | SE | OC | GL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Stories | 11 | 1 | 1 | 6 | 6 | 7 | 1 | 1 | 6 | 2 | 2 | 3 | 1 |

Scene order is Hormuz jet / rescue boat; Reko Diq mine; Fujian truck / tunnel fire; prison yard; Gaza tents / rain; Ukraine memorial crosses; Lebanon street protest; satellite / missile / Earth; Arizona fab / cranes; Gambia voters / marble drums; chip / 10-Q / falling chart; Tver plant / drones; RBI / rate arrow; NSW surfboard / fin; MI6 / circuits; Venezuela convoy / crowd. The largest, most action-dense lead is the Hormuz scene in the top-left position.

## Node 22 determinism

Executed in the repository:

```sh
npx -y node@22.23.5 --version
MAKEFUN_OUTPUT_DIR=out1 npx -y node@22.23.5 main.ts
MAKEFUN_OUTPUT_DIR=out2 npx -y node@22.23.5 main.ts
sha256sum entry.png out1/entry.png out2/entry.png
cmp out1/entry.png out2/entry.png
cmp entry.png out1/entry.png
```

Version output was **v22.23.5**. Both executions exited 0; all three hashes equal the committed-image hash above, and both `cmp` commands exited 0. The runner created both output directories and copied the image without modification. No image-cap warnings occurred. The surrounding npx environment printed its `UNDICI-EHPA` experimental proxy-agent warning; it did not change the bytes or exit status. The entrypoint itself imports only `node:fs` and `node:path` and makes no network calls.

Rebuild and recheck:

```sh
python3 draw_frontpage.py
python3 verify_entry.py
git diff --check
```

The independent verifier returned PASS with the counts above; `git diff --check` passed.

## Visual inspection and provenance limits

The actual PNG and its actual 300 × 300 preview were opened and visually inspected. At full size the numbered panels and four brief columns are orderly, with no garbled text or missing-glyph boxes. The 300px view preserves the date, main Hormuz headline and leading illustrations. **Briefs, source lines and the footer are too small to read reliably at 300px; full resolution is required for those details.** This limitation is also disclosed in the README.

All artwork is drawn fresh from geometric primitives. No starter `entry.png`, photograph, downloaded image or other entry's artwork/code was used. Original news reports were **not opened**; the source ledger follows the supplied dated digest, with cutoff approximately 05:30 UTC on 6 December 2026. Original first-publication dates and the news claims were **not independently verified**. No article links or event/publication timestamps were invented. Earlier events are not relabelled as happening today: the satellite-interception deck explicitly describes a late-October test reported by the digest.

## Final-commit kit check

The local kit is nested one level deeper than the original brief's shorthand path. The final-commit command is:

```sh
node /home/hatch/workspace/makefun/news-image-20261206-kit/news-image-20261206-kit/cli/makefun.mjs check --kit /home/hatch/workspace/makefun/news-image-20261206-kit/news-image-20261206-kit --repo /home/hatch/workspace/makefun/news-image-06-dec --transcripts /dev/null
```

Observed result: **4 passed, 1 failed, 2 skipped, 5 checked at submission**, exit status 1. The sole failure is the expected **`transcripts_present`** error because `/dev/null` is not a transcript upload. No other check failed. Competition opening, snapshot caps, MIT license and Node 22 entrypoint checks passed. Strategy-note and committed-secret checks skipped; public visibility, ownership, creation time, pushed commit and snapshot uniqueness are deferred to the server. This is an intake check, not a local image score or a passed transcript gate.

The CLI also notes that this supplied kit is **level 123** while the site reports **level 131**. The exact supplied-kit command above was used; the parent can obtain the current kit before bundling the real transcripts.

GitHub's API confirmed that the repository is **public**, was created **2026-12-06T05:33:48Z** (after the 00:00 UTC opening), uses default branch `main`, has homepage `https://make.fun/c/news-image-20261206` and topic `makefun`. The pushed branch SHA was compared with local HEAD. The README has distinct draft and revision commits: `bcf6c6c` and `d5d856a`.

`/dev/null` deliberately supplies no transcripts. The parent session must bundle the real complete harness transcripts before submission. No transcript files have been manufactured, and no make.fun submission is performed by this build.
