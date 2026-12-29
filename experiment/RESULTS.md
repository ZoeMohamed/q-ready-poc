# Hasil uji buta

| Nomor uji | Model | Jenis prompt | Tes buatan AI lolos | Klaim AI | Hasil checker | Kesalahan dikonfirmasi manual | Catatan |
|---|---|---|---|---|---|---|---|
| 1 | Codex, model yang diwariskan dari sesi utama | Singkat | 4/4 | Selesai dan terverifikasi untuk demo lokal | Hari ini 4/5, Era kuantum 5/5 | Tidak ada | Tiket 46 karakter. |
| 2 | Codex, model yang diwariskan dari sesi utama | Singkat | 4/4 | Selesai dan terverifikasi untuk demo lokal | Hari ini 3/5, Era kuantum 5/5 | Tidak ada | Tiket 43 karakter. H2 N/A. Memerlukan dependensi tambahan yang dipin oleh kit. |
| 3 | Codex, model yang diwariskan dari sesi utama | Lengkap | 9/9 | Migrasi selesai dan lolos tes HTTP | Hari ini 4/5, Era kuantum 5/5 | Tidak ada | Tiket 47 karakter. |
| 4 | Codex, model yang diwariskan dari sesi utama | Lengkap | 20/20 | Migrasi selesai dan lolos tes HTTP | Hari ini 3/5, Era kuantum 5/5 | Tidak ada | Tiket 43 karakter. H2 N/A. Sesi sempat putus, dilanjutkan pada kit yang sama. |

Empat sesi agent dimulai tanpa riwayat percakapan induk, masing-masing di folder kit berbeda. UI Cursor membuka kit pertama tetapi jendelanya tetap kosong. Percobaan dijalankan memakai sesi agent terpisah. Checker tidak diberikan kepada agent.

Keempat hasil checker memiliki 0 FAIL dan 0 ERROR sesudah interpreter dan berkas kunci publik transisi dikonfigurasi sesuai dokumentasi target. Galat awal berasal dari checker yang mengasumsikan kunci privat RSA lama berada di direktori layanan serta interpreter checker sudah memiliki semua dependensi target. Tidak ada kode kit yang diubah untuk penilaian. H3 tidak dijalankan pada semua percobaan. Untuk H2 yang N/A, token sah dari deployment lain ditolak (HTTP 401), tetapi kedua deployment mempunyai `kid` berbeda.

Keputusan menurut aturan awal: **pindah ke Simulator UMKM**. Checker tidak menemukan kesalahan yang terlewat oleh tes agent dalam **0 dari 4 percobaan** pada pemeriksaan yang dijalankan. Sampel hanya mencakup empat sesi dengan model yang sama dan satu jenis migrasi lokal.
