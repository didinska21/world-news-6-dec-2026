#!/usr/bin/env python3
"""Re-read the shipped artifacts and independently check the renderer's ledger."""

from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import struct
import zlib

from PIL import Image, ImageFont


ROOT = Path(__file__).resolve().parent
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def verify():
    stories = json.loads((ROOT / "stories.json").read_text())
    audit = json.loads((ROOT / "text-audit.json").read_text())
    payload = (ROOT / "entry.png").read_bytes()
    assert payload[:8] == b"\x89PNG\r\n\x1a\n"
    offset = 8
    chunks = []
    while offset < len(payload):
        size = struct.unpack_from(">I", payload, offset)[0]
        kind = payload[offset + 4:offset + 8]
        end = offset + 12 + size
        assert end <= len(payload), "Truncated PNG chunk"
        body = payload[offset + 8:end - 4]
        checksum = struct.unpack_from(">I", payload, end - 4)[0]
        assert zlib.crc32(kind + body) & 0xffffffff == checksum, kind
        chunks.append(kind.decode("ascii"))
        offset = end
        if kind == b"IEND":
            assert not body and offset == len(payload), "Trailing PNG bytes"
            break
    assert chunks[0] == "IHDR" and chunks[-1] == "IEND" and "IDAT" in chunks
    assert len(payload) <= 1048576
    assert sha256(payload).hexdigest() == audit["image"]["sha256"]
    assert len(payload) == audit["image"]["bytes"]
    with Image.open(ROOT / "entry.png") as picture:
        assert picture.format == "PNG" and picture.size == (1024, 1024)
        picture.verify()
    with Image.open(ROOT / "entry.png") as picture:
        picture.load()
        assert picture.mode == "RGB"
    with Image.open(ROOT / "preview-300.png") as preview:
        assert preview.size == (300, 300)
        preview.load()
    assert date(2026, 12, 6).strftime("%A") == "Sunday"
    assert len(stories) == 48
    assert Counter(s["id"] for s in stories) == Counter(range(1, 49))
    assert Counter(s["kind"] for s in stories) == {"lead": 16, "brief": 32}
    assert all(s["first_report_date"] == "2026-12-06" for s in stories)
    assert Counter(s["region"] for s in stories) == audit["regions"]
    assert set(audit["region_keys"]) == set(audit["regions"]) and len(audit["region_keys"]) == 13
    assert all(count >= 1 for count in audit["regions"].values())
    assert len(set(audit["scene_order"])) == 16 and audit["scene_order"][0] == "hormuz"
    assert audit["story_id_occurrences"] == {str(i): 1 for i in range(1, 49)}
    boxes = audit["boxes"]
    assert len(boxes) == audit["text_box_count"]
    assert len({box["label"] for box in boxes}) == len(boxes)
    face_cache = {}
    glyph_cache = set()
    ink_rectangles = []
    for box in boxes:
        assert box["fits"] and box["lines"]
        assert " ".join(box["text"].split()) == " ".join(" ".join(box["lines"]).split()), box["label"]
        x, y, width, height = box["box"]
        assert x >= 0 and y >= 0 and x + width <= 1024 and y + height <= 1024
        key = box["font"], round(box["font_size"] * 3)
        if key not in face_cache:
            face_cache[key] = ImageFont.truetype(str(FONT_DIR / key[0]), key[1])
        face = face_cache[key]
        assert len(box["lines"]) == len(box["ink_boxes"])
        for text, ink in zip(box["lines"], box["ink_boxes"]):
            b = face.getbbox(text)
            assert abs(ink[2] - ink[0] - (b[2] - b[0]) / 3) < 0.001
            assert abs(ink[3] - ink[1] - (b[3] - b[1]) / 3) < 0.001
            assert ink[0] >= x - 0.34 and ink[1] >= y - 0.34
            assert ink[2] <= x + width + 0.34 and ink[3] <= y + height + 0.34
            ink_rectangles.append((box["label"], ink))
        for char in set(box["text"]) - {" ", "\n"}:
            glyph_key = key[0], char
            if glyph_key in glyph_cache:
                continue
            mask = face.getmask(char)
            missing = face.getmask("\U0010ffff")
            assert (mask.size, bytes(mask)) != (missing.size, bytes(missing)), (box["label"], char)
            glyph_cache.add(glyph_key)
    intersections = []
    for index, (label, a) in enumerate(ink_rectangles):
        for other_label, b in ink_rectangles[index + 1:]:
            if label != other_label and min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5:
                intersections.append((label, other_label))
    assert not intersections, intersections
    for story in stories:
        prefix = f"story.{story['id']}."
        selected = [box for box in boxes if box["label"].startswith(prefix)]
        assert sum(box["label"] == prefix + "id" for box in selected) == 1
        assert any(story["source"] in box["text"] for box in selected)
    report = {
        "status": "PASS", "decoded_png": "1024x1024 RGB", "png_chunks_crc_verified": len(chunks),
        "bytes": len(payload), "sha256": sha256(payload).hexdigest(),
        "stories": 48, "scenes": 16, "regions": 13,
        "text_boxes_remeasured": len(boxes), "missing_glyphs": 0,
        "text_overflows": 0, "text_clipping": 0, "text_ink_intersections": 0,
        "distinct_font_character_pairs_checked": len(glyph_cache),
        "font_sha256": {name: sha256((FONT_DIR / name).read_bytes()).hexdigest()
                        for name in sorted({box["font"] for box in boxes})},
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    verify()
