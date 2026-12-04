# LUNA TASK F-REDESIGN: Cleanup + Redesign Frontend Gemini Connector

Repo: <workspace>
Owner: Luna (VS Code). Dibuat oleh: Claude atas permintaan user. Tanggal: 2026-12-04.
Mode: FULL AUTOMATIS, bertahap, dengan gate test di setiap fase. Hati-hati > cepat.

---

## 0. Tujuan

1. BERSIHKAN semua yang tidak perlu: ekstensi ini hanya untuk Gemini (gemini.google.com) dan hanya memakai MCP server vscode. Buang sisa Roblox/Luau/Studio, Firefox, target lain, dan teks/UI mati.
2. DESAIN ULANG menyeluruh: logo/ikon, design system (token CSS), bar in-page, chip tool-call, menu/settings panel, popup toolbar.
3. TEST maksimal secara otomatis (syntax, test statis, test parser, smoke bridge), lalu serahkan checklist live ke user.

## 1. Baca dulu (urutan wajib)

1. AGENTS.md  2. PLAN.md  3. COORDINATION.md  4. STATUS.md  5. handoff/claude-003-findings.md
6. File ini sampai habis sebelum mengedit apa pun.

## 2. ATURAN KERAS (jangan dilanggar, tidak ada pengecualian)

Dari AGENTS.md (tetap berlaku):
- Claim file di COORDINATION.md SEBELUM edit. Satu penulis per file.
- Dilarang: git reset, git checkout -- ., git clean, git stash, force push, amend.
- Dilarang menghapus: .git, PLAN.md, AGENTS.md, COORDINATION.md, STATUS.md, CLAUDE.md, LICENSE.
- Dilarang menyentuh checkout referensi upstream di luar workspace ini (read-only).
- Dilarang formatter massal (prettier/eslint --fix di seluruh repo).
- Port 18613/18614 TIDAK boleh berubah. Jangan sentuh PORT di background.js, CSP di manifest.json, bridge.py, start.bat kecuali hanya membaca.
- Update STATUS.md setelah SETIAP fase (apa berubah, apa dites, apa berikutnya).
- Diff kecil, laporkan file + rentang baris.

Khusus tugas ini:
- DILARANG mengedit gemini-extension/providers/gemini.js, tests/fixtures/, bridge.py, vscode_mcp.py, start.bat, config.json, *.exe. File itu milik OpenCode / sedang menunggu validasi live (perbaikan send-path 12-04 00:15 belum diuji di browser). Jika perlu perubahan di sana, tulis permintaan di bagian Blockers STATUS.md dan lanjut ke tugas lain.
- DILARANG mengubah SELECTOR DOM Gemini (aturan 8 AGENTS.md: tanpa bukti live/fixture).
- Jangan ubah LOGIKA loop agen (parse, kirim, baca, retry, truncation, resume). Redesign = markup + CSS + teks. Pembersihan kode Roblox = hanya menghapus cabang yang pasti mati.
- Pertahankan hook DOM ini (dipakai diagnostik dan logika): #zs-root, #zs-bar, #zs-action, #zs-state, #zs-dot, serta semua id/class yang dipakai query/addEventListener di main.js. Sebelum mengganti markup, cari (search_files) semua referensi id/class itu.
- JANGAN tulis fence triple-backtick di dalam content write_file/edit_file (parser belum terverifikasi aman untuk fence bersarang). Untuk file markdown yang butuh blok kode, pakai indentasi 4 spasi.
- Hapus file hanya jika (a) daftar file + alasan sudah ditulis di STATUS.md dulu, (b) bukan file terlarang, (c) tidak ada referensi tersisa (cek search_files). Satu delete_file per perintah.
- Jika sebuah langkah gagal 2x berturut-turut dengan penyebab yang sama: BERHENTI, tulis di STATUS.md bagian Blockers, jangan improvisasi.
- Jangan pernah mengklaim 'selesai' untuk hal yang butuh browser. Tandai 'LIVE TEST PENDING'.

## 3. Fase 0: Preflight dan snapshot (WAJIB paling awal)

