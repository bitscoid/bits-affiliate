"""Stage 1 (Flow): build the storyboard image with Flow's Image mode.

Flow Image uses Nano Banana Pro and costs 0 credits, so account rotation here
is only about daily image quota — never about money. The downloaded sheet
becomes assets/STORYBOARD.jpeg, which the video stage then uploads together
with the deterministic Flow prompt.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import time

from . import flow_cdp as fc
from . import flow_stage as fs

IMAGE_MODEL = "Nano Banana Pro"
ASPECT = "16:9"
OUTPUTS = 1

UPLOAD_LABEL = re.compile(r"\.(jpe?g|png|webp|heic)$", re.IGNORECASE)

TITLES_JS = """
(() => [...document.querySelectorAll('.asset-item-container .asset-title')]
  .map((e) => (e.innerText || '').trim())
  .filter(Boolean))()
"""

ATTACH_TITLE_JS = """
(() => {
  const title = %s;
  const rows = [...document.querySelectorAll('.asset-item-container')];
  const row = rows.find((r) => {
    const t = r.querySelector('.asset-title');
    return t && (t.innerText || '').trim() === title;
  });
  if (!row) return 'no asset';
  const target = row.querySelector('.asset-thumbnail')
    || row.querySelector('img') || row;
  target.click();
  return 'clicked';
})()
"""

TILES_JS = """
(() => {
  const out = [];
  for (const cont of document.querySelectorAll('flow-grid-tile-container')) {
    const img = cont.querySelector('img');
    if (!img || !img.src || img.naturalWidth === 0) continue;
    const row = cont.closest('.tile-row') || cont;
    out.push({
      src: img.src,
      label: (cont.getAttribute('aria-label') || '').trim(),
      pct: /(\\d+)\\s*%/.test(row.innerText || '')
    });
  }
  return JSON.stringify(out);
})()
"""

MENU_BY_SRC_JS = """
(() => {
  const src = %s;
  const img = [...document.images].find((i) => (i.src || '') === src);
  if (!img) return JSON.stringify({err: 'tile tidak ada'});
  const tile = img.closest(
    'flow-grid-tile-container,[class*=tile],[class*=card]') || img;
  const btn = [...tile.querySelectorAll('button')]
    .find((e) => /opsi lainnya|more options/i
      .test(e.getAttribute('aria-label') || ''));
  if (!btn) return JSON.stringify({err: 'tombol menu tidak ada'});
  btn.click();
  return 'open';
})()
"""

DOWNLOAD_ITEM_JS = """
(() => {
  const items = [...document.querySelectorAll(
      '[role="menuitem"],.mat-mdc-menu-item')]
    .filter((e) => e.offsetParent && /download|unduh/i.test(e.innerText || ''));
  if (!items.length) return 'no download item';
  items[0].click();
  return 'clicked';
})()
"""

PICK_QUALITY_JS = """
(() => {
  const items = [...document.querySelectorAll(
      '[role="menuitem"],.mat-mdc-menu-item,button')]
    .filter((e) => e.offsetParent)
    .map((e) => ({el: e, text: (e.innerText || '').replace(/\\s+/g, ' ').trim()}));
  const hit = items.find((i) => /^1K\\b/i.test(i.text)
    || /original size|ukuran asli/i.test(i.text));
  if (!hit) return null;
  hit.el.click();
  return hit.text.slice(0, 40);
})()
"""


async def _apply_image_settings(c):
    """Image, 16:9, x1, Nano Banana Pro. Image generations cost 0 credits."""
    row = await fs._open_settings(c)
    await fs._click(c, "Image", wait=3)
    await fs._click(c, ASPECT, wait=3)
    await fs._click(c, f"x{OUTPUTS}", wait=3)
    await c.eval(r"""
    (() => {
      const b = [...document.querySelectorAll('button')].find((e) =>
        /rangkaian model|model series|pilih model|select model/i
          .test(e.getAttribute('aria-label') || ''))
        || [...document.querySelectorAll('button')].find((e) =>
             /arrow_drop_down/.test(e.innerText || '')
             && /(Omni|Veo|Nano)/.test(e.innerText || ''));
      if (b) b.click();
      return true;
    })()
    """)
    await asyncio.sleep(2)
    await fs._click(c, IMAGE_MODEL, menu=True)
    await asyncio.sleep(2)
    cost = await c.eval(
        "(document.querySelector('.credit-cost-label') || {}).innerText || ''"
    )
    await fs._press_escape(c)
    await asyncio.sleep(2)
    chip = await c.eval(
        "(document.querySelector('.settings-trigger-button') || {}).innerText || ''"
    )
    return {"row": row, "cost": cost, "chip": (chip or "").replace("\n", " ")}


async def _open_library(c):
    if await c.eval("document.querySelectorAll('.asset-item-container').length"):
        return
    box = await fs._ingredients_button_box(c)
    if not box:
        raise fs.FlowSetupError("tombol bahan tidak ditemukan")
    await c.tap(*box)
    for _ in range(10):
        await asyncio.sleep(2)
        if await c.eval("document.querySelectorAll('.asset-item-container').length"):
            return
    raise fs.FlowSetupError("library bahan tidak terbuka")


async def _await_title(c, filename, timeout=45):
    for _ in range(timeout):
        if filename in (await c.eval(TITLES_JS)):
            return filename
        await asyncio.sleep(1)
    raise fs.FlowSetupError(f"aset {filename} tidak muncul setelah upload")


async def _attach_title(c, filename):
    """Click the library row whose title == filename until a chip lands."""
    await _open_library(c)
    before = await fs._chip_bar_count(c)
    for _ in range(8):
        clicked = await c.eval(ATTACH_TITLE_JS % json.dumps(filename))
        if clicked != "clicked":
            raise fs.FlowSetupError(f"aset {filename} tidak ada di library")
        for _ in range(5):
            await asyncio.sleep(2)
            if await fs._chip_bar_count(c) > before:
                return
    raise fs.FlowSetupError(f"chip tidak bertambah setelah {filename} ditempel")


async def _tiles(c):
    return json.loads(await c.eval(TILES_JS))


async def _wait_image_tile(c, before, timeout=900, interval=4):
    """Wait for a finished image tile that is not an upload and not in progress."""
    seen = set(before)
    candidate = None
    stable = 0
    elapsed = 0
    while elapsed < timeout:
        fresh = [
            t
            for t in await _tiles(c)
            if t["src"] not in seen
            and not UPLOAD_LABEL.search(t["label"])
            and not t["pct"]
        ]
        if fresh:
            if candidate and fresh[0]["src"] == candidate["src"]:
                stable += 1
            else:
                candidate, stable = fresh[0], 0
            if stable >= 2:
                return candidate
        else:
            candidate, stable = None, 0
        url = await c.eval("location.href") or ""
        if "/about" in url:
            raise SystemExit(
                "sesi Flow logout di tengah render. Login ulang: bits-login <email>"
            )
        await asyncio.sleep(interval)
        elapsed += interval
    raise SystemExit(f"render image tidak selesai dalam {timeout}s")


async def _download_image(c, downloads_dir, out_path, tile, before, timeout=240):
    await fs._press_escape(c)
    await asyncio.sleep(1)
    opened = await c.eval(MENU_BY_SRC_JS % json.dumps(tile["src"]))
    if opened != "open":
        res = (
            json.loads(opened)
            if isinstance(opened, str) and opened.startswith("{")
            else {"err": opened}
        )
        raise SystemExit(f"menu tile tidak terbuka: {res}")
    await asyncio.sleep(2)
    clicked = await c.eval(DOWNLOAD_ITEM_JS)
    if clicked != "clicked":
        raise SystemExit(f"item Download tidak ada di menu tile: {clicked}")
    picked = None
    for _ in range(10):
        await asyncio.sleep(2)
        picked = await c.eval(PICK_QUALITY_JS)
        if picked:
            break
    if not picked:
        raise SystemExit("kualitas 1K/original size tidak ada di submenu Download")
    src = await fs._await_new_file(downloads_dir, before, timeout)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    shutil.move(src, out_path)
    return {
        "via": "menu tile -> Download -> 1K original",
        "picked": picked,
        "bytes": os.path.getsize(out_path),
    }


def _image_size(path):
    try:
        from PIL import Image

        with Image.open(path) as im:
            return im.size
    except Exception:  # noqa: BLE001 — ukuran hanya metadata
        return (None, None)


def run_stage(
    account,
    images,
    prompt,
    out_dir,
    timeout=900,
    visible=True,
    downloads_dir=None,
    aspect=ASPECT,
):
    """Generate the storyboard image in Flow, save it as STORYBOARD.jpeg."""
    port = fc.port_for(account)
    downloads_dir = downloads_dir or os.path.join(fc.HOME, "downloads")
    os.makedirs(downloads_dir, exist_ok=True)
    storyboard = os.path.join(out_dir, "assets", "STORYBOARD.jpeg")

    fc.stop_chrome(port)
    time.sleep(1)
    fc.ensure_chrome(account, port, headless=not visible)

    async def body(r):
        project = await r.call(lambda conn: fs._new_project(conn), attempts=4)
        fs.log(f"project: {project}")
        settings = await r.call(lambda conn: _apply_image_settings(conn), attempts=4)
        fs.log(f"image setelan: {settings['chip']}")
        for path in images:
            fs.log(f"upload bahan: {os.path.basename(path)}")
            await r.call(lambda conn, p=path: fs._upload(conn, p), attempts=4)
            await r.call(
                lambda conn, p=path: _await_title(conn, os.path.basename(p)),
                attempts=4,
            )
        fs.log(f"tulis prompt ({len(prompt)} char)")
        await r.call(lambda conn: fs._type_prompt(conn, prompt), attempts=4)
        for path in images:
            name = os.path.basename(path)
            await r.call(lambda conn, n=name: _attach_title(conn, n), attempts=4)
        chips = await r.call(lambda conn: fs._chip_bar_count(conn), attempts=4)
        if chips != len(images):
            raise fs.FlowSetupError(
                f"chip {chips} != {len(images)} bahan — jangan generate"
            )
        await r.call(lambda conn: fs._press_escape(conn), attempts=4)

        before = [t["src"] for t in await r.call(lambda conn: _tiles(conn), attempts=4)]
        fs.log("klik Mulai pembuatan (image, 0 kredit)")
        await r.call(
            lambda conn: fs._generate(conn, settings.get("cost", "")), attempts=4
        )
        tile = await r.call(
            lambda conn: _wait_image_tile(conn, before, timeout), attempts=10
        )
        fs.log(f"tile image muncul: {tile['label'][:40]!r}")

        before_files = set(os.listdir(downloads_dir))

        async def dl(conn):
            return await _download_image(
                conn, downloads_dir, storyboard, tile, before_files
            )

        info = await r.call(dl, attempts=3)
        w, h = _image_size(storyboard)
        return {
            "project": project,
            "settings": settings,
            "images_attached": len(images),
            "prompt_chars": len(prompt),
            "storyboard": {"path": storyboard, "w": w, "h": h, "bytes": info["bytes"]},
            "download": info,
        }

    try:
        return fc.run_resilient(body, port)
    finally:
        fc.stop_chrome(port)
