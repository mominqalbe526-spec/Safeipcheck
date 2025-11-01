import os
import requests

def check_vpn_proxy(ip_address):
    """
    Checks for VPN, Proxy, or Tor usage using the VPNAPI.io API.
    Bypasses any system proxies.
    """
    api_key = os.environ.get('VPNAPI_KEY')
    if not api_key:
        print("VPNAPI.io API key not found.")
        return {"error": "VPNAPI.io key not configured.", "vpn": False, "proxy": False, "tor": False}

    url = f"https://vpnapi.io/api/{ip_address}?key={api_key}"
    
    try:
        response = requests.get(
            url, 
            timeout=5,
            proxies=None  # <--- Proxy Fix
        )
        response.raise_for_status()
        
        data = response.json()
        
        if 'security' in data:
            security = data['security']
            return {
                "vpn": security.get('vpn', False),
                "proxy": security.get('proxy', False),
                "tor": security.get('tor', False)
            }
        else:
            return {"error": data.get('message', 'Invalid response from VPNAPI.io'), "vpn": False, "proxy": False, "tor": False}

    except requests.exceptions.RequestException as e:
        print(f"VPNAPI.io check failed: {e}")
        return {"error": "Could not connect to VPNAPI.io.", "vpn": False, "proxy": False, "tor": False}