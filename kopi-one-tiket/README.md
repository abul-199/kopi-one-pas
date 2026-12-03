# Aplikasi Tiket Kopi One Pas Episode 2 (SMKN 1 Lubuk Pakam)

Flask + Supabase, siap dipasang di Vercel.

## Fitur
- **Jual tiket**: pilih hari, sesi, Reguler/VIP, jumlah. Total terhitung otomatis. VIP = harga tiket + Rp10.000 (2 minuman).
- **Tiket + QR**: tiap tiket punya kode unik (contoh KO2-7HQ3MX), bisa dicetak.
- **Cek tiket**: kode hanya bisa dipakai masuk satu kali. VIP bisa menukar voucher minuman satu per satu (maks. 2).
- **Laporan**: pendapatan, tiket per hari/sesi, yang sudah masuk, minuman diberikan, unduh CSV (bisa dibuka di Excel).
- **Atur harga**: ubah harga tanpa menyentuh kode.

Harga awal: Hari 1 (50.000 / 55.000), Hari 2 (60.000 / 65.000), Minggu (90.000 / 95.000), siang / malam.

## Langkah 1 - Siapkan database di Supabase
1. Buat akun di supabase.com, lalu **New project**.
2. Buka **SQL Editor > New query**, tempel seluruh isi `schema.sql`, klik **Run**.
3. Buka **Project Settings > API** (atau API Keys), salin:
   - **Project URL** -> untuk `SUPABASE_URL`
   - **service_role key** (atau *secret key*) -> untuk `SUPABASE_SERVICE_KEY`
   Kunci ini rahasia. Jangan dibagikan dan jangan di-upload ke GitHub publik.
4. Data bisa dilihat langsung di **Table Editor** (fungsinya seperti phpMyAdmin).

## Langkah 2 - Coba di laptop
```
pip install -r requirements.txt
copy .env.example .env      (Mac/Linux: cp .env.example .env)
```
Isi `.env` dengan URL, kunci Supabase, `ADMIN_PASSWORD` (password panitia), dan `SECRET_KEY` (teks acak panjang). Lalu:
```
python run.py
```
Buka http://localhost:5000 dan masuk dengan password panitia.

## Langkah 3 - Publikasikan di Vercel
Cara paling mudah lewat GitHub:
1. Upload folder ini ke repository GitHub (**private**). File `.env` tidak ikut karena sudah ada di `.gitignore`.
2. Di vercel.com: **Add New > Project**, pilih repository tadi, lalu **Deploy**.
3. Di **Settings > Environment Variables** isi 4 variabel: `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `ADMIN_PASSWORD`, `SECRET_KEY`.
4. **Redeploy** supaya variabel terbaca. Selesai, kamu dapat link `https://nama-proyek.vercel.app`.

Atau lewat terminal: `npm i -g vercel`, lalu `vercel` di folder ini.

## Sebelum hari event
- Pastikan proyek Supabase tidak dijeda (proyek gratis bisa dijeda kalau lama tidak dipakai). Buka dashboard beberapa hari sebelumnya.
- Tes jual satu tiket, cek, lalu hapus data uji di Table Editor.
- Ganti password panitia. Jangan pakai password yang mudah ditebak.
- Siapkan cadangan jika WiFi bermasalah, misalnya tiket kertas bernomor.
- Nama hari ("Hari 1", "Hari 2", "Minggu") bisa diganti di tabel `harga_tiket` **sebelum** ada penjualan.

## Struktur
```
api/index.py       logika aplikasi (Flask)
api/db.py          koneksi ke Supabase
api/templates/     tampilan halaman
schema.sql         tabel database
vercel.json        pengaturan Vercel
run.py             menjalankan di laptop
```
