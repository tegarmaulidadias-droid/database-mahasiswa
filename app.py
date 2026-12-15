import os
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, urlencode
from database import get_connection
from html import escape
from http.cookies import SimpleCookie
import secrets
import hmac
import hashlib
from decimal import Decimal, InvalidOperation

BASE_URL = ""

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"
SESSIONS = {}
SESSION_COOKIE = "admin_session"

def get_session_id(handler):
    cookie = SimpleCookie()
    cookie.load(handler.headers.get("Cookie", ""))

    if SESSION_COOKIE in cookie:
        return cookie[SESSION_COOKIE].value

    return None


def is_logged_in(handler):
    session_id = get_session_id(handler)
    return session_id is not None and session_id in SESSIONS


def halaman_login(error=""):
    error_html = (
        f'<div class="login-error">{escape(error)}</div>'
        if error else ""
    )

    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Login Sistem Informasi Akademik</title>
        <link rel="stylesheet" href="{BASE_URL}/static/style.css">
    </head>
    <body class="login-body">

        <div class="login-container">
            <div class="login-card">

                <div class="login-header">
                    <img src="{BASE_URL}/static/logo-uca.png" alt="Logo UCA" class="login-logo">

                    <h1>SISTEM INFORMASI AKADEMIK</h1>
                    <h1 style="margin-top: 10px;">UNIVERSITAS CENDEKIA ABDITAMA</h1>
                </div>

                {error_html}

                <form method="POST" action="{BASE_URL}/login">

                    <div class="login-group">
                        <label>Username</label>
                        <input
                            type="text"
                            name="username"
                            placeholder="Masukkan username"
                            autocomplete="username"
                            required
                        >
                    </div>

                    <div class="login-group">
                        <label>Password</label>
                        <div class="password-wrapper">
                            <input
                                type="password"
                                id="password"
                                name="password"
                                placeholder="Masukkan password"
                                autocomplete="current-password"
                                required
                            >
                            <button
                                type="button"
                                class="toggle-password"
                                onclick="togglePassword()"
                            >Lihat</button>
                        </div>
                    </div>

                    <button type="submit" class="login-button">
                        LOGIN
                    </button>

                </form>

                <div class="login-footer">
                    Belum punya akun mahasiswa?
                    <a href="{BASE_URL}/register" style="color:#1e3a5f;font-weight:bold;text-decoration:none;">Daftar di sini</a>
                    <br><br>
                    Sistem Informasi Akademik
                </div>

            </div>
        </div>

        
<script>
    function togglePassword() {{
        const password = document.getElementById("password");
        const button = document.querySelector(".toggle-password");

        if (password.type === "password") {{
            password.type = "text";
            button.textContent = "Sembunyikan";
        }} else {{
            password.type = "password";
            button.textContent = "Lihat";
        }}
    }}
</script>


    </body>
    </html>
    """


def get_total(table):
    allowed_tables = [
        "mahasiswa", "program_studi", "dosen",
        "mata_kuliah", "krs"
    ]

    if table not in allowed_tables:
        return 0

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return total


def get_program_studi():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT id_prodi, nama_prodi
        FROM program_studi
        ORDER BY nama_prodi
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data


def get_mahasiswa(nim):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM mahasiswa WHERE nim = %s", (nim,))
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data


def get_prodi(id_prodi):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM program_studi WHERE id_prodi = %s",
        (id_prodi,)
    )
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data


def get_dosen(nidn):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM dosen WHERE nidn = %s", (nidn,))
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data


def get_mata_kuliah(id_mk):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM mata_kuliah WHERE id_mk = %s",
        (id_mk,)
    )
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data


def get_krs(id_krs):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM krs WHERE id_krs = %s", (id_krs,))
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return data



def sidebar(active=""):
    menus = [
        ("Dashboard", "/", "dashboard"),
        ("Data Mahasiswa", "/mahasiswa", "mahasiswa"),
        ("Program Studi", "/prodi", "prodi"),
        ("Data Dosen", "/dosen", "dosen"),
        ("Manajemen Akun Dosen", "/akun-dosen", "akun-dosen"),
        ("Mata Kuliah", "/matakuliah", "matakuliah"),
        ("Data KRS", "/krs", "krs"),
        ("Laporan", "/laporan", "laporan")
    ]

    menu_html = ""

    for title, url, key in menus:
        active_class = "active" if active == key else ""
        menu_html += f"""
            <a class="{active_class}" href="{BASE_URL}{url}">
                {title}
            </a>
        """

    return f"""
    <aside class="sidebar">
        <div class="brand">
            <img
                src="{BASE_URL}/static/logo-uca-dashboard.png"
                alt="Logo Universitas Cendekia Abditama"
                style="width: 230px; max-width: 100%; height: auto; display: block; margin: 0 auto 18px;"
            >
            <h2>ADMIN PANEL</h2>
            <p>Sistem Informasi Akademik</p>
        </div>
        <nav>{menu_html}</nav>
    </aside>
    """



def layout(title, active, content):
    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{escape(title)}</title>
        <link rel="stylesheet" href="{BASE_URL}/static/style.css">
    </head>
    <body>
        {sidebar(active)}

        <main class="main-content">
            <header class="topbar">
                <div>
                    <h1>{escape(title)}</h1>
                    <p>Sistem Informasi Akademik</p>
                </div>

                <div class="admin-info">
                    <div class="admin-label">Administrator</div>
                    <a href="{BASE_URL}/logout" class="logout-button">Logout</a>
                </div>
            </header>

            {content}
        </main>
    <script>
    function togglePassword(id, button) {{
        const input = document.getElementById(id);

        if (input.type === "password") {{
            input.type = "text";
            button.querySelector(".eye-icon").textContent = "👁";
        }} else {{
            input.type = "password";
            button.querySelector(".eye-icon").textContent = "👁";
        }}
    }}
    </script>
    </body>
    </html>
    """


def dashboard():
    data = [
        ("Data Mahasiswa", "mahasiswa", "👨‍🎓"),
        ("Program Studi", "program_studi", "📚"),
        ("Data Dosen", "dosen", "👨‍🏫"),
        ("Mata Kuliah", "mata_kuliah", "📖"),
        ("Data KRS", "krs", "📝")
    ]

    cards = ""

    for title, table, icon in data:
        try:
            total = get_total(table)
        except Exception:
            total = "Error"

        cards += f"""
            <div class="card">
                <div class="card-icon">{icon}</div>
                <h3>{title}</h3>
                <p>{total}</p>
                <span>Total Data</span>
            </div>
        """

    content = f"""
        <section class="welcome">
            <h2>Selamat Datang, Admin!</h2>
            <p>
                Kelola seluruh data akademik melalui menu
                yang tersedia pada halaman ini.
            </p>
        </section>

        <section>
            <h2 class="section-title">Ringkasan Data</h2>
            <div class="card-container">{cards}</div>
        </section>

        <section class="quick-access">
            <h2>Menu Pengelolaan</h2>
            <p>
                Pilih menu di sebelah kiri untuk mengelola
                data akademik.
            </p>
        </section>
    """

    return layout("Dashboard Admin", "dashboard", content)


