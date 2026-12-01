"""Jaga label UI Flow tetap dua bahasa (ID + EN).

Regex label hidup di dalam string JS, jadi yang diuji: ALIASES (data) dan
sumber fungsi (teks regex). Kalau salah satu bahasa hilang saat refactor,
test ini gagal sebelum UI-nya sempat rusak.

    python3 tests/test_ui_labels.py
"""

import inspect

from bits_affiliate import flow_image_stage as fis
from bits_affiliate import flow_stage as fs


def test_aliases_bilingual():
    assert {"Bahan", "Ingredients"} <= set(fs.ALIASES["Ingredients"])
    assert {"Upload media", "Unggah media"} <= set(fs.ALIASES["Upload media"])
    assert {"Mulai pembuatan", "Start generation"} <= set(fs.ALIASES["Start"])
    assert {"Image", "Gambar"} <= set(fs.ALIASES["Image"])


def _source(*fns):
    return "\n".join(inspect.getsource(f) for f in fns)


def test_image_stage_labels_bilingual():
    src = _source(fis._apply_image_settings) + fis.MENU_BY_SRC_JS + fis.PICK_QUALITY_JS
    for id_label, en_label in (
        ("opsi lainnya", "more options"),
        ("ukuran asli", "original size"),
    ):
        assert id_label in src, id_label
        assert en_label in src, en_label
    assert fis.IMAGE_MODEL == "Nano Banana Pro"


def test_flow_labels_bilingual():
    src = _source(
        fs._new_project,
        fs._ingredients_button_box,
        fs._upload,
        fs._attach,
        fs._apply_settings,
        fs._credit_state,
        fs._generate,
        fs._download_from_tile,
        fs._wait_render,
    )
    for id_label, en_label in (
        ("proyek baru", "new project"),
        ("unggah media", "upload media"),
        ("tambahkan bahan", "add ingredients"),
        ("mulai pembuatan", "start generation"),
        ("opsi lainnya", "more options"),
        ("ukuran asli", "original size"),
        ("rangkaian model", "model series"),
        ("Buat dengan", "Create with"),  # penanda logout saat render
    ):
        assert id_label in src, id_label
        assert en_label in src, en_label


def test_logout_text_bilingual():
    src = inspect.getsource(fs._wait_render)
    assert "Buat" in src and "Create" in src


def main():
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    gagal = 0
    for name, fn in tests:
        try:
            fn()
            print(f"ok    {name}")
        except Exception as e:
            gagal += 1
            print(f"FAIL  {name}: {type(e).__name__}: {e}")
    print(f"\n{len(tests) - gagal}/{len(tests)} lulus")
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())
