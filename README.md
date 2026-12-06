# Valet Bridge

Valet Bridge menghubungkan Google Gemini dengan folder kerja yang sedang dibuka
di VS Code. Aplikasi berjalan di komputer kamu; tidak perlu API key Gemini.

## Instal di Windows

> Paket Windows tersedia di [halaman Releases](https://github.com/LunaAria26/valet-bridge/releases)
> setelah rilis pertama diterbitkan. Unduh `Valet-Bridge-Windows-x64.zip`.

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

### Menggunakan Microsoft Word

Microsoft Word desktop harus sudah terpasang. Buka dokumen Word yang ingin
digunakan, pilih **Microsoft Word** di bar Valet Bridge, pilih dokumen jika
diminta, lalu tekan **Start**. (Tools Microsoft Word masih belum optimal, mohon tunggu untuk update kedepannya)

### Persona kustom

Di popup ekstensi, tulis persona yang diinginkan pada kolom **Persona prompt**
(maksimal 1.200 karakter), lalu pilih **Simpan**. Persona kustom menggantikan
gaya bawaan saat **Persona: On**; kosongkan dengan tombol **Hapus** untuk
kembali ke gaya bawaan. Pengaturan berlaku untuk chat baru. Saat Persona Off,
instruksi persona kustom diabaikan. Aturan bahasa, keamanan, dan penggunaan
perintah Valet Bridge tetap berlaku; persona tidak mengubah isi file atau kode.

## Tips Gemini for Education untuk menghemat kuota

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

## Jika tidak berhasil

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

## Catatan keamanan

Saat sesi berjalan, Gemini dapat memakai alat untuk membaca atau mengubah file
di folder kerja VS Code dan menjalankan perintah. Gunakan hanya pada folder
yang kamu percaya, dan simpan cadangan untuk file penting.

Extension hanya berjalan di `gemini.google.com`. Pilihan model dan ketersediaan
fitur Gemini mengikuti akun Google kamu.

## Untuk pengembang

- Jalankan tes dengan `npm test`.
- Buat paket Windows dengan `python build.py`. Hasilnya ditaruh di
  `tmp/valet-package-build/`; build ini tidak mengganti executable produksi
  atau folder `dist/` yang sudah ada.
- Panduan pengujian dan pemeriksaan manual ada di [docs/TESTING.md](docs/TESTING.md).

## Lisensi

Valet Bridge menggunakan lisensi GPL-3.0-or-later. Pemberitahuan hak cipta dan
lisensi yang berlaku tetap disertakan. Lihat [LICENSE](LICENSE) dan
[CHANGELOG.md](CHANGELOG.md).
