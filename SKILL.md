---
name: bits-affiliate
version: 4.0.0
author: BITS
license: MIT
description: >
  Affiliate video pipeline in two Flow stages: Google Flow Image (Nano Banana
  Pro) turns a product photo (and an optional model photo) into a storyboard
  sheet, then Google Flow Video (Omni 1.2 Flash) renders a 9:16 clip. Use when
  the user says "pakai bits-affiliate", "buatkan video dengan bahan <path>",
  mentions product.jpg / model.jpg, or asks for the affiliate video skill.
  Outputs: <out>/<slug>/assets/STORYBOARD.jpeg, FLOW.md, output/<slug>.mp4,
  output/publish.txt, sumber.json.
metadata:
  hermes:
    tags: [video, affiliates, google-flow, omni, nano-banana, storyboard, cdp]
    related_skills: [bits-flow, bits-hyperframes, bits-motion]
---

# bits-affiliate

Product photo (+ optional model photo) → Flow storyboard image → Flow 9:16
video. Everything runs in Google Flow over Chrome DevTools Protocol (CDP); a
signed-in Chrome profile is the only input.

```
[0] PROBE   → account + duration (0 credits; 13 s preferred, 10 s fallback)
[1] IMAGE   → assets/STORYBOARD.jpeg + FLOW.md  (Flow Image, 0 credits)
[2] VIDEO   → output/<slug>.mp4                 (Flow Video, 9:16 Omni 1.2 720p x1)
```

## Install

```bash
pip install -e <skill-dir>
```

Python ≥ 3.10, Google Chrome (`FLOW_CHROME=/path/to/chrome` to override),
`ffmpeg`/`ffprobe` on PATH. Console scripts: `bits-affiliate`, `bits-credits`,
`bits-login`, `bits-publish`, `bits-sources`.

## Usage

```bash
cd <workdir>                                  # results land here
bits-affiliate --product product.jpg [--model model.jpg]
```

Results go to `<cwd>/<slug>/`; `--out DIR` overrides. No static paths: the caller
chooses the working folder. (Instalasi BITS memanggilnya dengan `--out /root/Projects`.)
`BITS_PROJECTS=/some/root` menggeser root `bits-sources`.

| Flag | Meaning |
|---|---|
| `--product path` | product photo (**required**) |
| `--model path` | model photo → product+model storyboard |
| `--title "text"` | video title; empty = derived from the product filename |
| `--slug name` | output folder; default derived from the title |
| `--account email` | starting account (default: first registered) |
| `--seconds 10\|13` | force duration, skipping the auto probe |
| `--timeout 900` | per-stage wait budget in seconds; keep ≥ 900 |
| `--skip-storyboard` | reuse existing STORYBOARD.jpeg + FLOW.md |
| `--skip-flow` | stop after the storyboard (0 credits) |
| `--dry-run` | Flow stops right before spending credits |
| `--out DIR` | parent folder for results (default: current directory) |
| `--vnc` | visible Chrome on Xvfb `:99` + VNC (watch the run) |

Identify images **by content**, never by argument order. Files are validated by
magic bytes and converted to JPEG when needed. Prompt templates live in
`bits_affiliate/prompts.py`; the video duration block is `prompts.SPEC[seconds]` —
adding a duration = adding one `SPEC` entry.

## Output

```
<slug>/
  assets/STORYBOARD.jpeg  storyboard dari Flow Image
  FLOW.md                 prompt Flow video (deterministik)
  output/<slug>.mp4       video jadi — satu-satunya tempat mp4
  output/publish.txt      caption siap Buffer
  sumber.json             bahan & metadata (khas affiliate)
```

Folder hasil hanya berisi bentuk di atas: pipeline membaca bahan langsung dari
lokasinya, dan konversi berjalan di folder sementara.

- `publish.txt` — Buffer-ready caption (header `# ` lines + `=== TikTok`,
  `=== Instagram Reels`, `=== YouTube Shorts` blocks), written automatically
  on every exit. Description uses `script.txt` bila ada (pipeline ini tidak
  menulisnya — sediakan manual bila mau caption khusus), else fallback
  generik; tags from the detected theme, never prices or "contact us" CTA.
  `# STATUS` is honest: `BELUM-ADA-VIDEO` when the mp4 does not exist.
  Rewrite anytime: `bits-publish <slug> [--channel C] [--status S]
  [--out DIR] [--seconds N]` — `--out` default folder saat ini, `--seconds`
  default probe mp4.
