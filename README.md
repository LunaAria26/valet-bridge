# Valet Bridge

[Bahasa Indonesia](#bahasa-indonesia) · [English](#english)

---

## Bahasa Indonesia

Valet Bridge menghubungkan Google Gemini dengan folder kerja yang sedang dibuka
di VS Code. Aplikasi berjalan di komputer kamu; tidak perlu API key Gemini.

### Instal di Windows

> Paket Windows tersedia di [halaman Releases](https://github.com/LunaAria26/valet-bridge/releases).
> Unduh `Valet-Bridge-Windows-x64.zip` (versi terbaru: v0.1.1).

1. Klik kanan file ZIP, pilih **Extract All**, lalu pilih lokasi yang mudah
   ditemukan. Jangan menjalankan aplikasi langsung dari dalam ZIP.
2. Buka Chrome atau Edge, lalu buka `chrome://extensions` atau
   `edge://extensions`.
3. Aktifkan **Developer mode**, pilih **Load unpacked**, lalu pilih folder
   `valet-extension` dari hasil ekstraksi.
4. Buka VS Code dan folder kerja yang ingin dipakai.
5. Jalankan **Valet Bridge.exe** dari folder hasil ekstraksi. Ikonnya akan
   muncul di area notifikasi Windows.
6. Buka [Gemini](https://gemini.google.com/app). Pilih **VS Code** di bar
   Valet Bridge, lalu tekan **Start**.

Biarkan Valet Bridge berjalan saat digunakan. Klik kanan ikonnya di area
notifikasi untuk membuka status, memulai ulang bridge, mengatur mulai otomatis,
atau keluar.

#### Menggunakan Microsoft Word

Microsoft Word desktop harus sudah terpasang. Buka dokumen Word yang ingin
digunakan, pilih **Microsoft Word** di bar Valet Bridge, pilih dokumen jika
diminta, lalu tekan **Start**. (Tools Microsoft Word masih belum optimal, mohon tunggu untuk update kedepannya)

#### Persona kustom

Di popup ekstensi, tulis persona yang diinginkan pada kolom **Custom persona**
(maksimal 1.200 karakter), lalu pilih **Save**. Persona kustom menggantikan
gaya bawaan saat **Persona: On**; kosongkan dengan tombol **Clear** untuk
kembali ke gaya bawaan. Pengaturan berlaku untuk chat baru. Saat Persona Off,
instruksi persona kustom diabaikan. Aturan bahasa, keamanan, dan penggunaan
perintah Valet Bridge tetap berlaku; persona tidak mengubah isi file atau kode.

### Tips Gemini for Education untuk menghemat kuota

Untuk tugas yang perlu mencari data, sumber, atau referensi:

1. Gunakan **Neon Menengah atau Tinggi** untuk menyusun rencana riset,
   membandingkan sumber, dan membuat kerangka. Minta tautan atau judul sumber
   agar kamu bisa memeriksanya sendiri.
2. Setelah catatan dan kerangka riset siap, pindah ke **Hydrogen Low** untuk
   menulis draf berdasarkan bahan yang sudah diperiksa.

Cara ini memakai model yang lebih kuat untuk riset dan perencanaan, lalu model
yang lebih ringan untuk penulisan, sehingga dapat membantu menghemat kuota
harian. Nama model, batas kuota, dan ketersediaannya bergantung pada akun serta
kebijakan Gemini for Education.

### Jika tidak berhasil

- **Bar tidak muncul:** pastikan extension Valet Bridge aktif, lalu muat ulang
  tab Gemini.
- **Bridge offline:** jalankan `Valet Bridge.exe` dan pastikan ikonnya terlihat
  di area notifikasi.
- **Workspace tidak terdeteksi:** buka folder lokal di VS Code; workspace
  Remote-SSH/WSL belum didukung. Secara default Valet Bridge mendeteksi folder
  lokal yang sedang dibuka; hapus `VSCODE_WORKSPACE` dari konfigurasi jika
  nilainya menunjuk ke folder lama atau tidak ada.
- **Muncul dua bar:** nonaktifkan extension Gemini lain yang juga menambahkan
  bar di halaman Gemini.
- **Peringatan keamanan Windows:** paket belum memiliki tanda tangan penerbit.
  Unduh hanya dari halaman GitHub resmi dan periksa checksum yang menyertai
  rilis. Jangan jalankan file dari sumber yang tidak dikenal.

### Catatan keamanan

Saat sesi berjalan, Gemini dapat memakai alat untuk membaca atau mengubah file
di folder kerja VS Code dan menjalankan perintah. Gunakan hanya pada folder
yang kamu percaya, dan simpan cadangan untuk file penting.

Extension hanya berjalan di `gemini.google.com`. Pilihan model dan ketersediaan
fitur Gemini mengikuti akun Google kamu.

### Untuk pengembang

- Jalankan tes dengan `npm test`.
- Buat paket Windows dengan `python build.py`. Hasilnya ditaruh di
  `tmp/valet-package-build/`; build ini tidak mengganti executable produksi
  atau folder `dist/` yang sudah ada.
- Panduan pengujian dan pemeriksaan manual ada di [docs/TESTING.md](docs/TESTING.md).

### Lisensi

Valet Bridge menggunakan lisensi GPL-3.0-or-later. Pemberitahuan hak cipta dan
lisensi yang berlaku tetap disertakan. Lihat [LICENSE](LICENSE) dan
[CHANGELOG.md](CHANGELOG.md).

---

## English

Valet Bridge connects Google Gemini to the workspace folder you currently have
open in VS Code. The app runs on your computer; no Gemini API key is needed.

### Install on Windows

> Windows packages are available on the [Releases page](https://github.com/LunaAria26/valet-bridge/releases).
> Download `Valet-Bridge-Windows-x64.zip` (latest: v0.1.1).

1. Right-click the ZIP file, choose **Extract All**, then pick an easy-to-find
   location. Do not run the app directly from inside the ZIP.
2. Open Chrome or Edge, then open `chrome://extensions` or
   `edge://extensions`.
3. Turn on **Developer mode**, choose **Load unpacked**, then select the
   `valet-extension` folder from the extracted package.
4. Open VS Code and the workspace folder you want to use.
5. Run **Valet Bridge.exe** from the extracted folder. Its icon appears in the
   Windows notification area.
6. Open [Gemini](https://gemini.google.com/app). Choose **VS Code** in the
   Valet Bridge bar, then press **Start**.

Keep Valet Bridge running while you use it. Right-click its notification icon
to open status, restart the bridge, enable start-on-login, or quit.

#### Using Microsoft Word

Microsoft Word desktop must be installed. Open the Word document you want to
use, choose **Microsoft Word** in the Valet Bridge bar, select the document if
asked, then press **Start**. (The Microsoft Word tools are still being
improved; an update is planned.)

#### Custom persona

In the extension popup, write the persona you want in the **Custom persona**
field (1,200 characters max), then choose **Save**. A custom persona replaces
the default voice while **Persona: On**; use **Clear** to return to the default
voice. Settings apply to new chats. When Persona is Off, custom persona
instructions are ignored. The language rule, security rules, and the
requirement to use Valet Bridge commands still apply; the persona never
changes file or code content.

### Gemini for Education tips to save quota

For tasks that need research, sources, or references:

1. Use **Neon Medium or High** to build a research plan, compare sources, and
   draft an outline. Ask for links or source titles so you can verify them
   yourself.
2. Once your notes and outline are ready, switch to **Hydrogen Low** to write a
   draft from the material you already checked.

This uses the stronger model for research and planning, then a lighter model
for writing, which can help stretch your daily quota. Model names, quota
limits, and availability depend on your account and on Gemini for Education
policy.

### Troubleshooting

- **The bar does not appear:** confirm the Valet Bridge extension is enabled,
  then reload the Gemini tab.
- **Bridge offline:** run `Valet Bridge.exe` and make sure its icon is visible
  in the notification area.
- **Workspace not detected:** open a local folder in VS Code; Remote-SSH/WSL
  workspaces are not supported yet. By default Valet Bridge detects the local
  folder you have open; remove `VSCODE_WORKSPACE` from the configuration if it
  points to an old or missing folder.
- **Two bars appear:** disable other Gemini extensions that also add a bar on
  the Gemini page.
- **Windows security warning:** the package is not publisher-signed yet.
  Download only from the official GitHub page and check the checksum that
  ships with the release. Never run files from unknown sources.

### Security notes

While a session is active, Gemini can use tools to read or change files in the
VS Code workspace folder and run commands. Use it only on folders you trust,
and keep backups of important files.

The extension only runs on `gemini.google.com`. Model choice and Gemini feature
availability follow your Google account.

### For developers

- Run tests with `npm test`.
- Build the Windows package with `python build.py`. Output goes to
  `tmp/valet-package-build/`; the build never replaces the production
  executable or an existing `dist/` folder.
- Testing guidance and the manual checklist live in [docs/TESTING.md](docs/TESTING.md).

### License

Valet Bridge is licensed under GPL-3.0-or-later. Copyright and applicable
license notices remain included. See [LICENSE](LICENSE) and
[CHANGELOG.md](CHANGELOG.md).
