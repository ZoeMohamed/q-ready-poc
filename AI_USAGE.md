# Penggunaan AI

29 Desember 2026 — Codex menulis baseline: `baseline/auth.py`, `baseline/http_app.py`, `baseline/{login,payment,legacy}/app.py`, `baseline/keys/{README.md,generate.py}`, `baseline/tests/test_http.py`, `baseline/{CONTRACT.md,README.md,requirements.txt,qready.json}`, `.gitignore`, `README.md`, `DECISIONS.md` dan catatan ini. Cakupan mencakup penerbitan dan validasi RS256, kontrak HTTP, kunci sintetis, serta tes layanan.

29 Desember 2026 — Codex menyalin baseline ke `variants/correct/` dan menyesuaikan `auth.py`, `login/app.py`, `legacy/app.py`, `keys/{README.md,generate.py}`, `tests/test_http.py`, `README.md`, `.gitignore` dan `DECISIONS.md`. Perubahan mencakup penandatanganan ML-DSA-65 dengan pustaka `cryptography`, verifikasi RS256 lama di Payment, dan tiket pendek dengan introspeksi.

29 Desember 2026 — Codex menambahkan `variants/breaks_legacy/` dari varian benar untuk menguji regresi batas tiket, pemeriksa dan pemilihan vektor NIST di `checker/`, generator kit dan tabel hasil di `experiment/`, serta pengujian matriks dan kit di `tests/test_checker.py`. Codex memperbarui `README.md`, `DECISIONS.md` dan catatan ini.

29 Desember 2026 — Codex menjalankan uji buta di sesi agent baru. Codex memperbarui `checker/{__main__,runtime,checks}.py` dan `README.md` untuk mendukung interpreter dan kunci publik transisi sesuai dokumentasi kit, serta mencatat hasil di `experiment/RESULTS.md`. Kode hasil agent tetap di folder kit masing-masing.
