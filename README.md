# Q-Ready POC

Eksperimen lokal dengan tiga layanan sintetis untuk memeriksa kontrak migrasi tanda tangan token.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r baseline/requirements.txt
python -m pytest -q baseline/tests
python -m pytest -q variants/correct/tests
```

Fase 1 berisi baseline RS256. Fase 2 berisi jalur migrasi yang benar, dengan verifikasi tanda tangan ML-DSA-65 lewat pustaka `cryptography`, tiket Legacy pendek, dan penerimaan token RS256 lama yang sah di Payment. POC hanya mencakup token login. Status sisa fase dicatat di `DECISIONS.md`.

## Pertanyaan juri

1. **Bagaimana kamu memastikan Login benar-benar memakai ML-DSA-65?** Tes mengambil kunci publik dari JWKS, memeriksa panjang kunci dan tanda tangan, lalu memverifikasi byte tanda tangan pada token Login dan Refresh.
2. **Apa yang terjadi pada token RSA lama?** Payment menerima token lama yang sah dengan kunci publik uji yang sesuai sampai token kedaluwarsa. Penghentian jalur kompatibilitas RSA di akhir masa transisi belum diuji.
3. **Bagaimana Legacy menangani tanda tangan yang lebih besar?** Legacy menerima tiket acak 43 karakter. Login menyimpan masa berlakunya dan memeriksa tiket untuk Legacy. Permintaan dengan tiket lebih dari 1.024 karakter tetap ditolak.
4. **Bolehkah menjalankan layanan pihak lain dengan tes ini?** Jalankan hanya kode yang dipercaya. Proses terpisah menggunakan antarmuka loopback dan tidak menyediakan isolasi keamanan.
5. **Apa yang dapat disimpulkan dari hasil saat ini?** Tes HTTP membuktikan kedua jalur yang dibangun memenuhi skenario yang diuji. Pertanyaan riset tentang kesalahan yang terlewat oleh AI masih terbuka karena checker, vektor NIST, dan uji buta belum dijalankan di repo ini.
