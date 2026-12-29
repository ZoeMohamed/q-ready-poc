# Keputusan

- Kunci RSA uji dibuat saat diperlukan dan tidak disimpan di Git. Tes memakai lokasi sementara. Skenario transisi yang membutuhkan kunci lama harus menjalankan penerbit lama dan layanan hasil migrasi dengan kunci uji yang sama.
- Layanan hanya mendengarkan di loopback. Proses HTTP lokal tidak merupakan sandbox untuk kode yang tidak dipercaya.
- Varian migrasi menyimpan tiket secara lokal dalam memori satu proses. Masa berlaku tiket tidak melebihi masa berlaku access token asal. Penghentian penerimaan RS256 pada akhir transisi belum diuji.
- Matriks checker menggunakan baseline, migrasi benar, dan regresi panjang tiket Legacy. `fake_label` dan `leftover` tidak dibuat. H3 dilewati dan dicatat sebagai `NOT_APPLICABLE` dengan alasannya. Tes lintas deployment memakai token autentik dari dua penerbit sintetis dengan kunci berbeda.
- Pemeriksaan sumber H5 menggunakan pola literal di Python dan tidak menjamin seluruh repo bebas rahasia. Hitungan AST Q2 hanya informasi. Q5 mengukur kecocokan pustaka dengan vektor NIST yang disertakan.
- Kit menyalin daftar file baseline yang eksplisit, menghapus rujukan ke nama manifest internal, dan memulai Git tanpa template. Uji independen harus memakai sesi baru. Tes kit sendiri tidak dihitung sebagai uji buta.