def halaman_mahasiswa(message=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.jenis_kelamin,
               m.tanggal_lahir, m.alamat, p.nama_prodi
        FROM mahasiswa m
        LEFT JOIN program_studi p ON m.id_prodi = p.id_prodi
        ORDER BY m.nim
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    rows = ""
    for mhs in data:
        nim = escape(str(mhs["nim"]), quote=True)
        tanggal = mhs["tanggal_lahir"]
        tanggal = tanggal.strftime("%d-%m-%Y") if tanggal else "-"

        rows += f"""
            <tr>
                <td>{nim}</td>
                <td>{escape(str(mhs["nama_mahasiswa"]))}</td>
                <td>{escape(str(mhs["jenis_kelamin"]))}</td>
                <td>{escape(str(tanggal))}</td>
                <td>{escape(str(mhs["nama_prodi"] or "-"))}</td>
                <td>
                    <div class="action-buttons">
                        <a class="btn-edit" href="{BASE_URL}/mahasiswa/edit?nim={nim}">✏️ Edit</a>
                        <form method="POST" action="{BASE_URL}/mahasiswa/hapus"
                              onsubmit="return confirm('Yakin ingin menghapus data mahasiswa ini?')">
                            <input type="hidden" name="nim" value="{nim}">
                            <button type="submit" class="btn-delete">🗑️ Hapus</button>
                        </form>
                    </div>
                </td>
            </tr>
        """

    if not rows:
        rows = '<tr><td colspan="6" class="empty">Belum ada data mahasiswa.</td></tr>'

    message_html = f'<div class="notice">{escape(message)}</div>' if message else ""
    content = f"""
        <section class="table-section">
            {message_html}
            <div class="table-heading">
                <div>
                    <h2>Daftar Mahasiswa</h2>
                    <p>Jumlah data: <strong>{len(data)}</strong> mahasiswa</p>
                </div>
                <a href="{BASE_URL}/mahasiswa/tambah" class="btn-add">+ Tambah Mahasiswa</a>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>NIM</th><th>Nama Mahasiswa</th>
                            <th>Jenis Kelamin</th><th>Tanggal Lahir</th>
                            <th>Program Studi</th><th>Aksi</th>
                        </tr>
                    </thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
        </section>
    """
    return layout("Data Mahasiswa", "mahasiswa", content)


def form_mahasiswa(mode="tambah", mhs=None, error=""):
    mhs = mhs or {}
    nim = escape(str(mhs.get("nim") or ""), quote=True)
    nama = escape(str(mhs.get("nama_mahasiswa") or ""), quote=True)
    jk = str(mhs.get("jenis_kelamin") or "")
    tanggal = mhs.get("tanggal_lahir")
    tanggal = tanggal.strftime("%Y-%m-%d") if tanggal else ""
    alamat = escape(str(mhs.get("alamat") or ""))
    id_prodi = str(mhs.get("id_prodi") or "")

    options = ""
    for prodi in get_program_studi():
        pid = str(prodi["id_prodi"])
        selected = "selected" if pid == id_prodi else ""
        options += f'<option value="{escape(pid, quote=True)}" {selected}>{escape(str(prodi["nama_prodi"]))}</option>'

    if mode == "edit":
        title = "Edit Data Mahasiswa"
        action = f"{BASE_URL}/mahasiswa/edit"
        nim_field = f'<input type="text" name="nim" value="{nim}" readonly><small>NIM tidak dapat diubah.</small>'
    else:
        title = "Tambah Data Mahasiswa"
        action = f"{BASE_URL}/mahasiswa/tambah"
        nim_field = '<input type="text" name="nim" placeholder="Masukkan NIM" required>'

    jk_options = f"""
        <option value="">Pilih jenis kelamin</option>
        <option value="L" {"selected" if jk == "L" else ""}>Laki-laki</option>
        <option value="P" {"selected" if jk == "P" else ""}>Perempuan</option>
    """
    error_html = f'<div class="notice error">{escape(error)}</div>' if error else ""

    content = f"""
        <section class="form-section">
            <div class="form-page-heading">
                <div><h2>{title}</h2><p>Lengkapi informasi mahasiswa pada formulir berikut.</p></div>
            </div>
            {error_html}
            <form method="POST" action="{action}" class="data-form">
                <div class="form-grid">
                    <div class="form-group"><label>NIM</label>{nim_field}</div>
                    <div class="form-group">
                        <label>Nama Mahasiswa</label>
                        <input type="text" name="nama_mahasiswa" value="{nama}" placeholder="Masukkan nama mahasiswa" required>
                    </div>
                    <div class="form-group">
                        <label>Jenis Kelamin</label>
                        <select name="jenis_kelamin" required>{jk_options}</select>
                    </div>
                    <div class="form-group">
                        <label>Tanggal Lahir</label>
                        <input type="date" name="tanggal_lahir" value="{escape(tanggal, quote=True)}">
                    </div>
                    <div class="form-group full">
                        <label>Alamat</label>
                        <textarea name="alamat" rows="4" placeholder="Masukkan alamat lengkap">{alamat}</textarea>
                    </div>
                    <div class="form-group full">
                        <label>Program Studi</label>
                        <select name="id_prodi" required>
                            <option value="">Pilih program studi</option>{options}
                        </select>
                    </div>
                    <div class="form-actions">
                        <button type="submit" class="btn-submit">Simpan Data</button>
                        <a href="{BASE_URL}/mahasiswa" class="btn-cancel">Batal</a>
                    </div>
                </div>
            </form>
        </section>
    """
    return layout(title, "mahasiswa", content)


def halaman_prodi(message=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT id_prodi, nama_prodi, jenjang, akreditasi
        FROM program_studi ORDER BY id_prodi
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    rows = ""
    for prodi in data:
        pid = escape(str(prodi["id_prodi"]), quote=True)
        rows += f"""
            <tr>
                <td>{pid}</td>
                <td>{escape(str(prodi["nama_prodi"]))}</td>
                <td>{escape(str(prodi["jenjang"]))}</td>
                <td>{escape(str(prodi["akreditasi"]))}</td>
                <td>
                    <div class="action-buttons">
                        <a class="btn-edit" href="{BASE_URL}/prodi/edit?id={pid}">✏️ Edit</a>
                        <form method="POST" action="{BASE_URL}/prodi/hapus"
                              onsubmit="return confirm('Yakin ingin menghapus program studi ini?')">
                            <input type="hidden" name="id_prodi" value="{pid}">
                            <button type="submit" class="btn-delete">🗑️ Hapus</button>
                        </form>
                    </div>
                </td>
            </tr>
        """

    if not rows:
        rows = '<tr><td colspan="5" class="empty">Belum ada data program studi.</td></tr>'

    message_html = f'<div class="notice">{escape(message)}</div>' if message else ""
    content = f"""
        <section class="table-section">
            {message_html}
            <div class="table-heading">
                <div><h2>Daftar Program Studi</h2><p>Jumlah data: <strong>{len(data)}</strong> program studi</p></div>
                <a href="{BASE_URL}/prodi/tambah" class="btn-add">+ Tambah Program Studi</a>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead><tr><th>ID Prodi</th><th>Nama Program Studi</th><th>Jenjang</th><th>Akreditasi</th><th>Aksi</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
        </section>
    """
    return layout("Program Studi", "prodi", content)


def form_prodi(mode="tambah", prodi=None, error=""):
    prodi = prodi or {}
    pid = escape(str(prodi.get("id_prodi") or ""), quote=True)
    nama = escape(str(prodi.get("nama_prodi") or ""), quote=True)
    jenjang = str(prodi.get("jenjang") or "")
    akreditasi = str(prodi.get("akreditasi") or "")

    if mode == "edit":
        title, action = "Edit Program Studi", f"{BASE_URL}/prodi/edit"
        id_field = f'<input type="number" name="id_prodi" value="{pid}" readonly><small>ID Program Studi tidak dapat diubah.</small>'
    else:
        title, action = "Tambah Program Studi", f"{BASE_URL}/prodi/tambah"
        id_field = '<input type="number" name="id_prodi" placeholder="Masukkan ID Program Studi" required>'

    jenjang_options = '<option value="">Pilih jenjang</option>'
    for value in ["D3", "D4", "S1", "S2", "S3"]:
        selected = "selected" if jenjang == value else ""
        jenjang_options += f'<option value="{value}" {selected}>{value}</option>'

    akreditasi_options = '<option value="">Pilih akreditasi</option>'
    for value in ["Unggul", "A", "Baik Sekali", "B", "Baik", "C"]:
        selected = "selected" if akreditasi == value else ""
        akreditasi_options += f'<option value="{escape(value, quote=True)}" {selected}>{escape(value)}</option>'

    error_html = f'<div class="notice error">{escape(error)}</div>' if error else ""
    content = f"""
        <section class="form-section">
            <div class="form-page-heading"><div><h2>{title}</h2><p>Lengkapi informasi program studi berikut.</p></div></div>
            {error_html}
            <form method="POST" action="{action}" class="data-form">
                <div class="form-grid">
                    <div class="form-group"><label>ID Program Studi</label>{id_field}</div>
                    <div class="form-group"><label>Nama Program Studi</label><input type="text" name="nama_prodi" value="{nama}" placeholder="Masukkan nama program studi" required></div>
                    <div class="form-group"><label>Jenjang</label><select name="jenjang" required>{jenjang_options}</select></div>
                    <div class="form-group"><label>Akreditasi</label><select name="akreditasi" required>{akreditasi_options}</select></div>
                    <div class="form-actions">
                        <button type="submit" class="btn-submit">Simpan Data</button>
                        <a href="{BASE_URL}/prodi" class="btn-cancel">Batal</a>
                    </div>
                </div>
            </form>
        </section>
    """
    return layout(title, "prodi", content)


def halaman_dosen(message=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT d.nidn, d.nama_dosen, d.no_telepon, p.nama_prodi
        FROM dosen d
        LEFT JOIN program_studi p ON d.id_prodi = p.id_prodi
        ORDER BY d.nidn
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    rows = ""
    for dosen in data:
        nidn = escape(str(dosen["nidn"]), quote=True)
        rows += f"""
            <tr>
                <td>{nidn}</td>
                <td>{escape(str(dosen["nama_dosen"]))}</td>
                <td>{escape(str(dosen["no_telepon"] or "-"))}</td>
                <td>{escape(str(dosen["nama_prodi"] or "-"))}</td>
                <td>
                    <div class="action-buttons">
                        <a class="btn-edit" href="{BASE_URL}/dosen/edit?nidn={nidn}">✏️ Edit</a>
                        <form method="POST" action="{BASE_URL}/dosen/hapus"
                              onsubmit="return confirm('Yakin ingin menghapus dosen ini?')">
                            <input type="hidden" name="nidn" value="{nidn}">
                            <button type="submit" class="btn-delete">🗑️ Hapus</button>
                        </form>
                    </div>
                </td>
            </tr>
        """

    if not rows:
        rows = '<tr><td colspan="5" class="empty">Belum ada data dosen.</td></tr>'

    message_html = f'<div class="notice">{escape(message)}</div>' if message else ""
    content = f"""
        <section class="table-section">
            {message_html}
            <div class="table-heading">
                <div><h2>Daftar Dosen</h2><p>Jumlah data: <strong>{len(data)}</strong> dosen</p></div>
                <a href="{BASE_URL}/dosen/tambah" class="btn-add">+ Tambah Dosen</a>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead><tr><th>NIDN</th><th>Nama Dosen</th><th>Nomor Telepon</th><th>Program Studi</th><th>Aksi</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
        </section>
    """
    return layout("Data Dosen", "dosen", content)


def form_dosen(mode="tambah", dosen=None, error=""):
    dosen = dosen or {}
    nidn = escape(str(dosen.get("nidn") or ""), quote=True)
    nama = escape(str(dosen.get("nama_dosen") or ""), quote=True)
    telepon = escape(str(dosen.get("no_telepon") or ""), quote=True)
    id_prodi = str(dosen.get("id_prodi") or "")

    options = ""
    for prodi in get_program_studi():
        pid = str(prodi["id_prodi"])
        selected = "selected" if pid == id_prodi else ""
        options += f'<option value="{escape(pid, quote=True)}" {selected}>{escape(str(prodi["nama_prodi"]))}</option>'

    if mode == "edit":
        title, action = "Edit Data Dosen", f"{BASE_URL}/dosen/edit"
        nidn_field = f'<input type="text" name="nidn" value="{nidn}" readonly><small>NIDN tidak dapat diubah.</small>'
    else:
        title, action = "Tambah Data Dosen", f"{BASE_URL}/dosen/tambah"
        nidn_field = '<input type="text" name="nidn" placeholder="Masukkan NIDN" required>'

    error_html = f'<div class="notice error">{escape(error)}</div>' if error else ""
    content = f"""
        <section class="form-section">
            <div class="form-page-heading"><div><h2>{title}</h2><p>Lengkapi informasi dosen berikut.</p></div></div>
            {error_html}
            <form method="POST" action="{action}" class="data-form">
                <div class="form-grid">
                    <div class="form-group"><label>NIDN</label>{nidn_field}</div>
                    <div class="form-group"><label>Nama Dosen</label><input type="text" name="nama_dosen" value="{nama}" placeholder="Masukkan nama dosen" required></div>
                    <div class="form-group"><label>Nomor Telepon</label><input type="text" name="no_telepon" value="{telepon}" placeholder="Masukkan nomor telepon"></div>
                    <div class="form-group"><label>Program Studi</label><select name="id_prodi" required><option value="">Pilih program studi</option>{options}</select></div>
                    <div class="form-actions">
                        <button type="submit" class="btn-submit">Simpan Data</button>
                        <a href="{BASE_URL}/dosen" class="btn-cancel">Batal</a>
                    </div>
                </div>
            </form>
        </section>
    """
    return layout(title, "dosen", content)



def halaman_akun_dosen():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                ad.id_akun,
                ad.nidn,
                ad.username,
                d.nama_dosen
            FROM akun_dosen ad
            JOIN dosen d ON ad.nidn = d.nidn
            ORDER BY d.nama_dosen ASC
        """)

        daftar_akun = cursor.fetchall()

        rows = ""

        for akun in daftar_akun:
            rows += f"""
                <tr>
                    <td>{escape(str(akun['nidn']))}</td>
                    <td>{escape(str(akun['nama_dosen']))}</td>
                    <td>{escape(str(akun['username']))}</td>
                    <td>Aktif</td>
                    <td>
                        <a href="{BASE_URL}/akun-dosen/edit?id_akun={akun['id_akun']}"
                        class="btn-submit">
                            Edit
                        </a>

                        <form method="POST"
                            action="{BASE_URL}/akun-dosen/hapus"
                            style="display: inline;"
                            onsubmit="return confirm('Yakin ingin menghapus akun dosen ini?')">

                            <input type="hidden"
                                name="id_akun"
                                value="{akun['id_akun']}">

                            <button type="submit" class="btn-cancel">
                                Hapus
                            </button>
                        </form>
                    </td>
                </tr>
            """

        content = f"""
            <section class="table-section">
                <h2>Manajemen Akun Dosen</h2>
                <p>Daftar akun login dosen yang terdaftar.</p>

                <div style="margin: 15px 0; text-align: right;">
                    <a href="{BASE_URL}/akun-dosen/tambah"
                       class="btn-submit">
                        + Tambah Akun Dosen
                    </a>
                </div>

                <div class="table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                <th>NIDN</th>
                                <th>Nama Dosen</th>
                                <th>Username</th>
                                <th>Status</th>
                                <th>Aksi</th>
                            </tr>
                        </thead>
                        <tbody>
                            {rows}
                        </tbody>
                    </table>
                </div>
            </section>
        """

        return layout(
            "Manajemen Akun Dosen",
            "akun-dosen",
            content
        )

    except Exception as e:
        return layout(
            "Manajemen Akun Dosen",
            "akun-dosen",
            f"<p>Gagal memuat data: {escape(str(e))}</p>"
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def halaman_matakuliah(message=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT mk.id_mk, mk.nama_mk, mk.semester, mk.sks, d.nama_dosen
        FROM mata_kuliah mk
        LEFT JOIN dosen d ON mk.nidn = d.nidn
        ORDER BY mk.id_mk
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    rows = ""
    for mk in data:
        id_mk = escape(str(mk["id_mk"]), quote=True)
        rows += f"""
            <tr>
                <td>{id_mk}</td>
                <td>{escape(str(mk["nama_mk"]))}</td>
                <td>{escape(str(mk["semester"]))}</td>
                <td>{escape(str(mk["sks"]))}</td>
                <td>{escape(str(mk["nama_dosen"] or "-"))}</td>
                <td>
                    <div class="action-buttons">
                        <a class="btn-edit" href="{BASE_URL}/matakuliah/edit?id_mk={id_mk}">✏️ Edit</a>
                        <form method="POST" action="{BASE_URL}/matakuliah/hapus"
                              onsubmit="return confirm('Yakin ingin menghapus mata kuliah ini?')">
                            <input type="hidden" name="id_mk" value="{id_mk}">
                            <button type="submit" class="btn-delete">🗑️ Hapus</button>
                        </form>
                    </div>
                </td>
            </tr>
        """

    if not rows:
        rows = '<tr><td colspan="6" class="empty">Belum ada data mata kuliah.</td></tr>'

    message_html = f'<div class="notice">{escape(message)}</div>' if message else ""
    content = f"""
        <section class="table-section">
            {message_html}
            <div class="table-heading">
                <div><h2>Daftar Mata Kuliah</h2><p>Jumlah data: <strong>{len(data)}</strong> mata kuliah</p></div>
                <a href="{BASE_URL}/matakuliah/tambah" class="btn-add">+ Tambah Mata Kuliah</a>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead><tr><th>ID Mata Kuliah</th><th>Nama Mata Kuliah</th><th>Semester</th><th>SKS</th><th>Dosen Pengampu</th><th>Aksi</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
        </section>
    """
    return layout("Mata Kuliah", "matakuliah", content)


def form_matakuliah(mode="tambah", mk=None, error=""):
    mk = mk or {}
    id_mk = escape(str(mk.get("id_mk") or ""), quote=True)
    nama = escape(str(mk.get("nama_mk") or ""), quote=True)
    semester = str(mk.get("semester") or "")
    sks = str(mk.get("sks") or "")
    nidn = str(mk.get("nidn") or "")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nidn, nama_dosen FROM dosen ORDER BY nama_dosen")
    dosen_list = cursor.fetchall()
    cursor.close()
    conn.close()

    options = ""
    for dosen in dosen_list:
        did = str(dosen["nidn"])
        selected = "selected" if did == nidn else ""
        options += f'<option value="{escape(did, quote=True)}" {selected}>{escape(str(dosen["nama_dosen"]))}</option>'

    if not dosen_list:
        options = '<option value="">Belum ada data dosen</option>'

    if mode == "edit":
        title, action = "Edit Mata Kuliah", f"{BASE_URL}/matakuliah/edit"
        id_field = f'<input type="text" name="id_mk" value="{id_mk}" readonly><small>ID mata kuliah tidak dapat diubah.</small>'
    else:
        title, action = "Tambah Mata Kuliah", f"{BASE_URL}/matakuliah/tambah"
        id_field = '<input type="text" name="id_mk" placeholder="Masukkan ID mata kuliah" required>'

    semester_options = '<option value="">Pilih semester</option>'
    for nomor in range(1, 9):
        selected = "selected" if str(nomor) == semester else ""
        semester_options += f'<option value="{nomor}" {selected}>Semester {nomor}</option>'

    sks_options = '<option value="">Pilih jumlah SKS</option>'
    for jumlah in range(1, 7):
        selected = "selected" if str(jumlah) == sks else ""
        sks_options += f'<option value="{jumlah}" {selected}>{jumlah} SKS</option>'

    error_html = f'<div class="notice error">{escape(error)}</div>' if error else ""
    content = f"""
        <section class="form-section">
            <div class="form-page-heading"><div><h2>{title}</h2><p>Lengkapi informasi mata kuliah berikut.</p></div></div>
            {error_html}
            <form method="POST" action="{action}" class="data-form">
                <div class="form-grid">
                    <div class="form-group"><label>ID Mata Kuliah</label>{id_field}</div>
                    <div class="form-group"><label>Nama Mata Kuliah</label><input type="text" name="nama_mk" value="{nama}" placeholder="Masukkan nama mata kuliah" required></div>
                    <div class="form-group"><label>Semester</label><select name="semester" required>{semester_options}</select></div>
                    <div class="form-group"><label>Jumlah SKS</label><select name="sks" required>{sks_options}</select></div>
                    <div class="form-group full"><label>Dosen Pengampu</label><select name="nidn" required><option value="">Pilih dosen pengampu</option>{options}</select></div>
                    <div class="form-actions">
                        <button type="submit" class="btn-submit">Simpan Data</button>
                        <a href="{BASE_URL}/matakuliah" class="btn-cancel">Batal</a>
                    </div>
                </div>
            </form>
        </section>
    """
    return layout(title, "matakuliah", content)


def halaman_krs(message=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT k.id_krs, k.nim, m.nama_mahasiswa, k.id_mk,
               mk.nama_mk, k.semester, k.nilai_angka
        FROM krs k
        JOIN mahasiswa m ON k.nim = m.nim
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        ORDER BY k.id_krs
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    rows = ""
    for item in data:
        id_krs = escape(str(item["id_krs"]), quote=True)
        rows += f"""
            <tr>
                <td>{id_krs}</td>
                <td>{escape(str(item["nim"]))}</td>
                <td>{escape(str(item["nama_mahasiswa"]))}</td>
                <td>{escape(str(item["nama_mk"]))}</td>
                <td>{escape(str(item["semester"]))}</td>
                <td>{escape(str(item["nilai_angka"] if item["nilai_angka"] is not None else "-"))}</td>
                <td>
                    <div class="action-buttons">
                        <a class="btn-edit" href="{BASE_URL}/krs/edit?id_krs={id_krs}">✏️ Edit</a>
                        <form method="POST" action="{BASE_URL}/krs/hapus"
                              onsubmit="return confirm('Yakin ingin menghapus data KRS ini?')">
                            <input type="hidden" name="id_krs" value="{id_krs}">
                            <button class="btn-delete" type="submit">🗑️ Hapus</button>
                        </form>
                    </div>
                </td>
            </tr>
        """

    if not rows:
        rows = '<tr><td colspan="7" class="empty">Belum ada data KRS.</td></tr>'

    message_html = f'<div class="notice">{escape(message)}</div>' if message else ""
    content = f"""
        <section class="table-section">
            {message_html}
            <div class="table-heading">
                <div><h2>Daftar KRS</h2><p>Jumlah data: <strong>{len(data)}</strong> KRS</p></div>
                <a href="{BASE_URL}/krs/tambah" class="btn-add">+ Tambah KRS</a>
            </div>
            <div class="table-wrapper">
                <table>
                    <thead><tr><th>ID KRS</th><th>NIM</th><th>Nama Mahasiswa</th><th>Mata Kuliah</th><th>Semester</th><th>Nilai</th><th>Aksi</th></tr></thead>
                    <tbody>{rows}</tbody>
                </table>
            </div>
        </section>
    """
    return layout("Data KRS", "krs", content)


def form_krs(mode="tambah", data=None, error=""):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nim, nama_mahasiswa FROM mahasiswa ORDER BY nama_mahasiswa")
    mahasiswa_list = cursor.fetchall()
    cursor.execute("SELECT id_mk, nama_mk FROM mata_kuliah ORDER BY nama_mk")
    matakuliah_list = cursor.fetchall()
    cursor.close()
    conn.close()

    data = data or {}
    nim_options = '<option value="">Pilih Mahasiswa</option>'
    for mhs in mahasiswa_list:
        selected = "selected" if str(data.get("nim", "")) == str(mhs["nim"]) else ""
        nim_options += f'<option value="{escape(str(mhs["nim"]), quote=True)}" {selected}>{escape(str(mhs["nim"]))} - {escape(str(mhs["nama_mahasiswa"]))}</option>'

    mk_options = '<option value="">Pilih Mata Kuliah</option>'
    for mk in matakuliah_list:
        selected = "selected" if str(data.get("id_mk", "")) == str(mk["id_mk"]) else ""
        mk_options += f'<option value="{escape(str(mk["id_mk"]), quote=True)}" {selected}>{escape(str(mk["id_mk"]))} - {escape(str(mk["nama_mk"]))}</option>'

    is_edit = mode == "edit"
    action = f"{BASE_URL}/krs/edit" if is_edit else f"{BASE_URL}/krs/tambah"
    heading = "Edit Data KRS" if is_edit else "Tambah Data KRS"
    button_text = "Simpan Perubahan" if is_edit else "Simpan Data"
    id_value = escape(str(data.get("id_krs", "")), quote=True)
    readonly = "readonly" if is_edit else ""
    semester_value = escape(str(data.get("semester", "")), quote=True)
    nilai_value = escape(str(data.get("nilai_angka") if data.get("nilai_angka") is not None else ""), quote=True)
    error_html = f'<div class="notice error">{escape(error)}</div>' if error else ""

    content = f"""
        <section class="form-section">
            <div class="form-page-heading"><div><h2>{heading}</h2><p>Isi formulir berikut untuk mengelola data KRS.</p></div></div>
            {error_html}
            <form method="POST" action="{action}" class="data-form">
                <div class="form-grid">
                    <div class="form-group"><label>ID KRS</label><input type="text" name="id_krs" value="{id_value}" {readonly} required></div>
                    <div class="form-group"><label>Semester</label><input type="number" name="semester" min="1" max="8" value="{semester_value}" required></div>
                    <div class="form-group full"><label>Mahasiswa</label><select name="nim" required>{nim_options}</select></div>
                    <div class="form-group full"><label>Mata Kuliah</label><select name="id_mk" required>{mk_options}</select></div>
                    <div class="form-group full"><label>Nilai Angka</label><input type="number" name="nilai_angka" step="0.01" value="{nilai_value}"></div>
                </div>
                <div class="form-actions">
                    <button type="submit" class="btn-submit">{button_text}</button>
                    <a href="{BASE_URL}/krs" class="btn-cancel">Batal</a>
                </div>
            </form>
        </section>
    """
    return layout(heading, "krs", content)


def halaman_laporan():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM mahasiswa")
    total_mahasiswa = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM dosen")
    total_dosen = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM program_studi")
    total_prodi = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM mata_kuliah")
    total_mk = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM krs")
    total_krs = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.jenis_kelamin,
               m.tanggal_lahir, m.alamat, p.nama_prodi
        FROM mahasiswa m
        LEFT JOIN program_studi p ON m.id_prodi = p.id_prodi
        ORDER BY m.nim
    """)
    data_mahasiswa = cursor.fetchall()

    cursor.execute("""
        SELECT d.nidn, d.nama_dosen, d.no_telepon, p.nama_prodi
        FROM dosen d
        LEFT JOIN program_studi p ON d.id_prodi = p.id_prodi
        ORDER BY d.nidn
    """)
    data_dosen = cursor.fetchall()

    cursor.execute("""
        SELECT id_prodi, nama_prodi, jenjang, akreditasi
        FROM program_studi
        ORDER BY id_prodi
    """)
    data_prodi_lengkap = cursor.fetchall()

    cursor.execute("""
        SELECT mk.id_mk, mk.nama_mk, mk.semester,
               mk.sks, d.nama_dosen
        FROM mata_kuliah mk
        LEFT JOIN dosen d ON mk.nidn = d.nidn
        ORDER BY mk.id_mk
    """)
    data_mk = cursor.fetchall()

    cursor.execute("""
        SELECT k.id_krs, k.nim, m.nama_mahasiswa,
               mk.nama_mk, k.semester, k.nilai_angka
        FROM krs k
        LEFT JOIN mahasiswa m ON k.nim = m.nim
        LEFT JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        ORDER BY k.id_krs
    """)
    data_krs = cursor.fetchall()

    cursor.execute("""
        SELECT p.nama_prodi, COUNT(m.nim) AS jumlah_mahasiswa
        FROM program_studi p
        LEFT JOIN mahasiswa m ON p.id_prodi = m.id_prodi
        GROUP BY p.id_prodi, p.nama_prodi
        ORDER BY p.id_prodi
    """)
    distribusi_prodi = cursor.fetchall()

    cursor.close()
    conn.close()

    def buat_rows(data, kolom, jumlah_kolom):
        hasil = ""

        for nomor, item in enumerate(data, start=1):
            hasil += f"<tr><td>{nomor}</td>"

            for key in kolom:
                nilai = item.get(key)

                if nilai is None:
                    nilai = "-"

                elif key == "tanggal_lahir":
                    nilai = nilai.strftime("%d-%m-%Y")

                elif key == "nilai_angka":
                    nilai = f"{float(nilai):.2f}"

                hasil += f"<td>{escape(str(nilai))}</td>"

            hasil += "</tr>"

        if not hasil:
            hasil = f"""
                <tr>
                    <td colspan="{jumlah_kolom + 1}"
                        style="text-align:center;">
                        Belum ada data.
                    </td>
                </tr>
            """

        return hasil

    rows_mahasiswa = buat_rows(
        data_mahasiswa,
        ["nim", "nama_mahasiswa", "jenis_kelamin",
         "tanggal_lahir", "alamat", "nama_prodi"],
        6
    )

    rows_dosen = buat_rows(
        data_dosen,
        ["nidn", "nama_dosen", "no_telepon", "nama_prodi"],
        4
    )

    rows_prodi = buat_rows(
        data_prodi_lengkap,
        ["id_prodi", "nama_prodi", "jenjang", "akreditasi"],
        4
    )

    rows_mk = buat_rows(
        data_mk,
        ["id_mk", "nama_mk", "semester", "sks", "nama_dosen"],
        5
    )

    rows_krs = buat_rows(
        data_krs,
        ["id_krs", "nim", "nama_mahasiswa",
         "nama_mk", "semester", "nilai_angka"],
        6
    )

    html_distribusi = ""

    for prodi in distribusi_prodi:
        jumlah = prodi["jumlah_mahasiswa"]

        persentase = (
            (jumlah / total_mahasiswa) * 100
            if total_mahasiswa > 0 else 0
        )

        html_distribusi += f"""
            <div class="report-prodi-item">
                <div class="report-prodi-info">
                    <span>{escape(str(prodi["nama_prodi"]))}</span>
                    <strong>{jumlah} mahasiswa</strong>
                </div>
                <div class="report-progress">
                    <div style="width:{persentase:.1f}%"></div>
                </div>
            </div>
        """

    if not html_distribusi:
        html_distribusi = "<p>Belum ada data program studi.</p>"

    content = f"""
        <section class="report-page">

            <div class="report-header">
                <div>
                    <span class="report-eyebrow">RINGKASAN AKADEMIK</span>
                    <h2>Laporan Data Akademik</h2>
                    <p>
                        Ringkasan informasi dan data akademik
                        yang tersimpan dalam sistem.
                    </p>
                </div>
                <div class="report-header-icon">📊</div>
            </div>

            <div class="report-stat-grid">

                <div class="report-stat-card">
                    <div class="report-stat-top">
                        <span>Total Mahasiswa</span>
                        <div class="report-stat-icon">👨‍🎓</div>
                    </div>
                    <h3>{total_mahasiswa}</h3>
                    <p>Data mahasiswa terdaftar</p>
                </div>

                <div class="report-stat-card">
                    <div class="report-stat-top">
                        <span>Total Dosen</span>
                        <div class="report-stat-icon">👨‍🏫</div>
                    </div>
                    <h3>{total_dosen}</h3>
                    <p>Data dosen terdaftar</p>
                </div>

                <div class="report-stat-card">
                    <div class="report-stat-top">
                        <span>Program Studi</span>
                        <div class="report-stat-icon">🏛️</div>
                    </div>
                    <h3>{total_prodi}</h3>
                    <p>Program studi tersedia</p>
                </div>

                <div class="report-stat-card">
                    <div class="report-stat-top">
                        <span>Mata Kuliah</span>
                        <div class="report-stat-icon">📚</div>
                    </div>
                    <h3>{total_mk}</h3>
                    <p>Mata kuliah tersedia</p>
                </div>

                <div class="report-stat-card">
                    <div class="report-stat-top">
                        <span>Total KRS</span>
                        <div class="report-stat-icon">📋</div>
                    </div>
                    <h3>{total_krs}</h3>
                    <p>Data KRS tersimpan</p>
                </div>

            </div>

            <div class="report-content-grid">

                <div class="report-panel">
                    <div class="report-panel-heading">
                        <div>
                            <h3>Mahasiswa per Program Studi</h3>
                            <p>Distribusi jumlah mahasiswa pada setiap prodi.</p>
                        </div>
                    </div>

                    <div class="report-prodi-list">
                        {html_distribusi}
                    </div>
                </div>

                <div class="report-panel report-summary-panel">
                    <div class="report-panel-heading">
                        <div>
                            <h3>Informasi Akademik</h3>
                            <p>Ringkasan keseluruhan data.</p>
                        </div>
                    </div>

                    <div class="report-summary-list">
                        <div><span>Mahasiswa</span><strong>{total_mahasiswa}</strong></div>
                        <div><span>Dosen</span><strong>{total_dosen}</strong></div>
                        <div><span>Program Studi</span><strong>{total_prodi}</strong></div>
                        <div><span>Mata Kuliah</span><strong>{total_mk}</strong></div>
                        <div><span>KRS</span><strong>{total_krs}</strong></div>
                    </div>
                </div>

            </div>

            <div class="report-panel report-table-panel">
                <div class="report-panel-heading">
                    <div>
                        <h3>Daftar Laporan Akademik</h3>
                        <p>Pilih laporan yang ingin dicetak atau disimpan sebagai PDF.</p>
                    </div>
                </div>

                <div id="report-print-area">

                    <div class="report-print-section" id="report-mahasiswa">
                        <h2>Laporan Data Mahasiswa</h2>
                        <p>Daftar seluruh mahasiswa</p>
                        <table>
                            <thead>
                                <tr>
                                    <th>No.</th><th>NIM</th>
                                    <th>Nama Mahasiswa</th>
                                    <th>Jenis Kelamin</th>
                                    <th>Tanggal Lahir</th>
                                    <th>Alamat</th>
                                    <th>Program Studi</th>
                                </tr>
                            </thead>
                            <tbody>{rows_mahasiswa}</tbody>
                        </table>
                    </div>

                    <div class="report-print-section" id="report-dosen">
                        <h2>Laporan Data Dosen</h2>
                        <p>Daftar seluruh dosen</p>
                        <table>
                            <thead>
                                <tr>
                                    <th>No.</th><th>NIDN</th>
                                    <th>Nama Dosen</th>
                                    <th>No. Telepon</th>
                                    <th>Program Studi</th>
                                </tr>
                            </thead>
                            <tbody>{rows_dosen}</tbody>
                        </table>
                    </div>

                    <div class="report-print-section" id="report-prodi">
                        <h2>Laporan Data Program Studi</h2>
                        <p>Daftar seluruh program studi</p>
                        <table>
                            <thead>
                                <tr>
                                    <th>No.</th><th>ID Prodi</th>
                                    <th>Nama Prodi</th>
                                    <th>Jenjang</th>
                                    <th>Akreditasi</th>
                                </tr>
                            </thead>
                            <tbody>{rows_prodi}</tbody>
                        </table>
                    </div>

                    <div class="report-print-section" id="report-mk">
                        <h2>Laporan Data Mata Kuliah</h2>
                        <p>Daftar seluruh mata kuliah</p>
                        <table>
                            <thead>
                                <tr>
                                    <th>No.</th><th>ID MK</th>
                                    <th>Nama Mata Kuliah</th>
                                    <th>Semester</th>
                                    <th>SKS</th>
                                    <th>Nama Dosen</th>
                                </tr>
                            </thead>
                            <tbody>{rows_mk}</tbody>
                        </table>
                    </div>

                    <div class="report-print-section" id="report-krs">
                        <h2>Laporan Data KRS</h2>
                        <p>Daftar Kartu Rencana Studi mahasiswa</p>
                        <table>
                            <thead>
                                <tr>
                                    <th>No.</th><th>ID KRS</th>
                                    <th>NIM</th>
                                    <th>Nama Mahasiswa</th>
                                    <th>Mata Kuliah</th>
                                    <th>Semester</th>
                                    <th>Nilai Angka</th>
                                </tr>
                            </thead>
                            <tbody>{rows_krs}</tbody>
                        </table>
                    </div>

                </div>

                <div class="report-print-buttons">
                    <button onclick="printReport('report-mahasiswa')">🖨️ Cetak Mahasiswa</button>
                    <button onclick="printReport('report-dosen')">🖨️ Cetak Dosen</button>
                    <button onclick="printReport('report-prodi')">🖨️ Cetak Program Studi</button>
                    <button onclick="printReport('report-mk')">🖨️ Cetak Mata Kuliah</button>
                    <button onclick="printReport('report-krs')">🖨️ Cetak KRS</button>
                </div>

            </div>

        </section>

        <style>
            .report-print-buttons {{
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
                margin-top: 22px;
            }}

            .report-print-buttons button {{
                border: none;
                padding: 11px 17px;
                border-radius: 8px;
                background: #710014;
                color: white;
                font-weight: 600;
                cursor: pointer;
            }}

            .report-print-buttons button:hover {{
                background: #95001b;
            }}

            .report-print-section {{
                display: none;
            }}

            @media print {{
                @page {{
                    size: landscape;
                    margin: 15mm;
                }}

                body * {{
                    visibility: hidden !important;
                }}

                #report-print-area,
                #report-print-area * {{
                    visibility: visible !important;
                }}

                #report-print-area {{
                    position: absolute;
                    left: 0;
                    top: 0;
                    width: 100%;
                }}

                .report-print-section {{
                    display: none !important;
                }}

                .report-print-section.is-printing {{
                    display: block !important;
                }}

                .report-print-buttons {{
                    display: none !important;
                }}

                .report-print-section h2 {{
                    text-align: center;
                    margin-bottom: 5px;
                }}

                .report-print-section p {{
                    text-align: center;
                    margin-bottom: 20px;
                }}

                .report-print-section table {{
                    width: 100%;
                    border-collapse: collapse;
                    font-size: 11px;
                }}

                .report-print-section th,
                .report-print-section td {{
                    border: 1px solid #333;
                    padding: 8px;
                    text-align: left;
                }}

                .report-print-section th {{
                    background: #eeeeee !important;
                    color: black !important;
                    -webkit-print-color-adjust: exact;
                    print-color-adjust: exact;
                }}
            }}
        </style>

        <script>
            function printReport(id) {{
                const sections = document.querySelectorAll('.report-print-section');

                sections.forEach(function(section) {{
                    section.classList.remove('is-printing');
                }});

                const selected = document.getElementById(id);

                if (selected) {{
                    selected.classList.add('is-printing');
                    window.print();
                }}
            }}

            window.addEventListener('afterprint', function() {{
                document.querySelectorAll('.report-print-section').forEach(function(section) {{
                    section.classList.remove('is-printing');
                }});
            }});
        </script>
    """

    return layout("Laporan Data", "laporan", content)


def hash_password(password):
    """Hash password dengan PBKDF2-HMAC-SHA256 dan salt acak."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 260000)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 260000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def halaman_register(error=""):
    error_html = f'<div class="login-error">{escape(error)}</div>' if error else ""
    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Registrasi Mahasiswa</title>
        <link rel="stylesheet" href="{BASE_URL}/static/style.css">
    </head>
    <body class="login-body">
        <div class="login-container">
            <div class="login-card">
                <div class="login-header">
                    <h1>REGISTRASI</h1>
                    <p>Sistem Informasi Akademik</p>
                </div>
                {error_html}
                <form method="POST" action="{BASE_URL}/register">
                    <div class="login-group">
                        <label>NIM</label>
                        <input type="text" name="nim" maxlength="15" placeholder="Masukkan NIM" required>
                    </div>
                    <div class="login-group">
                        <label>Tanggal Lahir</label>
                        <input type="date" name="tanggal_lahir" required>
                    </div>
                    <div class="login-group">
                        <label>Username</label>
                        <input type="text" name="username" maxlength="50" placeholder="Buat username" autocomplete="username" required>
                    </div>
                    <div class="login-group">
                        <label>Password</label>
                        <input type="password" name="password" minlength="8" placeholder="Minimal 8 karakter" autocomplete="new-password" required>
                    </div>
                    <div class="login-group">
                        <label>Konfirmasi Password</label>
                        <input type="password" name="konfirmasi_password" minlength="8" placeholder="Ulangi password" autocomplete="new-password" required>
                    </div>
                    <button type="submit" class="login-button">DAFTAR</button>
                </form>
                <div class="login-footer">
                    Sudah punya akun? <a href="{BASE_URL}/login" style="color:#1e3a5f;font-weight:bold;text-decoration:none;">Login di sini</a>
                </div>
            </div>
        </div>
    </body>
    </html>
    """

def dosen_sidebar(active=""):
    menus = [
        ("Dashboard", "/dosen/dashboard", "dashboard"),
        ("Mata Kuliah Saya", "/dosen/matakuliah", "matakuliah"),
        ("Data Mahasiswa", "/dosen/mahasiswa", "mahasiswa"),
        ("Input Nilai", "/dosen/nilai", "nilai"),
        ("Absensi", "/dosen/absensi", "absensi"),
        ("Profil Saya", "/dosen/profil", "profil")
    ]

    menu_html = "".join(
        f'<a class="{"active" if active == key else ""}" href="{BASE_URL}{url}">{title}</a>'
        for title, url, key in menus
    )

    return f"""
    <aside class="sidebar">
        <div class="brand">
            <img
                src="{BASE_URL}/static/logo-uca-dashboard.png"
                alt="Logo Universitas Cendekia Abditama"
                style="width: 230px; max-width: 100%; height: auto; display: block; margin: 0 auto 18px;"
            >
            <h2>DOSEN</h2>
            <p>Sistem Informasi Akademik</p>
        </div>
        <nav>{menu_html}</nav>
    </aside>
    """


def dosen_layout(title, active, content, username):
    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{escape(title)}</title>
        <link rel="stylesheet" href="{BASE_URL}/static/style.css?v=3">
    </head>
    <body>
        {dosen_sidebar(active)}
        <main class="main-content">
            <header class="topbar">
                <div>
                    <h1>{escape(title)}</h1>
                    <p>Sistem Informasi Akademik</p>
                </div>
                <div class="admin-info">
                    <div class="admin-label">{escape(username)}</div>
                    <a href="{BASE_URL}/logout" class="logout-button">Logout</a>
                </div>
            </header>
            {content}
        </main>
    </body>
    </html>
    """


def dosen_dashboard(nidn, username):
    dosen = get_dosen(nidn)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM mata_kuliah WHERE nidn = %s",
        (nidn,)
    )
    jumlah_mk = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT COUNT(DISTINCT k.nim)
        FROM krs k
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        WHERE mk.nidn = %s
        """,
        (nidn,)
    )
    jumlah_mahasiswa = cursor.fetchone()[0]

    cursor.close()
    conn.close()

    nama = dosen["nama_dosen"] if dosen else username

    content = f"""
        <section class="welcome">
            <h2>Selamat Datang, {escape(str(nama))}!</h2>
            <p>Selamat datang di halaman Dosen. Di sini lu dapat mengelola mata kuliah, melihat mahasiswa, dan memantau kegiatan akademik.</p>
        </section>

        <section>
            <h2 class="section-title">Ringkasan Akademik</h2>
            <div class="card-container">
                <div class="card">
                    <div class="card-icon">📚</div>
                    <h3>Mata Kuliah Saya</h3>
                    <p>{jumlah_mk}</p>
                    <span>Total mata kuliah yang diampu</span>
                </div>

                <div class="card">
                    <div class="card-icon">👨‍🎓</div>
                    <h3>Mahasiswa</h3>
                    <p>{jumlah_mahasiswa}</p>
                    <span>Total mahasiswa pada mata kuliah saya</span>
                </div>
            </div>
        </section>

        <section class="quick-access">
            <h2>Informasi</h2>
            <p>Gunakan menu di sebelah kiri untuk mengelola mata kuliah, melihat data mahasiswa, menginput nilai, dan mengelola absensi.</p>
        </section>
    """

    return dosen_layout("Dashboard Dosen", "dashboard", content, username)

def dosen_matakuliah(nidn, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            id_mk,
            nama_mk,
            semester,
            sks
        FROM mata_kuliah
        WHERE nidn = %s
        ORDER BY semester, nama_mk
    """, (nidn,))

    data = cursor.fetchall()

    cursor.close()
    conn.close()

    rows = ""

    for mk in data:
        rows += f"""
            <tr>
                <td>{mk['id_mk']}</td>
                <td>{escape(str(mk['nama_mk']))}</td>
                <td>{mk['semester']}</td>
                <td>{mk['sks']}</td>
            </tr>
        """

    if not rows:
        rows = """
            <tr>
                <td colspan="4" style="text-align:center;">
                    Belum ada mata kuliah yang diampu.
                </td>
            </tr>
        """

    content = f"""
        <section class="table-section">
            <h2 class="section-title">Daftar Mata Kuliah Saya</h2>

            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>ID Mata Kuliah</th>
                            <th>Nama Mata Kuliah</th>
                            <th>Semester</th>
                            <th>SKS</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </section>
    """

    return dosen_layout(
        "Mata Kuliah Saya",
        "matakuliah",
        content,
        username
    )

def dosen_mahasiswa(nidn, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT DISTINCT
            m.nim,
            m.nama_mahasiswa,
            p.nama_prodi
        FROM mahasiswa m
        JOIN krs k ON m.nim = k.nim
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        LEFT JOIN program_studi p ON m.id_prodi = p.id_prodi
        WHERE mk.nidn = %s
        ORDER BY m.nama_mahasiswa
    """, (nidn,))

    data = cursor.fetchall()

    cursor.close()
    conn.close()

    rows = ""

    for mhs in data:
        rows += f"""
            <tr>
                <td>{escape(str(mhs['nim']))}</td>
                <td>{escape(str(mhs['nama_mahasiswa']))}</td>
                <td>{escape(str(mhs['nama_prodi'] or '-'))}</td>
            </tr>
        """

    if not rows:
        rows = """
            <tr>
                <td colspan="3" style="text-align:center;">
                    Belum ada mahasiswa yang mengambil mata kuliah Anda.
                </td>
            </tr>
        """

    content = f"""
        <section class="table-section">
            <h2 class="section-title">Data Mahasiswa</h2>

            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>NIM</th>
                            <th>Nama Mahasiswa</th>
                            <th>Program Studi</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </section>
    """

    return dosen_layout(
        "Data Mahasiswa",
        "mahasiswa",
        content,
        username
    )


def dosen_nilai(nidn, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            k.id_krs,
            m.nim,
            m.nama_mahasiswa,
            mk.nama_mk,
            k.semester,
            k.nilai_angka
        FROM krs k
        JOIN mahasiswa m ON k.nim = m.nim
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        WHERE mk.nidn = %s
        ORDER BY mk.nama_mk, m.nama_mahasiswa
    """, (nidn,))

    data = cursor.fetchall()

    cursor.close()
    conn.close()

    rows = ""

    for item in data:
        nilai = item["nilai_angka"]

        rows += f"""
            <tr>
                <td>{escape(str(item['nim']))}</td>
                <td>{escape(str(item['nama_mahasiswa']))}</td>
                <td>{escape(str(item['nama_mk']))}</td>
                <td>{item['semester']}</td>
                <td>{nilai if nilai is not None else '-'}</td>
                <td>
                    <a href="{BASE_URL}/dosen/nilai/edit?id_krs={item['id_krs']}"
                        class="btn-submit">
                        Input / Edit Nilai
                    </a>
                </td>
            </tr>
        """

    if not rows:
        rows = """
            <tr>
                <td colspan="6" style="text-align:center;">
                    Belum ada data mahasiswa pada mata kuliah Anda.
                </td>
            </tr>
        """

    content = f"""
        <section class="table-section">
            <h2 class="section-title">Input Nilai Mahasiswa</h2>

            <div class="table-container">
                <table>
                    <thead>
                        <tr>
                            <th>NIM</th>
                            <th>Nama Mahasiswa</th>
                            <th>Mata Kuliah</th>
                            <th>Semester</th>
                            <th>Nilai</th>
                            <th>Aksi</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </section>
    """

    return dosen_layout(
        "Input Nilai",
        "nilai",
        content,
        username
    )


def form_dosen_nilai(nidn, username, id_krs):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            k.id_krs,
            k.nilai_angka,
            m.nim,
            m.nama_mahasiswa,
            mk.nama_mk
        FROM krs k
        JOIN mahasiswa m ON k.nim = m.nim
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        WHERE k.id_krs = %s
          AND mk.nidn = %s
    """, (id_krs, nidn))

    data = cursor.fetchone()

    cursor.close()
    conn.close()

    if not data:
        return dosen_layout(
            "Data Nilai Tidak Ditemukan",
            "nilai",
            "<section class='welcome'><p>Data tidak ditemukan atau bukan mata kuliah yang Anda ampu.</p></section>",
            username
        )

    nilai = data["nilai_angka"]

    content = f"""
        <section class="form-section">
            <h2 class="section-title">Form Input Nilai</h2>

            <form method="POST" action="{BASE_URL}/dosen/nilai/simpan">
                <input type="hidden" name="id_krs" value="{data['id_krs']}">

                <div class="form-group">
                    <label>NIM</label>
                    <input type="text" value="{escape(str(data['nim']))}" readonly>
                </div>

                <div class="form-group">
                    <label>Nama Mahasiswa</label>
                    <input type="text" value="{escape(str(data['nama_mahasiswa']))}" readonly>
                </div>

                <div class="form-group">
                    <label>Mata Kuliah</label>
                    <input type="text" value="{escape(str(data['nama_mk']))}" readonly>
                </div>

                <div class="form-group">
                    <label>Nilai Angka (0 - 100)</label>
                    <input
                        type="number"
                        name="nilai_angka"
                        min="0"
                        max="100"
                        step="0.01"
                        value="{nilai}"
                        required
                    >
                </div>

                <button type="submit" class="btn-primary">Simpan Nilai</button>
                <a href="{BASE_URL}/dosen/nilai">Kembali</a>
            </form>
        </section>
    """

    return dosen_layout(
        "Edit Nilai Mahasiswa",
        "nilai",
        content,
        username
    )


def dosen_profil(nidn, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            d.nidn,
            d.nama_dosen,
            d.no_telepon,
            p.nama_prodi
        FROM dosen d
        LEFT JOIN program_studi p
            ON d.id_prodi = p.id_prodi
        WHERE d.nidn = %s
    """, (nidn,))

    dosen = cursor.fetchone()

    cursor.close()
    conn.close()

    if not dosen:
        return dosen_layout(
            "Profil Saya",
            "profil",
            "<p>Data profil dosen tidak ditemukan.</p>",
            username
        )

    content = f"""
    <div class="content-header">
        <h1>Profil Saya</h1>
        <p>Informasi data pribadi dosen</p>
    </div>

    <div class="card">
        <h3>Informasi Dosen</h3>

        <table>
            <tr>
                <th>NIDN</th>
                <td>{escape(str(dosen['nidn']))}</td>
            </tr>
            <tr>
                <th>Nama Dosen</th>
                <td>{escape(str(dosen['nama_dosen']))}</td>
            </tr>
            <tr>
                <th>Nomor Telepon</th>
                <td>{escape(str(dosen['no_telepon']))}</td>
            </tr>
            <tr>
                <th>Program Studi</th>
                <td>{escape(str(dosen['nama_prodi'] or '-'))}</td>
            </tr>
            <tr>
                <th>Username</th>
                <td>{escape(str(username))}</td>
            </tr>
        </table>
    </div>
    """

    return dosen_layout(
        "Profil Saya",
        "profil",
        content,
        username
    )




def dosen_absensi(nidn, username, id_mk=""):
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id_mk, nama_mk, semester
            FROM mata_kuliah
            WHERE nidn = %s
            ORDER BY semester, nama_mk
        """, (nidn,))

        matakuliah = cursor.fetchall()

        content = """
        <div class="content-header">
            <h1>Absensi Mahasiswa</h1>
            <p>Kelola kehadiran mahasiswa pada mata kuliah yang Anda ajar.</p>
        </div>

        <div class="card">
            <h3>Pilih Mata Kuliah</h3>
        """

        if matakuliah:
            content += f"""
            <form method="GET" action="{BASE_URL}/dosen/absensi">
                <label>Mata Kuliah</label>
                <select name="id_mk" required>
                    <option value="">-- Pilih Mata Kuliah --</option>
            """

            for mk in matakuliah:
                selected = (
                    "selected"
                    if str(mk["id_mk"]) == str(id_mk)
                    else ""
                )

                content += f"""
                    <option value="{mk['id_mk']}" {selected}>
                        {escape(str(mk['nama_mk']))}
                        - Semester {mk['semester']}
                    </option>
                """

            content += """
                </select>
                <br><br>
                <button type="submit">Tampilkan Mahasiswa</button>
            </form>
            """

        else:
            content += "<p>Belum ada mata kuliah yang ditugaskan kepada Anda.</p>"

        content += "</div>"

        if id_mk:
            try:
                id_mk_int = int(id_mk)
            except (ValueError, TypeError):
                id_mk_int = None

            if id_mk_int is not None:
                cursor.execute("""
                    SELECT id_mk, nama_mk, semester
                    FROM mata_kuliah
                    WHERE id_mk = %s AND nidn = %s
                """, (id_mk_int, nidn))

                selected_mk = cursor.fetchone()

                if selected_mk:
                    cursor.execute("""
                        SELECT DISTINCT
                            k.id_krs,
                            m.nim,
                            m.nama_mahasiswa
                        FROM krs k
                        JOIN mahasiswa m ON k.nim = m.nim
                        WHERE k.id_mk = %s
                        ORDER BY m.nama_mahasiswa
                    """, (id_mk_int,))

                    mahasiswa = cursor.fetchall()

                    content += f"""
                    <div class="card">
                        <h3>Daftar Mahasiswa - {escape(str(selected_mk['nama_mk']))}</h3>
                    """

                    if mahasiswa:
                        content += f"""
                        <form method="POST" action="{BASE_URL}/dosen/absensi/simpan">
                            <input type="hidden" name="id_mk" value="{id_mk_int}">

                            <label>Tanggal Absensi</label>
                            <input type="date" name="tanggal" required>

                            <br><br>

                            <label>Pertemuan Ke-</label>
                            <input type="number" name="pertemuan"
                                   min="1" max="30" required>

                            <br><br>

                            <table>
                                <thead>
                                    <tr>
                                        <th>NIM</th>
                                        <th>Nama Mahasiswa</th>
                                        <th>Status Kehadiran</th>
                                        <th>Keterangan</th>
                                    </tr>
                                </thead>
                                <tbody>
                        """

                        for mhs in mahasiswa:
                            id_krs = mhs["id_krs"]

                            content += f"""
                                <tr>
                                    <td>{escape(str(mhs['nim']))}</td>
                                    <td>{escape(str(mhs['nama_mahasiswa']))}</td>
                                    <td>
                                        <select name="status_{id_krs}" required>
                                            <option value="">Pilih Status</option>
                                            <option value="Hadir">Hadir</option>
                                            <option value="Izin">Izin</option>
                                            <option value="Sakit">Sakit</option>
                                            <option value="Alpa">Alpa</option>
                                        </select>
                                    </td>
                                    <td>
                                        <input type="text"
                                               name="keterangan_{id_krs}"
                                               placeholder="Opsional">
                                    </td>
                                </tr>
                            """

                        content += """
                                </tbody>
                            </table>

                            <br>
                            <button type="submit">Simpan Absensi</button>
                        </form>
                        """

                    else:
                        content += "<p>Belum ada mahasiswa yang mengambil mata kuliah ini.</p>"

                    content += "</div>"

                    cursor.execute("""
                        SELECT
                            a.id_absensi,
                            a.tanggal,
                            a.pertemuan,
                            a.status,
                            a.keterangan,
                            m.nim,
                            m.nama_mahasiswa
                        FROM absensi a
                        JOIN krs k ON a.id_krs = k.id_krs
                        JOIN mahasiswa m ON k.nim = m.nim
                        WHERE k.id_mk = %s
                        ORDER BY a.tanggal DESC, a.pertemuan DESC,
                                 m.nama_mahasiswa ASC
                    """, (id_mk_int,))

                    riwayat_absensi = cursor.fetchall()
                    rows_riwayat = ""
                    rows_cetak = ""

                    for item in riwayat_absensi:
                        id_absensi = escape(str(item["id_absensi"]), quote=True)
                        tanggal_riwayat = item["tanggal"]
                        tanggal_riwayat = (
                            tanggal_riwayat.strftime("%d-%m-%Y")
                            if tanggal_riwayat else "-"
                        )

                        rows_cetak += f"""
                            <tr>
                                <td>{escape(str(item["nim"]))}</td>
                                <td>{escape(str(item["nama_mahasiswa"]))}</td>
                                <td>{escape(str(tanggal_riwayat))}</td>
                                <td>{escape(str(item["pertemuan"]))}</td>
                                <td>{escape(str(item["status"]))}</td>
                                <td>{escape(str(item["keterangan"] or "-"))}</td>
                            </tr>
                        """

                        rows_riwayat += f"""
                            <tr>
                                <td>{escape(str(item["nim"]))}</td>
                                <td>{escape(str(item["nama_mahasiswa"]))}</td>
                                <td>{escape(str(tanggal_riwayat))}</td>
                                <td>{escape(str(item["pertemuan"]))}</td>
                                <td>{escape(str(item["status"]))}</td>
                                <td>{escape(str(item["keterangan"] or "-"))}</td>
                                <td>
                                    <form method="POST"
                                          action="{BASE_URL}/dosen/absensi/hapus"
                                          onsubmit="return confirm('Yakin ingin menghapus data absensi ini?')">
                                        <input type="hidden" name="id_absensi"
                                               value="{id_absensi}">
                                        <input type="hidden" name="id_mk"
                                               value="{id_mk_int}">
                                        <button type="submit">🗑️ Hapus</button>
                                    </form>
                                </td>
                            </tr>
                        """

                    if not rows_riwayat:
                        rows_riwayat = """
                            <tr>
                                <td colspan="7">Belum ada riwayat absensi.</td>
                            </tr>
                        """
                        rows_cetak = """
                            <tr>
                                <td colspan="6">Belum ada riwayat absensi.</td>
                            </tr>
                        """

                    content += f"""
                    <div class="card">
                        <div class="attendance-history-heading">
                            <div>
                                <h3>Riwayat Absensi</h3>
                                <p>Daftar kehadiran mahasiswa pada mata kuliah ini.</p>
                            </div>
                            <button type="button" onclick="window.print()">
                                🖨️ Cetak Laporan
                            </button>
                        </div>

                        <div id="absensi-print-area">
                            <div class="attendance-print-heading">
                                <h2>LAPORAN RIWAYAT ABSENSI</h2>
                                <p>Sistem Informasi Akademik</p>
                                <p><strong>Mata Kuliah:</strong> {escape(str(selected_mk['nama_mk']))}</p>
                                <p><strong>Semester:</strong> {escape(str(selected_mk['semester']))}</p>
                                <p><strong>Dosen:</strong> {escape(str(username))}</p>
                            </div>
                            <table class="attendance-print-table">
                                <thead>
                                    <tr>
                                        <th>NIM</th>
                                        <th>Nama Mahasiswa</th>
                                        <th>Tanggal</th>
                                        <th>Pertemuan</th>
                                        <th>Status</th>
                                        <th>Keterangan</th>
                                    </tr>
                                </thead>
                                <tbody>{rows_cetak}</tbody>
                            </table>
                        </div>

                        <div class="attendance-screen-table" style="overflow-x:auto;">
                            <table>
                                <thead>
                                    <tr>
                                        <th>NIM</th>
                                        <th>Nama Mahasiswa</th>
                                        <th>Tanggal</th>
                                        <th>Pertemuan</th>
                                        <th>Status</th>
                                        <th>Keterangan</th>
                                        <th>Aksi</th>
                                    </tr>
                                </thead>
                                <tbody>{rows_riwayat}</tbody>
                            </table>
                        </div>
                    </div>

                    <style>
                        .attendance-history-heading {{
                            display: flex;
                            justify-content: space-between;
                            align-items: center;
                            gap: 15px;
                            margin-bottom: 15px;
                        }}

                        .attendance-history-heading button {{
                            border: none;
                            border-radius: 8px;
                            padding: 10px 16px;
                            background: #710014;
                            color: white;
                            font-weight: 600;
                            cursor: pointer;
                        }}

                        .attendance-print-heading,
                        .attendance-print-table {{
                            display: none;
                        }}

                        @media print {{
                            body * {{
                                visibility: hidden !important;
                            }}

                            #absensi-print-area,
                            #absensi-print-area * {{
                                visibility: visible !important;
                            }}

                            #absensi-print-area {{
                                display: block !important;
                                position: absolute;
                                left: 0;
                                top: 0;
                                width: 100%;
                                padding: 15px;
                                box-sizing: border-box;
                                color: #000;
                                background: #fff;
                            }}

                            .attendance-print-heading {{
                                display: block !important;
                                text-align: center;
                                margin-bottom: 20px;
                                color: #111 !important;
                            }}

                            .attendance-print-heading h2,
                            .attendance-print-heading p,
                            .attendance-print-heading strong {{
                                color: #111 !important;
                            }}

                            .attendance-print-heading h2 {{
                                margin-bottom: 5px;
                            }}

                            .attendance-print-table {{
                                display: table !important;
                                width: 100%;
                                border-collapse: collapse;
                                font-size: 11px;
                            }}

                            .attendance-print-table th,
                            .attendance-print-table td {{
                                border: 1px solid #333;
                                padding: 7px;
                                text-align: left;
                            }}

                            .attendance-print-table th {{
                                background: #710014 !important;
                                color: #fff !important;
                                font-weight: 700;
                                -webkit-print-color-adjust: exact;
                                print-color-adjust: exact;
                            }}

                            .attendance-print-table td {{
                                color: #222 !important;
                                background: #fff !important;
                            }}

                            @page {{
                                size: landscape;
                                margin: 15mm;
                            }}
                        }}
                    </style>
                    """

                else:
                    content += """
                    <div class="card">
                        <p>Mata kuliah tidak ditemukan atau bukan milik Anda.</p>
                    </div>
                    """

        return dosen_layout(
            "Absensi",
            "absensi",
            content,
            username
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def user_absensi(nim, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            a.tanggal,
            a.pertemuan,
            a.status,
            a.keterangan,
            mk.nama_mk,
            d.nama_dosen
        FROM absensi a
        JOIN krs k ON a.id_krs = k.id_krs
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        LEFT JOIN dosen d ON mk.nidn = d.nidn
        WHERE k.nim = %s
        ORDER BY a.tanggal DESC, a.pertemuan DESC
    """, (nim,))

    data_absensi = cursor.fetchall()

    cursor.execute("""
        SELECT
            mk.id_mk,
            mk.nama_mk,
            COUNT(*) AS total,
            SUM(a.status = 'Hadir') AS hadir,
            SUM(a.status = 'Izin') AS izin,
            SUM(a.status = 'Sakit') AS sakit,
            SUM(a.status = 'Alpa') AS alpa
        FROM absensi a
        JOIN krs k ON a.id_krs = k.id_krs
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        WHERE k.nim = %s
        GROUP BY mk.id_mk, mk.nama_mk
        ORDER BY mk.nama_mk
    """, (nim,))

    ringkasan_absensi = cursor.fetchall()

    cursor.close()
    conn.close()

    total_hadir = sum(int(item["hadir"] or 0) for item in ringkasan_absensi)
    total_izin = sum(int(item["izin"] or 0) for item in ringkasan_absensi)
    total_sakit = sum(int(item["sakit"] or 0) for item in ringkasan_absensi)
    total_alpa = sum(int(item["alpa"] or 0) for item in ringkasan_absensi)

    ringkasan_html = f"""
    <div style="
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 15px;
        margin: 25px 0;
    ">
        <div style="background:#e8f7ee; padding:20px; border-radius:12px;">
            <h2 style="color:#198754; margin:0;">{total_hadir}</h2>
            <p style="margin:5px 0 0; color:#555;">Hadir</p>
        </div>

        <div style="background:#e8f1ff; padding:20px; border-radius:12px;">
            <h2 style="color:#0d6efd; margin:0;">{total_izin}</h2>
            <p style="margin:5px 0 0; color:#555;">Izin</p>
        </div>

        <div style="background:#fff8e5; padding:20px; border-radius:12px;">
            <h2 style="color:#d39e00; margin:0;">{total_sakit}</h2>
            <p style="margin:5px 0 0; color:#555;">Sakit</p>
        </div>

        <div style="background:#fdeaea; padding:20px; border-radius:12px;">
            <h2 style="color:#dc3545; margin:0;">{total_alpa}</h2>
            <p style="margin:5px 0 0; color:#555;">Alpa</p>
        </div>
    </div>
    """

    rows = ""

    ringkasan_per_mk = ""

    for item in ringkasan_absensi:
        nama_mk_ringkasan = escape(str(item["nama_mk"]))
        total = int(item["total"] or 0)
        hadir = int(item["hadir"] or 0)

        persentase = (hadir / total * 100) if total > 0 else 0

        ringkasan_per_mk += f"""
        <div style="margin-bottom:20px;">
            <div style="
                display:flex;
                justify-content:space-between;
                margin-bottom:8px;
            ">
                <strong>{nama_mk_ringkasan}</strong>
                <strong>{persentase:.1f}%</strong>
            </div>

            <div style="
                background:#e9ecef;
                height:12px;
                border-radius:10px;
                overflow:hidden;
            ">
                <div style="
                    background:#198754;
                    width:{persentase:.1f}%;
                    height:100%;
                    border-radius:10px;
                "></div>
            </div>

            <small style="color:#666;">
                Hadir {hadir} dari {total} pertemuan tercatat
            </small>
        </div>
        """

    if not ringkasan_per_mk:
        ringkasan_per_mk = "<p>Belum ada ringkasan kehadiran.</p>"

    for data in data_absensi:
        tanggal = escape(str(data["tanggal"]))
        nama_mk = escape(str(data["nama_mk"]))
        nama_dosen = escape(str(data["nama_dosen"] or "-"))
        pertemuan = escape(str(data["pertemuan"]))
        status = escape(str(data["status"]))
        keterangan = escape(str(data["keterangan"] or "-"))

        rows += f"""
        <tr>
            <td>{tanggal}</td>
            <td>{nama_mk}</td>
            <td>{nama_dosen}</td>
            <td>{pertemuan}</td>
            <td>{status}</td>
            <td>{keterangan}</td>
        </tr>
        """

    if not rows:
        rows = """
        <tr>
            <td colspan="6" style="text-align:center; padding:25px;">
                Belum ada data absensi.
            </td>
        </tr>
        """


    content = f"""
    <div class="content-card">
        <h2>Ringkasan Kehadiran</h2>
        <p>Berikut adalah ringkasan kehadiran Anda pada setiap mata kuliah.</p>

        {ringkasan_html}

        <div style="margin-bottom:20px;">
            <h3>Persentase Kehadiran per Mata Kuliah</h3>
            <p>Persentase dihitung dari jumlah hadir dibandingkan seluruh pertemuan yang sudah tercatat.</p>

            <div style="margin-top:20px;">
                {ringkasan_per_mk}
            </div>
        </div>

        <h3 style="margin-top:30px; margin-bottom:15px;">
            Riwayat Absensi
        </h3>

        <div style="overflow-x:auto; margin-top:20px;">
            <table>
                <thead>
                    <tr>
                        <th>Tanggal</th>
                        <th>Mata Kuliah</th>
                        <th>Dosen</th>
                        <th>Pertemuan</th>
                        <th>Status</th>
                        <th>Keterangan</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
    </div>
    """


    return user_layout(
        "Absensi Saya",
        "absensi",
        content,
        username
    )

def user_sidebar(active=""):
    menus = [
    ("Dashboard", "/user/dashboard", "dashboard"),
    ("Profil Saya", "/user/profil", "profil"),
    ("Kartu Rencana Studi", "/user/krs", "krs"),
    ("Nilai Akademik", "/user/nilai", "nilai"),
    ("Data Mata Kuliah", "/user/matakuliah", "matakuliah"),
    ("Absensi Saya", "/user/absensi", "absensi")
    ]
    menu_html = "".join(
        f'<a class="{"active" if active == key else ""}" href="{BASE_URL}{url}">{title}</a>'
        for title, url, key in menus
    )
    return f"""
    <aside class="sidebar">
        <div class="brand">
            <img
                src="{BASE_URL}/static/logo-uca-dashboard.png"
                alt="Logo Universitas Cendekia Abditama"
                style="width: 230px; max-width: 100%; height: auto; display: block; margin: 0 auto 18px;"
            >
            <h2>MAHASISWA</h2>
            <p>Sistem Informasi Akademik</p>
        </div>
        <nav>{menu_html}</nav>
    </aside>
    """


def user_layout(title, active, content, username):
    return f"""
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{escape(title)}</title>
        <link rel="stylesheet" href="{BASE_URL}/static/style.css?v=2">
    </head>
    <body>
        {user_sidebar(active)}
        <main class="main-content">
            <header class="topbar">
                <div>
                    <h1>{escape(title)}</h1>
                    <p>Sistem Informasi Akademik</p>
                </div>
                <div class="admin-info">
                    <div class="admin-label">{escape(username)}</div>
                    <a href="{BASE_URL}/logout" class="logout-button">Logout</a>
                </div>
            </header>
            {content}
        </main>
    </body>
    </html>
    """


def get_user_mahasiswa(nim):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT m.nim, m.nama_mahasiswa, m.jenis_kelamin, m.tanggal_lahir,
               m.alamat, m.id_prodi, p.nama_prodi
        FROM mahasiswa m
        LEFT JOIN program_studi p ON m.id_prodi = p.id_prodi
        WHERE m.nim = %s
    """, (nim,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result


def user_dashboard(nim, username):
    mhs = get_user_mahasiswa(nim)
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM krs WHERE nim = %s", (nim,))
    jumlah_krs = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM krs WHERE nim = %s AND nilai_angka IS NOT NULL", (nim,))
    jumlah_nilai = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    nama = mhs["nama_mahasiswa"] if mhs else username
    prodi = mhs["nama_prodi"] if mhs and mhs["nama_prodi"] else "-"
    content = f"""
        <section class="welcome">
            <h2>Selamat Datang, {escape(str(nama))}!</h2>
            <p>Selamat datang di halaman mahasiswa. Di sini lu dapat melihat profil dan informasi akademik milik lu.</p>
        </section>
        <section>
            <h2 class="section-title">Ringkasan Akademik</h2>
            <div class="card-container">
                <div class="card"><div class="card-icon">👨‍🎓</div><h3>Program Studi</h3><p style="font-size:18px">{escape(str(prodi))}</p><span>Program studi kamu</span></div>
                <div class="card"><div class="card-icon">📝</div><h3>Mata Kuliah Diambil</h3><p>{jumlah_krs}</p><span>Total data KRS</span></div>
                <div class="card"><div class="card-icon">📊</div><h3>Nilai Tersedia</h3><p>{jumlah_nilai}</p><span>Nilai yang sudah diinput</span></div>
            </div>
        </section>
        <section class="quick-access">
            <h2>Informasi</h2>
            <p>Gunakan menu di sebelah kiri untuk melihat profil, KRS, nilai akademik, dan data mata kuliah.</p>
        </section>
    """
    return user_layout("Dashboard Mahasiswa", "dashboard", content, username)


def user_profil(nim, username):
    mhs = get_user_mahasiswa(nim)
    if not mhs:
        return user_layout("Profil Saya", "profil", '<div class="notice error">Data mahasiswa tidak ditemukan.</div>', username)
    tanggal = mhs["tanggal_lahir"].strftime("%d-%m-%Y") if mhs["tanggal_lahir"] else "-"
    fields = [
        ("NIM", mhs["nim"]), ("Nama Mahasiswa", mhs["nama_mahasiswa"]),
        ("Jenis Kelamin", mhs["jenis_kelamin"]), ("Tanggal Lahir", tanggal),
        ("Alamat", mhs["alamat"] or "-"), ("Program Studi", mhs["nama_prodi"] or "-")
    ]
    rows = "".join(f'<tr><th>{escape(str(label))}</th><td>{escape(str(value))}</td></tr>' for label, value in fields)
    content = f'<section class="report-panel"><div class="report-panel-heading"><div><h3>Informasi Pribadi</h3><p>Data profil mahasiswa yang terdaftar di sistem</p></div></div><div class="table-wrapper"><table><tbody>{rows}</tbody></table></div></section>'
    return user_layout("Profil Saya", "profil", content, username)


def user_krs(nim, username, nilai_only=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT k.id_krs, k.semester, k.nilai_angka, mk.id_mk, mk.nama_mk,
               mk.sks, d.nama_dosen
        FROM krs k
        JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
        LEFT JOIN dosen d ON mk.nidn = d.nidn
        WHERE k.nim = %s
        ORDER BY k.semester, mk.nama_mk
    """, (nim,))
    rows_data = cursor.fetchall()
    cursor.close()
    conn.close()
    if nilai_only:
        rows_data = [row for row in rows_data if row["nilai_angka"] is not None]
        title, active = "Nilai Akademik", "nilai"
    else:
        title, active = "Kartu Rencana Studi", "krs"
    rows = ""
    for row in rows_data:
        nilai = row["nilai_angka"] if row["nilai_angka"] is not None else "Belum tersedia"
        rows += f"<tr><td>{escape(str(row['semester']))}</td><td>{escape(str(row['id_mk']))}</td><td>{escape(str(row['nama_mk']))}</td><td>{escape(str(row['sks']))}</td><td>{escape(str(row['nama_dosen'] or '-'))}</td>"
        if nilai_only:
            rows += f'<td>{escape(str(nilai))}</td>'
        rows += '</tr>'
    if not rows:
        colspan = 6 if nilai_only else 5
        rows = f'<tr><td colspan="{colspan}" class="empty">Belum ada data.</td></tr>'
    last_heading = '<th>Nilai</th>' if nilai_only else ''
    
    tombol_cetak = "Cetak KHS" if nilai_only else "Cetak KRS"

    content = f"""
    <style>
        @media print {{
            body * {{
                visibility: hidden !important;
            }}

            #student-report-print,
            #student-report-print * {{
                visibility: visible !important;
            }}

            #student-report-print {{
                position: absolute;
                left: 0;
                top: 0;
                width: 100%;
            }}

            .student-print-button {{
                display: none !important;
            }}
        }}
    </style>

    <section class='report-panel' id='student-report-print'>
        <div class='report-panel-heading'>
            <div>
                <h3>{escape(title)}</h3>
                <p>Data akademik berdasarkan akun mahasiswa yang sedang login</p>
            </div>

            <button type="button"
                    class="student-print-button"
                    onclick="window.print()">
                🖨️ {tombol_cetak}
            </button>
        </div>

        <div class='table-wrapper'>
            <table>
                <thead>
                    <tr>
                        <th>Semester</th>
                        <th>Kode MK</th>
                        <th>Mata Kuliah</th>
                        <th>SKS</th>
                        <th>Dosen</th>
                        {last_heading}
                    </tr>
                </thead>
                <tbody>{rows}</tbody>
            </table>
        </div>
    </section>
    """

    return user_layout(title, active, content, username)


def user_matakuliah(nim, username):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT mk.id_mk, mk.nama_mk, mk.semester, mk.sks, d.nama_dosen
        FROM mata_kuliah mk
        LEFT JOIN dosen d ON mk.nidn = d.nidn
        ORDER BY mk.semester, mk.nama_mk
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    rows = "".join(
        f'<tr><td>{escape(str(r["id_mk"]))}</td><td>{escape(str(r["nama_mk"]))}</td><td>{escape(str(r["semester"]))}</td><td>{escape(str(r["sks"]))}</td><td>{escape(str(r["nama_dosen"] or "-"))}</td></tr>'
        for r in data
    ) or '<tr><td colspan="5" class="empty">Belum ada data mata kuliah.</td></tr>'
    content = f"<section class='report-panel'><div class='report-panel-heading'><div><h3>Daftar Mata Kuliah</h3><p>Informasi mata kuliah yang tersedia</p></div></div><div class='table-wrapper'><table><thead><tr><th>Kode MK</th><th>Nama Mata Kuliah</th><th>Semester</th><th>SKS</th><th>Dosen</th></tr></thead><tbody>{rows}</tbody></table></div></section>"
    return user_layout("Data Mata Kuliah", "matakuliah", content, username)


class AppHandler(BaseHTTPRequestHandler):

    def redirect(self, path):
        self.send_response(303)
        self.send_header("Location", path)
        self.end_headers()

    def get_form_data(self):
        length = int(self.headers.get("Content-Length", 0))
        raw_data = self.rfile.read(length).decode("utf-8")
        return parse_qs(raw_data)

    def get_value(self, data, key, default=""):
        return data.get(key, [default])[0].strip()

    def send_html(self, html, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def get_session_id(self):
        cookie = SimpleCookie()
        cookie.load(self.headers.get("Cookie", ""))

        if SESSION_COOKIE in cookie:
            return cookie[SESSION_COOKIE].value

        return None

    def is_logged_in(self):
        session_id = self.get_session_id()
        return session_id is not None and session_id in SESSIONS

    def set_login_cookie(self, session_id):
        self.send_header(
            "Set-Cookie",
            f"{SESSION_COOKIE}={session_id}; Path=/; HttpOnly; SameSite=Lax"
        )

    def clear_login_cookie(self):
        self.send_header(
            "Set-Cookie",
            f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
        )


    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        print("HALAMAN YANG DIBUKA:", path)
                
        if path == f"{BASE_URL}/api/sync-data":

            api_key = os.environ.get("SYNC_API_KEY", "")
            supplied_key = self.headers.get("X-Sync-Key", "")

            if not api_key:
                self.send_error(503, "API key belum dikonfigurasi")
                return

            if not hmac.compare_digest(
                supplied_key.encode("utf-8"),
                api_key.encode("utf-8")
            ):
                self.send_error(401, "API key tidak valid")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)

                tables = [
                    "program_studi",
                    "mahasiswa",
                    "dosen",
                    "mata_kuliah",
                    "krs"
                ]

                sync_data = {}

                for table in tables:
                    cursor.execute(f"SELECT * FROM {table}")
                    sync_data[table] = cursor.fetchall()

                response_data = {
                    "success": True,
                    "data": sync_data
                }

                response_body = json.dumps(
                    response_data,
                    default=str
                ).encode("utf-8")

                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "application/json; charset=utf-8"
                )
                self.send_header("Cache-Control", "no-store")
                self.send_header(
                    "Content-Length",
                    str(len(response_body))
                )
                self.end_headers()
                self.wfile.write(response_body)

            except Exception:
                self.send_error(500, "Gagal mengambil data database")

            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

            return


        
        if path == f"{BASE_URL}/static/style.css":
            try:
                with open("static/style.css", "rb") as file:
                    css = file.read()

                self.send_response(200)
                self.send_header("Content-Type", "text/css; charset=utf-8")
                self.end_headers()
                self.wfile.write(css)
            except FileNotFoundError:
                self.send_error(404, "File CSS tidak ditemukan")
            return

        if path == f"{BASE_URL}/static/logo-uca-dashboard.png":
            try:
                with open("static/logo-uca-dashboard.png", "rb") as file:
                    image_data = file.read()

                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(image_data)))
                self.end_headers()
                self.wfile.write(image_data)

            except FileNotFoundError:
                self.send_error(404, "Logo dashboard tidak ditemukan")

            return

        if path == f"{BASE_URL}/static/logo-uca.png":
            try:
                with open("static/logo-uca.png", "rb") as file:
                    image_data = file.read()

                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(image_data)))
                self.end_headers()
                self.wfile.write(image_data)

            except FileNotFoundError:
                self.send_error(404, "Logo tidak ditemukan")

            return

        if path == f"{BASE_URL}/register":
            if self.is_logged_in():
                session = SESSIONS.get(self.get_session_id(), {})
                role = session.get("role")

                if role == "mahasiswa":
                    destination = f"{BASE_URL}/user/dashboard"
                elif role == "dosen":
                    destination = f"{BASE_URL}/dosen/dashboard"
                else:
                    destination = f"{BASE_URL}/"

                self.redirect(destination)
                return
            self.send_html(halaman_register())
            return

        if path == f"{BASE_URL}/login":
            if self.is_logged_in():
                session = SESSIONS.get(self.get_session_id(), {})
                role = session.get("role")

                if role == "mahasiswa":
                    destination = f"{BASE_URL}/user/dashboard"
                elif role == "dosen":
                    destination = f"{BASE_URL}/dosen/dashboard"
                else:
                    destination = f"{BASE_URL}/"

                self.redirect(destination)
                return
            self.send_html(halaman_login())
            return

        
        if path == f"{BASE_URL}/logout":
            session_id = self.get_session_id()

            if session_id in SESSIONS:
                del SESSIONS[session_id]

            self.send_response(303)
            self.clear_login_cookie()
            self.send_header("Location", f"{BASE_URL}/login")
            self.end_headers()
            return

        
        if not self.is_logged_in():
            self.redirect(f"{BASE_URL}/login")
            return

        current_session = SESSIONS.get(self.get_session_id(), {})
        if current_session.get("role") == "mahasiswa":
            nim = current_session.get("nim", "")
            username = current_session.get("username", "Mahasiswa")
            if path in (f"{BASE_URL}/", f"{BASE_URL}/user", f"{BASE_URL}/user/dashboard"):
                self.send_html(user_dashboard(nim, username))
            elif path == f"{BASE_URL}/user/profil":
                self.send_html(user_profil(nim, username))
            elif path == f"{BASE_URL}/user/krs":
                self.send_html(user_krs(nim, username, False))
            elif path == f"{BASE_URL}/user/nilai":
                self.send_html(user_krs(nim, username, True))
            elif path == f"{BASE_URL}/user/matakuliah":
                self.send_html(user_matakuliah(nim, username))
            elif path == f"{BASE_URL}/user/absensi":
                self.send_html(user_absensi(nim, username))
            else:
                self.redirect(f"{BASE_URL}/user/dashboard")
            return
        if current_session.get("role") == "dosen":
            nidn = current_session.get("nidn", "")
            username = current_session.get("username", "Dosen")

            if path in (
                f"{BASE_URL}/",
                f"{BASE_URL}/dosen",
                f"{BASE_URL}/dosen/dashboard"
            ):
                self.send_html(dosen_dashboard(nidn, username))

            elif path == f"{BASE_URL}/dosen/matakuliah":
                self.send_html(dosen_matakuliah(nidn, username))

            elif path == f"{BASE_URL}/dosen/mahasiswa":
                self.send_html(dosen_mahasiswa(nidn, username))

            elif path == f"{BASE_URL}/dosen/nilai":
                self.send_html(dosen_nilai(nidn, username))

            elif path == f"{BASE_URL}/dosen/nilai/edit":
                id_krs = params.get("id_krs", [""])[0]
                self.send_html(form_dosen_nilai(nidn, username, id_krs))

            elif path == f"{BASE_URL}/dosen/profil":
                self.send_html(dosen_profil(nidn, username))

            elif path == f"{BASE_URL}/dosen/absensi":
                id_mk = params.get("id_mk", [""])[0]
                self.send_html(dosen_absensi(nidn, username, id_mk))


            else:
                self.redirect(f"{BASE_URL}/dosen/dashboard")

            return
        

        if current_session.get("role") != "admin":
            self.redirect(f"{BASE_URL}/login")
            return

        if path == f"{BASE_URL}/akun-dosen":
            self.send_html(halaman_akun_dosen())

        elif path == f"{BASE_URL}/akun-dosen/tambah":
            self.send_html(form_akun_dosen())

        elif path == f"{BASE_URL}/akun-dosen/edit":
            id_akun = params.get("id_akun", [""])[0]
            self.send_html(form_edit_akun_dosen(id_akun))

        elif path == f"{BASE_URL}/":
            self.send_html(dashboard())


        
        elif path == f"{BASE_URL}/mahasiswa":
            self.send_html(halaman_mahasiswa())

        elif path == f"{BASE_URL}/mahasiswa/tambah":
            self.send_html(form_mahasiswa())

        elif path == f"{BASE_URL}/mahasiswa/edit":
            nim = params.get("nim", [""])[0]

            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM mahasiswa WHERE nim = %s", (nim,))
            data = cursor.fetchone()
            cursor.close()
            conn.close()

            if data:
                self.send_html(form_mahasiswa("edit", data))
            else:
                self.redirect(f"{BASE_URL}/mahasiswa")

        
        elif path == f"{BASE_URL}/prodi":
            self.send_html(halaman_prodi())

        elif path == f"{BASE_URL}/prodi/tambah":
            self.send_html(form_prodi())

        elif path == f"{BASE_URL}/prodi/edit":
            id_prodi = params.get("id", [""])[0]

            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM program_studi WHERE id_prodi = %s",
                (id_prodi,)
            )
            data = cursor.fetchone()
            cursor.close()
            conn.close()

            if data:
                self.send_html(form_prodi("edit", data))
            else:
                self.redirect(f"{BASE_URL}/prodi")

       
        elif path == f"{BASE_URL}/dosen":
            self.send_html(halaman_dosen())

        elif path == f"{BASE_URL}/dosen/tambah":
            self.send_html(form_dosen())

        elif path == f"{BASE_URL}/dosen/edit":
            nidn = params.get("nidn", [""])[0]

            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM dosen WHERE nidn = %s", (nidn,))
            data = cursor.fetchone()
            cursor.close()
            conn.close()

            if data:
                self.send_html(form_dosen("edit", data))
            else:
                self.redirect(f"{BASE_URL}/dosen")

       
        elif path == f"{BASE_URL}/matakuliah":
            self.send_html(halaman_matakuliah())

        elif path == f"{BASE_URL}/matakuliah/tambah":
            self.send_html(form_matakuliah())

        elif path == f"{BASE_URL}/matakuliah/edit":
            id_mk = params.get("id_mk", [""])[0]

            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM mata_kuliah WHERE id_mk = %s",
                (id_mk,)
            )
            data = cursor.fetchone()
            cursor.close()
            conn.close()

            if data:
                self.send_html(form_matakuliah("edit", data))
            else:
                self.redirect(f"{BASE_URL}/matakuliah")

       
        elif path == f"{BASE_URL}/krs":
            self.send_html(halaman_krs())

        elif path == f"{BASE_URL}/krs/tambah":
            self.send_html(form_krs())

        elif path == f"{BASE_URL}/krs/edit":
            id_krs = params.get("id_krs", [""])[0]

            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM krs WHERE id_krs = %s", (id_krs,))
            data = cursor.fetchone()
            cursor.close()
            conn.close()

            if data:
                self.send_html(form_krs("edit", data))
            else:
                self.redirect(f"{BASE_URL}/krs")

        
        elif path == f"{BASE_URL}/laporan":
            self.send_html(halaman_laporan())

        else:
            self.send_error(404, "Halaman tidak ditemukan")

   

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        data = self.get_form_data()

     
        if path == f"{BASE_URL}/register":
            nim = self.get_value(data, "nim")
            tanggal_lahir = self.get_value(data, "tanggal_lahir")
            username = self.get_value(data, "username")
            password = self.get_value(data, "password")
            konfirmasi = self.get_value(data, "konfirmasi_password")

            if not all([nim, tanggal_lahir, username, password, konfirmasi]):
                self.send_html(halaman_register("Semua kolom wajib diisi."), 400)
                return
            if len(password) < 8:
                self.send_html(halaman_register("Password minimal 8 karakter."), 400)
                return
            if password != konfirmasi:
                self.send_html(halaman_register("Konfirmasi password tidak cocok."), 400)
                return
            if len(username) > 50 or len(nim) > 15:
                self.send_html(halaman_register("NIM atau username terlalu panjang."), 400)
                return

            conn = None
            cursor = None
            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)
                cursor.execute("SELECT nim FROM mahasiswa WHERE nim=%s AND tanggal_lahir=%s", (nim, tanggal_lahir))
                mahasiswa = cursor.fetchone()
                if not mahasiswa:
                    self.send_html(halaman_register("NIM atau tanggal lahir tidak sesuai dengan data mahasiswa."), 400)
                    return
                cursor.execute("SELECT id_akun FROM akun_mahasiswa WHERE nim=%s OR username=%s", (nim, username))
                existing = cursor.fetchone()
                if existing:
                    self.send_html(halaman_register("NIM sudah memiliki akun atau username sudah digunakan."), 400)
                    return
                cursor.execute(
                    "INSERT INTO akun_mahasiswa (nim, username, password_hash) VALUES (%s, %s, %s)",
                    (nim, username, hash_password(password))
                )
                conn.commit()
                self.redirect(f"{BASE_URL}/login")
            except Exception:
                if conn:
                    conn.rollback()
                self.send_html(halaman_register("Registrasi belum berhasil. Periksa koneksi database atau hubungi administrator."), 500)
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()
            return

        if path == f"{BASE_URL}/login":
            username = self.get_value(data, "username")
            password = self.get_value(data, "password")

            username_valid = hmac.compare_digest(
                username.encode("utf-8"), ADMIN_USERNAME.encode("utf-8")
            )
            password_valid = hmac.compare_digest(
                password.encode("utf-8"), ADMIN_PASSWORD.encode("utf-8")
            )

            if username_valid and password_valid:
                session_id = secrets.token_urlsafe(32)
                SESSIONS[session_id] = {"role": "admin", "username": "Administrator"}
                self.send_response(303)
                self.set_login_cookie(session_id)
                self.send_header("Location", f"{BASE_URL}/")
                self.end_headers()
                return

            
            conn = None
            cursor = None
            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)

                cursor.execute(
                    "SELECT nim, username, password_hash FROM akun_mahasiswa WHERE username=%s",
                    (username,)
                )
                account = cursor.fetchone()

                if account and verify_password(password, account["password_hash"]):
                    session_id = secrets.token_urlsafe(32)
                    SESSIONS[session_id] = {
                        "role": "mahasiswa",
                        "nim": account["nim"],
                        "username": account["username"]
                    }
                    self.send_response(303)
                    self.set_login_cookie(session_id)
                    self.send_header("Location", f"{BASE_URL}/user/dashboard")
                    self.end_headers()

                else:
                    cursor.execute(
                        "SELECT nidn, username, password_hash FROM akun_dosen WHERE username=%s",
                        (username,)
                    )
                    account = cursor.fetchone()

                    if account and verify_password(password, account["password_hash"]):
                        session_id = secrets.token_urlsafe(32)
                        SESSIONS[session_id] = {
                            "role": "dosen",
                            "nidn": account["nidn"],
                            "username": account["username"]
                        }
                        self.send_response(303)
                        self.set_login_cookie(session_id)
                        self.send_header("Location", f"{BASE_URL}/dosen/dashboard")
                        self.end_headers()

                    else:
                        self.send_html(halaman_login("Username atau password salah."), 401)

            except Exception:
                self.send_html(halaman_login("Tidak dapat menghubungi database. Coba lagi."), 500)
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

            return

        
        if not self.is_logged_in():
            self.redirect(f"{BASE_URL}/login")
            return

        current_session = SESSIONS.get(self.get_session_id(), {})
        role = current_session.get("role")

        if path == f"{BASE_URL}/dosen/nilai/simpan":

            if role != "dosen":
                self.redirect(f"{BASE_URL}/login")
                return

            nidn = current_session.get("nidn")
            id_krs = self.get_value(data, "id_krs")
            nilai_input = self.get_value(data, "nilai_angka")

            try:
                id_krs = int(id_krs)
            except (ValueError, TypeError):
                self.send_error(400, "ID KRS tidak valid")
                return

            try:
                nilai = Decimal(nilai_input)

                if not nilai.is_finite() or nilai < 0 or nilai > 100:
                    raise InvalidOperation

            except (InvalidOperation, TypeError, ValueError):
                self.send_error(400, "Nilai harus berupa angka antara 0 sampai 100")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    SELECT k.id_krs
                    FROM krs k
                    JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
                    WHERE k.id_krs = %s AND mk.nidn = %s
                """, (id_krs, nidn))

                data_krs = cursor.fetchone()

                if not data_krs:
                    self.send_error(403, "Anda tidak memiliki akses untuk mengubah nilai ini")
                    return

                cursor.execute("""
                    UPDATE krs
                    SET nilai_angka = %s
                    WHERE id_krs = %s
                """, (nilai, id_krs))

                conn.commit()
                self.redirect(f"{BASE_URL}/dosen/nilai")

            except Exception:
                if conn:
                    conn.rollback()

                self.send_error(500, "Gagal menyimpan nilai")

            finally:
                if cursor:
                    cursor.close()

                if conn:
                    conn.close()

            return

        if path == f"{BASE_URL}/dosen/absensi/hapus":

            if role != "dosen":
                self.redirect(f"{BASE_URL}/login")
                return

            nidn = current_session.get("nidn")
            id_absensi = self.get_value(data, "id_absensi").strip()
            id_mk = self.get_value(data, "id_mk").strip()

            if not id_absensi.isdigit() or not id_mk.isdigit():
                self.send_error(400, "Data absensi tidak valid")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)

                cursor.execute("""
                    SELECT a.id_absensi
                    FROM absensi a
                    JOIN krs k ON a.id_krs = k.id_krs
                    JOIN mata_kuliah mk ON k.id_mk = mk.id_mk
                    WHERE a.id_absensi = %s
                      AND mk.id_mk = %s
                      AND mk.nidn = %s
                """, (int(id_absensi), int(id_mk), nidn))

                if not cursor.fetchone():
                    self.send_error(403, "Anda tidak memiliki akses untuk menghapus absensi ini")
                    return

                cursor.execute(
                    "DELETE FROM absensi WHERE id_absensi = %s",
                    (int(id_absensi),)
                )

                conn.commit()
                self.redirect(f"{BASE_URL}/dosen/absensi?id_mk={int(id_mk)}")

            except Exception:
                if conn:
                    conn.rollback()
                self.send_error(500, "Gagal menghapus data absensi")

            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

            return

        if path == f"{BASE_URL}/dosen/absensi/simpan":

            if role != "dosen":
                self.redirect(f"{BASE_URL}/login")
                return

            nidn = current_session.get("nidn")
            id_mk = self.get_value(data, "id_mk")
            tanggal = self.get_value(data, "tanggal")
            pertemuan = self.get_value(data, "pertemuan")

            try:
                id_mk = int(id_mk)
                pertemuan = int(pertemuan)

                if pertemuan < 1 or pertemuan > 30:
                    raise ValueError

            except (ValueError, TypeError):
                self.send_error(400, "Mata kuliah atau pertemuan tidak valid")
                return

            from datetime import date

            try:
                tanggal_obj = date.fromisoformat(tanggal)

                if tanggal_obj > date.today():
                    self.send_error(400, "Tanggal absensi tidak boleh di masa depan")
                    return

            except (ValueError, TypeError):
                self.send_error(400, "Tanggal absensi tidak valid")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)

                cursor.execute("""
                    SELECT id_mk
                    FROM mata_kuliah
                    WHERE id_mk = %s AND nidn = %s
                """, (id_mk, nidn))

                if not cursor.fetchone():
                    self.send_error(403, "Anda tidak memiliki akses ke mata kuliah ini")
                    return

                cursor.execute("""
                    SELECT id_krs
                    FROM krs
                    WHERE id_mk = %s
                """, (id_mk,))

                daftar_krs = cursor.fetchall()

                if not daftar_krs:
                    self.send_error(400, "Belum ada mahasiswa pada mata kuliah ini")
                    return

                for item in daftar_krs:
                    id_krs = item["id_krs"]

                    status = self.get_value(data, f"status_{id_krs}")
                    keterangan = self.get_value(data, f"keterangan_{id_krs}")

                    if status not in ("Hadir", "Izin", "Sakit", "Alpa"):
                        raise ValueError("Status absensi tidak valid")

                    cursor.execute("""
                        INSERT INTO absensi
                            (id_krs, tanggal, pertemuan, status, keterangan)
                        VALUES (%s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            status = VALUES(status),
                            keterangan = VALUES(keterangan)
                    """, (
                        id_krs,
                        tanggal,
                        pertemuan,
                        status,
                        keterangan if keterangan else None
                    ))

                conn.commit()
                self.redirect(f"{BASE_URL}/dosen/absensi?id_mk={id_mk}")
                
            except ValueError as e:
                if conn:
                    conn.rollback()
                self.send_error(400, str(e))

            except Exception:
                if conn:
                    conn.rollback()
                self.send_error(500, "Gagal menyimpan absensi")

            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

            return

        if role != "admin":
            self.redirect(f"{BASE_URL}/login")
            return


        if path == f"{BASE_URL}/akun-dosen/hapus":
            id_akun = self.get_value(data, "id_akun").strip()

            if not id_akun.isdigit():
                self.send_error(400, "ID akun tidak valid")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    DELETE FROM akun_dosen
                    WHERE id_akun = %s
                """, (id_akun,))

                if cursor.rowcount == 0:
                    conn.rollback()
                    self.send_error(404, "Akun dosen tidak ditemukan")
                    return

                conn.commit()

                self.redirect(f"{BASE_URL}/akun-dosen")
                return

            except Exception as e:
                if conn:
                    conn.rollback()

                print("ERROR HAPUS AKUN DOSEN:", e)
                self.send_error(500, "Gagal menghapus akun dosen")
                return

            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()

        
        if path == f"{BASE_URL}/akun-dosen/edit":
            id_akun = self.get_value(data, "id_akun").strip()
            username = self.get_value(data, "username").strip()
            password = self.get_value(data, "password").strip()

            if not id_akun.isdigit() or not username:
                self.send_error(400, "Data akun tidak valid")
                return

            if len(username) > 50:
                self.send_error(400, "Username maksimal 50 karakter")
                return

            if password and len(password) < 8:
                self.send_error(400, "Password minimal 8 karakter")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor(dictionary=True)

                cursor.execute("""
                    SELECT id_akun
                    FROM akun_dosen
                    WHERE id_akun = %s
                """, (id_akun,))

                akun = cursor.fetchone()

                if not akun:
                    self.send_error(404, "Akun dosen tidak ditemukan")
                    return

                cursor.execute("""
                    SELECT id_akun
                    FROM akun_dosen
                    WHERE username = %s
                    AND id_akun != %s
                """, (username, id_akun))

                username_duplikat = cursor.fetchone()

                if username_duplikat:
                    self.send_error(400, "Username sudah digunakan")
                    return

                if password:
                    cursor.execute("""
                        UPDATE akun_dosen
                        SET username = %s,
                            password_hash = %s
                        WHERE id_akun = %s
                    """, (
                        username,
                        hash_password(password),
                        id_akun
                    ))

                else:
                    cursor.execute("""
                        UPDATE akun_dosen
                        SET username = %s
                        WHERE id_akun = %s
                    """, (username, id_akun))

                conn.commit()

                self.redirect(f"{BASE_URL}/akun-dosen")
                return

            except Exception as e:
                if conn:
                    conn.rollback()

                self.send_error(500, "Gagal memperbarui akun dosen")
                print("ERROR EDIT AKUN DOSEN:", e)
                return

            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()


        
        if path == f"{BASE_URL}/akun-dosen/tambah":
            nidn = self.get_value(data, "nidn").strip()
            username = self.get_value(data, "username").strip()
            password = self.get_value(data, "password")

            if not all([nidn, username, password]):
                self.send_error(400, "Semua kolom wajib diisi")
                return

            if len(username) > 50:
                self.send_error(400, "Username maksimal 50 karakter")
                return

            if len(password) < 8:
                self.send_error(400, "Password minimal 8 karakter")
                return

            conn = None
            cursor = None

            try:
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute(
                    "SELECT nidn FROM dosen WHERE nidn=%s",
                    (nidn,)
                )

                if not cursor.fetchone():
                    self.send_error(400, "Data dosen tidak ditemukan")
                    return

                cursor.execute("""
                    SELECT id_akun
                    FROM akun_dosen
                    WHERE nidn=%s OR username=%s
                """, (nidn, username))

                if cursor.fetchone():
                    self.send_error(
                        400,
                        "Dosen sudah memiliki akun atau username sudah digunakan"
                    )
                    return

                cursor.execute("""
                    INSERT INTO akun_dosen
                    (nidn, username, password_hash)
                    VALUES (%s, %s, %s)
                """, (
                    nidn,
                    username,
                    hash_password(password)
                ))

                conn.commit()

                self.redirect(f"{BASE_URL}/akun-dosen")

            except Exception:
                if conn:
                    conn.rollback()

                self.send_error(500, "Gagal membuat akun dosen")

            finally:
                if cursor:
                    cursor.close()

                if conn:
                    conn.close()

            return


        if path == f"{BASE_URL}/mahasiswa/tambah":
            nim = self.get_value(data, "nim")
            nama = self.get_value(data, "nama_mahasiswa")
            jk = self.get_value(data, "jenis_kelamin")
            tanggal = self.get_value(data, "tanggal_lahir") or None
            alamat = self.get_value(data, "alamat")
            id_prodi = self.get_value(data, "id_prodi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO mahasiswa
                (nim, nama_mahasiswa, jenis_kelamin, tanggal_lahir, alamat, id_prodi)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (nim, nama, jk, tanggal, alamat, id_prodi))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/mahasiswa")

        elif path == f"{BASE_URL}/mahasiswa/edit":
            nim = self.get_value(data, "nim")
            nama = self.get_value(data, "nama_mahasiswa")
            jk = self.get_value(data, "jenis_kelamin")
            tanggal = self.get_value(data, "tanggal_lahir") or None
            alamat = self.get_value(data, "alamat")
            id_prodi = self.get_value(data, "id_prodi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE mahasiswa
                SET nama_mahasiswa=%s, jenis_kelamin=%s,
                    tanggal_lahir=%s, alamat=%s, id_prodi=%s
                WHERE nim=%s
            """, (nama, jk, tanggal, alamat, id_prodi, nim))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/mahasiswa")


        elif path == f"{BASE_URL}/mahasiswa/hapus":
            nim = self.get_value(data, "nim")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM mahasiswa WHERE nim=%s", (nim,))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/mahasiswa")

       

        elif path == f"{BASE_URL}/prodi/tambah":
            id_prodi = self.get_value(data, "id_prodi")
            nama = self.get_value(data, "nama_prodi")
            jenjang = self.get_value(data, "jenjang")
            akreditasi = self.get_value(data, "akreditasi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO program_studi
                (id_prodi, nama_prodi, jenjang, akreditasi)
                VALUES (%s, %s, %s, %s)
            """, (id_prodi, nama, jenjang, akreditasi))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/prodi")

        elif path == f"{BASE_URL}/prodi/edit":
            id_prodi = self.get_value(data, "id_prodi")
            nama = self.get_value(data, "nama_prodi")
            jenjang = self.get_value(data, "jenjang")
            akreditasi = self.get_value(data, "akreditasi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE program_studi
                SET nama_prodi=%s, jenjang=%s, akreditasi=%s
                WHERE id_prodi=%s
            """, (nama, jenjang, akreditasi, id_prodi))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/prodi")

        elif path == f"{BASE_URL}/prodi/hapus":
            id_prodi = self.get_value(data, "id_prodi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM program_studi WHERE id_prodi=%s",
                (id_prodi,)
            )
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/prodi")


        elif path == f"{BASE_URL}/dosen/tambah":
            nidn = self.get_value(data, "nidn")
            nama = self.get_value(data, "nama_dosen")
            telepon = self.get_value(data, "no_telepon")
            id_prodi = self.get_value(data, "id_prodi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO dosen (nidn, nama_dosen, no_telepon, id_prodi)
                VALUES (%s, %s, %s, %s)
            """, (nidn, nama, telepon, id_prodi))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/dosen")

        elif path == f"{BASE_URL}/dosen/edit":
            nidn = self.get_value(data, "nidn")
            nama = self.get_value(data, "nama_dosen")
            telepon = self.get_value(data, "no_telepon")
            id_prodi = self.get_value(data, "id_prodi")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE dosen
                SET nama_dosen=%s, no_telepon=%s, id_prodi=%s
                WHERE nidn=%s
            """, (nama, telepon, id_prodi, nidn))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/dosen")

        elif path == f"{BASE_URL}/dosen/hapus":
            nidn = self.get_value(data, "nidn")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM dosen WHERE nidn=%s", (nidn,))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/dosen")

       

        elif path == f"{BASE_URL}/matakuliah/tambah":
            id_mk = self.get_value(data, "id_mk")
            nama = self.get_value(data, "nama_mk")
            semester = self.get_value(data, "semester")
            sks = self.get_value(data, "sks")
            nidn = self.get_value(data, "nidn")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO mata_kuliah (id_mk, nama_mk, semester, sks, nidn)
                VALUES (%s, %s, %s, %s, %s)
            """, (id_mk, nama, semester, sks, nidn))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/matakuliah")

        elif path == f"{BASE_URL}/matakuliah/edit":
            id_mk = self.get_value(data, "id_mk")
            nama = self.get_value(data, "nama_mk")
            semester = self.get_value(data, "semester")
            sks = self.get_value(data, "sks")
            nidn = self.get_value(data, "nidn")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE mata_kuliah
                SET nama_mk=%s, semester=%s, sks=%s, nidn=%s
                WHERE id_mk=%s
            """, (nama, semester, sks, nidn, id_mk))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/matakuliah")

        elif path == f"{BASE_URL}/matakuliah/hapus":
            id_mk = self.get_value(data, "id_mk")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM mata_kuliah WHERE id_mk=%s", (id_mk,))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/matakuliah")

       

        elif path == f"{BASE_URL}/krs/tambah":
            id_krs = self.get_value(data, "id_krs")
            nim = self.get_value(data, "nim")
            id_mk = self.get_value(data, "id_mk")
            semester = self.get_value(data, "semester")
            nilai = self.get_value(data, "nilai_angka") or None

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO krs (id_krs, nim, id_mk, semester, nilai_angka)
                VALUES (%s, %s, %s, %s, %s)
            """, (id_krs, nim, id_mk, semester, nilai))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/krs")

        elif path == f"{BASE_URL}/krs/edit":
            id_krs = self.get_value(data, "id_krs")
            nim = self.get_value(data, "nim")
            id_mk = self.get_value(data, "id_mk")
            semester = self.get_value(data, "semester")
            nilai = self.get_value(data, "nilai_angka") or None

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE krs
                SET nim=%s, id_mk=%s, semester=%s, nilai_angka=%s
                WHERE id_krs=%s
            """, (nim, id_mk, semester, nilai, id_krs))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/krs")

        elif path == f"{BASE_URL}/krs/hapus":
            id_krs = self.get_value(data, "id_krs")

            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM krs WHERE id_krs=%s", (id_krs,))
            conn.commit()
            cursor.close()
            conn.close()

            self.redirect(f"{BASE_URL}/krs")

        else:
            self.send_error(404, "Proses tidak ditemukan")

