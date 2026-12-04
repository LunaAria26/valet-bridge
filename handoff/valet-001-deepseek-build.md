# TASK VALET-001 - Aplikasi tray latar belakang, toggle persona, UI bar/popup, ganti nama

Repo: <workspace>
Ditulis oleh: Claude (perencana), 2026-12-04. Pelaksana: DeepSeek. Penguji: Luna (lihat handoff/valet-002-luna-testing.md).
Baca dulu: AGENTS.md, COORDINATION.md, 8 entri teratas STATUS.md, README.md, start.bat, bridge.py (seluruhnya, terutama run, MCPServer.start/stop, Bridge.load_config, _build_stream_app, _origin_allowed), gemini-extension/core/config.js (buildSystemPrompt), gemini-extension/popup.js dan popup.html, tests/test_static_guard.js.

## 0. Tujuan

Produk baru bernama **Valet Bridge** (nama final, sudah diputuskan user; di kode jadikan SATU konstanta). Hasil akhir:

1. `valet.exe` berjalan di latar belakang tanpa jendela konsol, tampil sebagai ikon di system tray Windows (area show hidden icons), menjalankan bridge dan semua server MCP.
2. Ekstensi punya toggle persona on/off.
3. Bar di chat Gemini dan popup ekstensi didesain ulang secara kreatif tapi tetap konsisten dengan design token yang ada.
4. Nama produk diganti dari 'Gemini Connector' (di fase terakhir, lewat satu konstanta).

Kerjakan HANYA yang ada di dokumen ini. Setiap fase = satu commit kecil. Berhenti di setiap gerbang.

## 1. Keadaan saat ini (sudah diverifikasi Claude lewat baca kode)

- start.bat: mengisi env var (ZS_BRIDGE_PORT=18613, ZS_BRIDGE_STREAM_PORT=18614, ZS_BRIDGE_ALLOWED_EXTENSION_IDS, ZS_WORKSPACE), mematikan instance lama lewat netstat+taskkill, lalu menjalankan bridge.exe di jendela konsol.
- bridge.py membaca env var itu SAAT IMPORT sebagai konstanta modul (PORT, STREAM_PORT, ALLOWED_EXTENSION_IDS, EXTRA_ORIGINS). Entry point: `asyncio.run(run())` di baris paling bawah.
- log() memanggil print(); pada build tanpa konsol sys.stdout bernilai None.
- run() memasang SIGINT/SIGTERM lewat loop.add_signal_handler; di Windows blok itu dilewati diam-diam. stop_event adalah variabel lokal run().
- MCPServer.start memakai asyncio.create_subprocess_exec tanpa creationflags. Server dibaca dari config.json (di-ignore Git, berisi path absolut): `vscode` (vscode_mcp.exe) dan `word` (python word_mcp.py).
- ALLOWED_EXTENSION_IDS kosong berarti SEMUA origin ekstensi diizinkan (lihat _origin_allowed). Default exe tidak boleh kosong.
- Live view sudah ada: http://127.0.0.1:18614/ dengan /status dan /events.
- Persona ada di DUA tempat dalam buildSystemPrompt (config.js): kalimat FIRST ACTION yang menyebut 'addressing the user as Sensei', dan butir pertama blok 'Voice and progress'. tests/test_static_guard.js memeriksa kalimat persona (sekitar baris 279-287).
- popup.js menulis 'Run start.bat' saat bridge offline.
- Dependensi: websockets, aiohttp, pywin32 (Windows). Build lama memakai PyInstaller (requirements-build.txt). *.spec di-ignore Git dan folder staging lama sudah dihapus: resep build yang terbukti TIDAK ada lagi di disk. Cari dulu di README.md dan STATUS.md (kata kunci PHASE6, PyInstaller, spec); jika tidak ketemu, tulis resep baru di fase F8 dan catat sebagai gap.

## 2. Keputusan yang sudah final (jangan diubah tanpa tanya user)

