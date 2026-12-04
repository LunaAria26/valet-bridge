# TASK VALET-002 - Pengujian Luna untuk VALET-001 (Valet Bridge)

Repo: <workspace>
Ditulis oleh: Claude (perencana), 2026-12-04. Pelaksana pembangunan: DeepSeek (lihat handoff/valet-001-deepseek-build.md). Penguji: Luna.
Baca dulu: AGENTS.md, COORDINATION.md, 8 entri teratas STATUS.md, handoff/valet-001-deepseek-build.md.

## 0. Peran

Luna adalah PENGUJI. Luna TIDAK mengedit source (.py, .js, .css, .html, manifest, config). Luna hanya:
- menjalankan tes otomatis dan gate manual setelah DeepSeek menyelesaikan satu fase,
- mencatat hasil di STATUS.md (entri baru paling atas; label PASS / PARTIAL / BLOCKED / LIVE TEST PENDING),
- melaporkan temuan ke user. Perbaikan dikerjakan DeepSeek, bukan Luna.

Nama produk final: Valet Bridge. Port produksi 18613/18614 dan port Claude 17613/17614 tidak boleh disentuh. Semua uji bridge baru memakai port 18623/18624.

## 1. Aturan kerja (WAJIB)

1. Klaim VALET-002 di COORDINATION.md hanya untuk COORDINATION.md dan STATUS.md sebelum menulis.
2. Setelah tiap fase DeepSeek (commit [V1] sampai [V9] di branch feature/valet) jalankan: `npm test` dan `python -m py_compile` untuk semua .py. Catat perintah dan hasil persis. Jangan mengklaim lolos tanpa output.
3. Jangan git reset, checkout, clean, stash, push. Jangan commit apa pun; DeepSeek yang commit.
4. Jangan taskkill berdasarkan nama image. Hentikan hanya PID yang Luna mulai sendiri setelah path exe-nya diverifikasi.
5. Jangan menyentuh: branch backup-pre-rewrite, tmp/luna008-backup-20261204/, tests/fixtures/, .git.
6. Jangan menulis path pribadi (drive lokal, nama user Windows) ke file ter-track; pakai <workspace>.
7. Bagian yang butuh mata manusia (ikon tray tampak, UI Gemini) dicatat LIVE TEST PENDING untuk user. Luna hanya menyatakannya lolos jika Luna sendiri melihat buktinya atau user melaporkannya.
8. Jika perilaku tidak bisa dipastikan, tulis sebagai gap di STATUS.md dan berhenti di gate terdekat.

## 2. Pemeriksaan umum setiap fase

- `git log -1 --stat` : commit sesuai pesan `[Vn] ...`, tanpa trailer Co-authored-by, identitas git Maki.
- `git show --stat HEAD` : tidak ada *.exe, *.spec, config.json, logs/, tmp/, dist/, build/, __pycache__.
- `git diff HEAD~1 HEAD` : tidak ada path pribadi (drive lokal, nama user Windows).
- Port 17613/17614 dan 18613/18614 tidak muncul sebagai nilai baru di diff; logika `_origin_allowed` tidak berubah tanpa persetujuan user.
- `npm test` hijau dan `python -m py_compile` lulus.

## 3. Gate per fase

### F1 - Fondasi bridge
- Jalankan `py -3 bridge.py` dengan ZS_BRIDGE_PORT=18623 dan ZS_BRIDGE_STREAM_PORT=18624. Cek `/status` di 18624 (versi, queue, busy). Hentikan hanya PID yang Luna mulai.
- Cek tes baru: log aman tanpa stdout, stop_event eksternal, default allowlist tidak kosong, env var menimpa default.

### F2 - Lifecycle (gate manual utama)
- Pastikan instance kedua tidak berjalan ganda: jalankan dua kali pada port uji; instance kedua membuka live view lalu keluar, dan TIDAK membunuh proses lain.
- Matikan paksa proses tray (hanya PID yang Luna mulai) lalu cek bahwa tidak ada proses MCP yatim (vscode_mcp, word_mcp) tersisa: periksa daftar proses anak sebelum dan sesudah. Catat PID dan jalur exe.
- Quit normal: proses berhenti bersih dalam batas waktu; port 18623/18624 bebas.
- Tandai bagian yang tidak bisa diuji otomatis sebagai LIVE TEST PENDING bila perlu mata user.

