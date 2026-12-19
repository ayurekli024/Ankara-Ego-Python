import time
import threading
import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI
import uvicorn

app = FastAPI()

class EgoSessionManager:
    def __init__(self):
        self.page_url = "https://www.ego.gov.tr/otobusnerede/sorgula"
        self.token_url = "https://www.ego.gov.tr/Security/GetDynamicToken"
        self.session = None
        self.dynamic_field_name = None
        self.last_init_time = 0
        self.lock = threading.Lock()

    def _init_session(self):
        s = requests.Session()
        s.headers.update({
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1"
        })

        # 1. Doğrudan /otobusnerede/index adresine GET at (EGOWEB_ ve __RequestVerificationToken çerezlerini alır)
        init_res = s.get(self.page_url, timeout=10)
        if init_res.status_code != 200:
            raise RuntimeError(f"Ana sayfa hatası: HTTP {init_res.status_code}")

        soup = BeautifulSoup(init_res.text, 'html.parser')
        bus_form = soup.find('form', class_='bus-form')
        if not bus_form:
            raise RuntimeError("Sorgu formu bulunamadı.")

        durak_input = bus_form.find('input', {'type': 'text'})
        if not durak_input or not durak_input.get('name'):
            raise RuntimeError("Dinamik input alanı bulunamadı.")

        self.dynamic_field_name = durak_input.get('name')
        self.session = s
        self.last_init_time = time.time()

        # JS tarafındaki 2.2 saniyelik süre kilidi
        time.sleep(2.2)

    def _get_dynamic_token(self):
        token_headers = {
            "X-Custom-Req": "JS-Tetikleme",
            "Accept": "*/*",
            "Referer": self.page_url,
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin"
        }
        res = self.session.get(self.token_url, headers=token_headers, timeout=10)
        if res.status_code != 200:
            return None
        data = res.json()
        return data.get("token") if data.get("success") else None

    def query_stop(self, durak_no: str):
        with self.lock:
            if not self.session or (time.time() - self.last_init_time > 600):
                self._init_session()

            token = self._get_dynamic_token()
            if not token:
                self._init_session()
                token = self._get_dynamic_token()
                if not token:
                    raise RuntimeError("Dinamik güvenlik token'ı üretilemedi.")

            payload = {
                "__RequestVerificationToken": token,
                self.dynamic_field_name: durak_no
            }

            post_headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://www.ego.gov.tr",
                "Referer": self.page_url,
                "Cache-Control": "max-age=0",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1"
            }

            response = self.session.post(self.page_url, data=payload, headers=post_headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')

            # Bir sonraki sorgu için yeni üretilen dinamik input name değerini kaydet
            new_form = soup.find('form', class_='bus-form')
            if new_form:
                new_inp = new_form.find('input', {'type': 'text'})
                if new_inp and new_inp.get('name'):
                    self.dynamic_field_name = new_inp.get('name')

            bus_cards = soup.find_all('div', class_='bus-card')
            return self._parse_cards(bus_cards, durak_no), soup

    def _parse_cards(self, bus_cards, durak_no: str):
        otobusler = []
        for card in bus_cards:
            badge = card.find('div', class_='route-badge')
            if not badge:
                continue
            title_div = card.find('div', class_='route-title')
            meta_div = card.find('div', class_='route-meta')
            eta_div = card.find('div', class_='eta-mins')
            queue_div = card.find('div', class_='eta-queue')

            otobusler.append({
                "hat": badge.get_text(strip=True),
                "guzergah": title_div.get_text(strip=True) if title_div else "",
                "detay": meta_div.get_text(strip=True).replace("\n", " ") if meta_div else "",
                "sure": eta_div.get_text(strip=True) if eta_div else "Bekleniyor",
                "durak_sirasi": queue_div.get_text(strip=True) if queue_div else "",
                "durak": durak_no
            })
        return otobusler

ego_manager = EgoSessionManager()

@app.on_event("startup")
def warmup_session():
    try:
        ego_manager._init_session()
    except Exception:
        pass

@app.get("/durak/{durak_no}")
def durak_sorgula(durak_no: str):
    start_t = time.time()
    try:
        otobusler, soup = ego_manager.query_stop(durak_no)
        elapsed_ms = round((time.time() - start_t) * 1000)

        if not otobusler:
            err = soup.find('label', id='errmsg')
            err_msg = err.get_text(strip=True) if err else ""
            return {
                "durum": "pasif",
                "mesaj": f"{durak_no} durağı için şu an yaklaşan otobüs yok.",
                "sunucu_uyarisi": err_msg,
                "sure_ms": elapsed_ms
            }
        return {
            "durum": "aktif",
            "durak": durak_no,
            "toplam": len(otobusler),
            "sure_ms": elapsed_ms,
            "otobusler": otobusler
        }
    except Exception as e:
        return {"durum": "hata", "mesaj": str(e)}

@app.get("/sorgu/{durak_no}/{hat_no}")
def hat_sorgula(durak_no: str, hat_no: str):
    start_t = time.time()
    try:
        otobusler, soup = ego_manager.query_stop(durak_no)
        elapsed_ms = round((time.time() - start_t) * 1000)

        for otobus in otobusler:
            if otobus["hat"] == hat_no:
                return {"durum": "aktif", "sure_ms": elapsed_ms, **otobus}

        return {
            "durum": "pasif",
            "mesaj": f"{hat_no} hattı için {durak_no} durağında aktif veri yok.",
            "duraktaki_diger_hatlar": [o["hat"] for o in otobusler],
            "sure_ms": elapsed_ms
        }
    except Exception as e:
        return {"durum": "hata", "mesaj": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=10000)