- Library tray: pystray + Pillow. Tray di thread utama, bridge asyncio di thread latar belakang (event loop sendiri; di Windows gunakan ProactorEventLoop supaya subprocess jalan di luar thread utama).
- Satu exe, banyak mode: `valet.exe` (tray), `valet.exe --mcp word`, `valet.exe --mcp vscode` jika vscode_mcp.py aman digabung (periksa dulu isolasi stdout/stdin-nya; MCP lewat stdio, JANGAN mencetak apa pun ke stdout selain protokol). Jika vscode tidak aman digabung, biarkan vscode_mcp.exe terpisah dan catat alasannya.
- Build: PyInstaller **onedir**, --noconsole. Bukan onefile.
- Autostart: default MATI. Toggle di menu tray, lewat kunci registry HKCU Run (tanpa hak admin, tanpa Task Scheduler).
- Persona: default ON (perilaku sekarang tidak berubah).
- Toggle persona di tengah chat: berlaku untuk percakapan baru dan untuk pengiriman ulang prompt berikutnya (RESEND_SYS_EVERY). UI harus memberi label jelas 'berlaku di chat baru'. Jangan membuat mekanisme sisip-di-tengah-chat.
- Jangan ubah port (18613/18614; 17613/17614 milik bridge Claude lain) atau logika allowlist origin.

## 3. Aturan kerja (WAJIB)

1. Kerja di branch baru `feature/valet` dari master. Jangan commit ke master. JANGAN push, tidak ada remote.
2. Klaim file di COORDINATION.md (ID: VALET-001) sebelum mengedit. Catat tiap fase di STATUS.md (entri baru paling atas; label PASS / PARTIAL / BLOCKED / LIVE TEST PENDING).
3. Setelah tiap fase jalankan `npm test` dan `python -m py_compile` untuk semua .py. Harus hijau sebelum commit. Jika gagal, perbaiki perubahan fase itu sendiri; jangan git reset/checkout/clean/stash.
4. Identitas git sudah diset lokal (Maki). JANGAN ubah git config. JANGAN tambahkan trailer Co-authored-by atau identitas lain di pesan commit. Format pesan: `[V1] deskripsi singkat`.
5. Jangan git_add seluruh workspace; stage path spesifik. Jangan commit: *.exe, *.spec, config.json, logs/, tmp/, dist/, build/, venv, __pycache__.
6. Jangan menulis path pribadi (drive lokal, nama user Windows) ke file ter-track; pakai placeholder seperti <workspace>.
7. Jangan menyentuh: branch backup-pre-rewrite, tmp/luna008-backup-20261204/, port 17613/17614, tests/fixtures/ (kecuali fixture baru yang memang diminta), .git.
8. Jangan taskkill berdasarkan nama image. Hentikan HANYA PID yang kamu mulai sendiri dan sudah diverifikasi path exe-nya.
9. Uji bridge baru hanya di port 18623/18624, jangan di produksi 18613/18614 sampai user setuju.
10. Tidak ada tebakan. Jika ada yang tidak bisa dipastikan (perilaku Windows, DOM Gemini), tulis sebagai gap di STATUS.md dan berhenti di gerbang terdekat. Jangan mengklaim lolos tanpa output perintah. Uji live di browser/tray hanya boleh dinyatakan lolos setelah user atau Luna melaporkan.
11. Perubahan UI in-page: baca dulu kode bar dan menu di main.js (cari zs-bar, zs-target-btn, zs-mcp-pop, HUD_HIDDEN_KEY) sebelum mengedit. Jangan hardcode warna di luar blok DESIGN TOKENS. Hormati prefers-reduced-motion. Jaga kontrak #zs-root (z-index 2147483647, pointer-events none). Popup dan overlay token harus tetap sinkron (tes statis memeriksanya).
12. Jika bash/pip/PyInstaller gagal karena lingkungan, berhenti dan laporkan perintah dan error persisnya. Jangan improvisasi cara yang mengubah sistem.

## F0 - Verifikasi awal (read-only)

- git status (harus bersih), git log -3, daftar branch. Buat branch feature/valet. CATATAN: pada STATUS terakhir (LUNA-008) worktree masih berisi perubahan lama yang belum di-commit (dokumen, file ekstensi, beberapa handoff). Jika git status tidak bersih, JANGAN commit, stage, atau membuang perubahan itu; berhenti di F0, laporkan daftarnya, dan tunggu keputusan user.
- Jalankan npm test dan py_compile; catat hasilnya sebagai baseline.
- Audit _build_stream_app: apakah /status, /events, dan / memeriksa Origin? Menu tray dan live view akan memakainya. Catat temuan di STATUS.md. Jangan mengubah perilaku tanpa persetujuan user; jika ada celah, laporkan sebagai gap.
- Cari resep build lama (lihat bagian 1). Catat hasilnya.
- Klaim VALET-001 di COORDINATION.md.

