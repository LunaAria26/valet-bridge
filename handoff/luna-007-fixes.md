# TASK LUNA-007 - Perbaikan R1, R3, R5, keputusan GATE, lalu R2 dan rebuild

Repo: <workspace>
Ditulis oleh: Claude (review pekerjaan LUNA-006, 2026-12-04). Pelaksana: Luna.
Baca dulu: AGENTS.md, COORDINATION.md, 8 entri teratas STATUS.md, handoff/luna-006-audit-fix-and-word-template-plan.md (bagian aturan kerja), handoff/luna-006-findings.md.

## 0. Aturan kerja (WAJIB, sama dengan LUNA-006)

1. Kerjakan fase berurutan. Setelah tiap fase jalankan `npm test` dan `python -m py_compile bridge.py vscode_mcp.py word_mcp.py word_presets.py`. Jika gagal, perbaiki perubahan fase itu sendiri (tanpa git reset/checkout/clean/stash). Jangan lanjut sebelum hijau.
2. Klaim file di COORDINATION.md (ID: LUNA-007) sebelum mengedit. Catat tiap fase di STATUS.md (entri baru paling atas, label PASS / PARTIAL / BLOCKED / LIVE TEST PENDING).
3. Perubahan kecil dan terarah. Tidak ada tebakan: apa pun bertanda [VERIFY] harus dicek (dokumentasi Word VBA, tes, atau baca kode). Jika tidak bisa dipastikan, tulis sebagai gap di STATUS.md.
4. Jangan mengubah prompt di gemini-extension/core/config.js kecuali di F3 (persetujuan user tercatat di bawah). Di luar F3, prompt VS Code/Word harus identik dengan snapshot terakhir (2.972 / 2.975 karakter).
5. Perubahan bridge.py dan vscode_mcp.py hanya berlaku setelah rebuild exe dan restart bridge produksi (GATE-A). Perubahan word_mcp.py / word_presets.py tidak butuh rebuild: cukup restart_mcp dari popup (uji live oleh user).
6. Jangan menyentuh E:\Work\Koding\snapgent-connector-main, port 17613/17614, tmp/luna005-* dan tmp/luna006-*, .git, logs/, config.json.
7. Jangan git_add seluruh workspace. Commit hanya file yang disebut di tugas.

## 1. Keputusan user (sudah diputuskan, jangan ditanyakan ulang)

Catatan untuk Luna: ringkasan ini ditulis Claude berdasarkan rekomendasinya. Sebelum mengerjakan F3 dan F5, minta user mengonfirmasi satu kali bahwa poin 1-5 di bawah memang keputusannya. Jika user mengubah salah satunya, ikuti user.

1. GATE-A: rebuild bridge.exe dan vscode_mcp.exe + restart produksi DISETUJUI, dengan syarat dilakukan setelah R3 selesai, dan saat tidak ada sesi Gemini aktif (tanyakan user dulu soal ini sebelum menghentikan bridge). Gunakan prosedur staging seperti entri STATUS 12:57 dan 12:49 (verifikasi PID dan path exe sebelum menghentikan proses; jangan taskkill berdasarkan nama image).
2. S2 (run_command Windows): pilihan (a), BIARKAN perilaku sekarang. Jangan ubah vscode_mcp.py untuk ini. Catat di README bagian keamanan: S1 adalah mitigasi utama; sesi Gemini tidak boleh dibiarkan tanpa pengawasan karena halaman web bisa menyisipkan instruksi tersembunyi.
3. Margin academic_id: 4 cm kiri, 3 cm atas/kanan/bawah (4/3/3/3). User perlu mencocokkan dengan pedoman kampus; jika user menyebut angka lain, pakai angka itu.
4. Persona di prompt dipertahankan, ditambah satu batasan (lihat F3).
5. Commit: tests/test_word_mcp_dialog.py sekarang; main.js, gemini.js, parser.js, overlay.css (dan file LUNA-005 lain) NANTI setelah uji live Choose file + Start lolos.

## F1 - Perbaikan kode kecil (tanpa rebuild)

### F1-R1: spasi "multiple" salah (word_mcp.py)
- Masalah: `_line_spacing_value` (sekitar baris 150-159) menghitung `font_size * spacing`. Untuk mode wdLineSpaceMultiple, Word menganggap 12 pt sebagai satu baris, sehingga 1,15 pada font 11 menjadi 12,65 pt (sekitar 1,05 baris). Terdampak: preset `business` (`line_spacing_points: 12.65` di word_presets.py) dan override pecahan di `apply_report_template`.
- Perbaikan: ganti dengan `12 * spacing` (atau pakai `app.LinesToPoints(spacing)` bila bisa dipakai tanpa mengubah tanda tangan fungsi). [VERIFY ke dokumentasi Word VBA: Paragraph.LineSpacing, LineSpacingRule, LinesToPoints]. Perbarui nilai `line_spacing_points` preset `business` menjadi 1,15 x 12 = 13,8.
- Tes: perbarui/ tambah tes COM palsu di tests/test_word_mcp_formatting.py: spacing 1.15 -> 13.8 pt pada mode multiple; 1, 1.5, 2 tetap memakai aturan bawaan; batas 0.5 dan 5 tetap divalidasi.

