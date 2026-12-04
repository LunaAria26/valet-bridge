# Tugas Eksekusi & Pengujian: Integrasi MCP Microsoft Word (Real-Time)

- **Arsitek:** Toki
- **Eksekutor & Tester:** Luna
- **Ruang Kerja:** `<workspace>`
- **Tujuan:** Menyelesaikan integrasi peladen MCP Microsoft Word (`word_mcp.py`) agar dapat dipilih dari Gemini Connector berdampingan dengan `VS Code`, lalu memverifikasi seluruh alur secara end-to-end.

## 1. Status Awal
- `word_mcp.py` sudah dibuat (JSON-RPC 2.0 via `stdio`, Windows COM `pywin32`, 15 tool).
- `config.json` sudah mendaftarkan server `word` di samping `vscode`.

## 2. Daftar Tugas Teknis (Berurutan)

### Tahap A â€” Audit Lingkungan & Hardening `word_mcp.py`
1. **Cek `pywin32`:** Jalankan `python -c "import pythoncom, win32com.client; print('OK')"`. Jika gagal, instal `pywin32` atau arahkan `config.json` ke Python yang memiliki `pywin32`. Tambahkan `"PYTHONUTF8": "1"` pada `mcpServers.word.env` di `config.json`.
2. **Perbaiki edge-case di `word_mcp.py`:**
   - **UTF-8 stdio Windows:** Di `if __name__ == "__main__":` sebelum loop `sys.stdin`, tambahkan `reconfigure(encoding="utf-8")` untuk `sys.stdin` dan `sys.stdout` agar karakter Unicode tidak crash di pipe Windows (`cp1252`).
   - **Bug `create_document()`:** Saat ini jika `Documents.Count == 1`, dokumen baru tidak dibuat. Ubah agar selalu memanggil `app = _get_word_app(create_if_missing=True)` lalu `doc = app.Documents.Add()`, `app.Visible = True`, dan `app.Activate()`.
   - **Guard `edit_paragraph()`:** Sebelum `rng.End = rng.End - 1`, pastikan `if rng.End > rng.Start:` agar aman pada paragraf kosong.
   - **COM Init Guard:** Gunakan flag modul `_COM_INITIALIZED = False` di `_ensure_com()` agar `pythoncom.CoInitialize()` hanya dipanggil sekali per proses.

### Tahap B â€” Penyesuaian Ekstensi (`gemini-extension`)
**Aturan Wajib `tests/test_static_guard.js`:**
- Setiap `<button>` di `gemini-extension/core/main.js` wajib punya `aria-label` dan `title`.
- `buildMenu()` di `main.js` tidak boleh memuat nama provider/target terlarang (`DeepSeek|ChatGPT|Claude|Kimi|Qwen|GLM|Roblox|Blender|Sketchfab`).
- **JANGAN ubah teks/jumlah kata** `buildSystemPrompt()` di `gemini-extension/core/config.js` (guard membatasi 400-470 kata; template sudah dinamis memakai `${targetName}` dan `${targetServer}`).

Perubahan yang harus dikerjakan:
1. **`gemini-extension/core/config.js`:** Tambahkan 15 tool Word ke `TOOL_CATEGORIES`:
   - `read`: `get_word_status`, `open_document`, `read_document`, `read_paragraphs`, `get_selection`
   - `edit`: `create_document`, `save_document`, `type_at_cursor`, `append_paragraph`, `insert_heading`, `replace_text`, `edit_paragraph`, `delete_paragraph`, `format_selection`, `insert_table`
2. **`gemini-extension/core/main.js`:**
   - Audit seluruh hardcode `"vscode"` pada alur target (`selectedTargetId`, `TARGET_STORAGE_KEY`, `getTargetName`, `setTarget`, `allMcpOptions`, `list_mcp_servers`, dan listener `change` pada `targetSelect`).
   - `getTargetName(id = selectedTargetId)`: `"vscode"` -> `"VS Code"`, `"word"` -> `"Microsoft Word"`, fallback `id || "VS Code"`.
   - `allMcpOptions()`: kembalikan `[{ id: "vscode", name: "VS Code" }, { id: "word", name: "Microsoft Word" }]` dan gabungkan aman jika `mergedMcpServers()` melaporkan server lain tanpa duplikasi.
   - `setTarget(nextId)`: hapus hardcode `const id = "vscode"`. Filter `allMcpOptions()` dengan `isMcpEnabled(o.id)` (fallback ke semua opsi jika semua nonaktif). Pilih `nextId` jika valid, lalu `selectedTargetId`, lalu opsi pertama. Perbarui `selectedTargetId`, `<option>` di `targetSelect`, `#zs-target-name`, `refreshActiveToolNames()`, dan `renderTargetMenu()` jika terbuka.
   - `list_mcp_servers`: gunakan `getTargetName(sv.id)` alih-alih hardcode `"VS Code"`.
   - Pastikan perpindahan target tersimpan ke `chrome.storage.local` (`TARGET_STORAGE_KEY`) dan `activeTools()` tetap mengisolasi tool hanya milik `selectedTargetId`.

## 3. Rencana Pengujian Wajib
1. **Test 1 â€” Syntax & Static Guard:** Jalankan `node --check gemini-extension/core/main.js`, `node --check gemini-extension/core/config.js`, `node tests/test_static_guard.js`, serta test script lain di `package.json`. Wajib PASS.
2. **Test 2 â€” Protokol MCP `word_mcp.py` (stdio):** Kirim JSON-RPC `initialize`, `notifications/initialized`, dan `tools/list` via subprocess. Verifikasi `serverInfo.name == "word-mcp"` dan tepat 15 tool terdaftar tanpa error UTF-8.
3. **Test 3 â€” Live COM Integration ke Microsoft Word:** Uji berurutan: `get_word_status` -> `create_document` -> `insert_heading` (Unicode/em-dash) -> `append_paragraph` -> `type_at_cursor` -> `read_paragraphs` -> `edit_paragraph` -> `replace_text` -> `insert_table` (2x2) -> `save_document` ke `tmp/test_word_mcp_output.docx` -> `read_document`. Pastikan semua sukses dan file hasil terverifikasi.
4. **Test 4 â€” Bridge Integration:** Verifikasi `config.json` valid, lalu uji `bridge.py` di port sementara (`ZS_BRIDGE_PORT=18623` agar tidak memutus sesi aktif di port 18613). Pastikan log memuat `[word] MCP server up (15 tools advertised)` dan `[vscode] MCP server up`.

## 4. Format Laporan Akhir Luna
Laporkan ke Sensei dan Toki:
1. Daftar file yang diubah + ringkasan tiap perubahan.
2. Status PASS/FAIL untuk Test 1 sampai Test 4 (serta detail jika ada penyesuaian).
3. Langkah manual untuk Sensei (restart bridge, Reload ekstensi di `chrome://extensions`, reload tab Gemini, pilih target **Microsoft Word**).
