
from database import get_connection
from app import hash_password
import getpass

nidn = "091201"
username = input("Username Dosen: ")
password = getpass.getpass("Password Dosen: ")

conn = None
cursor = None

try:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT nidn FROM dosen WHERE nidn = %s",
        (nidn,)
    )

    if not cursor.fetchone():
        print("NIDN tidak ditemukan.")
    else:
        cursor.execute(
            "INSERT INTO akun_dosen (nidn, username, password_hash) VALUES (%s, %s, %s)",
            (nidn, username, hash_password(password))
        )

        conn.commit()
        print("Akun Dosen berhasil dibuat!")

except Exception as e:
    if conn:
        conn.rollback()
    print("Gagal membuat akun:", e)

finally:
    if cursor:
        cursor.close()
    if conn:
        conn.close()