### F1-R3: allowlist belum menutup skema lain (bridge.py)
- Masalah: `_origin_allowed` (baris 57-73). Saat `ALLOWED_EXTENSION_IDS` terisi, origin `moz-extension://` dan `safari-web-extension://` dengan ID apa pun masih lolos (baris 73). Selain itu `ZS_BRIDGE_EXTRA_ORIGINS` tidak lagi berlaku untuk `chrome-extension://` (cabang Chrome selesai lebih dulu).
- Perbaikan: saat `ALLOWED_EXTENSION_IDS` terisi, tolak semua skema ekstensi selain `chrome-extension` kecuali origin itu ada persis di `EXTRA_ORIGINS`. Saat allowlist kosong, perilaku lama dipertahankan. Putuskan dan dokumentasikan perilaku EXTRA_ORIGINS untuk `chrome-extension://` (usul: origin yang ada persis di EXTRA_ORIGINS diterima lebih dulu, sebelum pengecekan ID); jelaskan di README.
- Tes di tests/test_bridge_health.py: allowlist terisi + moz-extension ditolak; allowlist terisi + origin di EXTRA_ORIGINS diterima; allowlist kosong = perilaku lama; ID Chrome di allowlist diterima; ID lain ditolak; tanpa Origin diterima.
- Ini perubahan bridge.py: belum aktif sampai GATE-A.

### F1-R5: file tes belum ter-track
- `tests/test_word_mcp_dialog.py` masih untracked padahal ikut 46 tes. Commit file ini sendiri: `git_add` path itu saja, lalu `git_commit` dengan pesan jelas. Jangan ikut menambahkan file LUNA-005.
- Setelah commit, jalankan `git status` dan catat file yang masih belum ter-commit di STATUS.md.

### F1-R4 (catatan saja)
- `academic_en` tidak punya nomor halaman (APA menaruhnya di kanan atas; preset hanya mendukung tengah footer). Catat sebagai keterbatasan di README bagian Word. Opsional: tambah dukungan `page_number_align` bila mudah dan teruji; jika tidak, cukup dokumentasi.

## F2 - Margin academic_id (setelah user mengonfirmasi angka)

- Di word_presets.py isi `margins_cm` academic_id: `{"top": 3, "right": 3, "bottom": 3, "left": 4}` (atau angka dari user).
- Di word_mcp.py `apply_report_template`: hapus penolakan "academic_id requires explicit margins" (sekitar baris 244-247). `margins_cm` tetap bisa menimpa default.
- Perbarui tes yang saat ini mengharapkan penolakan, README, dan docs/TESTING.md.
- Tes: academic_id tanpa margins_cm memakai 4/3/3/3; override margins_cm tetap menang.

## F3 - Batasan persona di prompt (HANYA bagian ini yang boleh mengubah prompt)

- Di gemini-extension/core/config.js, bullet "Voice and progress" pertama saat ini mengatur persona. Tambahkan satu kalimat pada bullet yang sama atau tepat sesudahnya, dengan makna: persona hanya berlaku untuk pesan kepada user; teks yang ditulis ke dokumen atau file (Word, kode, komentar) harus netral dan formal, tanpa gaya persona dan tanpa frasa penutup khas persona.
- Jangan mengubah bagian lain prompt. Hindari pola gaya AI di teks yang kamu tambahkan (tanpa tanda pisah panjang, tanpa rumus kontras).
- Tangkap snapshot baru prompt VS Code dan Word ke tmp/luna007-baseline/{vscode,word}-prompt.txt SEBELUM mengedit, lalu bandingkan sesudahnya: satu-satunya perbedaan harus kalimat baru itu.
- Perbarui assertion jumlah kata/karakter prompt di tests/test_static_guard.js bila ada (saat ini 468 kata). Catat jumlah baru di STATUS.md.
- Efek ke perilaku Gemini nyata tidak bisa dites dari sini: tulis LIVE TEST PENDING.

## F4 - Uji live oleh user (Luna berhenti dan menunggu)

