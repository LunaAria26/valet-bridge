# TASK luna-005 - Jadikan Gemini Connector independen + tombol Choose File (Word)

Repo: <workspace>
Dibuat oleh: Claude (audit read-only, tidak ada file kode yang diubah)
Baca dulu: AGENTS.md, COORDINATION.md, STATUS.md (aturan claim-before-edit berlaku)

## Tujuan

1. Hapus semua fitur peninggalan snapgent yang tidak relevan dengan Gemini Connector (Gemini-only, target VS Code + Microsoft Word).
2. Tambah tombol **Choose file** untuk mode Microsoft Word yang bisa dipakai SEBELUM Start.
3. Perbaiki bug yang ditemukan audit.

## Aturan kerja

- Claim semua file di COORDINATION.md sebelum edit. Diff kecil, laporkan file + rentang baris.
- Jangan ubah port, jangan sentuh E:\Work\Koding\snapgent-connector-main, jangan git destruktif.
- JANGAN percaya temuan di bawah secara buta: verifikasi tiap item dengan membaca kodenya sendiri sebelum menghapus. Audit ini memakai search_files, dan beberapa read_file_lines mengembalikan hasil kosong (lihat bagian C).
- Atribusi GPL/upstream di LICENSE, README, CHANGELOG sengaja dipertahankan. Jangan dihapus. Penanda kompatibilitas transkrip lama di gemini-extension/core/main.js (sekitar baris 5292, string "System note from snapgentV3") juga tetap dipertahankan.
- Setelah selesai: npm test, node --check semua JS, python -m py_compile, lalu update STATUS.md.

## A. Temuan terbukti (dari hasil pencarian)

### A1. Fitur Antislop rusak dan harus dihapus
- gemini-extension/core/main.js ~2076-2111: ANTISLOP_KEY, ANTISLOP_TARGETS, antislopEnabled, antislopApplies, antislopNames, antislopWordRules, setAntislopEnabled. Fungsi ini menulis SKILL.md ke workspace pengguna lewat create_file (~2101-2104).
- main.js ~2226: antislopRules: antislopWordRules() dikirim ke buildSystemPrompt.
- main.js ~3917-3927 dan ~4004-4008: baris toggle "Antislop" di menu model.
- gemini-extension/core/config.js ~208 dan ~240: parameter antislopRules.
- Bukti rusak: core/antislop-data.js TIDAK ada di folder core/ dan TIDAK ada di content_scripts manifest.json, jadi ZS_ANTISLOP tidak pernah terdefinisi. Toggle tampil tetapi tidak berfungsi.

### A2. Fitur Skills workspace harus dihapus
- main.js: loadWorkspaceSkills() didefinisikan ~2120 dan dipanggil di ~2100, ~2112, ~2468 (setiap Start), ~3875, ~3914 (setiap menu dibuka). Fungsi ini juga memakai setSkillEnabled dan skillsBlock di config.js ~240.
- Efek buruk: tiap Start dan tiap buka menu memicu find_files ke .gemini-connector/skills, yang gagal bila folder tidak ada dan membuat recent_error di /status tampak tidak sehat (tercatat di STATUS 10:35).
- Hapus: UI baris Skills di menu model, semua pemanggil, state terkait, dan skillsBlock di config.js. Pastikan tidak ada pemakai tersisa lewat search_files.

### A3. Sisa Roblox di sisi ekstensi
- config.js ~211: cabang if (targetServer !== "roblox") dan blok prompt legacy Roblox/Luau sampai ~309 (baris 247, 249, 307, 309 menyebut Roblox Studio, list_mcp_servers, execute_luau, multi_edit). Prompt aktif untuk VS Code/Word harus tetap utuh dan tidak berubah perilakunya. Catatan STATUS: penghapusan blok ini pernah gagal berulang kali lewat apply_patch. Gunakan pendekatan yang berbeda (mis. tulis ulang fungsi lewat write_file setelah backup, atau hapus per bagian kecil).
- parser.js ~17: komentar dan dukungan sufiks :Edit|:Server|:Client untuk datamodel Roblox. Verifikasi apakah regex parser masih memprosesnya, lalu hapus dengan menjaga 15 kasus di tests/test_parser.js tetap lulus (sesuaikan kasus yang memang khusus Roblox).
- main.js hanya komentar Roblox/Blender/Sketchfab: ~1041, ~1429, ~1527, ~1724, ~3256, ~4099, ~4384. Bersihkan komentar, dan cek ~4384 serta ~4099 apakah ada logika di sekitarnya.
- Komentar Discord tersisa di overlay.css ~233 dan main.js ~4223 (tidak ada tombol/tautan Discord aktif).

