​🚌 EGO Bus Tracker API (Ankara)
A lightweight FastAPI wrapper that scrapes real-time bus arrival data from the Ankara EGO website. This tool allows you to fetch the estimated arrival time (ETA) for a specific bus line at a specific stop.
​🚀 Features
-​Real-time Scraping: Fetches live data directly from the official EGO "Where is the Bus?" portal.
-Specific Filtering: Unlike the web interface, this API filters the results to give you exactly the bus line you are looking for.
-Clean JSON Output: Returns data in a structured format, perfect for mobile apps, IoT projects, or smart mirrors.
​🛠️ Tech Stack
-FastAPI: High-performance web framework.
-BeautifulSoup4: For HTML parsing and data extraction.
-Requests: For handling HTTP communication.
-Uvicorn: ASGI server for production.

📖 Usage
To query a bus, send a GET request to the following endpoint:
GET /sorgu/{stop_id}/{bus_line_id}
Example Request:
http://localhost:10000/sorgu/12345/439
Example Response:
{
    "durum": "aktif",
    "hat": "439",
    "guzergah": "PURSAKLAR-ULUS-SIHHIYE",
    "detay": "3 durak kaldı (2.5 km)",
    "sure": "8 dk",
    "durak": "12345"
}
​📄 License
Distributed under the MIT License. See LICENSE for more information.
