"""Lapisan database: bicara ke Supabase lewat REST API (PostgREST)."""
import os
import requests


class DBError(RuntimeError):
    pass


def _cfg():
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
    if not url or not key:
        raise DBError("SUPABASE_URL dan SUPABASE_SERVICE_KEY belum diisi di environment variable.")
    return url, key


def _req(method, table, params=None, body=None, prefer=None, extra_headers=None):
    url, key = _cfg()
    headers = {"apikey": key, "Content-Type": "application/json"}
    if key.startswith("eyJ"):  # key lama berbentuk JWT
        headers["Authorization"] = f"Bearer {key}"
    if prefer:
        headers["Prefer"] = prefer
    if extra_headers:
        headers.update(extra_headers)
    try:
        r = requests.request(method, f"{url}/rest/v1/{table}", headers=headers,
                             params=params, json=body, timeout=15)
    except requests.RequestException as e:
        raise DBError(f"Tidak bisa terhubung ke Supabase: {e}")
    if not r.ok:
        raise DBError(f"Supabase error {r.status_code}: {r.text}")
    return r.json() if r.text else []


# ---------- harga ----------
def get_harga():
    return _req("GET", "harga_tiket", {"select": "*", "order": "urutan.asc,id.asc"})


def update_harga(id_, harga):
    return _req("PATCH", "harga_tiket", {"id": f"eq.{id_}"}, {"harga": harga})


def get_vip():
    rows = _req("GET", "pengaturan", {"select": "nilai", "kunci": "eq.vip_tambahan"})
    return rows[0]["nilai"] if rows else 10000


def set_vip(nilai):
    return _req("PATCH", "pengaturan", {"kunci": "eq.vip_tambahan"}, {"nilai": nilai})


# ---------- tiket ----------
def insert_tiket(rows):
    return _req("POST", "tiket", body=rows, prefer="return=representation")


def get_tiket(kode):
    rows = _req("GET", "tiket", {"select": "*", "kode": f"eq.{kode}", "limit": "1"})
    return rows[0] if rows else None


def get_nota(nota):
    return _req("GET", "tiket", {"select": "*", "nota": f"eq.{nota}", "order": "id.asc"})


def list_tiket():
    """Ambil semua tiket (dipecah per 1000 baris karena batas Supabase)."""
    out, start = [], 0
    while True:
        rows = _req("GET", "tiket", {"select": "*", "order": "id.asc"},
                    extra_headers={"Range-Unit": "items", "Range": f"{start}-{start + 999}"})
        out.extend(rows)
        if len(rows) < 1000:
            return out
        start += 1000


def tandai_masuk(kode, waktu_iso):
    """Hanya berhasil kalau tiket belum pernah dipakai. Return list kosong jika sudah dipakai."""
    return _req("PATCH", "tiket", {"kode": f"eq.{kode}", "sudah_masuk": "eq.false"},
                {"sudah_masuk": True, "waktu_masuk": waktu_iso}, prefer="return=representation")


def kurangi_minuman(kode, sisa_sekarang):
    """Kurangi 1 voucher. Gagal (list kosong) kalau ada yang menukar bersamaan."""
    return _req("PATCH", "tiket", {"kode": f"eq.{kode}", "minuman_sisa": f"eq.{sisa_sekarang}"},
                {"minuman_sisa": sisa_sekarang - 1}, prefer="return=representation")
