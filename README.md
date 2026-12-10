# Ankara Live Bus Tracking API

A FastAPI-based web service that provides real-time bus locations, estimated arrival times (ETA), and stop queue information in JSON format for the Ankara urban public transportation network.

## ⚠️ Important Notice & Stability Disclaimer

This project operates by parsing live data (web scraping) from the Ankara public transportation web interface. **Due to continuous updates made to the layout structure, security verification mechanisms, or form parameters of the Ankara public transportation web page, this code may occasionally stop working or cease returning data.**

In such cases, the form and session structure in the page source must be re-examined and updated accordingly. Additionally, to prevent firewall rate-limiting or blocks, it is strongly recommended to cache responses on your end (e.g., for 10–15 seconds) rather than sending rapid, consecutive requests.

## Features

* **Stop-Based Querying:** Lists all active bus routes currently approaching a specified stop in a single request.  
* **Route-Based Filtering:** Extracts live tracking details exclusively for a targeted bus route at a given stop.  
* **Session Caching:** Stores session and security verification states in memory to deliver subsequent responses within milliseconds.

## Installation

Install the required Python dependencies:

```sh
pip install requests beautifulsoup4 "pydantic<2.0.0" "fastapi==0.99.1" uvicorn
```

## Usage

Run the following command in the project directory to start the server:

```sh
python egoguncel.py
```

By default, the server starts listening on `http://0.0.0.0:10000`.

### API Endpoints

#### 1\. Query All Active Buses at a Stop

```http
GET /durak/{stop_id}
```

&nbsp;

**Example Request:** `GET http://localhost:10000/durak/11329`

**Example Response:**

```json
{
  "durum": "aktif",
  "durak": "11329",
  "toplam": 1,
  "sure_ms": 340,
  "otobusler": [
    {
      "hat": "115-4",
      "guzergah": "GÖLBAŞI-KAMPÜS-YURTLAR-MİLLİ KÜTÜPHANE",
      "detay": "06 DY 3526- [12-114]",
      "sure": "Geliyor",
      "durak_sirasi": "6/7",
      "durak": "11329"
    }
  ]
}
```

#### 2\. Query a Specific Route at a Stop

```http
GET /sorgu/{stop_id}/{route_id}
```

&nbsp;

**Example Request:** `GET http://localhost:10000/sorgu/11329/115-4`

## Legal Disclaimer

This software is developed strictly for educational and personal development purposes. It has no official affiliation with Ankara public transportation authorities.