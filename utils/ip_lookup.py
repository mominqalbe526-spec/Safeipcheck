import requests
import socket

def get_ip_info():
    """
    Fetches the user's public IP and geolocation info.
    Uses multiple fallback APIs with DNS prefetch and no system proxy interference.
    """

    proxy_settings = None

    # --- Pre-resolve DNS early to avoid Eventlet DNS issues ---
    try:
        socket.getaddrinfo("ip-api.com", 80)
        socket.getaddrinfo("ipinfo.io", 443)
        socket.getaddrinfo("freegeoip.app", 443)
    except Exception as e:
        print(f"DNS prefetch failed: {e}")

    # --- Try 1: ip-api.com ---
    try:
        fields = "query,status,message,country,regionName,city,lat,lon,isp,org,as"
        url = f"http://ip-api.com/json/?fields={fields}"

        response = requests.get(
            url,
            timeout=8,
            proxies=proxy_settings
        )
        response.raise_for_status()
        data = response.json()

        if data.get("status") == "success":
            return {
                "ip": data.get("query"),
                "isp": data.get("isp"),
                "org": data.get("org"),
                "country": data.get("country"),
                "asn": data.get("as"),
                "city": data.get("city"),
                "region": data.get("regionName"),
                "lat": data.get("lat"),
                "lon": data.get("lon"),
                "source": "ip-api.com"
            }

    except Exception as e:
        print(f"Primary IP lookup (ip-api.com) failed: {e}")

    # --- Try 2: ipinfo.io ---
    try:
        response = requests.get(
            "https://ipinfo.io/json",
            timeout=8,
            proxies=proxy_settings
        )
        response.raise_for_status()
        data = response.json()
        lat, lon = data.get("loc", ",").split(",")

        return {
            "ip": data.get("ip"),
            "isp": data.get("org"),
            "org": data.get("org"),
            "country": data.get("country"),
            "asn": data.get("org"),
            "city": data.get("city"),
            "region": data.get("region"),
            "lat": float(lat) if lat else None,
            "lon": float(lon) if lon else None,
            "source": "ipinfo.io"
        }

    except Exception as e:
        print(f"Backup IP lookup (ipinfo.io) failed: {e}")

    # --- Try 3: freegeoip.app (last resort) ---
    try:
        response = requests.get("https://freegeoip.app/json/", timeout=8, proxies=proxy_settings)
        response.raise_for_status()
        data = response.json()

        return {
            "ip": data.get("ip"),
            "isp": "Unknown",
            "org": "Unknown",
            "country": data.get("country_name"),
            "asn": "Unknown",
            "city": data.get("city"),
            "region": data.get("region_name"),
            "lat": data.get("latitude"),
            "lon": data.get("longitude"),
            "source": "freegeoip.app"
        }

    except Exception as e:
        print(f"Third fallback (freegeoip.app) failed: {e}")

    # --- Final fallback ---
    return {"error": "Could not connect to any IP lookup service. Please check your internet connection."}