def form_akun_dosen():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT d.nidn, d.nama_dosen
            FROM dosen d
            LEFT JOIN akun_dosen ad ON d.nidn = ad.nidn
            WHERE ad.nidn IS NULL
            ORDER BY d.nama_dosen ASC
        """)

        daftar_dosen = cursor.fetchall()

        options = ""

        for dosen in daftar_dosen:
            options += f"""
                <option value="{escape(str(dosen['nidn']))}">
                    {escape(str(dosen['nidn']))} -
                    {escape(str(dosen['nama_dosen']))}
                </option>
            """

        if not options:
            options = '<option value="">Semua dosen sudah memiliki akun</option>'

        content = f"""
            <section class="form-section">
                <h2 class="section-title">Tambah Akun Dosen</h2>

                <form class="data-form" method="POST"
                      action="{BASE_URL}/akun-dosen/tambah">

                    <div class="form-grid">

                        <div class="form-group full">
                            <label>Pilih Dosen</label>
                            <select name="nidn" required>
                                <option value="">-- Pilih Dosen --</option>
                                {options}
                            </select>
                        </div>

                        <div class="form-group">
                            <label>Username</label>
                            <input type="text" name="username"
                                   maxlength="50" required>
                        </div>

                        <div class="form-group">
                            <label>Password</label>
                            <div style="position: relative;">
                                <input type="password" name="password"
                                    id="password-tambah"
                                    minlength="8" required
                                    style="padding-right: 45px;">

                                <button type="button"
                                        onclick="togglePassword('password-tambah', this)"
                                        style="position: absolute; right: 10px; top: 50%;
                                            transform: translateY(-50%);
                                            border: none; background: none;
                                            cursor: pointer;">
                                    <span class="eye-icon">👁</span>
                                </button>
                            </div>
                        </div>

                        <div class="form-actions">
                            <button type="submit" class="btn-submit">
                                Simpan Akun
                            </button>

                            <a href="{BASE_URL}/akun-dosen"
                               class="btn-cancel">
                                Kembali
                            </a>
                        </div>

                    </div>
                </form>
            </section>
        """

        return layout(
            "Tambah Akun Dosen",
            "akun-dosen",
            content
        )

    except Exception as e:
        return layout(
            "Tambah Akun Dosen",
            "akun-dosen",
            f"<p>Gagal memuat form: {escape(str(e))}</p>"
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def form_edit_akun_dosen(id_akun):
    conn = None
    cursor = None

    try:
        if not str(id_akun).isdigit():
            return layout(
                "Edit Akun Dosen",
                "akun-dosen",
                "<p>ID akun tidak valid.</p>"
            )

        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                ad.id_akun,
                ad.nidn,
                ad.username,
                d.nama_dosen
            FROM akun_dosen ad
            JOIN dosen d ON ad.nidn = d.nidn
            WHERE ad.id_akun = %s
        """, (id_akun,))

        akun = cursor.fetchone()

        if not akun:
            return layout(
                "Edit Akun Dosen",
                "akun-dosen",
                "<p>Akun dosen tidak ditemukan.</p>"
            )

        content = f"""
            <section class="form-section">
                <h2 class="section-title">Edit Akun Dosen</h2>

                <form class="data-form" method="POST"
                      action="{BASE_URL}/akun-dosen/edit">

                    <input type="hidden" name="id_akun"
                           value="{akun['id_akun']}">

                    <div class="form-grid">

                        <div class="form-group full">
                            <label>NIDN</label>
                            <input type="text"
                                   value="{escape(str(akun['nidn']))}"
                                   disabled>
                        </div>

                        <div class="form-group full">
                            <label>Nama Dosen</label>
                            <input type="text"
                                   value="{escape(str(akun['nama_dosen']))}"
                                   disabled>
                        </div>

                        <div class="form-group full">
                            <label>Username</label>
                            <input type="text" name="username"
                                   value="{escape(str(akun['username']))}"
                                   maxlength="50" required>
                        </div>

                        <div class="form-group full">
                            <label>Password Baru</label>
                            <div style="position: relative;">
                                <input type="password" name="password"
                                    id="password-edit"
                                    minlength="8"
                                    placeholder="Kosongkan jika tidak diganti"
                                    style="padding-right: 45px;">

                                <button type="button"
                                        onclick="togglePassword('password-edit', this)"
                                        style="position: absolute; right: 10px; top: 50%;
                                            transform: translateY(-50%);
                                            border: none; background: none;
                                            cursor: pointer;">
                                    <span class="eye-icon">👁</span>
                                </button>
                            </div>
                        </div>

                        <div class="form-actions">
                            <button type="submit" class="btn-submit">
                                Simpan Perubahan
                            </button>

                            <a href="{BASE_URL}/akun-dosen"
                               class="btn-cancel">
                                Kembali
                            </a>
                        </div>

                    </div>
                </form>
            </section>
        """

        return layout(
            "Edit Akun Dosen",
            "akun-dosen",
            content
        )

    except Exception as e:
        return layout(
            "Edit Akun Dosen",
            "akun-dosen",
            f"<p>Gagal memuat form: {escape(str(e))}</p>"
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", 8000))

    server = HTTPServer((host, port), AppHandler)

    print("===================================")
    print(" SISTEM INFORMASI DATA MAHASISWA")
    print("===================================")
    print("Server berjalan di port {port}")
    print("Tekan CTRL + C untuk menghentikan server.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
        server.server_close()
