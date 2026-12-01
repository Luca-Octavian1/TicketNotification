# 🚆 CFR Seat Notifier

> [!WARNING]
> **Project Status: Archived (No Longer Functional)**
> This application is no longer actively running. CFR Călători introduced **CAPTCHAv3** protection on `bilete.cfrcalatori.ro`, which blocks the lightweight HTTP session-based scraping engine (`requests` + `BeautifulSoup4`). Migrating to full real-browser emulation to handle anti-bot challenges would exceed the resource and bandwidth limits of the free-tier hosting environment (`alwaysdata`), so the scheduled monitoring task has been stopped and the repository has been archived for reference.

A web application and automated seat-monitoring system for **2nd Class** tickets on [CFR Călători](https://bilete.cfrcalatori.ro) (Romanian Railways), built to send instant email notifications whenever a seat became available on a sold-out train.

The project combines a **Streamlit** web interface, a lightweight HTTP session-based scraper (`requests` + `BeautifulSoup4`), **PostgreSQL (Supabase)** persistence, **alwaysdata** scheduled execution, and **SMTP (Gmail)** email alerts.

---

## ✨ Key Features

- **Password-protected web interface (`web_app.py`)**
  - Authentication backed by `st.secrets` with brute-force protection (1.5s delay on failed attempts and a 1-minute lockout after 3 consecutive wrong passwords).
  - Automatic logout 5 seconds after submitting a monitoring job, plus a manual sidebar logout option.
- **Headless-free seat availability checking (`scraping.py`)**
  - Replicated the real 4-step HTTP search and booking flow on `bilete.cfrcalatori.ro`, maintaining session cookies and anti-CSRF tokens without needing Selenium or Playwright.
  - Added randomized delays (_jitter_) between requests for natural traffic behavior.
- **Automated job lifecycle management (`app.py` & `database.py`)**
  - Fetched all active monitoring jobs (`activ = 1`) from PostgreSQL on every scheduled run.
  - Automatically expired and deactivated jobs whose departure date had passed.
  - Marked a job as completed (`activ = 0`) right after sending an alert to prevent duplicate emails.
- **Email notifications (`notifications.py`)**
  - Sent an email over a secure `SMTP_SSL` connection as soon as at least one 2nd Class seat was detected.

---

## 🏗️ Architecture & Workflow

```mermaid
flowchart LR
    User --> Web["Streamlit UI (web_app.py)"]
    Web -->|Save job| DB[("PostgreSQL / Supabase")]
    Cron["alwaysdata Cron (every 15 min)"] -->|Trigger| Worker["Worker (app.py)"]
    DB -->|Active jobs| Worker
    Worker <-->|Check seats| CFR["CFR Website (scraping.py)"]
    Worker -->|Seats found| Email["Email Alert (notifications.py)"]
```

### How the Scraping Engine Worked (`scraping.py`)

Instead of spinning up a headless browser, seat availability was queried directly through an authenticated HTTP session (`requests.Session`), keeping memory and CPU usage minimal:

1. **Route initialization (`GET /ro-RO/Rute-trenuri/{departure}/{arrival}`)** – Loaded the route page for the requested date and extracted `__RequestVerificationToken` and `ConfirmationKey`.
2. **Fetching train itineraries (`POST /ro-RO/Itineraries/GetItineraries`)** – Sent an AJAX request for the train list, located the target train number in the returned HTML, and traversed up the DOM tree to find its corresponding purchase form (`TransactionString` and refreshed CSRF token).
3. **Entering the booking step (`POST /ro-RO/Buying/Go`)** – Simulated clicking "Buy", followed the redirect, and extracted `RequestIdString` (from the query string), `TrainServiceKeys[0]`, and the next verification token.
4. **Querying available seats (`POST /api/ro-RO/Buying/BuySecondStepAvailablePlacesPartial`)** – Fetched the partial HTML snippet with seat availability, inspected the `<ul class="mb-2">` list, and parsed the number of available **2nd Class** seats using regular expressions.

---

## 📁 Project Structure

```text
ProiectCFR/
├── web_app.py              # Streamlit web UI (authentication + job submission form)
├── app.py                  # Main worker script that checks active jobs and sends alerts
├── scraping.py             # HTTP/BeautifulSoup engine for checking seat availability on CFR
├── database.py             # PostgreSQL (Supabase) connection and CRUD helpers
├── notifications.py        # Gmail SMTP SSL email notification module
├── requirements.txt        # Python dependencies
├── .gitignore              # Ignores .env, secrets.toml, local databases, and caches
├── .env                    # (Local, git-ignored) PostgreSQL and email credentials
└── .streamlit/
    └── secrets.toml        # (Local, git-ignored) Admin password for the web panel
```

---

## 🛠️ Tech Stack

- **Language:** Python 3
- **Web Interface:** [Streamlit](https://streamlit.io/), `streamlit-keyup`
- **Scraping & HTTP:** `requests`, `beautifulsoup4`
- **Database:** PostgreSQL ([Supabase](https://supabase.com/)), `psycopg2-binary`
- **Scheduling & Hosting:** [alwaysdata](https://www.alwaysdata.com/) (scheduled cron task), Streamlit Community Cloud
- **Notifications:** `smtplib` (Gmail over SMTP SSL)
- **Configuration:** `python-dotenv`

---

## 🗄️ Database Schema

The `joburi` table is created automatically when running `init_db()` in `database.py`:

| Column       | Type                 | Description                                        |
| :----------- | :------------------- | :------------------------------------------------- |
| `id`         | `SERIAL PRIMARY KEY` | Unique job identifier                              |
| `plecare`    | `TEXT`               | Departure station (e.g., `Bucuresti-Nord`)         |
| `sosire`     | `TEXT`               | Arrival station (e.g., `Bacau`)                    |
| `data_tren`  | `TEXT`               | Travel date in `DD.MM.YYYY` format                 |
| `numar_tren` | `TEXT`               | Train number (digits only, e.g., `1657`)           |
| `email`      | `TEXT`               | Recipient email address for notifications          |
| `activ`      | `INTEGER DEFAULT 1`  | `1` = active monitoring, `0` = completed / expired |

---

## 🚀 Deployment Architecture

The system was deployed using a decoupled, zero-cost cloud architecture separating the web UI, persistence layer, and background monitoring worker:

- **Database Layer (Supabase):** Managed cloud PostgreSQL instance storing active monitoring watchlists (`joburi`), accessible from both the web interface and the background worker.
- **Web Interface (Streamlit Community Cloud):** Hosted `web_app.py` to provide a password-protected form for submitting new train monitoring jobs, with credentials managed via Streamlit Secrets.
- **Background Worker (alwaysdata):** Deployed `app.py` and its supporting modules on an `alwaysdata` account configured with a **scheduled cron task running every 15 minutes**. On each cycle, the worker queried active jobs from Supabase, checked seat availability against CFR, deactivated expired or fulfilled jobs, and triggered Gmail SMTP alerts when seats became available.

### Why Maintenance Was Discontinued

The architecture intentionally relied on lightweight HTTP requests (`requests.Session`) rather than browser automation so it could run reliably within free-tier CPU, memory, and bandwidth constraints. Following a security update on `bilete.cfrcalatori.ro` that introduced **CAPTCHAv3**, automated HTTP session requests can no longer complete the search/booking flow.

Updating the scraper to simulate a full browser environment would significantly increase data transfer and compute overhead—exceeding the resource limits of the `alwaysdata` free tier. Consequently, the 15-minute scheduled task was disabled and the repository was archived.

---

## ⚙️ Local Setup & Usage

> **Note:** Local setup is documented for reference and code review only; live scraping against `bilete.cfrcalatori.ro` will fail due to CAPTCHAv3.

### 1. Clone the repository and install dependencies

```bash
git clone <repository-url>
cd ProiectCFR

python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
SUPABASE_URL=postgresql://<user>:<password>@<host>:<port>/<database>
EMAIL_USER=your_email@gmail.com
EMAIL_PASS=your_gmail_app_password
```

> **Note:** Gmail requires an **App Password** generated from your Google Account security settings (with 2FA enabled).

Create `.streamlit/secrets.toml` for web UI authentication:

```toml
PAROLA_ADMIN = "your_secret_password"
```

### 3. Initialize the database

```bash
python database.py
```

### 4. Run the application

**Start the Streamlit web interface:**

```bash
streamlit run web_app.py
```

**Run a monitoring cycle for active jobs:**

```bash
python app.py
```

---

## ⚠️ Disclaimer

This project was built for personal and educational use to automate train ticket availability checks. Built-in randomized delays were used between requests to avoid putting unnecessary load on CFR Călători servers.
