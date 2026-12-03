
from database import get_connection

try:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT DATABASE(), VERSION()")
    hasil = cursor.fetchone()

    print("KONEKSI BERHASIL!")
    print("Database:", hasil[0])
    print("Versi:", hasil[1])

    cursor.execute("SHOW TABLES")
    print("\nDaftar tabel:")
    for tabel in cursor.fetchall():
        print("-", tabel[0])

    cursor.close()
    conn.close()

except Exception as e:
    print("KONEKSI GAGAL!")
    print(e)
