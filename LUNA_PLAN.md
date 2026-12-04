# LUNA_PLAN.md: Rencana Perbaikan Valet Bridge (hasil audit)

Dibuat dari hasil audit agen sebelumnya (hanya baca kode, belum ada perbaikan). Tugas Luna: verifikasi tiap temuan, lalu perbaiki satu per satu dengan hati-hati.

## 0. Aturan kerja (wajib, mode autopilot)

1. Satu temuan = satu siklus: baca kode terkait -> buktikan temuan masih valid -> perbaiki minimal -> tambah/ubah test -> jalankan test -> commit kecil. Jangan gabungkan banyak temuan dalam satu commit.
2. Jangan percaya daftar ini 100%. Nomor baris bisa bergeser. Kalau temuan ternyata salah atau sudah tidak berlaku, tandai `[SKIP: alasan]` dan lanjut.
3. Buat branch baru dulu (misalnya `fix/audit-2026-12`). Jangan kerja di branch utama.
4. Jalankan test dasar SEBELUM mengubah apa pun, dan catat hasilnya di bagian Log di bawah. Setelah tiap perbaikan, jalankan test lagi. Kalau ada test yang tadinya lulus lalu gagal, batalkan perubahan itu (git checkout file terkait) dan tandai `[BLOCKED]`.
5. Hati-hati dengan replay guard bridge: panggilan identik tanpa turn dalam jendela TURNLESS_REPLAY_TTL dijawab dari cache. Saat menjalankan run_tests atau perintah yang sama berulang, pakai `force: true` atau ubah argumen supaya benar-benar dijalankan.
6. Jangan melakukan hal berikut tanpa persetujuan pemilik: rebuild file .exe (bridge.exe, vscode_mcp.exe, dll), menghapus file, mengubah package.json atau dependency, mengubah lisensi, git push, force push, mengubah history git, mengedit di luar workspace.
7. Jangan menghapus kemampuan tool yang sudah ada. Kalau perbaikan keamanan mengubah perilaku (misalnya run_command), pilih opsi yang paling kompatibel, dokumentasikan di CHANGELOG.md, dan tulis di Log sebagai `[NEEDS-OWNER-REVIEW]`.
8. Kalau satu item terasa berisiko besar atau butuh keputusan desain, jangan menebak. Tandai `[NEEDS-OWNER-REVIEW]` dengan opsi dan rekomendasi singkat, lalu lanjut ke item berikutnya.
9. Baca file sebelum menulis. Jangan menulis ulang seluruh file untuk perubahan kecil; pakai edit/patch. Jaga gaya kode, encoding UTF-8, dan line ending yang ada.
10. Update checklist dan Log di file ini setelah tiap item (centang, tulis commit message singkat). Ini jadi titik lanjut kalau sesi terputus.
11. Tulis hanya fakta yang kamu verifikasi sendiri. Kalau tidak yakin, tulis `[VERIFY]`, jangan mengarang.

## 1. Konteks proyek

Valet Bridge: Gemini chat -> browser extension (gemini-extension/) -> bridge lokal port 18613 (bridge.py) -> vscode_mcp.py / word_mcp.py. Windows-only v0.1.0, GPL-3.0-or-later. File penting: bridge.py, vscode_mcp.py, word_mcp.py, word_presets.py, tray_app.py, valet_*.py, build.py, tests/. Dokumen: README.md, AGENTS.md, CLAUDE.md, PLAN.md, STATUS.md, CHANGELOG.md. Baca AGENTS.md dan CLAUDE.md dulu untuk konvensi proyek.

Gejala nyata yang dilaporkan: error `vscode MCP server stopped` dan sesekali `Open a project folder...` saat get_workspace_info. Fase 2 menargetkan ini.

## 2. Fase 1: Keamanan (prioritas tertinggi)