0.1 Claim di COORDINATION.md satu baris: F-REDESIGN | Luna | IN PROGRESS | gemini-extension/core/config.js, core/main.js, background.js, overlay.css, popup.html, popup.js, manifest.json, icon.png, icons/**, tests/**, docs/TESTING.md, README.md, handoff/**, COORDINATION.md, STATUS.md | tanggal. (core/guard.js dan core/parser.js: read-only kecuali bug nyata.)
0.2 Jalankan git_status. Saat plan ini ditulis ada perubahan belum-commit milik OpenCode/Luna (COORDINATION.md, STATUS.md, config.js, overlay.css, gemini.js, tests/, handoff/). Jangan buang. Buat snapshot: git_add path spesifik (BUKAN seluruh workspace; jangan sertakan logs/ dan config.json), lalu git_commit dengan pesan: [baseline] snapshot sebelum frontend redesign. Ini satu-satunya komit yang menyertakan pekerjaan agen lain; user telah mengizinkan lewat tugas ini.
0.3 Jalankan baseline test dan simpan hasilnya di STATUS.md: node --check semua JS (background, core/main, core/parser, core/config, core/guard, providers/gemini, popup), python -m py_compile bridge.py vscode_mcp.py, node tests/test_gemini_parse.js. Jika baseline sudah merah, catat dan BERHENTI (jangan mulai redesign di atas dasar rusak).
0.4 Setiap fase berikutnya diakhiri komit kecil: [F1] ..., [F2] ... dst, dengan git_add path spesifik. Ini titik rollback. Jangan amend.

## 4. Fase 1: Inventaris (read-only, tulis laporan)

Output: handoff/luna-004-inventory.md (tanpa fence). Isi:
1.1 Peta Roblox/target-lain: jalankan search_files (case-insensitive) untuk: roblox, luau, studio, blender, sketchfab, effectcraft, figcraft, addon, degraded, list_mcp_servers, memoryNudge, datamodel, execute_luau, multi_edit, screen_capture. Per file, kelompokkan: (A) komentar saja, (B) string yang tampil ke user/model, (C) cabang logika, (D) fungsi/ikon/CSS terkait. Tandai tiap item AMAN-HAPUS / BUTUH-HATI-HATI.
1.2 Peta UI: baca main.js dengan read_file_lines per blok (jangan read_file utuh). Catat nomor baris renderBar, placeBar, SVG icon map, menu/settings panel, chip tool-call, pill unstable, toast/status text, drag/hide logic, dan semua id/class yang dibuat. Catat juga bagian CSS di overlay.css yang memakainya.
1.3 Peta rujukan: siapa memakai toolCategory/tema kategori (read, edit, screen, generate, roblox, tool). Putuskan kategori generik baru untuk VS Code (mis. read, edit, run, git, search, tool) dan petakan nama 28 tool VS Code ke kategori itu (daftar tool ada di handoff/ atau STATUS.md; list_commands bridge adalah sumber kebenaran).
1.4 Kandidat file tak terpakai di repo (jangan hapus dulu): daftar saja dengan alasan.
Gate: laporan selesai, tidak ada file kode berubah. Komit: [F1] inventory.

## 5. Fase 2: Pembersihan (bertahap, tiap langkah di-test)

Urutan dari paling aman. Setelah SETIAP sub-langkah: node --check file yang diubah + node tests/test_gemini_parse.js + search_files untuk memastikan tidak ada referensi menggantung. Komit per sub-langkah.

2.1 manifest.json: hapus blok browser_specific_settings (gecko) dan background.scripts (Chromium-only v0.1; PLAN.md sec 1). Pertahankan service_worker, CSP 18613, content_scripts, host_permissions apa adanya. Validasi JSON dengan node -e yang JSON.parse file itu. Pertimbangkan apakah host_permissions localhost/127.0.0.1 http:// perlu dipersempit ke 127.0.0.1:18613; ubah hanya jika background.js memang hanya memakai itu (cek dulu).
2.2 background.js dan popup.js: hapus/ringkas komentar dan logika Roblox (placeLoaded/studio connected/get_tools roblox offline, baris sekitar 50-110, 307, 456). Hanya bagian yang pasti tidak dipakai VS Code. Jangan ubah koneksi bridge, retry, atau pesan antar-komponen.
2.3 core/config.js: hapus (a) cabang Roblox di buildSystemPrompt (cabang targetServer === roblox, sekitar baris 179-272, termasuk teks Luau/execute_luau/multi_edit/list_mcp_servers), (b) pesan Roblox di feedback (sekitar baris 107-113), (c) TOOL_NOTES khusus Roblox (mis. key_code) dan kategori roblox di toolCategory (sekitar baris 21-32). PERTAHANKAN: prompt generik VS Code hasil D4 (jangan ubah kata-katanya), SYS_MARKER, RESEND_MARKER. Setelah itu uji: bangun prompt dan pastikan JSON contoh di dalamnya lolos parser (ada tes inline dari D3: ulangi). Pastikan hitung kata prompt tetap kira-kira 358 kata (+-10%).
2.4 core/main.js sisa logika Roblox: kerjakan per kelompok dari inventaris, dari yang paling terisolasi: (a) komentar, (b) string UI Roblox, (c) cabang selectedTargetId === roblox dan perbaikan execute_luau/datamodel_type/Luau parse error, (d) logika degraded/addon dan filter sv.id !== roblox, (e) ikon roblox dan entri dropdown target. Target akhir: selectedTargetId selalu vscode; tetap pertahankan struktur data server (bridge tetap mengirim daftar server) tapi UI hanya menampilkan satu target VS Code. Jangan sederhanakan sampai mematahkan penghitungan tools (28 tools harus tetap tampil benar) dan status Ready/Bridge offline. Satu kelompok per komit.
2.5 Pembersihan repo: untuk setiap kandidat di inventaris, putuskan pakai bukti (tidak ada referensi). Jika ragu, JANGAN hapus; pindahkan keputusan ke user di STATUS.md. Handoff file lama (luna-001..003, claude-002/003) JANGAN dihapus (jejak kerja); boleh dibuat handoff/README.md yang mengindeksnya.
Gate fase 2: grep akhir untuk roblox|luau|studio|blender|sketchfab|effectcraft|figcraft di gemini-extension/ harus 0 hasil, KECUALI yang dijustifikasi tertulis di STATUS.md (mis. kata studio dalam arti umum). node --check semua JS lulus. tests lulus. Komit: [F2] cleanup.

## 6. Fase 3: Design system

Buat satu sumber kebenaran visual di overlay.css (blok paling atas bernama /* DESIGN TOKENS */) dan pakai ulang di popup.html (popup tidak bisa import overlay.css; salin token yang sama dengan nama sama, beri komentar sinkron).
Arah desain: bersih, tenang, teknis, terasa native di samping Gemini tapi TIDAK meniru logo/warna merek Google. Nama produk: Gemini Connector. Konsep identitas: dua node tersambung (konektor) dengan kurung kode, bentuk sederhana, jelas di 16px.
Token minimal: warna (surface, surface-raised, border, text, text-muted, accent, ok, warn, danger, semua dengan varian terang dan gelap lewat prefers-color-scheme dan, jika Gemini punya class tema yang terbukti ada di fixture/live, jangan menebak: pakai prefers-color-scheme saja), radius (3 ukuran), spasi (skala 4px), tipografi (system-ui stack, 3 ukuran, 2 bobot, monospace untuk output tool), bayangan (2 level), durasi/easing animasi.
Aksesibilitas wajib: kontras teks minimal 4.5:1, focus-visible ring jelas, target klik minimal 32px, semua tombol punya aria-label/title, status berubah diumumkan lewat aria-live=polite, hormati prefers-reduced-motion (matikan animasi), tidak ada warna sebagai satu-satunya penanda status (tambahkan ikon/teks).
Pertahankan yang sudah benar dari fix OpenCode: #zs-root z-index 2147483647 dengan pointer-events none dan anak auto. JANGAN kurangi.
Gate: overlay.css valid (tidak ada kurung tak seimbang: tulis tes statis sederhana yang menghitung { dan }), tidak ada hardcoded warna di luar blok token kecuali dalam SVG. Komit: [F3] design tokens.

