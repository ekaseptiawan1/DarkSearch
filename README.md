# DarkSearch

Website mesin pencari independen dengan antarmuka sederhana bergaya Google.

## Fitur antarmuka
- Halaman beranda responsif untuk ponsel dan desktop.
- Kolom pencarian, tombol hapus, dan tampilan hasil.
- Siap dihubungkan ke endpoint `GET /api/search?q=...`.

## Struktur
- `index.html` — struktur halaman.
- `styles.css` — tampilan dan layout responsif.
- `script.js` — interaksi pencarian dan render hasil dengan aman.

## Status
Versi ini berisi frontend. Backend pencarian, crawler yang mematuhi kebijakan situs, dan indeks database belum tersedia. Endpoint pencarian diharapkan mengembalikan JSON seperti:

```json
{
  "results": [
    {
      "title": "Judul halaman",
      "url": "https://example.com/page",
      "snippet": "Ringkasan halaman."
    }
  ]
}
```

Jangan menganggap website sudah memiliki indeks web sendiri sebelum backend dan crawler dipasang serta diuji.
