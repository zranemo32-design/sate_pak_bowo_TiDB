#!/bin/bash
# Untuk macOS/Linux: klik dua kali (macOS) atau jalankan ./JALANKAN.command
cd "$(dirname "$0")"
[ -f .sudah_install ] || { python3 -m pip install -r requirements.txt && touch .sudah_install; }
[ -f .streamlit/secrets.toml ] || python3 siapkan_database.py || exit 1
python3 -m streamlit run app.py