## 7. Fase 4: Redesign komponen

Kerjakan satu komponen per komit; tiap komponen: ubah markup + CSS saja, hook DOM tetap.
4.1 Bar utama (renderBar dan placeBar): tata letak ringkas satu baris: [logo kecil] [status dot + teks status] [tombol aksi utama Start/Stop] [menu]. Keadaan yang harus tampil rapi: Bridge offline, MCP not ready, Ready, Starting (spinner), Active (jumlah tools), Error/pesan gagal kirim, Stopping. Teks status singkat, bahasa Inggris konsisten (UI produk berbahasa Inggris, sesuai popup saat ini). Jangan ubah kapan masing-masing status muncul, hanya tampilannya.
4.2 Chip tool-call (kartu hasil perintah di chat): nama tool, ringkasan param (dipotong), status (running/ok/error) dengan ikon dan warna dari token, tombol expand untuk output (jangan ubah logika truncation), monospace untuk output. Ikon kategori baru sesuai tabel kategori VS Code dari Fase 1.3 (SVG inline sederhana, satu gaya stroke).
4.3 Menu/settings panel: kelompokkan (Connection, Behavior, About), buang entri target Roblox/addon, tampilkan satu kartu VS Code (status + jumlah tools + workspace jika sudah tersedia di data yang ada; jangan tambah panggilan bridge baru). Tambahkan baris About: nama, versi ekstensi, versi bridge.
4.4 Pill unstable dan toast/notifikasi: konsisten dengan token.
4.5 popup.html + popup.js: header dengan logo baru dan versi, kartu status (dot + state + tools + daftar server), tombol Reconnect / Restart / Resume / Settings dengan ikon konsisten, hint singkat. Pertahankan id: reconnect, restart, resume, settings, dot, state, tools, servers, ver dan semua alur di popup.js. Ketika bridge offline, tampilkan instruksi jelas: jalankan start.bat.
4.6 Layout: dukung viewport sempit (popup 340px, bar di jendela sempit), tidak ada overflow horizontal, teks panjang dipotong dengan ellipsis dan title penuh.
Gate tiap komponen: node --check, tes statis (Fase 6), search bahwa semua id/class yang dirujuk logika masih ada. Komit: [F4a]...[F4e].

