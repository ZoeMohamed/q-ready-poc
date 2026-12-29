# Kontrak layanan demo

Login menerbitkan access token dan tiket untuk data sintetis. Payment hanya menyimulasikan pembayaran.

| Layanan | Endpoint | Permintaan | Respons sukses |
|---|---|---|---|
| Semua | `GET /health` | Tanpa autentikasi | `{"status":"ok"}` |
| Login | `POST /login` | JSON `username` dan `password` | `{"access_token":"…"}` |
| Login | `POST /refresh` | Bearer access token | `{"access_token":"…"}` |
| Login | `POST /legacy-ticket` | Bearer access token | `{"ticket":"…"}` |
| Login | `GET /.well-known/jwks.json` | Tanpa autentikasi | Objek dengan array `keys` |
| Payment | `POST /pay` | Bearer access token dan JSON `to` serta `amount` (integer positif) | `{"status":"paid","sub":"demo"}` |
| Legacy | `POST /report` | Header `X-Auth` dengan tiket | `{"sub":"demo"}` |

Kredensial atau token tidak sah menghasilkan 401. Legacy memeriksa panjang tiket sebelum autentikasi dan merespons 431 di atas 1.024 karakter. Tiket kedaluwarsa harus ditolak.

Token JWT memiliki claim `iss` (`urn:demo:login`), `aud` (`payment` untuk access token, `legacy` untuk tiket JWT), `sub`, `iat`, `exp`, `jti` dan header `alg`, `kid`, `typ` (`JWT`). Payment mengambil kunci publik dari JWKS Login. Selama transisi, Payment tetap menerima access token RS256 lama yang sah dan belum kedaluwarsa. Untuk ML-DSA-65, entri JWKS memakai `kty: AKP`, `alg: ML-DSA-65`, `use: sig`, `kid`, dan `pub` (base64url tanpa padding dari 1.952 byte).
