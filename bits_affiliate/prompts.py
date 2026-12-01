"""Prompt storyboard Flow (image) + video Flow — templat + blok durasi.

Dua templat (produk saja, produk+model) + `SPEC` per durasi, disusun oleh
`render_prompt()` — hasil render dijaga byte-identik oleh
tests/test_prompt_render.py. Menambah durasi = menambah satu entri `SPEC`,
bukan menyalin berkas.
"""

from __future__ import annotations

# ── Blok spesifikasi video (beda per durasi) ────────────────────────────────
# {detik}, {kata}, {pola}, {batas}, {produk} diisi oleh _nilai().
SPEC = {
    13: "Final Google Flow video must be exactly 13 seconds, vertical 9:16, 720×1280, with six timed beats:\n- 00:00–00:02 Hook\n- 00:02–00:04 Feature\n- 00:04–00:06.5 Demo or neutral product presentation\n- 00:06.5–00:08.5 Supported benefit or neutral product presentation\n- 00:08.5–00:11 Product detail/value without price or comparison claim\n- 00:11–00:13 Closing hero hold\n\nAdapt beat content to visible evidence. Keep six beats and timing even if a beat uses neutral {produk}presentation. Hard cuts only; no transition effects.\n\nVoice-over must be natural Indonesian and evidence-based, and it MUST finish inside the beat it belongs to. A clipped final word makes the video unusable, so stay within the per-beat word budget below:\n- Hook (00:00–00:02): 4 words maximum\n- Feature (00:02–00:04): 4 words maximum\n- Demo (00:04–00:06.5): 5 words maximum\n- Benefit (00:06.5–00:08.5): 4 words maximum\n- Product detail (00:08.5–00:11): 5 words maximum\n- Closing (00:11–00:13): 4 words maximum\nTotal across all six beats: 26 words maximum, never more. Keep the last 0.35 seconds silent — the final spoken word must end by 00:12.65. Write every line as one complete short sentence; when in doubt, use fewer words. No music, captions, subtitles, or CTA.",
    10: "Final Google Flow video must be exactly 10 seconds, vertical 9:16, 720×1280, with six timed beats:\n- 00:00–00:01.5 Hook\n- 00:01.5–00:03.0 Feature\n- 00:03.0–00:04.5 Demo or neutral product presentation\n- 00:04.5–00:06.5 Supported benefit or neutral product presentation\n- 00:06.5–00:08.0 Product detail/value without price or comparison claim\n- 00:08.0–00:10.0 Closing hero hold\n\nAdapt beat content to visible evidence. Keep six beats and timing even if a beat uses neutral {produk}presentation. Hard cuts only; no transition effects.\n\nVoice-over must be natural Indonesian and evidence-based, and it MUST finish inside the beat it belongs to. A clipped final word makes the video unusable, so stay within the per-beat word budget below:\n- Hook (00:00–00:01.5): 3 words maximum\n- Feature (00:01.5–00:03.0): 3 words maximum\n- Demo (00:03.0–00:04.5): 3 words maximum\n- Benefit (00:04.5–00:06.5): 4 words maximum\n- Product detail (00:06.5–00:08.0): 3 words maximum\n- Closing (00:08.0–00:10.0): 4 words maximum\nTotal across all six beats: 20 words maximum, never more. Keep the last 0.35 seconds silent — the final spoken word must end by 00:09.65. Write every line as one complete short sentence; when in doubt, use fewer words. No music, captions, subtitles, or CTA.",
}

# Angka anggaran kata per durasi. Dipakai juga oleh _nilai().
ANGGARAN = {
    13: {"kata": 26, "pola": "4/4/5/4/5/4", "batas": "00:12.65"},
    10: {"kata": 20, "pola": "3/3/3/4/3/4", "batas": "00:09.65"},
}


# ── Prompt stage image (Flow, Nano Banana Pro) ──────────────────────────────
_RULES = """Treat the uploaded product image as the single source of truth for product identity: exact shape, proportions, colors, pattern, material, texture, label, logo, stitching and hardware. Do not redraw, restyle or reinterpret any detail. Ignore marketplace UI, prices, ratings, seller badges and buttons. Never invent specifications, performance, safety, durability, certification, health effects or superiority. No CTA, prices, discounts, urgency, platform logos or marketplace graphics. No on-screen advertising text, no captions, no doodles or arrows.
"""

