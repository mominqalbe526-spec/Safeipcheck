# Predefined network requirements for various popular applications
APPS_REQUIREMENTS = {
    "Secure Banking & Finance": {
        "download": 1, "upload": 0.5, "ping": 500,
        "security_check": True  # Flag for a special security check
    },
    "Freelance Platforms (Fiverr, Upwork)": {
        "download": 10, "upload": 5, "ping": 100
    },
    "4K Streaming (Netflix, YouTube)": {
        "download": 25, "upload": 2, "ping": 80
    },
    "HD Streaming (1080p)": {
        "download": 5, "upload": 0.5, "ping": 100
    },
    "Video Call (Zoom, Google Meet)": {
        "download": 3, "upload": 1, "ping": 75
    },
    "Competitive Online Gaming": {
        "download": 5, "upload": 1, "ping": 40
    },
    "Large File Upload (YouTube, Drive)": {
        "download": 2, "upload": 10, "ping": 150
    },
}

def get_app_compatibility(performance_data, security_data):
    """
    Analyzes network stats against app requirements.
    
    Args:
        performance_data (dict): {'download', 'upload', 'ping'}
        security_data (dict): The full session report containing 
                              {'reputation', 'vpn_proxy'}
    """
    results = {}
    
    # Extract performance data
    download = performance_data.get('download', 0)
    upload = performance_data.get('upload', 0)
    ping = performance_data.get('ping', 999)
    
    # Extract security data
    reputation_score = security_data.get('reputation', {}).get('abuseConfidenceScore', 0)
    vpn_info = security_data.get('vpn_proxy', {})
    is_anonymous = (vpn_info.get('vpn') or 
                    vpn_info.get('proxy') or 
                    vpn_info.get('tor'))

    for name, req in APPS_REQUIREMENTS.items():
        
        # --- 1. SPECIAL SECURITY CHECK (for Banking) ---
        if req.get("security_check"):
            if is_anonymous:
                results[name] = {
                    "status": "❌ High Risk", 
                    "comment": "Not recommended. Your connection is anonymized (VPN/Proxy/Tor). Use a trusted, direct network for financial transactions."
                }
                continue  # Skip performance check
            if reputation_score > 20:
                results[name] = {
                    "status": "❌ High Risk", 
                    "comment": f"Not recommended. Your IP has an abuse score of {reputation_score}. Secure your network before accessing financial data."
                }
                continue  # Skip performance check
            # If security checks pass, fall through to performance check

        # --- 2. STANDARD PERFORMANCE CHECK ---
        is_smooth = (download >= req["download"] and 
                     upload >= req["upload"] and 
                     ping <= req["ping"])
        
        is_laggy = (download >= req["download"] * 0.8 and
                    upload >= req["upload"] * 0.8 and
                    ping <= req["ping"] * 1.2)

        if is_smooth:
            results[name] = {
                "status": "✅ Recommended", 
                "comment": "Your connection is ideal for this activity."
            }
        elif is_laggy:
            results[name] = {
                "status": "⚠️ Possible Lag", 
                "comment": "Performance may be inconsistent. You meet the basic requirements."
            }
        else:
            # Check for specific bottlenecks
            if download < req["download"]:
                comment = f"Requires at least {req['download']} Mbps download."
            elif upload < req["upload"]:
                comment = f"Requires at least {req['upload']} Mbps upload."
            elif ping > req["ping"]:
                comment = f"Requires ping below {req['ping']} ms."
            else:
                comment = "Your connection does not meet the minimum requirements."
                
            results[name] = {
                "status": "❌ Not Recommended", 
                "comment": comment
            }
            
    return results