### A4. Sisa Roblox dan fitur server kustom di bridge.py
- Handler studio_status (~816-825), method _studio_status (~1085-1107), atribut _last_studio (~585), dan pemanggilan _process_running("RobloxStudioBeta.exe"). Ekstensi sudah berhenti memanggil studio_status (dihapus di F2.2b), jadi ini kode mati. Hapus, dan pastikan _process_running tidak dipakai di tempat lain sebelum dihapus.
- _change_server (~1109-1135) dengan penjaga server_id == "roblox" (~1116): jalur tambah/hapus server MCP kustom via config.json.
- gemini-extension/background.js ~415-424: case add_server dan remove_server. Tidak ada pengirimnya di main.js maupun popup.js (search "add_server" hanya cocok di background.js 415-417). Hapus semuanya sebagai satu kesatuan (background + handler bridge). Verifikasi dulu tidak ada pemanggil lain.
- JANGAN hapus restart_mcp: dipakai tombol di popup.js ~44 dan diteruskan di background.js ~410.

### A5. Bug: GITHUB_URL tidak terdefinisi
- main.js ~4051 memanggil navigator.clipboard.writeText(GITHUB_URL), tetapi tidak ada definisi GITHUB_URL di mana pun (search "GITHUB_URL" hanya cocok di 4051; baris 81 hanya komentar). tmp/rebrand.py tampaknya menghapus definisinya tanpa membersihkan pemakainya.
- Pemakaiannya ada di dalam try, sehingga kemungkinan ReferenceError tertangkap diam-diam. Baca konteks ~4036-4066, tentukan tombolnya (kemungkinan salin tautan unduh bridge), lalu hapus tombol itu atau definisikan URL yang benar. Karena proyek ingin independen, putuskan apakah tautan upstream snapgent memang layak ada. Rekomendasi: hapus.

