import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    db_url = os.getenv("SUPABASE_URL")
    if not db_url:
        raise ValueError("Variabila SUPABASE_URL nu este setată în .env!")
    return psycopg2.connect(db_url)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS joburi (
            id SERIAL PRIMARY KEY,
            plecare TEXT,
            sosire TEXT,
            data_tren TEXT,
            numar_tren TEXT,
            email TEXT,
            activ INTEGER DEFAULT 1
        )
    ''')
    conn.commit()
    conn.close()

def adauga_job(plecare, sosire, data, numar, email):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO joburi (plecare, sosire, data_tren, numar_tren, email)
        VALUES (%s, %s, %s, %s, %s)
    ''', (plecare, sosire, data, numar, email))
    conn.commit()
    conn.close()

def get_active_jobs():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, plecare, sosire, data_tren, numar_tren, email FROM joburi WHERE activ = 1')
    jobs = cursor.fetchall()
    conn.close()
    return jobs

def mark_job_done(job_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE joburi SET activ = 0 WHERE id = %s', (job_id,))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Baza de date PostgreSQL a fost inițializată cu succes!")