## F1 - Fondasi bridge (tanpa UI)

Perubahan minimal pada bridge.py; CLI `py -3 bridge.py` harus berperilaku sama seperti sekarang.

1. log() aman saat sys.stdout None: bungkus print dengan pengecekan atau try/except. Pastikan logging.basicConfig tetap menulis ke logs/bridge_debug.log.
2. run() menerima stop_event opsional dari luar (parameter), dan menyediakan cara memicunya lintas thread (`loop.call_soon_threadsafe(stop_event.set)`). Perilaku signal handler lama tetap ada.
3. MCPServer.start memakai creationflags=CREATE_NO_WINDOW (0x08000000) di Windows (sys.platform == 'win32'); tidak mengubah apa pun di platform lain.
4. Port, stream port, allowed IDs, dan extra origins dibaca lewat fungsi/objek settings (bukan konstanta saat import) supaya tray bisa memberi default internal dan membaca config. Default ID ekstensi = nilai yang sekarang ada di start.bat. Env var tetap menimpa default.
5. Tes baru di tests/ (pola test_bridge_health.py): log aman tanpa stdout; stop_event eksternal menghentikan run(); default allowlist tidak kosong; env var menimpa default.
Gate: npm test hijau; `py -3 bridge.py` di port 18623/18624 jalan dan /status benar. Commit: [V1] bridge foundation.

## F2 - Lifecycle

1. Satu instance: named mutex Windows (pywin32 win32event.CreateMutex) dengan nama unik per workspace-exe. Instance kedua membuka live view lalu keluar; JANGAN membunuh proses lain berdasarkan port.
2. Job Object (pywin32 win32job) dengan JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE; masukkan proses MCP anak ke job tersebut. Jika tray mati paksa, anak harus ikut mati.
3. Shutdown bersih: Quit memicu stop_event, menunggu stop_servers, lalu keluar; ada batas waktu, lalu tree-kill PID anak yang kita mulai sendiri.
Gate: tes otomatis untuk bagian yang bisa diuji (mock); sisanya ditandai LIVE TEST PENDING untuk Luna. Commit: [V2] single instance and child lifecycle.

## F3 - Tray minimal

Buat tray_app.py (entry point exe). Ikon, tooltip, menu: Buka live view, Keluar. Ikon digambar dengan Pillow (tanpa file gambar biner baru di repo kecuali SVG/PNG kecil yang memang perlu). Tiga warna: hijau idle, kuning sibuk, merah error/server mati. Gate: py_compile + tes mock; uji visual oleh Luna/user. Commit: [V3] minimal tray.

## F4 - Menu lengkap dan autostart

Tambahkan: ringkasan status dinamis (poll /status tiap beberapa detik, jangan lebih sering dari 2 detik), Buka folder log, Buka config.json, Restart bridge, toggle 'Jalankan saat Windows start' (HKCU Run, default mati; baca status dari registry, jangan dari variabel), Keluar. Perintah autostart harus menunjuk path exe yang sedang berjalan. Gate: tes mock untuk fungsi registry (jangan menyentuh registry asli dalam tes otomatis). Commit: [V4] full tray menu and autostart.

## F5 - Konfigurasi

1. config.example.json (ter-track, tanpa path pribadi). Dalam mode exe, command server MCP diresolusi relatif terhadap folder exe.
2. Jika config.json tidak ada: tray menampilkan notifikasi jelas dan menawarkan membuat dari contoh; bridge tidak diam-diam memakai {}.
3. Pembuatan config.json dilakukan oleh aplikasi saat dijalankan, bukan oleh commit.
Gate: tes untuk resolusi path dan kasus config hilang. Commit: [V5] config handling.

## F6 - Toggle persona