## 8. Fase 5: Logo dan ikon

5.1 Buat sumber SVG: gemini-extension/icons/logo.svg (mark penuh), icons/mark.svg (versi mark 16px yang disederhanakan). Palet dari token. Hindari gradien rumit dan hindari bentuk/warna bintang-empat-sudut merek Gemini.
5.2 Hasilkan PNG 16, 32, 48, 128 sebagai icons/icon-16.png dst. Cek dulu alat yang tersedia lewat run_command: node, python, dan apakah Pillow/cairosvg terpasang (python -c 'import PIL'). Urutan pilihan: (1) Pillow/cairosvg jika ada; (2) skrip Python stdlib murni yang merender bentuk sederhana ke PNG (zlib+struct) langsung dari geometri (lingkaran/garis); (3) jika gagal semua, tulis SVG + instruksi konversi di STATUS.md dan JANGAN merusak icon.png lama. Jangan menginstal paket dengan pip tanpa konfirmasi user (jaringan mungkin nonaktif).
5.3 Verifikasi PNG: tulis skrip yang membaca header PNG dan memastikan dimensi persis 16/32/48/128 dan ukuran file wajar (< 20 KB).
5.4 Update manifest.json: icons dan action.default_icon menunjuk ke file baru (16/48/128). Pertahankan icon.png lama sampai user menyetujui (jangan hapus; catat sebagai kandidat hapus). Pakai mark.svg inline di bar dan popup (data via SVG inline, bukan file eksternal, agar tidak butuh web_accessible_resources).
Gate: manifest tetap JSON valid, semua path ikon ada di disk. Komit: [F5] logo.

## 9. Fase 6: Testing (otomatis, tulis dan jalankan)

Buat tests/test_static_guard.js (Node murni, tanpa dependensi, exit code non-zero jika gagal). Cek:
- manifest.json valid, manifest_version 3, hanya host gemini.google.com untuk content script, tidak ada gecko, versi 0.1.0, semua path ikon/script/css/popup yang disebut ada di disk.
- Port: 18613 muncul di manifest CSP dan background.js; tidak ada 17613/17614 di gemini-extension/.
- Tidak ada kata roblox|luau|effectcraft|figcraft|blender|sketchfab di gemini-extension/ (kecuali daftar pengecualian terdokumentasi).
- Semua id yang dipakai getElementById/querySelector di popup.js ada di popup.html; hook wajib bar (zs-root, zs-bar, zs-action, zs-state, zs-dot) masih dibuat di main.js.
- overlay.css: kurung seimbang; #zs-root punya z-index 2147483647 dan pointer-events none; ada blok DESIGN TOKENS; ada @media (prefers-reduced-motion).
- Prompt: panggil buildSystemPrompt di vm sandbox untuk target vscode, pastikan tidak mengandung kata terlarang, mengandung contoh JSON yang lolos parser, panjang dalam rentang.
Buat juga tests/ui-preview.html: halaman statis yang memuat overlay.css dengan markup tiruan semua keadaan bar/chip/menu agar user bisa melihat sekilas di browser tanpa Gemini (tidak diperlukan untuk lulus tes; sebagai bantuan visual).
Jalankan SEMUA: node --check seluruh JS, python -m py_compile bridge.py vscode_mcp.py, node tests/test_gemini_parse.js, node tests/test_static_guard.js. Semua harus lulus, atau gagalnya dicatat dengan alasan di STATUS.md.
Opsional bila aman: smoke bridge pada port 18613 seperti OpenCode lakukan 12-03 (set ZS_BRIDGE_PORT=18613, jalankan, cek /status, hentikan HANYA proses yang kamu mulai; jangan taskkill berdasarkan nama image). Lewati jika ada bridge yang sudah berjalan di 18613.
Komit: [F6] tests.