_MODEL_RULES = """The uploaded model image is the source of truth for the person's identity and presentation. Preserve the face, hairstyle, skin tone and body proportions exactly; never beautify, morph, age or replace. For wearable products show the product exactly as sold: true cut, sleeve length, hem length, neckline and fit. Never add substitute garments over the product's as-sold cut. Resolve one wardrobe plan (outfit, headwear, hairstyle, footwear) and keep it identical in every panel. Describe what is worn positively; never enumerate removed garments or mention removing a hijab. If the reference conflicts with an accurate display, change the styling instead of hiding the product.
"""

_IMG_BODY = """Create ONE advertising storyboard sheet: a landscape 16:9 canvas with six chronological panels in a 3-column x 2-row grid and a small production note under each panel (scene number, camera, action, lighting). Each panel shows a cinematic photographic scene, distinct composition, consistent product identity{model_clause}. Panels follow six beats: hook, feature, demo or neutral product presentation, supported benefit or neutral presentation, product detail without price, closing hero hold.

Style: premium e-commerce product photography, clean and realistic, natural light, sharp detail, consistent palette across panels. The storyboard sheet is a reference, not a frame to appear in the final video. No text overlays beyond the small production notes; no collage of products, no extra products or extra people.
"""


def _model_clause(kind: str) -> str:
    if kind == "product+model":
        return (
            " and a consistent adult model whose face, hairstyle and locked wardrobe "
            "are identical in every panel where they appear"
        )
    return ""


def render_image_prompt(kind: str) -> str:
    """Prompt for the Flow IMAGE stage that builds the storyboard sheet."""
    if kind not in ("product-only", "product+model"):
        raise ValueError(f"kind tidak dikenal: {kind!r}")
    rules = _RULES + (_MODEL_RULES if kind == "product+model" else "")
    return rules + "\n" + _IMG_BODY.replace("{model_clause}", _model_clause(kind))


# ── Prompt stage video (Flow, Omni 1.2 Flash) ───────────────────────────────
_FLOW_HEAD = """Use the uploaded storyboard sheet ONLY as a guide to the six shot concepts, visual continuity and product identity. Rebuild six NEW live-action shots; never display the storyboard sheet itself. Reproduce the exact product from the uploaded product reference in every shot; do not invent details that are unclear. """

_FLOW_MODEL = """Preserve the model's identity and the locked wardrobe (outfit, headwear, hairstyle, footwear) in every shot where the model appears; keep the product's as-sold cut visible. """

_FLOW_BEATS = """Output exactly {detik} seconds, vertical 9:16, 720x1280, with these beats:
- 00:00-00:02 Hook
- 00:02-00:04 Feature
- 00:04-00:06.5 Demo or neutral product presentation
- 00:06.5-00:08.5 Supported benefit or neutral product presentation
- 00:08.5-00:11 Product detail/value without price or comparison claim
- 00:11-00:13 Closing hero hold
"""

_FLOW_10 = """Output exactly 10 seconds, vertical 9:16, 720x1280, with these beats:
- 00:00-00:01.5 Hook
- 00:01.5-00:03.0 Feature
- 00:03.0-00:04.5 Demo or neutral product presentation
- 00:04.5-00:06.5 Supported benefit or neutral product presentation
- 00:06.5-00:08.0 Product detail/value without price or comparison claim
- 00:08.0-00:10.0 Closing hero hold
"""

_FLOW_TAIL = """Hard cuts only, no transitions. Natural Indonesian voice-over only where it fits the beat ({kata} words maximum in total), evidence-based, ending before {batas}. No music, captions, subtitles, on-screen text, CTA, prices, discounts, platform logos or unsupported claims. End with a negative line: no storyboard sheet, no collage or split-screen, no extra products or people, no invented text or claims."""


def render_flow_prompt(kind: str, detik: int) -> str:
    """Deterministic Google Flow video prompt for `kind` + duration."""
    if kind not in ("product-only", "product+model"):
        raise ValueError(f"kind tidak dikenal: {kind!r}")
    if detik not in SPEC:
        raise ValueError(f"durasi tidak didukung: {detik} (pilih {sorted(SPEC)})")
    v = {"detik": detik, **ANGGARAN[detik]}
    beats = _FLOW_BEATS.format(**v) if detik == 13 else _FLOW_10
    parts = [_FLOW_HEAD]
    if kind == "product+model":
        parts.append(_FLOW_MODEL)
    parts.append(beats)
    parts.append(_FLOW_TAIL.format(**v))
    return "\n".join(parts).strip()


def render_prompt(kind: str, detik: int) -> str:
    """Alias kompatibilitas untuk render_flow_prompt()."""
    return render_flow_prompt(kind, detik)
