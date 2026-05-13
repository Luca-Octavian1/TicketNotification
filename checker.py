import sqlite3
import time
import random
# Importăm funcția de scraping construită anterior (presupunem că e în scraping_logic.py)
from scraping import check_available_seats 

def run_checker():
    conn = sqlite3.connect('monitorizare_cfr.db')
    cursor = conn.cursor()
    
    # Luăm doar joburile active
    cursor.execute("SELECT id, plecare, sosire, data_tren, numar_tren, email FROM joburi WHERE activ = 1")
    joburi = cursor.fetchall()
    
    for job in joburi:
        job_id, plecare, sosire, data, numar, email = job
        
        # Humanize: pauză scurtă înainte de fiecare job
        time.sleep(random.randint(5, 15))
        
        numar_locuri = check_available_seats(plecare, sosire, data, numar)
        
        if numar_locuri > 0:
            print(f"S-au găsit {numar_locuri} locuri pentru trenul {numar}! Trimitere email către {email}...")
            
            # Aici apelezi funcția de trimis email (pe care o vom defini ulterior)
            # trimite_email(email, plecare, sosire, data, numar, numar_locuri)
            
            # Dezactivăm jobul după succes
            cursor.execute("UPDATE joburi SET activ = 0 WHERE id = ?", (job_id,))
            conn.commit()
            
    conn.close()

if __name__ == "__main__":
    run_checker()