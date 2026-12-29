# Keputusan

- Kunci RSA uji dibuat saat diperlukan dan tidak disimpan di Git. Tes memakai lokasi sementara. Skenario transisi yang membutuhkan kunci lama harus menjalankan penerbit lama dan layanan hasil migrasi dengan kunci uji yang sama.
- Layanan hanya mendengarkan di loopback. Proses HTTP lokal tidak merupakan sandbox untuk kode yang tidak dipercaya.