- [x] S1 (tinggi) [NEEDS-OWNER-REVIEW: runtime behavior retained; arbitrary commands must remain supported or receive an approved policy decision.] Verified `cmd.exe /c` and an unrestricted command path. Kept behavior for compatibility; clarified tool, README, and changelog warnings and added a regression assertion.
- [x] S2 Verified writable path helpers allowed `.git` paths; `normalize_target(..., for_write=True)` now rejects any case-insensitive `.git` path segment across file/directory mutations and patch operations. Regression coverage verifies the protected file remains unchanged.
- [x] S3 Verified `_iter_files` yielded symlinked entries and search/reference read their targets. `_iter_files` now skips symlink files/directories and symlink bases; tests simulate external symlink entries and verify search/reference/file enumeration omit them.
- [x] S4 Verified the stream gate checked only Origin, and the CORS helper echoed any nonempty Origin. Routes now require Host `127.0.0.1` or `localhost` with the configured stream port; CORS helper independently checks the allowlist. Tests cover invalid/wrong-port hosts and allowed localhost.
- [x] S5 Verified client frames accepted arbitrary event names and could override `seq`/`at`; `self` could break keyword dispatch. Added a fixed event allowlist, reserved internal fields, SSE newline sanitation, and 256 KiB serialized-frame bound (oversize frames retain only metadata). Regression tests cover injection, reserved keys, and size.
- [x] S6 Verified delete/move resolved final symlinks and `.git` delete protection was case-sensitive. Final symlinks are now preserved for delete/move, and `.git` matching is case-insensitive. A deterministic test simulates symlink resolution (actual symlink creation requires an unavailable Windows privilege here) and verifies target preservation.
- [x] S7 [NEEDS-OWNER-REVIEW: choose an allowlist/filter policy only after identifying required runtime variables.] Verified `MCPServer.start` copies the complete bridge environment then overlays per-server config. Preserved behavior; documented inheritance and added a regression test confirming inherited and configured values.
- [x] S8 [NEEDS-OWNER-REVIEW: any sandbox/allowlist beyond script names requires an owner-approved policy.] Verified name allowlisting does not constrain package script contents. Preserved execution behavior and clarified the tool description/README/CHANGELOG; added a description regression test.
- [x] S9 Verified path resolution/containment checks occur before a separate filesystem operation. Documented the remaining TOCTOU race in README and CHANGELOG; no unsafe synchronization workaround was introduced.

## 3. Fase 2: Stabilitas server MCP (penyebab dugaan 'server stopped')

Urutkan dengan R1-R4 dulu, karena paling mungkin menjadi penyebab.

