# TASK LUNA-008 - GATE-A: rebuild bridge dan restart produksi (hati-hati)

Repo: <workspace>
Ditulis oleh: Claude, 2026-12-04. Pelaksana: Luna.
Baca dulu: AGENTS.md, COORDINATION.md, 8 entri teratas STATUS.md, handoff/luna-007-fixes.md (bagian 0 dan F6), entri STATUS lama tentang staging dan promosi LUNA-005 (cari "PHASE6" di STATUS.md dan COORDINATION.md).

## 0. Tujuan

Membuat pengamanan origin (R3 di bridge.py) aktif di produksi. Perubahan bridge.py hanya berlaku setelah exe dibangun ulang dan bridge produksi di port 18613/18614 di-restart. Kerjakan dengan urutan ketat, dan berhenti di setiap gerbang. Utamakan keamanan dan ketelitian di atas kecepatan.

## 1. Keadaan saat ini (sudah diverifikasi Claude)

- Commit terbaru: 0623a6e (word_mcp.py, word_presets.py, tests/test_word_mcp_formatting.py). Tes terakhir hijau: 50 tes Python + 4 tes JavaScript.
- Belum ter-commit dan relevan untuk tugas ini: bridge.py (R3 allowlist) dan tests/test_bridge_health.py.
- Belum ter-commit, JANGAN disentuh di tugas ini: file ekstensi (main.js, parser.js, gemini.js, overlay.css, config.js, tests/test_parser.js, tests/test_static_guard.js), README.md, docs/TESTING.md, .github/copilot-instructions.md, file handoff/.
- Bridge produksi: /status di http://127.0.0.1:18614/status (versi 3.9.14, queue 0). Port 18613 adalah WebSocket, curl biasa ditolak dengan pesan "missing Connection header" (itu normal).
- apply_report_template (preset academic_id) DITUNDA sebagai known issue. Jangan didiagnosis atau diubah di tugas ini.
- Identitas commit: repo tidak punya user.name/email. Pakai opsi sementara: git -c user.name=Maki -c user.email=alione.music25@gmail.com commit ... Jangan ubah git config.

## 2. Aturan kerja (WAJIB)

1. Klaim file di COORDINATION.md (ID: LUNA-008) sebelum mengedit. Catat tiap fase di STATUS.md (entri baru paling atas; label PASS / PARTIAL / BLOCKED / LIVE TEST PENDING).
2. Setelah tiap fase jalankan npm test dan python -m py_compile bridge.py vscode_mcp.py word_mcp.py word_presets.py. Jika gagal, perbaiki perubahan fase itu sendiri (tanpa git reset/checkout/clean/stash). Jangan lanjut sebelum hijau.
3. Jangan menyentuh: E:\Work\Koding\snapgent-connector-main, port 17613/17614, tmp/luna005-*, tmp/luna006-*, .git, logs/, config.json. Jangan mengubah source (bridge.py, vscode_mcp.py, word_mcp.py, prompt) di tugas ini kecuali ada bug build yang terbukti; jika ada, berhenti dan laporkan dulu.
4. Jangan taskkill berdasarkan nama image. Hentikan HANYA PID yang sudah diverifikasi.
5. Jangan git_add seluruh workspace. Jangan commit tmp/, logs/, config.json, *.exe.
6. Tidak ada tebakan. Jika ada yang tidak bisa dipastikan, tulis sebagai gap di STATUS.md dan berhenti di gerbang terdekat.
7. Jika bash/pip/PyInstaller gagal karena lingkungan (misalnya tanpa jaringan), berhenti, laporkan persis perintah dan error-nya, jangan improvisasi cara lain yang mengubah sistem.
8. Jangan mengklaim sesuatu lolos sebelum ada buktinya (output perintah). Uji live di browser/Word hanya boleh dinyatakan lolos setelah user melaporkan.

## G0 - Verifikasi keadaan awal (read-only)

- git status dan git log -3; pastikan HEAD adalah 0623a6e atau turunannya dan catat file yang berubah.
- Baca bridge.py bagian _origin_allowed, ALLOWED_EXTENSION_IDS, EXTRA_ORIGINS dan tests/test_bridge_health.py. Catat ID ekstensi yang diizinkan.
- Ambil /status produksi (port 18614), catat versi, queue, busy, active_clients.
- Catat SHA-256 bridge.exe dan vscode_mcp.exe produksi saat ini (Get-FileHash lewat powershell).
- Jalankan npm test dan py_compile. Harus hijau.
- Klaim LUNA-008 di COORDINATION.md.

