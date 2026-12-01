import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs
import re
import time
import random

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BASE_URL = "https://bilete.cfrcalatori.ro"

def check_available_seats(departure_station, arrival_station, departure_date, train_number):
    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept-Language": "ro-RO,ro;q=0.9,en-US;q=0.8,en;q=0.7"
    })

    try:
        # Retrieve initial session tokens and keys
        print(f"-> [Pas 1] Căutare rută: {departure_station} - {arrival_station} [{departure_date}]")
        route_url = f"{BASE_URL}/ro-RO/Rute-trenuri/{departure_station}/{arrival_station}?DepartureDate={departure_date}"
        
        response_1 = session.get(route_url, timeout=15)
        response_1.raise_for_status()
        soup_1 = BeautifulSoup(response_1.text, 'html.parser')
        
        token_1 = soup_1.find('input', {'name': '__RequestVerificationToken'})['value']
        conf_key = soup_1.find('input', {'name': 'ConfirmationKey'})['value']

        sleep_time = random.uniform(1.5, 10.0)
        print(f"-> Așteptare random: {sleep_time:.2f} secunde...")
        time.sleep(sleep_time)

        # Fetch the list of available trains
        print(f"-> [Pas 2] Obținere listă trenuri (Căutare: {train_number})...")
        session.headers.update({"X-Requested-With": "XMLHttpRequest"})
        
        payload_2 = {
            "ArrivalStationName": arrival_station,
            "ArrivalTrainRunningNumber": "",
            "ChangeStationName": "",
            "ConnectionsTypeId": "1",
            "DepartureDate": departure_date,
            "DepartureStationName": departure_station,
            "DepartureTrainRunningNumber": "",
            "MinutesInDay": "0",
            "OrderingTypeId": "0",
            "TimeSelectionId": "0",
            "ReCaptcha": "",
            "ConfirmationKey": conf_key,
            "IsBikesServiceRequired": "False",
            "IsOnlineBuyingRequired": "False",
            "IsBarRestaurantServiceRequired": "False",
            "IsSleeperCouchetteServiceRequired": "False",
            "BetweenTrainsMinimumMinutes": "15",
            "PrmRequestStringId": "",
            "IsSearchWanted": "False",
            "IsReCaptchaFailed": "False",
            "__RequestVerificationToken": token_1
        }
        
        response_2 = session.post(f"{BASE_URL}/ro-RO/Itineraries/GetItineraries", data=payload_2, timeout=15)
        response_2.raise_for_status()
        soup_2 = BeautifulSoup(response_2.text, 'html.parser')
        
        # Locate the target train by matching its number within an <a> element
        train_link = soup_2.find('a', string=lambda text: text and train_number in text.strip())
        if not train_link:
             raise Exception(f"Nu am găsit trenul {train_number} pe această rută.")
             
        # Locate the purchase form associated with the matched train
        current_element = train_link
        train_form = None
        
        # Traverse up the DOM tree until we find the container holding the purchase form
        while current_element and current_element.name != 'body':
            # Search for form elements within the current container
            possible_forms = current_element.find_all('form')
            
            for form in possible_forms:
                # Verify this is the purchase form by checking for the TransactionString field
                if form.find('input', {'name': 'TransactionString'}):
                    train_form = form
                    break
            
            if train_form:
                break
                
            current_element = current_element.parent
            
        if not train_form:
             raise Exception(f"Am găsit trenul {train_number}, dar butonul 'Cumpără' lipsește sau este indisponibil.")

        transaction_string = train_form.find('input', {'name': 'TransactionString'})['value']
        token_2 = train_form.find('input', {'name': '__RequestVerificationToken'})['value']

        sleep_time = random.uniform(1.5, 10.0)
        print(f"-> Așteptare random: {sleep_time:.2f} secunde...")
        time.sleep(sleep_time)

        # Submit purchase form (redirect to step 2)
        print("-> [Pas 3] Accesare tren specific (Redirect Step 2)...")
        session.headers.pop("X-Requested-With", None) 
        
        payload_3 = {
            "__RequestVerificationToken": token_2,
            "TransactionString": transaction_string
        }
        
        response_3 = session.post(f"{BASE_URL}/ro-RO/Buying/Go", data=payload_3, timeout=15)
        response_3.raise_for_status()
        
        # Extract the purchase session ID from the redirected URL query parameters
        current_url = response_3.url
        parsed_url = urlparse(current_url)
        request_id_string = parse_qs(parsed_url.query).get('RequestIdString', [None])[0]
        
        soup_3 = BeautifulSoup(response_3.text, 'html.parser')
        token_3 = soup_3.find('input', {'name': '__RequestVerificationToken'})['value']
        
        # Internal train service identifier required by the seat availability API
        train_service_key = soup_3.find('input', {'name': 'TrainServiceKeys[0]'})['value']

        sleep_time = random.uniform(1.5, 10.0)
        print(f"-> Așteptare random: {sleep_time:.2f} secunde...")
        time.sleep(sleep_time)

        # Query seat availability modal API
        print("-> [Pas 4] Interogare API pentru disponibilitate locuri...")
        session.headers.update({"X-Requested-With": "XMLHttpRequest"})
        
        # If the API returns an error, inspect the request payload in DevTools for additional required fields
        payload_4 = {
            "__RequestVerificationToken": token_3,
            "RequestIdString": request_id_string,
            "TrainServiceKeys[0]": train_service_key,
        }
        
        api_url = f"{BASE_URL}/api/ro-RO/Buying/BuySecondStepAvailablePlacesPartial"
        response_4 = session.post(api_url, data=payload_4, timeout=15)
        response_4.raise_for_status()
        
        soup_4 = BeautifulSoup(response_4.text, 'html.parser')
        lista_locuri = soup_4.find('ul', class_='mb-2')
        
        locuri_clasa_2 = 0
        
        if lista_locuri:
            # Iterate through each list item to find 2nd class seat availability
            for li in lista_locuri.find_all('li'):
                text_li = li.get_text(strip=True).lower()  # Normalize text for case-insensitive matching
                
                # Match 2nd class keywords (e.g., "clasa 2", "clasa a 2-a")
                if 'clasa 2' in text_li or 'clasa a 2' in text_li:
                    # Extract the first numeric value representing available seats
                    match = re.search(r'(\d+)', text_li)
                    if match:
                        locuri_clasa_2 = int(match.group(1))
                        break
        
        print("\n=====================================")
        if locuri_clasa_2 > 0:
            print(f"✅ SUCCES: S-au găsit {locuri_clasa_2} locuri libere la Clasa a 2-a pentru trenul {train_number}!")
        else:
            print(f"❌ SOLD OUT: Nu mai sunt locuri libere la Clasa a 2-a pentru trenul {train_number}.")
        print("=====================================\n")
        
        return locuri_clasa_2

    except requests.exceptions.RequestException as e:
        print(f"Eroare de conexiune/rețea: {e}")
        return -1
    except Exception as e:
        print(f"Eroare procesare DOM: {e}")
        return -1

