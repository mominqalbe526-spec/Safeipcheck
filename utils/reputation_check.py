import os
import requests

def check_ip_reputation(ip_address):
    """
    Checks the IP reputation using the AbuseIPDB API.
    Bypasses any system proxies.
    """
    api_key = os.environ.get('ABUSEIPDB_KEY')
    if not api_key:
        print("AbuseIPDB API key not found.")
        return {"error": "AbuseIPDB API key not configured.", "abuseConfidenceScore": 0}

    url = 'https://api.abuseipdb.com/api/v2/check'
    
    headers = {
        'Accept': 'application/json',
        'Key': api_key
    }
    
    params = {
        'ipAddress': ip_address,
        'maxAgeInDays': '90'
    }
    
    try:
        response = requests.get(
            url, 
            headers=headers, 
            params=params, 
            timeout=5,
            proxies=None  # <--- Proxy Fix
        )
        response.raise_for_status()
        
        data = response.json().get('data', {})
        
        return {
            "abuseConfidenceScore": data.get('abuseConfidenceScore', 0),
            "totalReports": data.get('totalReports', 0),
            "lastReportedAt": data.get('lastReportedAt')
        }
        
    except requests.exceptions.RequestException as e:
        print(f"AbuseIPDB check failed: {e}")
        return {"error": "Could not connect to AbuseIPDB.", "abuseConfidenceScore": 0}