1. Kunci storage baru `zsPersonaEnabled` (default true bila tidak ada), mengikuti pola zsCustomPrompt di main.js (getter di objek ui; systemPrompt() meneruskannya).
2. buildSystemPrompt menerima opsi `persona` (default true). Jika false:
   - FIRST ACTION: ganti ke 'reply with ONE short sentence that you are ready' tanpa menyebut Sensei.
   - Butir persona di 'Voice and progress' diganti SATU kalimat: 'Use a clear, neutral, professional tone; do not adopt a character.' Butir progress lain tetap.
   - Tidak boleh ada kata 'Sensei', 'saya', 'Peace, peace', atau 'maid' di prompt saat persona off.
3. Jalur resend (RESEND_SYS_EVERY) memakai nilai toggle terbaru.
4. Ubah tests/test_static_guard.js: persona ON harus tetap lolos pemeriksaan yang sekarang; tambah pemeriksaan persona OFF. Jangan melemahkan pemeriksaan lain.
5. Tombol toggle ditempatkan di F7.
Gate: npm test hijau; Luna membandingkan prompt on/off. Commit: [V6] persona toggle.

## F7 - UI bar Gemini dan popup

Baca dulu kode bar/menu (lihat aturan 11). Ide yang boleh dikerjakan (pilih yang konsisten dengan kode; jangan lebih dari yang perlu):

- Chip status bridge di bar: titik hijau/kuning/merah dan teks pendek ('Online - 2 server', 'Sibuk: edit_file 3s'), memakai data yang sudah ada (/status atau pesan status dari background).
- Switch persona di bar dan di menu, ikon berubah antara mode persona dan netral, dengan label 'berlaku di chat baru'.
- Saat bridge offline: ganti teks 'Run start.bat' (popup.js dan bar) menjadi petunjuk membuka aplikasi tray Valet.
- Ringkasan sesi: jumlah perintah, durasi, token estimasi dari data yang sudah dihitung.
- Popup: lencana status, switch persona (membaca kunci yang sama lewat storage.onChanged), tombol Buka live view.
- Kreativitas boleh di tampilan dan mikro-interaksi, bukan di perilaku kirim/parse. Jangan mengubah logika parser, penghitung token, atau pengiriman perintah.
Gate: npm test hijau (static guard termasuk kontras warna); uji live oleh user. Commit per bagian kecil: [V7a], [V7b], dst.

## F8 - Build

1. Skrip build yang ter-track (build.ps1 atau build.py): venv terisolasi, requirements-build.txt, PyInstaller onedir --noconsole, nama keluaran valet. Tambahkan pillow dan pystray ke requirements.txt.
2. Output ke folder yang di-ignore Git (dist/ atau tmp/). Jangan menaruh exe hasil build menimpa bridge.exe/vscode_mcp.exe produksi.
3. Catat SHA-256 hasil build di STATUS.md dan jelaskan cara memindai string 'snapgent' (tidak boleh ada).
4. Uji bundle di port 18623/18624: /status, katalog tool lengkap, origin ditolak/diterima seperti LUNA-008 G2.
Gate: berhenti dan lapor; user yang memutuskan promosi ke produksi. Commit: [V8] build script.

## F9 - Ganti nama dan dokumen

Satu konstanta nama produk; ganti 'Gemini Connector' di prompt, judul jendela/log/tray, manifest, README, dan tes secara konsisten. Jangan mengganti prefix internal `zs-` dan jangan ubah ID ekstensi. Hindari 'Gemini' sebagai bagian nama produk (merek dagang Google); 'Gemini' boleh muncul sebagai deskripsi kompatibilitas. Update README.md dan STATUS.md. Nama final adalah Valet Bridge (sudah diputuskan user, tidak perlu bertanya lagi). Commit: [V9] rename and docs.

## Gerbang yang menghentikan otomatisasi

- Akhir F0 (laporkan temuan audit stream server dan resep build).
- Akhir F4 (uji tray manual oleh Luna/user).
- Akhir F7 (uji live UI oleh user).
- Akhir F8 (promosi ke produksi butuh persetujuan user).
- (Gerbang awal F9 dihapus: nama final Valet Bridge sudah diputuskan user.)
Di luar itu, kerjakan berurutan.

## Laporan akhir yang diharapkan

Per fase: commit hash, perintah dan hasil tes, file yang berubah, gap tersisa, apa yang LIVE TEST PENDING. Tulis juga ke STATUS.md. Lepas klaim VALET-001 di COORDINATION.md (DONE atau BLOCKED).