- `sumber.json` — provenance written on every exit: `slug`, `waktu`, `berkas`,
  `perintah`, `exit`. `bits-sources bersihkan` reads it — never guess from
  folder names.

Cleanup is automatic: Chrome/Xvfb/x11vnc started by a run are stopped on every
exit path (`flow_cdp.cleanup_all` via `atexit`).

## Sources (WhatsApp attachments)

```bash
bits-sources status             # what is waiting, what is finished
bits-sources ambil [--dry-run]  # move new cache images into Sources
bits-sources bersihkan [--dry-run]  # empty Sources once a project finished
```

`bersihkan` refuses to run while no project has finished.

## Credits — one rule

Flow Image (Nano Banana Pro) costs **0 credits**. Only the video click
(**Mulai pembuatan / Start generation**) bills: 30 credits for 10 s, 48 for 13 s.
Probe, `--dry-run`, `--skip-flow` all cost 0.

Duration is **measured, never assumed** (caps vary per account tier): accounts
are walked richest-first, each cap is read from `~/.config/bits-affiliate/
caps.json` or probed (slider `max` + cost chip, before billing). 13 s wins
when an affordable account supports it, else the best 10 s account; the chosen
duration selects `prompts.SPEC[seconds]`. Locked regardless of duration:
Ingredients mode, 9:16, 720p, x1, Omni 1.2 Flash.

```bash
bits-credits 48          # which accounts can pay for one video? (exit 1 = none)
bits-login               # account status board
```

## Stage 1 — Flow Image (0 credits)

1. `https://flow.google.com/` → **New project** (`.mdc-fab`); `/about` or
   `/?pli=` = logged out → rotate.
2. Settings (`.settings-trigger-button`): **Image** → 16:9 → x1 →
   **Nano Banana Pro**. Image cost chip reads 0.
3. Upload `product.jpg` (+ `model.jpg`) in the ingredients panel via
   `Page.setInterceptFileChooserDialog` + `DOM.setFileInputFiles`.
4. Wait until the library row `.asset-item-container .asset-title` shows the
   **filename**, then paste the image prompt.
5. Attach each ingredient by clicking the row whose `.asset-title` equals the
   filename. Verify `.prompt-ingredient-bar flow-ingredient-chip` with `<img>`
   count == number of inputs **before** generating.
6. Click **Mulai pembuatan / Start generation**.
7. Poll tiles: a `flow-grid-tile-container` image whose `src` was absent before
   the click, no `%` in `.tile-row`, stable two polls. Upload tiles are labelled
   with the filename — ignore them.
8. Tile ⋮ **More options** → **Download** → **1K Original size** → move the
   stable file to `assets/STORYBOARD.jpeg`.

`FLOW.md` is written before this stage from
`prompts.render_flow_prompt(kind, seconds)` — deterministic, pure Python.

## Stage 2 — Flow Video

1. New project; Settings: Video → Ingredients → 9:16 → 720p → x1 →
   Omni 1.2 Flash.
2. Duration slider `input.mdc-slider__input`: raw value = seconds − 3. Read
   `max` first — cap below target → `FlowSetupError` → rotate (0 credits).
   Verify the chip shows the chosen duration.
3. Upload `STORYBOARD.jpeg`; attach by filename; paste `FLOW.md`.
4. Click **Mulai pembuatan / Start generation** — the ONLY credit-spending
   click. `prompt-warning-button` = cannot pay → switch accounts.
5. Poll (4 s) until the clip tile appears: a `/asb/` image taller than wide
   INSIDE a tile container (the prompt-bar chip also uses `/asb/`).
6. Tile ⋮ **More options** → **Download** → **720p** (skip 1080p/4K), move to
   `output/<slug>.mp4`.

All page calls go through the reconnecting CDP wrapper (`r.call`).

