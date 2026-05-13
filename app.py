import time
import random
import os
from datetime import datetime
from dotenv import load_dotenv

from scraping import check_available_seats
from notifications import trimite_mail_notificare
from database import get_active_jobs, mark_job_done

load_dotenv()

def main():
    print("-> Rulare în mod Worker. Pornire buclă infinită...")
    while True:
        try:
            initial_sleep = random.uniform(20.0, 180.0)
            print(f"\n-> Pornire ciclu verificare cu o așteptare random de {initial_sleep:.2f} secunde...")
            time.sleep(initial_sleep)

            jobs = get_active_jobs()
            
            if not jobs:
                print("Nu există joburi active în baza de date. Așteptăm 15 minute...")
            else:
                print(f"S-au găsit {len(jobs)} job(uri) activ(e). Începem verificarea...")

                for job in jobs:
                    job_id, departure_station, arrival_station, departure_date, train_number, destinatar = job
                    
                    # Validare dată expirată
                    try:
                        data_tren_obiect = datetime.strptime(departure_date, "%d.%m.%Y").date()
                        if data_tren_obiect < datetime.now().date():
                            print(f"\n--- Job #{job_id}: trenul {train_number} pe {departure_date} este EXPIRAT. Îl marcăm inactiv. ---")
                            mark_job_done(job_id)
                            continue
                    except ValueError:
                        pass # Ignorăm eroarea dacă formatul e cumva corupt
                    
                    print(f"\n--- Verificare Job #{job_id}: {train_number} pe ruta {departure_station} - {arrival_station} [{departure_date}] ---")
                    
                    numar_locuri = check_available_seats(departure_station, arrival_station, departure_date, train_number)
                    
                    if numar_locuri > 0:
                        print(f"Locuri disponibile la Clasa a 2-a: {numar_locuri}")
                        print("Se trimite email-ul de notificare...")
                        trimite_mail_notificare(train_number, destinatar)
                        print("Email trimis!")
                        
                        mark_job_done(job_id)
                        print(f"Job #{job_id} a fost marcat ca finalizat (activ = 0).")
                    else:
                        print("Nu sunt locuri libere la Clasa a 2-a")
            
            print("-> Ciclu finalizat. Se așteaptă 15 minute până la următoarea verificare...")
            time.sleep(900)  # Pauză de 15 minute (900 secunde) între cicluri
            
        except Exception as e:
            print(f"Eroare neașteptată în bucla principală: {e}")
            time.sleep(60) # În caz de eroare de rețea, așteaptă 1 minut și reîncearcă

if __name__ == "__main__":
    main()
