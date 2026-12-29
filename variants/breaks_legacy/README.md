# Demo Login, Payment, dan Legacy

Varian uji kompatibilitas. Login, Refresh, dan penerbitan tiket menggunakan ML-DSA-65. Tes lokal memeriksa pembayaran, penerbitan tiket, dan penolakan permintaan tidak sah. Checker terpisah memeriksa penggunaan tiket yang diterbitkan pada Legacy.

Gunakan Python 3.12+. Dari folder ini jalankan `python -m pip install -r requirements.txt` dalam virtual environment, lalu `python -m pytest -q` untuk menguji ketiga layanan melalui HTTP. Tes membuat kunci sintetis di direktori sementara.

Untuk menjalankan manual, buat kunci dengan `python -m keys.generate`, lalu jalankan `DEMO_PASSWORD=demo-only python -m login.app`, `python -m payment.app` dan `python -m legacy.app` di terminal terpisah. Gunakan `demo` sebagai username dan nilai `DEMO_PASSWORD` sebagai password.

Port default 8101, 8102, dan 8103. Atur `PORT` per layanan. `LOGIN_URL` default `http://127.0.0.1:8101`, `KEY_DIR` default `keys` dan `TOKEN_TTL_SECONDS` default `900`.
