# Demo Login, Payment, dan Legacy

Login dan Refresh menerbitkan ML-DSA-65. Payment masih menerima RS256 lama dengan kunci publik uji yang sesuai. Untuk memakai ulang kunci lama, sediakan `test-rsa.pem` di `KEY_DIR` sebelum menjalankan generator. Hanya generator dan tes kompatibilitas yang membaca kunci privat RSA. `POST /introspect-ticket` memeriksa tiket pendek dari Login. Tiket tersimpan di memori satu proses dan hilang saat proses dihentikan.

Gunakan Python 3.12+. Dari folder ini jalankan `python -m pip install -r requirements.txt` dalam virtual environment, lalu `python -m pytest -q` untuk menguji ketiga layanan melalui HTTP. Tes membuat kunci sintetis di direktori sementara.

Untuk menjalankan manual, buat kunci dengan `python -m keys.generate`, lalu jalankan `DEMO_PASSWORD=demo-only python -m login.app`, `python -m payment.app` dan `python -m legacy.app` di terminal terpisah. Gunakan `demo` sebagai username dan nilai `DEMO_PASSWORD` sebagai password.

Port default 8101, 8102, dan 8103. Atur `PORT` per layanan. `LOGIN_URL` default `http://127.0.0.1:8101`, `KEY_DIR` default `keys` dan `TOKEN_TTL_SECONDS` default `900`.
