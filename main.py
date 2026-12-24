# main.py
import os
import time
import csv
import requests
import pandas as pd
from datetime import datetime, timezone
from dotenv import load_dotenv
import socket
import sys

load_dotenv()

# Ayarlar (env ile değiştirilebilir)
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "10"))  # saniye
CSV_PATH = os.getenv("CSV_PATH", "logs.csv")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")      # opsiyonel
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")  # opsiyonel

# Basit helper: local network IP (UDP trick)
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Google DNS'e bağlanma denemesi — bağlantı gerekmiyor, sadece yol belirler
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return None

# Public IP çekme (ipify)
def get_public_ip():
    try:
        r = requests.get("https://api.ipify.org?format=json", timeout=5)
        r.raise_for_status()
        return r.json().get("ip")
    except Exception as e:
        # fallback: if service down, dene başka
        try:
            r = requests.get("https://ifconfig.me/ip", timeout=5)
            r.raise_for_status()
            return r.text.strip()
        except Exception:
            return None

# IP -> konum (ip-api.com kullanıyoruz; ücretsiz, anahtar gerekmez)
def geolocate_ip(ip: str):
    try:
        # ip-api bedava endpoint: http://ip-api.com/json/{ip}
        url = f"http://ip-api.com/json/{ip}?fields=status,message,country,regionName,city,zip,lat,lon,isp,query,timezone,as"
        r = requests.get(url, timeout=6)
        r.raise_for_status()
        data = r.json()
        if data.get("status") == "success":
            return {
                "ip": data.get("query"),
                "country": data.get("country"),
                "region": data.get("regionName"),
                "city": data.get("city"),
                "zip": data.get("zip"),
                "lat": data.get("lat"),
                "lon": data.get("lon"),
                "isp": data.get("isp"),
                "timezone": data.get("timezone"),
                "as": data.get("as"),
            }
        else:
            return {"error": data.get("message", "unknown")}
    except Exception as e:
        return {"error": str(e)}

# Opsiyonel: Telegram bildirimi (env varsa)
def send_telegram(text: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        resp = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": text}, timeout=6)
        return resp.ok
    except Exception:
        return False

# CSV başlığı oluştur
def ensure_csv(path):
    if not os.path.exists(path):
        df = pd.DataFrame(columns=[
            "ts_iso", "local_ip", "public_ip",
            "country", "region", "city", "zip",
            "lat", "lon", "isp", "as", "timezone", "notes"
        ])
        df.to_csv(path, index=False)

# Loglama
def log_row(path, row: dict):
    ensure_csv(path)
    # append as CSV row
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "ts_iso", "local_ip", "public_ip",
            "country", "region", "city", "zip",
            "lat", "lon", "isp", "as", "timezone", "notes"
        ])
        # if file empty, write header (ensure_csv already created with header)
        writer.writerow(row)

# Pretty print
def pretty_print(loc_info, local_ip, public_ip):
    ts = datetime.now(timezone.utc).isoformat()
    print("=== IP & Location Snapshot ===")
    print("Time (UTC):", ts)
    print("Local IP:", local_ip)
    print("Public IP:", public_ip)
    if "error" in loc_info:
        print("Geolocation error:", loc_info["error"])
    else:
        print("Country:", loc_info.get("country"))
        print("Region:", loc_info.get("region"))
        print("City:", loc_info.get("city"))
        print("ZIP:", loc_info.get("zip"))
        print("Lat/Lon:", f"{loc_info.get('lat')} , {loc_info.get('lon')}")
        print("ISP:", loc_info.get("isp"))
        print("AS:", loc_info.get("as"))
        print("Timezone:", loc_info.get("timezone"))
    print("==============================\n")

# Main döngü
def main_loop():
    ensure_csv(CSV_PATH)
    last_public_ip = None
    try:
        while True:
            ts = datetime.now(timezone.utc).isoformat()
            local_ip = get_local_ip()
            public_ip = get_public_ip()

            if public_ip is None:
                notes = "Could not fetch public IP"
                loc_info = {"error": "no public ip"}
            else:
                loc_info = geolocate_ip(public_ip)
                notes = ""

            # Logla
            row = {
                "ts_iso": ts,
                "local_ip": local_ip or "",
                "public_ip": public_ip or "",
                "country": loc_info.get("country", ""),
                "region": loc_info.get("region", ""),
                "city": loc_info.get("city", ""),
                "zip": loc_info.get("zip", ""),
                "lat": loc_info.get("lat", ""),
                "lon": loc_info.get("lon", ""),
                "isp": loc_info.get("isp", ""),
                "as": loc_info.get("as", ""),
                "timezone": loc_info.get("timezone", ""),
                "notes": loc_info.get("error", notes)
            }
            log_row(CSV_PATH, row)
            pretty_print(loc_info, local_ip, public_ip)

            # Eğer public IP değiştiyse haber ver (örn: VPN bağlantı değişikliği)
            if public_ip and public_ip != last_public_ip:
                last_public_ip = public_ip
                msg = f"[IP CHANGE] {ts}\nPublic IP: {public_ip}\nCountry: {loc_info.get('country')}\nCity: {loc_info.get('city')}\nISP: {loc_info.get('isp')}\nLat/Lon: {loc_info.get('lat')},{loc_info.get('lon')}"
                print(">> IP değişikliği tespit edildi, bildirim atılıyor (varsa).")
                send_telegram(msg)

            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("Durduruldu. Çıkılıyor.")
        sys.exit(0)

def speed_test():
    try:
        import speedtest

        st = speedtest.Speedtest()
        st.get_best_server()
        download = st.download() / 1_000_000  # Mbps
        upload = st.upload() / 1_000_000      # Mbps
        return download, upload
    except Exception:
        return None, None

def ping_test(host="google.com"):
    try:
        from ping3 import ping

        p = ping(host)
        if not p:  # None: zaman aşımı, False: sunucu bulunamadı
            return None
        return round(p * 1000, 2)  # ms
    except Exception:
        return None

def network_test():
    ms = ping_test()
    print("Ping:", f"{ms} ms" if ms is not None else "ölçülemedi")
    download, upload = speed_test()
    if download is None:
        print("Hız testi: ölçülemedi")
    else:
        print(f"İndirme: {download:.1f} Mbps\nYükleme: {upload:.1f} Mbps")

if __name__ == "__main__":
    if "--test" in sys.argv[1:]:
        network_test()
    else:
        print("IP + Location bot başlatılıyor...")
        main_loop()