## G1 - Build staging

- Folder baru: tmp/luna007-stage-20261204/ (jangan pakai ulang folder lama).
- Ikuti prosedur staging yang terbukti di STATUS LUNA-005-PHASE6-STAGE: venv terisolasi, PyInstaller dari requirements-build.txt, bangun bridge.py dan vscode_mcp.py.
- Catat SHA-256 exe staging. Pastikan exe di root workspace TIDAK berubah (bandingkan hash sebelum dan sesudah).

## G2 - Uji staging (port 18623/18624 saja, bukan produksi)

Jalankan bridge staging di 18623/18624 dan verifikasi:
1. /status: versi benar.
2. Katalog tool lengkap: 30 tool VS Code + 26 tool Word.
3. get_bridge_health OK.
4. Origin tidak ada di allowlist (misalnya chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa dan moz-extension://x) DITOLAK.
5. Origin ID ekstensi ini DITERIMA.
6. Tanpa header Origin diterima (sesuai test_bridge_health).
7. Tes B4 (file LF/CRLF dan non-UTF-8) lewat vscode_mcp.exe staging.
Hentikan proses staging dengan PID yang kamu mulai sendiri, lalu verifikasi port 18623/18624 sudah bebas.

## G3 - Pindai hasil build

Tidak boleh ada string "snapgent" di exe staging (pemeriksaan yang sama seperti sebelumnya; jelaskan cara pindainya di STATUS). Jika ditemukan, berhenti dan laporkan.

## GERBANG 1 - Berhenti, lapor ke user

Tulis STATUS (PASS atau PARTIAL) berisi: hash staging, hasil G2 per butir, hasil G3. Lalu minta DUA konfirmasi eksplisit dari user:
(a) tidak ada sesi Gemini aktif (tab Gemini dengan connector ditutup, tidak ada tugas berjalan);
(b) user menyetujui promosi ke produksi.
Jangan lanjut tanpa keduanya.

## G4 - Promosi (hanya setelah Gerbang 1 disetujui)

1. Cek ulang /status produksi: queue 0, busy kosong. Jika tidak, berhenti dan tanya user.
2. Verifikasi PID yang listen di 18613 dan 18614 adalah bridge.exe dari workspace ini (cek path exe-nya lewat powershell, bukan hanya nama).
3. Simpan exe lama (bridge.exe dan vscode_mcp.exe) ke folder backup baru, misalnya tmp/luna008-backup-20261204/. Catat SHA-256 lama dan baru.
4. Hentikan HANYA PID terverifikasi. Pastikan port 18613/18614 bebas.
5. Salin exe staging ke lokasi produksi, jalankan lewat start.bat pada port yang sama.
6. Verifikasi: /status (versi, queue 0), katalog 30 + 26 tool, origin ditolak/diterima seperti G2 (butir 4 dan 5) terhadap produksi.
7. Rencana pemulihan: jika langkah 5 atau 6 gagal, kembalikan exe dari backup, jalankan lagi lewat start.bat, verifikasi /status, lalu lapor. Jangan membiarkan produksi mati.

## G5 - Setelah promosi

- Tulis STATUS dengan label LIVE TEST PENDING.
- Minta user: reload ekstensi Chrome, buka Gemini, tekan Choose file lalu Start, pastikan bar menunjukkan target aktif dan jumlah tool, dan pastikan koneksi tidak ditolak. Jangan klaim lolos sebelum user melapor.
- Lepas klaim LUNA-008 di COORDINATION.md (DONE atau BLOCKED).

## G6 - Commit (hanya setelah user setuju, dan sebaiknya setelah live test lolos)

Tanyakan user. Usul: satu commit berisi bridge.py dan tests/test_bridge_health.py saja (pesan: R3 allowlist origin). Pakai git add dengan path spesifik dan opsi -c identitas di atas. Setelah commit, jalankan git status dan catat sisa file yang belum ter-commit.

## Gerbang yang menghentikan otomatisasi

- Gerbang 1 (konfirmasi tidak ada sesi aktif + persetujuan promosi).
- G5 (uji live user).
- G6 (persetujuan commit).
Di luar gerbang itu, kerjakan berurutan.

## Laporan akhir yang diharapkan

Ringkasan per fase: perintah dan hasil, hash lama dan baru, PID yang dihentikan, hasil uji origin, gap yang tersisa, apa yang LIVE TEST PENDING, dan gerbang yang menunggu user. Tulis juga ke STATUS.md.