### A6. Banner bridge masih "snapgent"
- Screenshot terminal pengguna menampilkan "snapgent bridge v3.9.14" dan kotak "Gemini Connector bridge is running" bercampur.
- Sumber bridge.py sudah bersih dari kata snapgent (tmp/rebrand.py sudah mengganti log(f"snapgent bridge v...) tetapi bridge.exe yang dijalankan kemungkinan belum di-build ulang. Verifikasi: cari string "snapgent" di bridge.exe (tmp/exe_scan.py sudah ada untuk itu) dan di start.bat.
- Bila benar, rebuild bridge.exe dan vscode_mcp.exe dengan prosedur staging + hash-verified seperti di STATUS 04:23 (build di staging, tes di port terpisah 18623/18624, baru ganti). Jangan hentikan bridge produksi tanpa izin pengguna.

### A7. Perbedaan jumlah tool VS Code: 28 vs 30
- Bridge di screenshot melaporkan "vscode MCP server up (30 tools)", sedangkan list_commands yang diterima sesi audit ini hanya memuat 28 tool (tanpa get_bridge_health dan find_references). Kemungkinan: sesi audit terhubung ke proses MCP vscode yang lebih lama, atau katalog di-cache/difilter. Selidiki di bridge.py (list_tools, cache, filter) dan pastikan semua 30 tool terlihat oleh model.

## B. Tombol Choose file untuk mode Word

Keadaan sekarang (terbukti):
- Tool MCP choose_document sudah ada di word_mcp.py (STATUS 11:59) dan terdaftar kategori read di config.js:26.
- Tidak ada tombol UI. Bar (main.js ~3434-3454) berisi: brand mark, #zs-state, #zs-action (Start), #zs-stop, .zs-target-wrap (#zs-target-btn), #zs-switch (model/opsi), #zs-bar-hide. Satu-satunya tombol sejenis hanya #zs-model-picker (~3976).
- Label tombol target di ~3444 hardcode "VS Code MCP target" tetapi ditimpa saat runtime di ~3667-3669 lewat getTargetName(), jadi itu BUKAN bug.

Yang harus dibuat:
1. Tombol "Choose file" di bar, tampil HANYA saat target = Word, dan sebelum maupun sesudah Start. Pasang setelah .zs-target-wrap (setelah elemen #zs-target-btn) dan gunakan gaya token yang sama dengan tombol lain di overlay.css (jangan hardcode warna; ikuti blok token overlay.css ~4-100 dan lapisan komponen ~1543-1938). Beri aria-label dan title yang jelas, ikuti pola aksesibilitas bar yang ada.
2. Klik memanggil tool choose_document pada server word lewat jalur yang sudah ada: bg({ type: "call_tool", name: "choose_document", arguments: {}, timeout: <besar>, server: "word" }) (pola di main.js ~1281 dan ~2103). VERIFIKASI bahwa call_tool bekerja tanpa sesi Start aktif (hanya butuh bridge terhubung). Jika tidak, cari jalur lain, bukan memaksa Start.
3. Timeout harus panjang (mis. 120000 ms atau lebih): dialog native menunggu pengguna, sedangkan timeout tool biasa pendek. Pastikan hardCap/stopWatch di sekitar ~1281 tidak membunuh panggilan ini. Cek juga timeout di background.js send().
4. Hasil tool dan tampilan: tampilkan di #zs-state nama file terpilih (mis. "Word - namafile.docx"); bila cancelled, tampilkan "Pemilihan dibatalkan" tanpa mengubah dokumen yang sedang terbuka. Tangani error (Word tidak terpasang, bridge offline) dengan pesan jelas, tanpa klaim sukses.
5. Simpan file yang terpilih di state (tanpa chrome.storage jika tidak perlu) dan masukkan nama/path file itu ke prompt bootstrap saat Start sehingga Gemini tahu dokumen aktif dan tidak membuat dokumen baru. Jangan ubah isi prompt VS Code.
6. Saat target diganti ke VS Code, sembunyikan tombol.
7. Tombol dinonaktifkan sementara dialog terbuka (cegah klik ganda).
8. Tambah pengecekan di tests/test_static_guard.js (tombol ada, ID unik, aria-label ada) dan catat di docs/TESTING.md langkah uji manual: pilih Word, klik Choose file sebelum Start, pilih .docx, batalkan dialog, lalu Start.

Catatan: bridge produksi (port 18613) belum direstart sejak choose_document ditambahkan (STATUS 11:59). Minta pengguna merestart bridge sebelum uji live.

## C. Belum terverifikasi / bukan keputusan audit

- Mojibake: baris main.js ~2076 tampil di output tool dengan karakter rusak pada komentar pemisah (pola khas UTF-8 yang dibaca sebagai Latin-1), tetapi pencarian literal untuk pola itu tidak menemukan apa pun. Bisa jadi artefak encoding transport tool, bukan isi file. Verifikasi di level byte (python membaca file, cari urutan UTF-8 ganda, mis. byte c3 a2 diikuti e2 80). Perbaiki hanya jika benar ada.
- read_file_lines mengembalikan hasil kosong untuk main.js baris 3655-3715 (tiga percobaan), 3660-3700, 3662-3674, dan 4036-4066, padahal rentang 3425-3475, 940-985 di main.js dan 1108-1135 di bridge.py terbaca normal. Penyebab belum diketahui (mungkin karakter tertentu atau bug tool). Tidak ada kesimpulan yang diambil dari hasil kosong itu. Luna sebaiknya membaca bagian tersebut langsung di editor, terutama ~3655-3715 (isi label target) dan ~4036-4066 (konteks GITHUB_URL).
- search_files dengan karakter pipa tidak memperlakukannya sebagai alternasi regex, jadi pencarian gabungan mengembalikan kosong. Cari satu kata per satu.
- find_files dengan pola **/* hanya mengembalikan file di dalam subfolder, bukan file root ekstensi.

## D. Belum diaudit (jangan anggap bersih)

- word_mcp.py (15+1 tool): tidak dibaca isinya. Perlu pemeriksaan keamanan dan fungsi, terutama jalur choose_document.
- Seluruh isi vscode_mcp.py (hanya dicari kata snapgent), sisa bridge.py di luar bagian yang disebut di atas, popup.html, popup.js, overlay.css (CSS legacy sebelum lapisan token), guard.js, providers/gemini.js, background.js secara penuh.
- tests/, docs/, .github/, tmp/ (berisi skrip rebrand sementara yang menyebut snapgent; pertimbangkan dihapus atau dimasukkan .gitignore), kesesuaian gemini-extension/ dengan README.
- Perilaku run_command lewat cmd.exe /c (sudah tercatat di README sebagai keterbatasan; keputusan kebijakan ada di pengguna).
- Tidak ada uji live yang dijalankan dalam audit ini.

## Acceptance

- [ ] Tidak ada referensi Antislop, Skills workspace, Roblox, add_server/remove_server, atau GITHUB_URL tak terdefinisi yang tersisa (cek dengan search_files per kata).
- [ ] Prompt VS Code dan Word tidak berubah perilakunya; 30 tool VS Code terlihat oleh model.
- [ ] Tombol Choose file bekerja di mode Word sebelum Start, menangani batal/error.
- [ ] bridge.exe tidak lagi menampilkan "snapgent" setelah rebuild yang terverifikasi.
- [ ] npm test, node --check, py_compile lulus; STATUS.md dan COORDINATION.md diperbarui.

Return: ringkasan, file + rentang baris yang berubah, output tes, pertanyaan terbuka.
