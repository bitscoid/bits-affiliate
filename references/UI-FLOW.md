# Peta UI — Google Flow

Diselaraskan dengan kode: 1 Des 2026. Dokumen ini **tidak dibaca kode** — hanya
peta maintenance saat UI Google berubah. Sumber kebenaran:

- `bits_affiliate/flow_image_stage.py` — tahap storyboard (Image)
- `bits_affiliate/flow_stage.py` — tahap video

Kalau selector berubah: perbaiki kode dulu, baru perbarui tabel ini. Selector
memakai class/aria-label stabil; teks label bisa berubah bahasa (ID/EN).

## Halaman

| Halaman | URL | Penanda |
|---|---|---|
| Beranda | `/` | `.mdc-fab` atau tombol `Project baru` / `Proyek baru` / `New project` |
| Project | `/project/<uuid>` | `.settings-trigger-button` |
| Signed out | `/about` atau `/?pli=` | tidak ada `.mdc-fab` |

`/about` dipakai `flow_stage._new_project` dan `login_bench.probe_live` sebagai
tanda logout. Saat render, logout juga dideteksi dari teks
`Buat dengan Google Flow`. Dialog onboarding ditutup dulu (`_dismiss`).

## Panel setelan (klik `.settings-trigger-button`)

| Kontrol | Nilai |
|---|---|
| Mode | `Video` / `Gambar` (Image) |
| Sumber | `Bahan` (Ingredients) |
| Aspect | `3:4`, `16:9`, `9:16`, `1:1` |
| Model image | dropdown model series → **`Nano Banana Pro`** |
| Model video | dropdown model series → **`Omni 1.2 Flash`** |
| Resolusi video | `720p` |
| Durasi video | slider `input.mdc-slider__input`, nilai mentah = **detik − 3**; `max` = cap akun |
| Output | `x1` |
| Biaya | `.credit-cost-label` → `parse_cost()`; image = 0 kredit |

Alias terpusat di `ALIASES`: `Image` (`Gambar`), `Ingredients` (`Bahan`),
`Upload media` (`Unggah media`), `Nano Banana Pro`, `Start` (`Mulai pembuatan` /
`Start generation` / `Mulai`).

## Composer

| Elemen | Selector |
|---|---|
| Prompt | `[contenteditable="true"]` aria-label `what do you want to create` / `apa yang ingin anda buat` |
| Tombol bahan | `button` aria-label `/add ingredients\|tambahkan bahan\|bahan ke kotak/i` |
| Kirim | `button` aria-label `/mulai pembuatan\|start generation/i` |

`.prompt-warning-button` = kredit tidak cukup → berhenti sebelum generate.

## Panel bahan (modal library)

| Elemen | Selector |
|---|---|
| Menu upload | `.upload-text` atau teks `Upload media` / `Unggah media` |
| File chooser | `Page.setInterceptFileChooserDialog` → `Page.fileChooserOpened` → `DOM.setFileInputFiles(backendNodeId)` |
| Baris aset | `.asset-item-container` + `.asset-title` |
| Judul aset upload | `.asset-title` = **nama file**; hasil generate diberi judul lain |
| Tempel ke prompt | klik `.asset-thumbnail` di baris yang judulnya = nama file |
| Bukti menempel | chip `.prompt-ingredient-bar flow-ingredient-chip` ber-`<img>` |

Upload hanya menaruh berkas di library. Menempel = klik baris/thumbnail.
Panel ditutup dengan **Escape** (`Cancel` bisa membuang chip).

Penting: snapshot daftar aset harus diambil **setelah** modal terbuka; kalau
sebelum, semua aset warisan terlihat "baru" dan yang menempel aset salah.

## Hasil image (storyboard)

| Keadaan | Penanda |
|---|---|
| Tile hasil | `flow-grid-tile-container` dengan `img` `/asb/`; tile upload ber-`aria-label` nama file |
| Sedang render | teks persen (`%`) di `.tile-row` |
| Selesai | tile baru (src belum ada sebelum generate) tanpa persen, stabil 2 polling |
| Unduh | menu tile `⋮ More options` → `Download` → **`1K Original size`** (hindari 2K/4K berbayar) |

## Hasil video

| Keadaan | Penanda |
|---|---|
| Selesai | `img` `/asb/` dengan `naturalHeight > naturalWidth` (9:16) di dalam tile |
| Unduh | menu tile → `Download` → **`720p`** (fallback `Original size`) |
| File | tunggu file >100 KB dengan ukuran stabil 2 polling; **pindahkan** ke folder project |

## Yang tidak ada di DOM

- Flow: `<input type="file">` biasa — memakai file chooser native
  (`Page.setInterceptFileChooserDialog` + `DOM.setFileInputFiles`).

## Kode terkait

| Bagian | Fungsi |
|---|---|
| Image: setelan + biaya | `flow_image_stage._apply_image_settings` |
| Image: tunggu judul aset | `flow_image_stage._await_title` |
| Image: tempel bahan | `flow_image_stage._attach_title` |
| Image: tunggu tile + unduh 1K | `flow_image_stage._wait_image_tile`, `_download_image` |
| Video: setelan + durasi | `flow_stage._apply_settings`, `_set_duration` |
| Video: upload + tempel bahan | `flow_stage._upload`, `_attach` |
| Video: prompt + generate | `flow_stage._type_prompt`, `_generate` |
| Video: peringatan kredit | `flow_stage._credit_state` |
| Video: tunggu clip | `flow_stage._wait_render` |
| Video: unduh 720p | `flow_stage._download_from_tile` |
| Project baru / logout | `flow_stage._new_project` |
| Tutup dialog onboarding | `flow_stage._dismiss` |