## 10. Fase 7: Dokumentasi dan serah-terima

7.1 docs/TESTING.md: tambahkan checklist visual live untuk user (muat ulang ekstensi; bar tampil di atas composer; tiap status; chip ok/error; menu; popup; mode gelap dan terang; viewport sempit; ikon toolbar; tidak ada error konsol; tidak ada dua bar). Sertakan tombol/langkah persis dan hasil yang diharapkan.
7.2 README.md: hapus rujukan non-Gemini/Roblox jika ada, perbarui screenshot-teks/fitur; jangan mengklaim hal yang belum diuji live.
7.3 STATUS.md: entri akhir berformat standar: Changed (file + rentang baris), Tested (perintah + hasil), LIVE TEST PENDING (daftar), Kandidat hapus untuk keputusan user, Blockers, Next.
7.4 COORDINATION.md: ubah klaim F-REDESIGN ke REVIEW (bukan DONE; aturan 8.5 PLAN.md: butuh review agen lain atau konfirmasi user). Tambahkan antrean: review Claude atas diff UI; tes live user.
7.5 Jangan commit sebelum user sempat melihat? Tidak perlu menunggu: komit fase-per-fase sudah dilakukan; komit akhir: [F7] docs and handoff.

## 11. Kriteria selesai (Definition of Done)

- [ ] Baseline snapshot ada; tiap fase punya komit terpisah (bisa di-rollback per fase oleh user/OpenCode).
- [ ] Tidak ada sisa Roblox/Luau/Firefox/target lain di gemini-extension/ (kecuali pengecualian tertulis).
- [ ] Bar, chip, menu, popup, logo, ikon sudah didesain ulang dengan token yang konsisten.
- [ ] Semua hook DOM dan logika loop tidak berubah perilakunya.
- [ ] Semua tes otomatis lulus; hasil tercatat.
- [ ] gemini.js, bridge, port, config.json tidak tersentuh.
- [ ] STATUS.md, COORDINATION.md, docs/TESTING.md terbarui; bagian LIVE TEST PENDING jelas.

## 12. Kondisi berhenti dan eskalasi

Berhenti dan tulis Blockers di STATUS.md bila: baseline merah; tes yang tadinya lulus menjadi merah dan 2x percobaan perbaikan gagal; perlu mengubah file terlarang; perlu mengubah selector DOM atau logika loop; perlu menginstal paket atau akses jaringan; ada klaim agen lain pada file yang kamu butuhkan; ragu apakah sebuah kode Roblox benar-benar mati. Dalam kasus itu jangan menebak: kerjakan fase/bagian lain yang tidak terblokir, lalu laporkan.

## 13. Format laporan tiap fase (ke STATUS.md, entri terbaru di atas)

    ## YYYY-MM-DD HH:MM - Luna - F-REDESIGN Fase N (STATUS)
    - Changed: file (baris)
    - Tested: perintah -> hasil
    - Commit: pesan
    - LIVE TEST PENDING: ...
    - Next / Blockers: ...

## 14. Catatan konteks

- Baris yang disebut di atas adalah perkiraan per 2026-12-04 dan akan bergeser; selalu cari dengan search_files sebelum mengedit, lalu read_file_lines blok kecil di sekitarnya.
- Pakai edit_file atau apply_patch (jangan write_file untuk file besar seperti main.js, config.js, overlay.css). Baca sebelum edit.
- main.js sangat besar (5500+ baris): jangan read_file utuh.
- Temuan terbuka dari Claude (handoff/claude-003-findings.md): run_command di Windows lewat cmd.exe /c; belum ada keputusan kebijakan allowlist. Di luar lingkup tugas ini; jangan ubah, hanya catat jika UI menampilkannya.
