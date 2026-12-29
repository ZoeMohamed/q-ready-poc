# Q-Ready POC

Eksperimen lokal dengan tiga layanan sintetis untuk memeriksa kontrak migrasi tanda tangan token.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r baseline/requirements.txt
python -m pytest -q baseline/tests
```
