import csv
import hmac
import io
import os
import secrets
import sys
from datetime import datetime, timedelta, timezone
from functools import wraps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

from flask import (Flask, Response, flash, redirect, render_template, request,
                   send_from_directory, session, url_for)

import db

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or "dev-saja-ganti-di-env"
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                  PERMANENT_SESSION_LIFETIME=timedelta(hours=12))

JENIS = ("Reguler", "VIP")
ALFABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # tanpa 0/O/1/I biar tidak salah baca
WIB = timezone(timedelta(hours=7))


# ---------- util ----------
def rupiah(n):
    try:
        return "Rp" + f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "-"


def waktu_wib(s):
    if not s:
        return "-"
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d.astimezone(WIB).strftime("%d/%m %H:%M")
    except ValueError:
        return str(s)


app.jinja_env.filters["rp"] = rupiah
app.jinja_env.filters["wib"] = waktu_wib


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("admin"):
            return redirect(url_for("login", next=request.path))
        return fn(*a, **kw)
    return wrapper


def kode_baru():
    return "KO2-" + "".join(secrets.choice(ALFABET) for _ in range(6))


def daftar_unik(rows, key):
    seen = []
    for r in rows:
        if r[key] not in seen:
            seen.append(r[key])
    return seen


# ---------- file gambar ----------
@app.get("/aset/<path:nama>")
def aset(nama):
    return send_from_directory(os.path.join(app.root_path, "aset"), nama, max_age=604800)


# ---------- login ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        benar = os.environ.get("ADMIN_PASSWORD", "")
        isi = request.form.get("password", "")
        if benar and hmac.compare_digest(isi.encode(), benar.encode()):
            session.clear()
            session["admin"] = True
            session.permanent = True
            tujuan = request.args.get("next", "")
            return redirect(tujuan if tujuan.startswith("/") and not tujuan.startswith("//") else url_for("jual_form"))
        flash("Password salah.", "err")
    return render_template("login.html", belum_diatur=not os.environ.get("ADMIN_PASSWORD"))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- jual tiket ----------
@app.get("/")
@login_required
def jual_form():
    harga = db.get_harga()
    return render_template(
        "jual.html",
        hari_list=daftar_unik(harga, "hari"),
        sesi_list=daftar_unik(harga, "sesi"),
        harga_map={f"{r['hari']}|{r['sesi']}": r["harga"] for r in harga},
        vip=db.get_vip(),
    )


@app.post("/jual")
@login_required
def jual():
    harga = db.get_harga()
    vip = db.get_vip()
    nama = request.form.get("nama", "").strip()[:60]
    hari = request.form.get("hari", "")
    sesi = request.form.get("sesi", "")
    jenis = request.form.get("jenis", "")
    try:
        jumlah = int(request.form.get("jumlah", "0"))
    except ValueError:
        jumlah = 0

    dasar = next((r["harga"] for r in harga if r["hari"] == hari and r["sesi"] == sesi), None)
    if not nama:
        flash("Isi nama pembeli.", "err")
    elif dasar is None:
        flash("Pilih hari dan sesi yang tersedia.", "err")
    elif jenis not in JENIS:
        flash("Pilih jenis tiket: Reguler atau VIP.", "err")
    elif not 1 <= jumlah <= 20:
        flash("Jumlah tiket harus 1 sampai 20.", "err")
    else:
        satuan = dasar + (vip if jenis == "VIP" else 0)
        nota = "".join(secrets.choice(ALFABET) for _ in range(8))
        for _ in range(3):
            rows = [{"kode": kode_baru(), "nota": nota, "nama": nama, "hari": hari, "sesi": sesi,
                     "jenis": jenis, "harga": satuan, "minuman_sisa": 2 if jenis == "VIP" else 0}
                    for _ in range(jumlah)]
            try:
                db.insert_tiket(rows)
                return redirect(url_for("nota", nota=nota))
            except db.DBError as e:
                if "23505" not in str(e):  # selain bentrok kode, lempar ke penanganan error
                    raise
        flash("Gagal membuat kode tiket unik. Coba lagi.", "err")
    return redirect(url_for("jual_form"))


@app.get("/nota/<nota>")
@login_required
def nota(nota):
    tiket = db.get_nota(nota)
    if not tiket:
        flash("Nota tidak ditemukan.", "err")
        return redirect(url_for("jual_form"))
    return render_template("nota.html", tiket=tiket, total=sum(t["harga"] for t in tiket))


