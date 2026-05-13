import streamlit as st
from database import init_db, adauga_job
from datetime import datetime, timedelta
import re
import time
from st_keyup import st_keyup

# Configurări inițiale
init_db()
st.set_page_config(page_title="CFR Seat Notifier", page_icon="🚆")

st.markdown("""
<style>
    div.stButton > button[kind="primary"] {
        background-color: #003366 !important;
        color: white !important;
        border: none !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #004080 !important;
    }
</style>
""", unsafe_allow_html=True)

# --- SISTEMUL DE LOGIN ---
PAROLA = st.secrets["PAROLA_ADMIN"]

# Inițializăm variabilele de stare dacă nu există
if "logat" not in st.session_state:
    st.session_state.logat = False
if "incercari" not in st.session_state:
    st.session_state.incercari = 0
if "lockout_time" not in st.session_state:
    st.session_state.lockout_time = None
if "job_lansat" not in st.session_state:
    st.session_state.job_lansat = False

# Dacă nu suntem logați, afișăm doar ecranul de parolă
if not st.session_state.logat:
    st.title("🔒 Autentificare necesară")
    
    # Verificăm dacă utilizatorul este blocat
    if st.session_state.lockout_time:
        if datetime.now() < st.session_state.lockout_time:
            ramas = int((st.session_state.lockout_time - datetime.now()).total_seconds())
            st.error(f"Prea multe încercări greșite! Te rugăm să aștepți {ramas} secunde.")
            st.stop()
        else:
            # Resetează blocajul după ce expiră timpul
            st.session_state.incercari = 0
            st.session_state.lockout_time = None
            
    with st.form("form_login"):
        parola_introdusa = st.text_input("Introdu parola pentru a accesa panoul:", type="password")
        submit_login = st.form_submit_button("Loghează-te")
        
        if submit_login:
            if parola_introdusa == PAROLA:
                st.session_state.incercari = 0
                st.session_state.logat = True
                st.rerun()  # Reîncărcăm pagina pentru a afișa aplicația
            else:
                time.sleep(1.5) # Anti brute-force delay
                st.session_state.incercari += 1
                if st.session_state.incercari >= 3:
                    st.session_state.lockout_time = datetime.now() + timedelta(minutes=1)
                    st.error("3 încercări greșite. Cont blocat pentru 1 minut.")
                    st.rerun()
                else:
                    incercari_ramase = 3 - st.session_state.incercari
                    st.error(f"Parolă incorectă. Încercări rămase: {incercari_ramase}")

# Dacă suntem logați, rulăm aplicația principală
else:
    if st.sidebar.button("Ieșire (Logout)"):
        st.session_state.logat = False
        st.rerun()

    st.title("🚆 Monitorizare Locuri CFR")
    st.write("Introdu datele trenului pentru a primi notificare când se eliberează un loc la clasa a 2-a.")

    orase = ["Bacau", "Bucuresti-Nord", "Constanta", "Cluj-Napoca", "Ploiesti-Sud", "Valenii-de-Munte"]

    # Variabile pentru interschimbarea stațiilor
    if "statie_plecare" not in st.session_state:
        st.session_state.statie_plecare = orase[1]
    if "statie_sosire" not in st.session_state:
        st.session_state.statie_sosire = orase[0]

    def interschimba_statii():
        st.session_state.statie_plecare, st.session_state.statie_sosire = st.session_state.statie_sosire, st.session_state.statie_plecare

    col1, col_swap, col2 = st.columns([5, 1, 5])
    
    with col1:
        plecare = st.selectbox("Stație Plecare", options=orase, index=orase.index(st.session_state.statie_plecare))
        data_selectata = st.date_input("Data Călătoriei", min_value=datetime.now())
    
    with col_swap:
        st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
        st.button("🔄", on_click=interschimba_statii, use_container_width=True, help="Interschimbă rutele")
        
    with col2:
        sosire = st.selectbox("Stație Sosire", options=orase, index=orase.index(st.session_state.statie_sosire))
        numar_tren = st.text_input("Număr Tren (ex: 1657)", help="Doar cifrele, fără IR/IC")
        
    # Sincronizare cu starea internă
    st.session_state.statie_plecare = plecare
    st.session_state.statie_sosire = sosire
    
    email_utilizator = st_keyup("Email pentru notificare", key="email_keyup")
    
    email_valid = False
    if email_utilizator:
        email_valid = bool(re.match(r"^[\w\.-]+@[\w\.-]+\.\w+$", email_utilizator))
        if not email_valid:
            st.warning("⚠️ Formatul adresei de email pare invalid.")
    
    st.write("") # Spațiu
    
    col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
    with col_btn2:
        submit = st.button("Lansează Monitorizarea", use_container_width=True, type="primary", disabled=st.session_state.job_lansat)

    if submit:
        if not numar_tren.isdigit() or len(numar_tren) > 6:
            st.error("Te rugăm să introduci un număr de tren valid (maxim 6 cifre).")
        elif not email_utilizator or not email_valid or len(email_utilizator) > 100:
            st.error("Te rugăm să introduci o adresă de email validă (maxim 100 caractere).")
        elif plecare == sosire:
            st.error("Stația de plecare nu poate fi aceeași cu cea de sosire.")
        else:
            data_cfr = data_selectata.strftime("%d.%m.%Y")
            adauga_job(plecare, sosire, data_cfr, numar_tren, email_utilizator)
            
            st.session_state.job_lansat = True
            st.rerun()

    if st.session_state.job_lansat:
        data_cfr = data_selectata.strftime("%d.%m.%Y")
        st.success(f"Job adăugat! Vom verifica trenul {numar_tren} din {data_cfr} la fiecare 15 minute.")
        
        countdown_ph = st.empty()
        for i in range(5, 0, -1):
            countdown_ph.info(f"⏳ Vei fi deconectat automat în {i} secunde...")
            time.sleep(1)
            
        st.session_state.logat = False
        st.session_state.job_lansat = False
        st.rerun()