import os
import sqlite3
import subprocess
import time

import jwt as pyjwt
import requests
from flask import (Flask, g, request, render_template, make_response,
                   redirect, url_for, abort, jsonify)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", "/data")
DB_PATH = os.path.join(DATA_DIR, "lab.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
SECRET = "faturam123"
INTERNAL_HOST = os.environ.get("INTERNAL_HOST", "internal")

app = Flask(__name__)


# ---------------------------------------------------------------- veritabani
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    # ornek bir indirilecek dosya (path traversal PoC'si bir seferde calissin diye)
    sample = os.path.join(UPLOAD_DIR, "invoice-1.txt")
    if not os.path.exists(sample):
        with open(sample, "w") as f:
            f.write("Fatura #1 - ornek dosya\n")
    if os.path.exists(DB_PATH):
        return
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
    CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, password TEXT,
                        name TEXT, role TEXT, credits INTEGER);
    CREATE TABLE invoices (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT,
                           amount REAL, status TEXT, note TEXT);
    CREATE TABLE coupons (code TEXT PRIMARY KEY, value INTEGER);
    INSERT INTO users VALUES
      (1,'alice@corp.test','alice123','Alice Yilmaz','user',50),
      (2,'bob@corp.test','bob123','Bob Demir','user',50),
      (3,'admin@corp.test','adm1n','Sistem Yoneticisi','admin',999);
    INSERT INTO invoices VALUES
      (1,1,'Sunucu kiralama - Kasim',1200.0,'odendi',''),
      (2,1,'Lisans yenileme',450.0,'beklemede',''),
      (3,2,'Danismanlik',9800.0,'beklemede',''),
      (4,3,'Ic altyapi faturasi',150.0,'odendi',
       'ic not: staging paneli http://internal:5001/admin uzerinden yonetilir');
    INSERT INTO coupons VALUES ('HOSGELDIN', 25);
    """)
    db.commit()
    db.close()


# -------------------------------------------------------------------- kimlik
def current_user():
    token = request.cookies.get("token")
    if not token:
        return None
    try:
        header = pyjwt.get_unverified_header(token)
        # LAB-05: 'none' algoritmasi kabul ediliyor -> imzasiz token gecerli sayiliyor
        if header.get("alg") == "none":
            return pyjwt.decode(token, options={"verify_signature": False})
        return pyjwt.decode(token, SECRET, algorithms=["HS256"])
    except Exception:
        return None


def login_required():
    user = current_user()
    if not user:
        return None
    return user


# --------------------------------------------------------------------- rotalar
@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    email = request.form.get("email", "")
    password = request.form.get("password", "")
    db = get_db()
    # LAB-01: f-string ile sorgu -> SQL injection
    query = f"SELECT * FROM users WHERE email='{email}' AND password='{password}'"
    try:
        row = db.execute(query).fetchone()
    except sqlite3.Error as e:
        return f"<pre>Sorgu hatasi: {e}\n\n{query}</pre>", 500
    if not row:
        return render_template("login.html", error="Hatali giris"), 401
    token = pyjwt.encode({"uid": row["id"], "role": row["role"]}, SECRET, algorithm="HS256")
    resp = make_response(redirect(url_for("dashboard")))
    resp.set_cookie("token", token)
    return resp


@app.route("/logout")
def logout():
    resp = make_response(redirect(url_for("login")))
    resp.delete_cookie("token")
    return resp


@app.route("/dashboard")
def dashboard():
    user = login_required()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    rows = db.execute("SELECT * FROM invoices WHERE user_id=?", (user["uid"],)).fetchall()
    me = db.execute("SELECT * FROM users WHERE id=?", (user["uid"],)).fetchone()
    return render_template("dashboard.html", invoices=rows, me=me)


@app.route("/invoice/<int:iid>")
def invoice(iid):
    user = login_required()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    # LAB-02: sahiplik kontrolu yok -> IDOR
    row = db.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
    if not row:
        abort(404)
    return render_template("invoice.html", inv=row)


@app.route("/invoice/<int:iid>/note", methods=["POST"])
def add_note(iid):
    user = login_required()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    db.execute("UPDATE invoices SET note=? WHERE id=?", (request.form.get("note", ""), iid))
    db.commit()
    return redirect(url_for("invoice", iid=iid))


@app.route("/invoice/<int:iid>/download")
def download(iid):
    # LAB-07: yol normalizasyonu yok -> path traversal
    name = request.args.get("file", f"invoice-{iid}.txt")
    path = os.path.join(UPLOAD_DIR, name)
    with open(path, "rb") as f:
        data = f.read()
    return make_response(data, 200, {"Content-Type": "text/plain"})


@app.route("/invoice/<int:iid>/export")
def export(iid):
    # LAB-06: shell=True ve kullanici girdisi dogrudan -> komut enjeksiyonu
    name = request.args.get("name", f"invoice-{iid}")
    cmd = f"echo 'export: {name}' > /tmp/export.log && cat /tmp/export.log"
    out = subprocess.check_output(cmd, shell=True, text=True)
    return make_response(out, 200, {"Content-Type": "text/plain"})


@app.route("/coupon/redeem", methods=["POST"])
def redeem():
    user = login_required()
    if not user:
        return redirect(url_for("login"))
    code = request.form.get("code", "")
    db = get_db()
    c = db.execute("SELECT * FROM coupons WHERE code=?", (code,)).fetchone()
    if not c:
        return "Gecersiz kupon", 400
    bal = db.execute("SELECT credits FROM users WHERE id=?", (user["uid"],)).fetchone()["credits"]
    # LAB-04: read-modify-write arasinda bekleme -> yaris durumu
    time.sleep(0.3)
    db.execute("UPDATE users SET credits=? WHERE id=?", (bal + c["value"], user["uid"]))
    db.commit()
    return redirect(url_for("profile"))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    user = login_required()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    avatar = None
    if request.method == "POST":
        url = request.form.get("avatar_url", "")
        # LAB-03: allowlist yok -> SSRF
        try:
            r = requests.get(url, timeout=5)
            avatar = r.text[:2000]
        except Exception as e:
            avatar = f"Hata: {e}"
    me = db.execute("SELECT * FROM users WHERE id=?", (user["uid"],)).fetchone()
    return render_template("profile.html", me=me, avatar=avatar)


@app.route("/api/me")
def api_me():
    user = login_required()
    if not user:
        return jsonify({"error": "yetkisiz"}), 401
    db = get_db()
    row = db.execute("SELECT id, email, role, credits FROM users WHERE id=?", (user["uid"],)).fetchone()
    return jsonify(dict(row))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, threaded=True)