- [x] R1 Verified `_run_process` inherited the server's JSON-RPC stdin. It now supplies `stdin=subprocess.DEVNULL`; a focused mock test asserts the subprocess boundary.
- [x] R2 Verified only `tools/call` had a local exception handler. Added a stdio request loop that logs ordinary request exceptions, sends a JSON-RPC error where possible, and continues. A broken response pipe is logged and terminates cleanly.
- [x] R3 [VERIFY: the original `charmap` log cause was not reproduced.] Verified stdout/stderr were configured but stdin was not; all file and subprocess text paths already specify UTF-8. Configured stdin too and added a non-ASCII decoding regression test.
- [x] R4 Verified decoded JSON was assumed to be a dict, and any integer ID could resolve a future. Reader now ignores non-object messages and server requests, accepts only exact integer IDs on response-shaped dicts, and logs broader read exceptions. Regression test covers array + request + matching response.
- [x] R5 Verified the reader's `finally` skipped pending futures once the process had an exit code. Pending futures are now failed whenever the still-current process reader stops; a regression test covers an already-exited child.
- [x] R6 Verified stop did not serialize with start and start caught only selected exceptions. Public stop now uses `_start_lock`; start uses its lock-held cleanup helper and handles cancellation/any ordinary exception without leaking the spawned child. Tests cover overlap and unexpected startup failure.
- [x] R7 Verified restart was unlocked and only caught OSError/RuntimeError. Added a shared bridge lifecycle lock around start/stop/restart and monitor recovery, catches ordinary restart failures, and still broadcasts status. Tests cover overlap, monitor lock acquisition, and unexpected restart failure.
- [x] R8 Verified catalog/health/broadcast work was outside the monitor's error handling; `broadcast` awaits client sends and can hang. Wrapped each iteration in logged exception handling, preserved cancellation, and set a finite 5-second broadcast timeout. Regression test hangs broadcast and confirms monitor progresses to its next iteration.
- [ ] R9 (sedang) Shutdown di `run()` (sekitar baris 1367-1373): `stream_runner.cleanup()` bisa menunggu koneksi SSE yang masih terbuka sampai shutdown_timeout aiohttp (lama), sementara tray hanya menunggu thread bridge 8 detik. Langkah teardown juga tidak dibungkus try/finally, jadi bila cleanup atau wait_closed melempar exception, `stop_servers()` dilewati dan proses anak tertinggal. Perbaikan: try/finally per langkah, `stop_servers()` selalu dijalankan, beri timeout atau tutup koneksi SSE lebih dulu.
- [ ] R10 (sedang) `_send` memanggil `drain()` di bawah `_write_lock` tanpa timeout; bila pipe penuh, semua permintaan ke server itu menggantung. Perbaikan: bungkus dengan `asyncio.wait_for`.
- [ ] R11 (sedang) Timeout dan disconnect tidak menghentikan tool yang sedang berjalan: `_request` hanya membuang future, tidak mengirim `notifications/cancelled`, dan di Windows `TimeoutExpired` hanya membunuh proses induk, proses cucu (misalnya node dari npm) jadi yatim. Perbaikan: kirim cancel bila didukung, dan di timeout subprocess pakai `taskkill /T /F` untuk membunuh pohon proses di Windows.
- [ ] R12 (sedang-tinggi, desain) Loop stdin di vscode_mcp.py sinkron: tool lambat (sampai 300 detik) memblokir ping dan tools/list sehingga bridge bisa mengira server mati. Opsi: jalankan tools/call di worker thread dengan penulisan stdout yang diserialisasi. Ini perubahan arsitektur: `[NEEDS-OWNER-REVIEW]`, kerjakan paling akhir di fase ini dan hanya jika R1-R11 selesai dan test stabil.
- [ ] R13 (sedang) Deteksi root workspace (`get_root` / `_vscode_active_folder`) tidak stabil: menjalankan `tasklist` tiap panggilan (timeout 5 detik) dan hasil None membuat semua tool gagal dengan 'Open a project folder...'; prioritas storage.json dari Code/Insiders/VSCodium bisa memilih folder yang salah; pencocokan 'Code.exe' terlalu longgar; multi-root (.code-workspace) dan skema URI non-file tidak ditangani; `ZS_WORKSPACE` yang tidak valid diabaikan tanpa peringatan. Perbaikan bertahap: cache hasil terakhir yang valid dengan TTL singkat, retry satu kali, log peringatan untuk env tidak valid. Gejala 'Open a project folder...' sempat muncul sekali lalu pulih sendiri (transient).
- [ ] R14 (rendah) Kegagalan di `tools/list` karena folder tidak terdeteksi menyembunyikan semua tool kecuali get_bridge_health tanpa pesan. Perbaikan: pesan/log yang jelas.
- [ ] R15 (rendah) Kecil di vscode_mcp.py: `notifications/*` selain initialized dibalas error `-32601` dengan `id: null` (seharusnya diabaikan), JSON rusak dibuang tanpa respons, `protocolVersion` dikunci '2024-11-05'. Perbaikan: abaikan notifikasi tak dikenal.
- [ ] R16 (rendah) `_read_stderr` hanya menangani CancelledError; bila loop berhenti karena ValueError, pipe stderr tidak dikuras dan child bisa macet menulis stderr sementara `alive` tetap True. Perbaikan: tangani exception dan tandai server bermasalah.
- [ ] R17 (rendah) Buffer 128 MB (`limit=128*1024*1024`) di stdout/stderr; respons terlalu besar menggagalkan semua future pending (bukan hanya yang terkait) dan pembuangan chunk bisa memotong awal pesan berikutnya. Perbaikan: gagalkan hanya future terkait dan jaga batas pesan.

## 4. Fase 3: Bug fungsional dan konsistensi