# ---------- cek tiket di pintu masuk ----------
@app.get("/cek")
@login_required
def cek():
    kode = request.args.get("kode", "").strip().upper()
    tiket = db.get_tiket(kode) if kode else None
    return render_template("cek.html", kode=kode, tiket=tiket)


@app.post("/cek/<kode>/masuk")
@login_required
def masuk(kode):
    hasil = db.tandai_masuk(kode, datetime.now(timezone.utc).isoformat())
    if hasil:
        flash("Tiket sah. Silakan masuk.", "ok")
    else:
        flash("Tiket ini sudah pernah dipakai masuk.", "err")
    return redirect(url_for("cek", kode=kode))


@app.post("/cek/<kode>/minuman")
@login_required
def minuman(kode):
    tiket = db.get_tiket(kode)
    if not tiket or tiket["minuman_sisa"] <= 0:
        flash("Tidak ada voucher minuman tersisa.", "err")
    elif db.kurangi_minuman(kode, tiket["minuman_sisa"]):
        flash("1 minuman diberikan.", "ok")
    else:
        flash("Data berubah saat diproses. Coba lagi.", "err")
    return redirect(url_for("cek", kode=kode))


# ---------- laporan ----------
def ringkas(tiket, urutan):
    baris = {}
    for h, s in urutan:
        baris[(h, s)] = {"hari": h, "sesi": s, "reguler": 0, "vip": 0, "masuk": 0, "pendapatan": 0}
    for t in tiket:
        b = baris.setdefault((t["hari"], t["sesi"]), {"hari": t["hari"], "sesi": t["sesi"], "reguler": 0,
                                                       "vip": 0, "masuk": 0, "pendapatan": 0})
        b["vip" if t["jenis"] == "VIP" else "reguler"] += 1
        b["masuk"] += 1 if t["sudah_masuk"] else 0
        b["pendapatan"] += t["harga"]
    return list(baris.values())


@app.get("/laporan")
@login_required
def laporan():
    tiket = db.list_tiket()
    urutan = [(r["hari"], r["sesi"]) for r in db.get_harga()]
    baris = ringkas(tiket, urutan)
    total_vip = sum(1 for t in tiket if t["jenis"] == "VIP")
    return render_template(
        "laporan.html", baris=baris, total=len(tiket),
        pendapatan=sum(t["harga"] for t in tiket),
        masuk=sum(1 for t in tiket if t["sudah_masuk"]),
        vip=total_vip,
        minuman_keluar=total_vip * 2 - sum(t["minuman_sisa"] for t in tiket if t["jenis"] == "VIP"),
        terbaru=list(reversed(tiket))[:30],
    )


@app.get("/laporan.csv")
@login_required
def laporan_csv():
    tiket = db.list_tiket()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["kode", "nama", "hari", "sesi", "jenis", "harga", "sudah_masuk", "waktu_masuk",
                "minuman_sisa", "dibeli_pada", "nota"])
    for t in tiket:
        w.writerow([t["kode"], t["nama"], t["hari"], t["sesi"], t["jenis"], t["harga"],
                    "ya" if t["sudah_masuk"] else "tidak", waktu_wib(t["waktu_masuk"]),
                    t["minuman_sisa"], waktu_wib(t["dibuat_pada"]), t["nota"]])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=laporan-kopi-one.csv"})


# ---------- atur harga ----------
@app.route("/harga", methods=["GET", "POST"])
@login_required
def harga():
    rows = db.get_harga()
    if request.method == "POST":
        try:
            for r in rows:
                v = int(request.form.get(f"h_{r['id']}", r["harga"]))
                if v < 0:
                    raise ValueError
                if v != r["harga"]:
                    db.update_harga(r["id"], v)
            vip = int(request.form.get("vip", "0"))
            if vip < 0:
                raise ValueError
            db.set_vip(vip)
            flash("Harga disimpan. Berlaku untuk penjualan berikutnya.", "ok")
        except ValueError:
            flash("Harga harus berupa angka 0 atau lebih.", "err")
        return redirect(url_for("harga"))
    return render_template("harga.html", rows=rows, vip=db.get_vip())


@app.errorhandler(db.DBError)
def error_db(e):
    return render_template("error.html", pesan=str(e)), 500
