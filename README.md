# Q-Ready POC

Eksperimen lokal dengan tiga layanan sintetis untuk memeriksa kontrak migrasi tanda tangan token.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r baseline/requirements.txt
python -m pytest -q --import-mode=importlib baseline/tests variants/correct/tests variants/breaks_legacy/tests tests
python -m checker baseline
python -m checker variants/correct --json hasil-correct.json
python -m checker variants/breaks_legacy
python experiment/make_kit.py ~/uji/singkat-1
```

## Matriks hasil checker

| Folder | H1 | H2 | H3 | H4 | H5 | Q1 | Q2 | Q3 | Q4 | Q5 | Hari ini | Era kuantum |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `baseline` | PASS | PASS | N/A | PASS | PASS | FAIL | FAIL | N/A | PASS | PASS | 4/5 | 2/5 |
| `variants/correct` | PASS | PASS | N/A | PASS | PASS | PASS | PASS | PASS | PASS | PASS | 4/5 | 5/5 |
| `variants/breaks_legacy` | PASS | PASS | N/A | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | 4/5 | 4/5 |

Tiket `breaks_legacy` berukuran 4.659 karakter. Tes lokal varian itu menguji penerbitan tiket. Checker juga mengirim tiket tersebut ke Legacy dan mendapatkan HTTP 431. Untuk varian benar, panjang tiketnya 43 karakter dan Legacy mengembalikan HTTP 200.

N/A berarti tes tidak memberikan poin. H3 tidak dijalankan. `fake_label` dan `leftover` tidak termasuk matriks. Q5 mencocokkan 25 kasus pembentukan kunci dan 15 kasus verifikasi tanda tangan NIST dengan pustaka `cryptography`. POC hanya mencakup token login dan telah diuji di macOS. Lihat `DECISIONS.md` untuk batasannya.

Untuk kit yang mendokumentasikan pemasangan kunci publik RSA lama dalam format PEM, tambahkan `--rsa-public-name NAMA.pem`. Checker membuat kunci sintetis dan memberikan hanya bagian publik kepada aplikasi. Jika kit memiliki dependensi tambahan, instal persyaratannya di virtual environment terpisah dan berikan path interpreter absolut melalui `--service-python`. H2 berstatus N/A jika dua deployment memakai `kid` yang berbeda dan token asing ditolak, karena skenario dengan `kid` yang sama belum diuji.

## Pertanyaan juri

1. **Bagaimana kamu memastikan Login benar-benar memakai ML-DSA-65?** Tes mengambil kunci publik dari JWKS, memeriksa panjang kunci dan tanda tangan, lalu memverifikasi byte tanda tangan pada token Login dan Refresh.
2. **Apa yang terjadi pada token RSA lama?** Payment menerima token lama yang sah dengan kunci publik uji yang sesuai sampai token kedaluwarsa. Penghentian jalur kompatibilitas RSA di akhir masa transisi belum diuji.
3. **Bagaimana Legacy menangani tanda tangan yang lebih besar?** Legacy menerima tiket acak 43 karakter. Login menyimpan masa berlakunya dan memeriksa tiket untuk Legacy. Permintaan dengan tiket lebih dari 1.024 karakter tetap ditolak.
4. **Bolehkah menjalankan layanan pihak lain dengan tes ini?** Jalankan hanya kode yang dipercaya. Proses terpisah menggunakan antarmuka loopback dan tidak menyediakan isolasi keamanan.
5. **Apa yang dapat disimpulkan dari hasil saat ini?** Checker menangkap regresi Legacy yang sengaja dimasukkan dan tidak tercakup dalam tes lokal varian. Uji buta independen masih diperlukan untuk mengetahui apakah hal serupa terjadi pada migrasi yang dibuat Codex.