- [ ] F1 (sedang) `read_file_lines` memanggil `read_file` yang memotong isi di MAX_FILE_CHARS (200.000), jadi baris setelah titik potong tidak bisa dibaca, dan teks `[truncated]` ikut dihitung sebagai baris. `get_file_outline` punya masalah sama. Perbaikan: baca file per baris langsung tanpa pemotongan, dan beri peringatan di outline bila dipotong. Batas 1000 baris per request juga perlu masuk ke deskripsi tool.
- [ ] F2 (sedang) `_run_process`: keluaran memakai `stdout.strip() or stderr.strip()` sehingga stderr hilang bila stdout terisi. Di log, `run_command` gagal dengan pesan kosong 12 kali (`Command exited with status 1:` tanpa isi). Perbaikan: gabungkan stdout dan stderr dengan label.
- [ ] F3 (sedang) Validasi parameter: KeyError mentah bocor sebagai pesan (`'path'`, `'edits'`). Dispatch tidak memvalidasi tipe argumen (`args` string di-splat per karakter, `max_depth`/`start_line` string melempar error mentah; `arguments` bukan dict). Perbaikan: validasi parameter wajib dan tipe, pesan error yang menyebut nama parameter yang kurang.
- [ ] F4 (sedang) Replay guard (bridge.py `_call_tool` sekitar baris 1027-1040): panggilan tanpa turn yang identik dalam TURNLESS_REPLAY_TTL dijawab dari cache, termasuk tool dengan efek samping (run_tests, run_command, git_commit, git_status setelah edit). Perbaikan: cache hanya untuk tool read-only atau hapus cache untuk tool berefek samping. Juga: signature tidak memuat `server` (cek replay terjadi sebelum cek isolasi server), dan `_last_calls.pop` (baris sekitar 1043) jalan sebelum validasi tool sehingga panggilan yang ditolak menghapus cache sebelumnya. Cache hanya menyimpan satu entri per klien dan dihapus saat disconnect (risiko memori rendah).
- [ ] F5 (rendah) Isolasi server opsional: tanpa field `server`, tool dari server mana pun boleh dipanggil. Tool ganda di dua server menghasilkan pesan menyesatkan 'Unknown or unavailable MCP tool' padahal sebenarnya ambigu. Perbaikan: pesan error yang tepat; keputusan soal mewajibkan `server` adalah `[NEEDS-OWNER-REVIEW]`.
- [ ] F6 (rendah) Timeout NaN atau boolean lolos validasi dan menjadi 1 detik; batas bridge 300 detik sama dengan timeout run_project_script sehingga bridge bisa menyerah lebih dulu. Perbaikan: validasi angka (`math.isfinite`, bukan bool) dan beri margin timeout.
- [ ] F7 (rendah) `hub._busy` memakai `str(call_id)` sebagai key global (baris sekitar 1078-1079), bukan per koneksi, sehingga dua klien dengan id sama saling menimpa. ID fallback dari tool_name+milidetik bisa bertabrakan. Perbaikan: sertakan client_key di key. `[VERIFY]` dulu dengan membaca kode.
- [ ] F8 (rendah-sedang) `MCPServer.call_tool` membungkus hasil non-dict tanpa `'type': 'text'`, sehingga `_call_tool` (hanya mengambil item bertipe text) menghasilkan teks kosong namun `ok:true`; `content: null` melempar TypeError; hasil None menjadi teks 'None'. Perbaikan: bentuk hasil yang konsisten.
- [ ] F9 (rendah) Di `_call_tool`, bila `_send_client` pada jalur sukses melempar exception (koneksi putus), kode jatuh ke `except Exception`, mencoba mengirim lagi, dan `hub.end` mencatat gagal padahal tool berhasil. Juga error lama (`self.error`) bisa dikembalikan saat server offline. Perbaikan: pisahkan error pengiriman dari error eksekusi.
- [ ] F10 (rendah) Handler `_run` membalas error `tool_result` juga untuk frame stream/progress fire-and-forget; tidak ada batas antrean task per koneksi (`max_queue=256` tidak membantu karena task dibuat langsung per pesan, max_size 128 MB). Perbaikan: batasi jumlah task menunggu per koneksi dan jangan balas untuk frame yang tidak mengharapkan balasan.
- [ ] F11 (rendah-sedang) `apply_patch`: tiap edit dievaluasi terhadap isi hasil edit sebelumnya, bukan isi asli, sehingga 'must match exactly once' menyesatkan. Perbaikan: validasi terhadap isi asli atau dokumentasikan perilaku, jangan menulis bila ada yang gagal.
- [ ] F12 (rendah-sedang) Penulisan tidak atomik: write_file/edit_file memakai mode 'w' yang langsung mengosongkan file. Perbaikan: tulis ke file sementara di folder yang sama lalu `os.replace`. Jaga line ending dan izin file.
- [ ] F13 (rendah) `move_file`: symlink sumber menyebabkan target yang dipindah dan link tertinggal rusak; rename hanya beda huruf besar/kecil (a.py ke A.py) gagal di Windows dengan 'Destination already exists'. `read_files`: satu file bermasalah menggagalkan seluruh batch dan tidak ada batas total keluaran (hingga sekitar 10 MB). Perbaikan: kembalikan hasil parsial per file dan beri batas gabungan.
- [ ] F14 (rendah-sedang) `search_files`/`find_references` membaca seluruh file tanpa batas ukuran atau pengecualian biner (bridge.exe sekitar 10 MB ikut dipindai). `list_tree` memakai `is_dir()` yang mengikuti symlink padahal `os.walk` tidak turun ke sana. `IGNORED_DIRECTORIES` diam-diam melewati dist dan build. Perbaikan: batas ukuran, lewati biner, beri catatan di hasil bila ada yang dilewati.
- [ ] F15 (rendah) `run_tests` tidak fallback ke pytest/dotnet bila package.json ada tapi tanpa script test. `get_project_info` hanya mencari manifest di root. `get_workspace_info` menjanjikan 'Git status' padahal hanya mengembalikan `is_git_repository`. Perbaikan: perbaiki perilaku atau deskripsinya.
- [ ] F16 (rendah) Pesan error edit_file 'The exact old_text was not found.' (terjadi 7 kali di log) tidak menunjukkan baris terdekat atau perbedaan whitespace/CRLF. Perbaikan: tambahkan petunjuk perbedaan.
- [ ] F17 (sedang, Word MCP) `apply_report_template` gagal berulang dengan error COM `(-2147467259, 'Unspecified error', None, None)` (6 kali di log, 15:18-15:49). Perbaikan: bungkus error COM dengan konteks yang bisa ditindaklanjuti (langkah mana yang gagal, apakah Word terbuka, template/preset apa). Butuh Word terpasang untuk reproduksi `[VERIFY]`; kalau tidak bisa direproduksi, cukup perbaiki penanganan error.
- [ ] F18 (rendah) Konsistensi: tool list tidak cocok (list_commands di sesi ini mengembalikan 28 tool, README dan source menyebut 30, termasuk find_references dan get_bridge_health). STATUS.md mencatat vscode_mcp.exe di root tidak di-rebuild. Verifikasi hanya dengan membaca; JANGAN rebuild exe, laporkan ke pemilik. Sisa branding lama: `clientInfo.name` masih `gemini-connector-bridge`, path `.snapgent/skills` di find_files gagal terus di log, default port 18613 ditulis literal di `get_bridge_health` (duplikasi DEFAULT_PORT), komentar/docstring `run()` soal sinyal tidak sesuai kode, Ctrl+C di Windows (`add_signal_handler` NotImplementedError, KeyboardInterrupt tidak ditangkap), perubahan daftar tool tanpa perubahan status alive tidak memicu rebuild katalog.
- [ ] F19 (rendah) Log: `logs/bridge_debug.log` besar (lebih dari 2.400 baris dalam dua hari) tanpa tanda rotasi; baris 844 mencatat User-Agent dan Sec-WebSocket-Protocol tiap koneksi. Perbaikan: RotatingFileHandler. Fallback `_serve_bridge` menelan error pertama tanpa log (baris sekitar 1304-1305): tambahkan log.