### F3 dan F4 - Tray dan menu (gate manual, berhenti di akhir F4)
- Ikon muncul di tray (area show hidden icons Windows 11; pengguna mungkin perlu menyeretnya ke taskbar sekali). Tiga keadaan warna: hijau idle, kuning sibuk, merah error/server mati. Laporan visual dari user.
- Menu: Buka live view, Buka folder log, Buka config.json, Restart bridge (bersih, tanpa proses yatim, port sama kembali), Keluar.
- Autostart: default MATI. Toggle menulis dan menghapus kunci HKCU Run yang menunjuk path exe yang sedang berjalan. Cek lewat `reg query` hanya baca; catat sebelum dan sesudah, lalu kembalikan ke keadaan semula. Jangan mengubah registry di luar kunci Valet Bridge.
- Poll /status tidak lebih sering dari tiap 2 detik (periksa log atau waktu panggilan).
- Config hilang: tray menampilkan notifikasi jelas dan menawarkan membuat dari config.example.json; bridge tidak diam-diam memakai {}.

### F5 - Konfigurasi
- config.example.json ter-track tanpa path pribadi. Pada mode exe command server MCP diresolusi relatif terhadap folder exe. Cek lewat tes dan baca file.

### F6 - Toggle persona
- Hasilkan prompt VS Code dan Word dengan persona ON dan OFF, simpan ke tmp/valet-prompt-compare/ (di-ignore Git).
- ON: identik dengan snapshot prompt sebelum perubahan (perilaku sekarang tidak berubah).
- OFF: tidak mengandung kata 'Sensei', 'saya', 'Peace, peace', atau 'maid'; kalimat FIRST ACTION dan butir 'Voice and progress' sesuai brief F6; butir progress lain tetap.
- Jalur resend memakai nilai toggle terbaru. Catat selisih panjang karakter on/off.
- Uji live di Gemini: LIVE TEST PENDING untuk user (toggle berlaku di chat baru dan pengiriman ulang prompt berikutnya, bukan di tengah chat).

### F7 - UI bar dan popup (gate manual, berhenti di akhir F7)
- `npm test` termasuk static guard kontras warna dan sinkron token popup/overlay.
- Periksa diff: tidak ada warna hardcode di luar blok DESIGN TOKENS; prefers-reduced-motion dihormati; kontrak #zs-root (z-index 2147483647, pointer-events none) utuh; logika parser, penghitung token, dan pengiriman perintah tidak berubah.
- Teks 'Run start.bat' tidak tersisa di popup.js dan bar; diganti petunjuk membuka aplikasi tray Valet Bridge.
- Uji live (bar, chip status, switch persona, popup, tombol live view): user yang melaporkan.

### F8 - Build (gate: berhenti, user putuskan promosi)
- Jalankan bundle onedir hasil build di folder bersih tanpa Python di PATH (uji dengan PATH minimal). Catat perintah persis dan hasil.
- Di port 18623/18624: /status, katalog tool lengkap, origin tidak terdaftar ditolak (403), origin ekstensi yang diizinkan dan permintaan tanpa Origin diterima, seperti LUNA-008 G2.
- Catat SHA-256 hasil build. Pindai string 'snapgent' (ASCII/UTF-8 dan UTF-16LE, tidak peka huruf besar-kecil): harus nol temuan.
- Pastikan build tidak menimpa bridge.exe dan vscode_mcp.exe produksi (bandingkan hash dengan nilai di STATUS.md LUNA-008 G4).

### F9 - Ganti nama dan dokumen
- Satu konstanta nama produk; 'Gemini Connector' tidak tersisa di prompt, judul jendela/log/tray, manifest, README, dan tes kecuali catatan sejarah di STATUS.md dan CHANGELOG.
- Prefix internal `zs-` dan ID ekstensi tidak berubah. 'Gemini' hanya muncul sebagai keterangan kompatibilitas.
- Cari dengan search_files (tanpa mengedit) dan lampirkan hasilnya.

## 4. Laporan

Per fase tulis di STATUS.md: commit hash yang diuji, perintah dan hasil, temuan, gap, dan apa yang LIVE TEST PENDING. Lepas klaim VALET-002 di COORDINATION.md (DONE atau BLOCKED) setelah fase terakhir.
