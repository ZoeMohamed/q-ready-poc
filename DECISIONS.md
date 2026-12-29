# Keputusan

- Kunci RSA uji dibuat saat diperlukan dan tidak disimpan di Git. Tes memakai lokasi sementara. Skenario transisi yang membutuhkan kunci lama harus menjalankan penerbit lama dan layanan hasil migrasi dengan kunci uji yang sama.
- Layanan hanya mendengarkan di loopback. Proses HTTP lokal tidak merupakan sandbox untuk kode yang tidak dipercaya.
- Varian migrasi menyimpan tiket secara lokal dalam memori satu proses. Masa berlaku tiket tidak melebihi masa berlaku access token asal. Penghentian penerimaan RS256 pada akhir transisi belum diuji.
- Implementasi berhenti pada jalur migrasi yang benar dalam Fase 2. Varian yang menerima tanda tangan dengan label algoritma palsu dan penyusunan token untuk algorithm confusion tidak disertakan. Karena fase berikutnya bergantung pada matriks lengkap, hasil Fase 3 dan uji buta belum tersedia.
