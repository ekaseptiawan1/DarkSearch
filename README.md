# DarkSearch

Website mesin pencari independen dengan antarmuka sederhana bergaya Google.

## Fitur
- Frontend responsif untuk ponsel dan desktop.
- Backend FastAPI dengan endpoint `GET /api/search?q=...`.
- Indeks mandiri menggunakan SQLite FTS5.
- Crawler untuk halaman HTML publik pada domain yang diizinkan.
- Crawler menghormati `robots.txt`, membatasi ukuran halaman, memberi jeda permintaan, dan tidak mengikuti redirect.

## Struktur proyek

- `index.html` — halaman utama.
- `styles.css` — tampilan responsif.
- `script.js` — interaksi pencarian dan tampilan hasil.
- `backend/app.py` — API pencarian dan database indeks.
- `backend/crawler.py` — crawler situs publik yang diizinkan.
- `backend/requirements.txt` — dependensi Python.
- `backend/README.md` — panduan instalasi dan penggunaan backend.

## Menjalankan backend

Gunakan Python 3.10+:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

API tersedia di `http://127.0.0.1:8000`. Periksa `/health` dan cari melalui `/api/search?q=kata-kunci`.

## Mengisi indeks

Contoh untuk domain publik yang mengizinkan crawling:

```bash
cd backend
python crawler.py --seed https://example.org/ --domain example.org --max-pages 50
```

Ganti `example.org` dengan situs yang kamu miliki atau yang secara jelas mengizinkan crawling. Baca panduan backend sebelum menjalankan crawler.

## Integrasi frontend

Frontend mengirim permintaan ke path relatif `/api/search`. Saat deployment, sajikan frontend dan proxy path `/api` ke FastAPI agar keduanya memakai origin yang sama. Untuk pengembangan lokal, gunakan reverse proxy atau atur `DARKSEARCH_CORS_ORIGINS` sesuai origin frontend.

## Batasan dan keamanan

Ini adalah fondasi awal, bukan indeks seluruh internet. Hasil hanya berasal dari halaman yang berhasil dimasukkan ke indeks. DarkSearch tidak melewati login, paywall, CAPTCHA, kontrol akses, atau aturan `robots.txt`. Sebelum dibuka ke publik, pasang HTTPS, pembatasan trafik, monitoring, dan konfigurasi server produksi.

Status: backend dan crawler sudah ditambahkan ke repository; deployment dan pengujian end-to-end masih perlu dilakukan.
