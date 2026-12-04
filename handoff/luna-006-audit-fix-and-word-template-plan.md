# TASK LUNA-006 - Perbaikan hasil audit + tool Word & preset template laporan

Repo: <workspace>
Ditulis oleh: Claude (audit read-only, 2026-12-04). Pelaksana: Luna.
Baca dulu: AGENTS.md, COORDINATION.md, 8 entri teratas STATUS.md, handoff/luna-005-independence-audit.md, tests/test_word_mcp_dialog.py.

## 0. Cara kerja (WAJIB)

1. Kerjakan fase berurutan F1 sampai F6. Setelah tiap fase: `npm test` dan `python -m py_compile bridge.py vscode_mcp.py word_mcp.py`. Jika gagal, perbaiki atau kembalikan perubahan fase itu sendiri (jangan pakai git reset/checkout/clean/stash). Jangan lanjut ke fase berikutnya sebelum hijau.
2. Klaim file di COORDINATION.md sebelum mengedit (ID: LUNA-006). Catat tiap fase di STATUS.md (entri baru paling atas, label PASS / PARTIAL / BLOCKED / LIVE TEST PENDING).
3. Perubahan kecil dan terarah. Tidak ada formatter massal. Tidak ada tebakan: apa pun bertanda [VERIFY] harus dicek (dokumentasi Word VBA, pengujian, atau baca kode) sebelum dipakai. Jika tidak bisa dipastikan, tulis sebagai gap di STATUS.md, jangan dikarang.
4. Jangan ubah prompt di gemini-extension/core/config.js. Prompt VS Code (2.814 karakter) dan Word (2.817 karakter) harus tetap identik dengan tmp/luna005-baseline/*-prompt.txt. Jika tool baru perlu masuk prompt Word, berhenti dan minta keputusan user.
5. Perubahan bridge.py hanya berlaku setelah rebuild bridge.exe dan restart bridge produksi. Itu GATE-A (butuh persetujuan eksplisit user). Perubahan word_mcp.py tidak butuh rebuild: cukup restart_mcp dari popup (uji live oleh user).
6. Jangan menyentuh E:\Work\Koding\snapgent-connector-main, port 17613/17614, tmp/luna005-* (retensi sampai user review), .git, logs/, config.json (kecuali F5-B7 dengan persetujuan).
7. Jangan commit tanpa persetujuan (GATE-C). Jangan git_add seluruh workspace.

### Gerbang yang menghentikan otomatisasi
- GATE-A: rebuild bridge.exe / vscode_mcp.exe dan restart produksi.
- GATE-B: keputusan kebijakan run_command (S2) dan nilai margin preset academic_id.
- GATE-C: git commit.
Saat bertemu gerbang: selesaikan semua yang bisa dikerjakan tanpa gerbang itu, tulis status BLOCKED di STATUS.md, lalu tanyakan user dengan satu pertanyaan ringkas. Jangan berhenti untuk hal lain.

## 1. Temuan audit (status verifikasi)

| ID | Tingkat | Temuan | Status |
|---|---|---|---|
| S1 | Tinggi | `_origin_allowed` di bridge.py menerima semua origin `chrome-extension://`; ekstensi lain bisa memakai bridge (termasuk run_command/write_file). ID ekstensi ini di log: `cknadhaknjackbgcchphbdgommjofich`. | Terverifikasi dari kode |
| S2 | Tinggi | `run_command` Windows = `cmd.exe /c <command>`, tanpa allowlist; `& | >` tetap ditafsirkan. | Terverifikasi |
| S3 | Sedang | `save_document`/`open_document` menerima path & ekstensi apa pun; `SaveAs2` bisa menimpa file tanpa konfirmasi. Lokasi di luar workspace SENGAJA diizinkan (dokumen user di E:\Work\Tugas). | Kode terverifikasi; perilaku timpa perlu dites |
| B1 | Sedang | Tabel kosong pada tes Gemini 13:08. Hipotesis: `data` tiba sebagai string JSON, `data[:r_count]` mengiterasi karakter -> sel berisi `[` dan `"`. Log bridge tidak mencatat argumen. | Hipotesis kuat, belum terbukti |
| B2 | Sedang | Setelah tabel 4x3, jumlah paragraf melonjak 5 -> 23 (log 13:21:43 -> 13:21:49): sel tabel dihitung paragraf, sehingga edit/delete_paragraph bisa salah sasaran. | Terverifikasi dari angka log |
| B3 | Sedang | Style dipakai dengan nama Inggris (`Heading 1`); di Word berbahasa Indonesia nama bawaan bisa berbeda. | Hipotesis, perlu uji |
| B4 | Sedang | `apply_patch` membaca `errors="replace"` lalu menulis ulang: file non-UTF-8 rusak diam-diam; di Windows LF bisa berubah jadi CRLF. `edit_file`/`write_file` (vscode_mcp.py baris 473-498) BELUM dibaca. | `errors="replace"` terverifikasi; LF->CRLF dari semantik Python, perlu tes |
| B5 | Rendah | guard.js `createScrollTracker`: `liveKeys` (Set biasa) menyimpan semua key, `forget()` tak pernah dipanggil -> elemen DOM terbuang tetap tertahan (WeakMap sia-sia). | Terverifikasi dari kode |
| B6 | Rendah | `FAST_TYPES` di background.js memuat `list_mcp_servers`, `get_servers`, `get_tools`, `capabilities` yang tak dikenal bridge; handler `server_changed` kode mati; komentar usang DeepSeek/Kimi. | Terverifikasi |
| B7 | Rendah | config.json menjalankan word_mcp via `python` (bergantung PATH). | Terverifikasi |
| W1 | Efisiensi | Gemini menulis dokumen per paragraf dengan pasangan format_selection + type_at_cursor: sekitar 30 panggilan / 6 menit (log 13:26-13:32). | Terverifikasi |
| W2 | Efisiensi | Tool berbasis Selection rentan balapan; log 13:32:21 menunjukkan koneksi kedua (nclients=2). | Terverifikasi |
| H1 | Kebersihan | 19 file modified + 4 untracked (word_mcp.py dan tests/test_word_mcp_dialog.py belum di-commit). | Terverifikasi |
| H2 | Kebersihan | STATUS.md sekitar 60 KB; jumlah tool tertulis 28/30/46 di entri berbeda; badge "VS Code" tetap di popup.html (sekitar baris 223); komentar usang di background.js. | Terverifikasi |
| H3 | Kebersihan | host_permissions `http://127.0.0.1/*` dan `http://localhost/*` tanpa batas port. Chrome mungkin mengabaikan port pada match pattern. | Hipotesis, cek dulu |

Koreksi: penjaga replay di bridge TIDAK menekan panggilan Word yang sah (setiap panggilan dari chip membawa `turn`). Jangan diubah; ia melindungi append_paragraph/insert_table dari eksekusi ganda.

Belum diaudit (jangan dianggap aman): core/main.js, core/config.js, core/parser.js, providers/gemini.js, popup.js, overlay.css, README.md, isi edit_file/write_file/search_files, semua tes -> lihat F6.

## F1 - Baseline (tanpa perubahan kode)

1. Jalankan `npm test`, `python -m py_compile bridge.py vscode_mcp.py word_mcp.py`, `node --check` untuk 7 file JS ekstensi. Catat hasil sebagai baseline.
2. Baca tests/test_word_mcp_dialog.py (pola objek COM palsu) dan tests/test_bridge_health.py, tests/test_vscode_mcp.py.
3. Baca vscode_mcp.py baris 399-500 (read_file ... edit_file) untuk B4.
4. Klaim file di COORDINATION.md. Catat entri STATUS.md.

## F2 - Tool Word & preset template (word_mcp.py, tanpa rebuild)

Prinsip: (1) berbasis style, bukan format langsung per paragraf; (2) berbasis Range, bukan Selection (hindari W2); (3) satu panggilan banyak blok (W1); (4) ada tool baca-balik untuk verifikasi; (5) style dipilih lewat konstanta built-in, bukan nama Inggris (B3).

Konstanta [VERIFY semuanya ke dokumentasi Word VBA sebelum dipakai]: Normal -1, Heading 1..9 = -2..-10, Title -63, Caption -35, List Bullet -49, List Number -50, alignment (left 0, center 1, right 2, justify 3), line spacing rule (single 0, 1.5 lines 1, double 2, multiple 5), Information(wdWithInTable)=12, warna otomatis Font.Color = -16777216.

### F2-A Perbaiki insert_table (B1, B2) - kerjakan paling awal
- `data` harus list of list. Jika string, coba `json.loads`. Jika hasilnya bukan list of list, lempar `ValueError` (jangan mengiterasi diam-diam). Ubah semua sel ke string, validasi panjang baris, tolak ukuran di luar batas.
- Tambah parameter opsional: `header_row` (baris 1 tebal), `style` (default Table Grid), `col_widths_cm`, `autofit`.
- `read_paragraphs`: tambah field `in_table` (Range.Information(12)). `edit_paragraph`/`delete_paragraph`: tolak paragraf dalam tabel kecuali parameter eksplisit `allow_table: true`.
- Tes: data valid, data string JSON, data string bukan JSON, data bukan list of list, baris kepanjangan, paragraf dalam tabel.

### F2-B Preset di modul baru `word_presets.py` (diimpor word_mcp.py)
Catatan: skrip dijalankan dengan cwd = folder proyek (bridge memakai cwd=ROOT), jadi impor bersaudara bekerja; verifikasi dengan tes impor. Preset = dict Python bernilai eksplisit; semua nilai bisa ditimpa lewat argumen tool; preset HARUS idempoten (dijalankan dua kali -> hasil sama).

- `academic_id` (laporan Indonesia): A4; margin kiri 4 cm, atas/kanan/bawah 3 cm [GATE-B: konfirmasi pedoman kampus user]; Normal Times New Roman 12, spasi 1,5, rata kiri-kanan (justify), indentasi baris pertama 1,25 cm, space after 0; Heading 1: TNR 12 tebal kapital rata tengah; Heading 2: TNR 12 tebal rata kiri; Heading 3: TNR 12 tebal miring rata kiri; Caption 11; teks tabel 11 spasi tunggal tanpa indentasi baris pertama; style daftar pustaka hanging indent 1,27 cm spasi tunggal; nomor halaman footer tengah; bahasa proofing Indonesia [VERIFY konstanta wdIndonesian].
- `academic_en` (APA 7): ukuran kertas A4 atau Letter (parameter), margin 1 inci, TNR 12, spasi ganda, rata kiri (tanpa justify), indentasi baris pertama 0,5 inci, daftar pustaka hanging 0,5 inci, proofing English (US).
- `business`: Calibri 11, spasi 1,15, margin 2,54 cm (opsional, boleh ditunda).

Jebakan wajib ditangani:
- Heading dan Caption diturunkan dari Normal -> mewarisi indentasi baris pertama dan justify. Setel FirstLineIndent = 0 dan alignment eksplisit pada style turunan.
- Heading bawaan berwarna biru: setel Font.Color ke otomatis [VERIFY].
- Gunakan `app.CentimetersToPoints` / `InchesToPoints` untuk satuan.

### F2-C Tool baru (urutan prioritas)

Prioritas 1:
- `apply_report_template(preset, font_name?, font_size?, line_spacing?, margins_cm?, justify?)` - atur page setup + semua style sekali jalan, di dokumen aktif.
- `append_blocks(blocks)` - array `{type: heading|paragraph|bullet|numbered|table|page_break|caption, text, level, style, data}`. Maksimum 100 blok. VALIDASI SELURUH ARRAY SEBELUM menulis apa pun (atomik secara logika). Pakai Range di akhir dokumen, bukan Selection.
- `get_document_format()` - kembalikan ukuran kertas, orientasi, margin, jumlah section, dan font/ukuran/spasi/rata/indentasi untuk style yang dipakai. Dipakai Gemini untuk memverifikasi hasil.

Prioritas 2: `set_page_setup(paper, orientation, margins_cm)`, `configure_style(style, font_name, font_size, bold, italic, align, line_spacing, first_line_indent_cm, space_before, space_after)`, `format_paragraph(index, align, line_spacing, first_line_indent_cm, left_indent_cm, hanging_indent_cm)`, `insert_page_number(position, align, start_at)`, `insert_toc(upper_level, lower_level)`, `insert_page_break()`, `update_fields()`.

Prioritas 3: `search_document(query, match_case)` (kembalikan indeks paragraf), `insert_image(path, width_cm, caption)` (batasi ekstensi gambar & file harus ada), `export_pdf(path)` (aturan ekstensi/timpa seperti F3-S3), `close_document(save)`, `insert_footnote`, `insert_hyperlink`.

Kerjakan prioritas 1 dan 2 dulu; prioritas 3 hanya jika F2 sebelumnya hijau.

### F2-D Integrasi tiap tool
Tiap tool baru wajib: entri `_tool(...)` dengan skema ketat, handler di `tool_dispatch`, validasi argumen (tipe, rentang), tes unit COM palsu (sukses, parameter salah, array kosong, batas maksimum), dan entri kategori visual di gemini-extension/core/config.js agar tidak jatuh ke kategori `tool` (ini perubahan tabel kategori, BUKAN teks prompt; verifikasi prompt tetap identik dengan snapshot). Perbarui hitungan tool Word di tests/test_static_guard.js (saat ini mengasersi 16), README.md, docs/TESTING.md.

## F3 - Keamanan

- S3 (word_mcp.py, tanpa rebuild): `save_document` hanya menerima ekstensi .docx/.doc/.pdf; tolak jika file sudah ada kecuali `overwrite: true`; `open_document` batasi ke .doc/.docx. Perbarui skema tool dan tes.
- S1 (bridge.py, GATE-A untuk berlaku): tambah env `ZS_BRIDGE_ALLOWED_EXTENSION_IDS` (dipisah koma). Jika terisi, origin `chrome-extension://<id>` hanya diterima bila id ada di daftar; jika kosong, perilaku lama + peringatan di log saat startup. Isi nilai di start.bat dengan ID ekstensi ini (`cknadhaknjackbgcchphbdgommjofich`, verifikasi ke chrome://extensions). Catatan: ID unpacked bergantung pada path folder; dokumentasikan di README. Tes di tests/test_bridge_health.py: origin diizinkan, ditolak, tanpa origin. Kode boleh ditulis dan dites tanpa gerbang; yang butuh GATE-A hanya rebuild + restart produksi.
- S2 (GATE-B): JANGAN diubah sebelum user memilih: (a) biarkan, mengandalkan S1; (b) tolak karakter `& | > < ^ %` pada `command`; (c) hindari cmd.exe memakai shutil.which (cmd hanya untuk .cmd/.bat; npm di Windows = npm.cmd, perlu uji khusus). Default sementara: (a).

## F4 - Perbaikan bug

- B4 (vscode_mcp.py; butuh rebuild vscode_mcp.exe = GATE-A): baca/tulis apply_patch, edit_file, write_file dengan `newline=""`; ganti `errors="replace"` dengan penolakan eksplisit untuk file non-UTF-8. Tes dengan file LF dan CRLF, serta file non-UTF-8.
- B5 (guard.js): hapus `liveKeys` (hitung size() dengan cara aman, atau hapus size() bila tak dipakai). Cek tests/test_static_guard.js dan main.js dulu untuk pemakai size().
- B6 (background.js): hapus 4 tipe tak dikenal dari FAST_TYPES, hapus handler `server_changed`, bersihkan komentar DeepSeek/Kimi. Jangan ubah logika koneksi/ping.
- H2: popup.html badge "VS Code" mengikuti target terpilih (popup.js); satukan klaim jumlah tool di README/docs (hitung dari katalog nyata, jangan dikarang).
- H3: uji dulu apakah mempersempit host_permissions merusak popup/status; jika ragu, biarkan dan catat.
- B7: opsi aman = tulis ke docs/README bahwa Python harus ada di PATH; mengubah config.json hanya dengan persetujuan user (file ini di-ignore Git).

## F5 - Rekonsiliasi dokumen

Dengan persetujuan user: pindahkan entri lama STATUS.md ke docs/STATUS_ARCHIVE.md (sisakan sekitar 8 entri terbaru, aturan append-only tetap). Jangan menghapus isi.

## F6 - Audit tahap 2 (hanya baca)

Baca core/main.js, core/config.js, core/parser.js, providers/gemini.js, popup.js, overlay.css, README.md. Jangan mengulang handoff/luna-005-independence-audit.md (sudah mencatat: selector tombol kirim gem-icon-button, CSS provider lain tak terjangkau manifest, retensi tmp/luna005-*). Tulis temuan baru ke handoff/luna-006-findings.md dengan tingkat keparahan dan status verifikasi. Jangan mengubah kode di fase ini.

## Uji live (hanya user)

1. Setelah F2/F3-S3: restart_mcp dari popup; dokumen baru; `apply_report_template academic_id`; `append_blocks` (judul, paragraf, tabel 3x3); `get_document_format`; periksa tampilan di Word.
2. Uji di Word berbahasa Indonesia (menutup B3).
3. Setelah GATE-A: reload ekstensi, cek origin lain ditolak, Choose file + Start masih normal.
Sampai user mengonfirmasi, tulis LIVE TEST PENDING.

## Pertanyaan keputusan untuk user

1. GATE-A: boleh rebuild bridge.exe dan vscode_mcp.exe lalu restart produksi (prosedur staging seperti STATUS 12:57 dan 12:49)?
2. GATE-B: kebijakan run_command (S2) dan margin academic_id (4/3/3/3 cm sudah sesuai pedoman kampus?).
3. GATE-C: boleh commit? Usulan kelompok: (a) word_mcp.py + word_presets.py + tes + requirements.txt; (b) bridge.py + start.bat; (c) ekstensi + CSS; (d) dokumen/handoff.
4. F5: boleh memindahkan entri lama STATUS.md ke arsip?

## Laporan akhir yang diharapkan

Ringkasan per fase: file + rentang baris yang berubah, hasil tes (perintah + hasil), gap [VERIFY] yang tersisa, apa yang masih LIVE TEST PENDING, dan gerbang yang menunggu user.