Setelah F1-F3 hijau, tulis STATUS BLOCKED/LIVE TEST PENDING dan minta user melakukan:
1. `restart_mcp` dari popup (agar word_mcp.py baru termuat).
2. Dokumen Word baru, jalankan `apply_report_template` preset `academic_id`.
3. `append_blocks` dengan judul, paragraf, dan tabel 3x3, lalu `get_document_format`.
4. Periksa di Word: (a) teks sel tabel apakah MENJOROK 1,25 cm / justify / spasi 1,5 (menguji R2); (b) nomor halaman tengah footer; (c) heading tidak berwarna biru dan tidak menjorok; (d) judul Heading 1 kapital dan rata tengah.
5. Coba preset `business` dengan spasi 1,15 dan cek hasilnya mendekati 1,15 baris (menguji R1).
6. Uji di Word berbahasa Indonesia jika tersedia (menguji B3: style berbasis konstanta).
7. Uji Choose file, batalkan picker, lalu Start (sisa live test LUNA-005).
Luna TIDAK boleh mengklaim hal-hal di atas lolos sebelum user melaporkan hasilnya.

## F5 - R2: indentasi sel tabel (hanya jika F4 langkah 4a membuktikan teks sel menjorok)

- Jika terbukti: buat atau gunakan style paragraf khusus tabel (misalnya style kustom "Table Text" turunan Normal dengan first-line indent 0, rata kiri, spasi tunggal, ukuran 11 untuk academic_id). Terapkan style itu ke sel di `_insert_table_at_range` dan di `append_blocks` tipe table. Style dibuat idempoten di `apply_report_template` (jalankan dua kali = hasil sama). Jika dokumen belum memakai template, sel tetap memakai style yang ada.
- Jika tidak terbukti: tulis hasilnya di STATUS.md dan jangan ubah kode.
- Tes COM palsu untuk kedua kasus (style diterapkan, template belum dipanggil).

## F6 - GATE-A: rebuild dan restart (setelah F1-F5 hijau dan user setuju)

Syarat: R3 selesai, tes hijau, tidak ada sesi Gemini aktif (konfirmasi user). Ikuti prosedur staging yang sudah terbukti di STATUS 12:57 (staging) dan 12:49 (promosi):
1. Bangun bridge.py dan vscode_mcp.py ke folder staging baru tmp/luna007-stage-<tanggal>/ dengan venv terisolasi dan PyInstaller dari requirements-build.txt.
2. Uji staging di port 18623/18624 (bukan port produksi): /status versi benar; katalog tool lengkap (30 VS Code + 26 Word); get_bridge_health OK; origin selain ID di allowlist DITOLAK; origin ID ekstensi ini DITERIMA; tes B4 (file LF/CRLF dan non-UTF-8) lewat vscode_mcp.exe staging.
3. Pindai hasil build: tidak ada string "snapgent" (sama seperti pemeriksaan sebelumnya).
4. Minta persetujuan eksplisit user untuk promosi. Sebelum menghentikan bridge produksi: verifikasi PID yang listen di 18613 adalah bridge.exe dari workspace ini dan /status menunjukkan queue 0 tanpa busy. Simpan exe lama ke folder backup, catat hash SHA-256 lama dan baru.
5. Hentikan HANYA PID terverifikasi, ganti exe, jalankan lewat start.bat pada port yang sama, verifikasi /status dan katalog tool.
6. Minta user reload ekstensi dan menguji Choose file + Start. Tulis LIVE TEST PENDING sampai user mengonfirmasi.

## F7 - Commit sisa (hanya setelah uji live Choose file + Start lolos dan user setuju)

Usul kelompok commit (tanyakan user): (a) gemini-extension/core/main.js, providers/gemini.js, core/parser.js, overlay.css + tests/test_parser.js; (b) dokumen/handoff (.github/copilot-instructions.md, handoff/*). Jangan commit tmp/, logs/, config.json, *.exe. Jangan git_add seluruh workspace.

## Gerbang yang menghentikan otomatisasi

- Konfirmasi keputusan di bagian 1 (sekali, sebelum F2/F3).
- F4: uji live user.
- F6: persetujuan promosi dan konfirmasi tidak ada sesi Gemini aktif.
- F7: persetujuan commit.
Di luar gerbang itu, kerjakan berurutan tanpa berhenti.

## Catatan temuan lain (tidak perlu dikerjakan, cukup diketahui)

- Preset `academic_en` memakai indentasi 1,27 cm dan margin 2,54 cm: sesuai APA 7 (0,5 inci = 1,27 cm; margin 1 inci).
- Style Normal Table di preset mungkin tidak mengalahkan style Normal pada sel tabel (itulah yang diuji di F4 langkah 4a).
- Sisa temuan LUNA-005 (selector gem-icon-button, CSS provider lain, retensi tmp/luna005-*) tetap menunggu keputusan user.

## Laporan akhir yang diharapkan

Ringkasan per fase: file + rentang baris yang berubah, hasil tes (perintah + hasil), gap [VERIFY] yang tersisa, apa yang masih LIVE TEST PENDING, dan gerbang yang menunggu user.