Pre-billing failures (settings/upload/attach/network) → rotate account, 0
credits. Render/download failure → hard stop (rotating would pay twice).

## Accounts & login

One account = one Chrome profile (`~/.config/bits-affiliate/profiles/<email>/`,
chmod 700) = one CDP port (`9500 + crc32(email) % 400`). Login once, manually,
through VNC:

```bash
bits-login                  # status of all accounts
bits-login --add <email>    # create profile + open login page
bits-login --done <email>   # verify session email (exit 1 on mismatch)
bits-login --check [-j N]   # headless probe, -j clamped to 4
```

One Chrome per profile at a time. `account_balance()` reads the avatar credit
panel (ID + EN) and powers auto account-switching.

## Testing

All offline, no Chrome:

```bash
python3 tests/test_check_credits.py   # ID/EN parsers + CLI contract
python3 tests/test_flow_duration.py   # adaptive duration: pick/parse/template
python3 tests/test_login_bench.py     # --add/--done/--check behavior
python3 tests/test_output_dir.py      # --out / skip flags
python3 tests/test_prompt_render.py   # image + video prompts match contract
python3 tests/test_publish.py         # publish.txt shape, tags, honest status
python3 tests/test_ui_labels.py       # UI labels exist in ID AND EN
```

`test_ui_labels` guards UI drift: labels used by code must have both language
variants.

## Pitfalls (all happened in the field)

- Headless is the default; `--vnc` only to watch a run. VNC credentials:
  `~/.config/bits-affiliate/vnc.passwd`.
- Flow rejects prompts that enumerate removed garments or mention hijab removal
  — "This generation might violate our policies", refund, wasted poll. The
  prompt builders keep positive-only wardrobe wording, modest framing, and no
  "barefoot"/body-part camera wording.
- Google's "We noticed some unusual activity" toast = bot detection on the
  CDP-driven session. It can force a Flow logout mid-render AFTER the video
  click — credits spent, no video, pipeline hard-stops. Recover by re-login,
  retry with another account, or wait; if it repeats on every account assume
  the block is per-IP and stop before burning credits.
- Snapshot the asset list **after** the library modal opens. Snapshotting before
  makes every inherited asset look new and attaches the wrong reference (this
  once produced a camisole crop instead of the product).
- Attach by `.asset-title == filename`, not by index or `src`: existing asset
  URLs can refresh mid-run and a `src` diff then points at an old asset.
- A real attachment chip is inside `.prompt-ingredient-bar` AND contains an
  `<img>`. The upload-progress chip (innerText `cancel`, no image) is NOT proof
  — the pipeline once paid for a prompt-only generation.
- Closing the library panel with Cancel can DISCARD the chip; Escape is safe.
- Flow's UI follows the profile language: stable classes + ID/EN aliases;
  add a language = add aliases.
- Storyboard must sit in `<proyek>/assets/STORYBOARD.jpeg`. A missing file makes
  the upload silently do nothing; both stages stop early with the real reason.
- Prompts sent to Flow must be English, even with Indonesian overlay text.

## File map

| File | Role |
|---|---|
| `bits_affiliate/pipeline.py` | orchestrator, CLI, account fallback, `sumber.json`, cleanup hook |
| `bits_affiliate/prompts.py` | storyboard image prompt + flow video prompt + `SPEC[seconds]` |
| `bits_affiliate/publish.py` | `publish.txt` builder (`publish_cli.py` = `bits-publish`) |
| `bits_affiliate/flow_image_stage.py` | stage 1: Image settings → upload → attach → render → download 1K |
| `bits_affiliate/flow_stage.py` | stage 2: settings → render → download, probe |
| `bits_affiliate/flow_cdp.py` | CDP transport, profiles, Chrome, VNC, `cleanup_all()` |
| `bits_affiliate/sources.py` | `bits-sources` inbox + cleanup |
| `bits_affiliate/check_credits.py` | credit balance reader (ID/EN) |
| `bits_affiliate/login_bench.py` | login workbench |
| `references/UI-FLOW.md` | UI selector reference (read when UI drifts) |
| `tests/test_*.py` | offline unit tests |
| `~/.config/bits-affiliate/caps.json` | cached probe: duration cap + cost per account |