## 5. Hal yang sudah dicek dan TIDAK perlu diperbaiki

- `normalize_target` (resolve lalu cek root) sudah benar untuk `..` dan symlink keluar workspace pada path awal.
- `TimeoutExpired` di `_run_process` tertangkap oleh `except Exception` di tools/call (sekitar baris 807), jadi server tidak crash. Yang tersisa hanya proses cucu yatim (lihat R11).
- Bridge sudah memakai UTF-8 di jalur pipe (baris sekitar 449, 532, 561); error charmap berasal dari sisi child (lihat R3).
- `hub.end` selalu dipanggil lewat finally di `_call_tool`, jadi entri busy tidak bocor saat cancel.
- `TypeError` karena key `event` tidak terjadi (payload.pop('event') dilakukan sebelum publish).
- Log yang dicek tidak berisi bukti langsung 'vscode MCP server stopped'; penyebab pasti belum terbukti. Pesan itu berasal dari `MCPServer.stop()` (sekitar baris 424). Jalur paling masuk akal: R1, R2, R3, R5, R6, R7. Setelah fase 2, kalau ada log baru, cocokkan lagi.
- Bridge start/stop sangat sering di log (misalnya selang sekitar 10 detik pada 21:06 dan 22:48). Belum diketahui apakah itu tes otomatis di tests/ atau loop restart sungguhan `[VERIFY]` (cek apakah tests/ memang memulai dan menghentikan bridge).

