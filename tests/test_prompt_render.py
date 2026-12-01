"""Prompt tersusun benar: image storyboard (Flow) + video (Flow), 2 x 2 varian.

Yang diuji bukan cuma "ada teks", tapi angka yang mudah salah: durasi,
anggaran kata, batas akhir kalimat, dan frasa yang hanya boleh muncul di
salah satu varian.

    python3 tests/test_prompt_render.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bits_affiliate import flow_stage, prompts  # noqa: E402

lulus = 0


def ok(kondisi, nama):
    global lulus
    assert kondisi, nama
    lulus += 1


# ── keempat kombinasi bisa dirender ─────────────────────────────────────────
for kind in ("product-only", "product+model"):
    for detik in (13, 10):
        img = prompts.render_image_prompt(kind)
        flow = prompts.render_flow_prompt(kind, detik)
        ok(len(img) > 800, f"{kind}: prompt image utuh ({len(img)} char)")
        ok(len(flow) > 500, f"{kind} {detik}s: prompt video utuh ({len(flow)} char)")
        ok(img == prompts.render_image_prompt(kind), f"{kind}: image deterministik")
        ok(
            flow == prompts.render_flow_prompt(kind, detik),
            f"{kind} {detik}s: video deterministik",
        )

# ── image prompt: landscape 6 panel + aturan produk ─────────────────────────
img = prompts.render_image_prompt("product+model")
for frasa in (
    "storyboard sheet",
    "3-column x 2-row",
    "six chronological panels",
    "source of truth for product identity",
    "No on-screen advertising text",
):
    ok(frasa in img, f"image: wajib ada {frasa!r}")
ok("model" in img, "image model: klausa model ada")

# ── flow prompt: durasi & timing hadir persis ───────────────────────────────
t13 = prompts.render_flow_prompt("product-only", 13)
t10 = prompts.render_flow_prompt("product-only", 10)
ok("exactly 13 seconds" in t13, "13s: durasi tertulis")
ok("exactly 10 seconds" in t10, "10s: durasi tertulis")
ok("00:11-00:13" in t13, "13s: beat terakhir")
ok("00:08.0-00:10.0" in t10, "10s: beat terakhir")
ok("13 seconds" not in t10, "10s: tidak menyebut 13 dtk")
ok("10 seconds" not in t13, "13s: tidak menyebut 10 dtk")

# ── anggaran kata: hard limit yang pernah bikin kata terpotong ──────────────
ok("26 words maximum" in t13, "13s: total 26 kata")
ok("20 words maximum" in t10, "10s: total 20 kata")
ok("00:12.65" in t13, "13s: VO berhenti 00:12.65 (0,35 dtk hening)")
ok("00:09.65" in t10, "10s: VO berhenti 00:09.65")

# ── larangan yang wajib ada di semua varian ────────────────────────────────
for kind in ("product-only", "product+model"):
    for detik in (13, 10):
        t = prompts.render_flow_prompt(kind, detik)
        for frasa in (
            "No music, captions, subtitles",
            "never display the storyboard sheet",
            "vertical 9:16, 720x1280",
        ):
            ok(frasa in t, f"{kind} {detik}s: wajib ada {frasa!r}")

# ── varian model: aturan identitas/wardrobe hanya di sana ──────────────────
m13 = prompts.render_flow_prompt("product+model", 13)
ok("Preserve the model's identity" in m13, "model: aturan identitas ada")
ok(
    "Preserve the model's identity" not in t13,
    "hanya-produk: tanpa aturan model",
)

# ── jenis/durasi tak dikenal ditolak ───────────────────────────────────────
for fn, arg, pesan in (
    (prompts.render_image_prompt, ("produk-saja",), "kind tidak dikenal"),
    (prompts.render_flow_prompt, ("produk-saja", 13), "kind tidak dikenal"),
    (prompts.render_flow_prompt, ("product-only", 15), "durasi tidak didukung"),
):
    try:
        fn(*arg)
        ok(False, f"{arg}: harus menolak")
    except ValueError as e:
        ok(pesan in str(e), f"{arg}: menolak dengan pesan jelas")

# ── flow_stage.SECONDS harus punya spec ────────────────────────────────────
ok(flow_stage.SECONDS in prompts.SPEC, f"default {flow_stage.SECONDS}s punya spec")
ok(set(prompts.SPEC) == set(prompts.ANGGARAN), "SPEC dan ANGGARAN sinkron")

print(f"{lulus}/{lulus} lulus")