## 6. Verifikasi akhir

- Semua test lulus (jalankan run_tests dengan `force: true`), dan test baru untuk tiap perbaikan penting (R1, R3, R4, S2, S5, F1, F2, F4 minimal).
- `git diff --stat` ditinjau; tidak ada file di luar lingkup yang berubah.
- CHANGELOG.md diperbarui ringkas. STATUS.md/README.md hanya disesuaikan bila faktanya berubah (misalnya jumlah tool, perilaku run_command).
- Tulis ringkasan akhir di bagian Log: apa yang selesai, apa yang `[SKIP]`, `[BLOCKED]`, `[NEEDS-OWNER-REVIEW]`.

## 7. Log kemajuan (Luna isi di sini)

- Baseline test (sebelum perubahan): PASS `npm test` (static guard, 16 parser assertions, 2 Gemini fixtures, browser layout, 115 Python unittest; 1.225s).
- Branch: `fix/luna-audit-2026-12-05` (dibuat dari `feature/valet`; worktree awal hanya memiliki `LUNA_PLAN.md` untracked).
- Item selesai / commit: S1 documented with compatibility-preserving warning and regression test (`6a77e35`); S2 blocks `.git` mutations (`ad10fa9`); S3 skips search/list symlinks (`7979ce6`); S4 checks stream Host/CORS allowlist (`1e4acc7`); S5 validates/bounds progress frames (`14840f9`); S6 handles symlink mutations and case-insensitive `.git` protection (`9aa9b95`); S7 documents inherited MCP environment with regression test (`04fc0b3`); S8 documents non-sandboxed project scripts (`b4d53aa`); S9 documents TOCTOU risk (`ef72533`); R1 sets subprocess stdin to DEVNULL (`64e1809`); R2 isolates request errors (`407d67f`); R3 configures UTF-8 stdio (`754cabc`); R4 validates MCP stdout response shapes (`b7bd2af`); R5 fails pending requests when reader exits (`41fdbf3`); R6 serializes start/stop and cleans up startup exceptions (`211c933`); R7 serializes restart/monitor recovery and preserves broadcast on errors (`2d9ddb3`); R8 recovers monitor loop and bounds broadcast (commit pending).
- Item skip / blocked / butuh keputusan pemilik: ...

## 8. Prompt untuk Luna

Kamu bekerja otonom di workspace ini. Baca dulu AGENTS.md, CLAUDE.md, dan LUNA_PLAN.md (file ini) sampai habis. Tugasmu: mengerjakan LUNA_PLAN.md berurutan dari Fase 1 sampai Fase 3 dengan sangat hati-hati dan teliti, sesuai Bagian 0 (aturan kerja).

Urutan kerja: (1) buat branch baru dan jalankan test baseline, catat hasilnya di Bagian 7; (2) untuk setiap item, verifikasi dulu temuannya dengan membaca kode saat ini, perbaiki seminimal mungkin, tambahkan atau perbarui test, jalankan test, lalu commit kecil dengan pesan yang jelas (git_add hanya file terkait); (3) centang item dan isi Log setelah tiap item supaya bisa dilanjutkan bila sesi terputus; (4) bila ada test yang rusak karena perubahanmu, batalkan perubahan itu dan tandai item sebagai BLOCKED.

Larangan keras tanpa persetujuan pemilik: rebuild .exe, hapus file, ubah package.json atau dependency, push, ubah history git, edit di luar workspace. Jangan menghapus kemampuan tool yang sudah ada. Untuk keputusan desain atau perubahan perilaku (S1, S7, S8, F5, R12), pilih opsi paling kompatibel atau tandai NEEDS-OWNER-REVIEW lalu lanjut.

Ingat replay guard bridge: gunakan `force: true` saat memanggil ulang run_tests atau perintah identik. Jangan mengarang fakta; tandai ketidakpastian dengan [VERIFY]. Kerjakan satu item sampai tuntas sebelum pindah ke item berikutnya. Di akhir, berikan ringkasan: item selesai, skip, blocked, dan yang butuh keputusan pemilik.
