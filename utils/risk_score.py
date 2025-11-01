def calculate_risk(abuse_score, vpn_proxy_info, speed_info):
    """
    Calculates a risk score (0-100) based on analysis results
    and provides recommendations.
    """
    
    # Extract values, providing defaults if keys are missing
    vpn_detected = vpn_proxy_info.get('vpn', False)
    proxy_detected = vpn_proxy_info.get('proxy', False)
    tor_detected = vpn_proxy_info.get('tor', False)
    is_anonymous = vpn_detected or proxy_detected or tor_detected
    
    download = speed_info.get('download', 0)
    upload = speed_info.get('upload', 0)
    
    score = 0
    
    # 1. Abuse Score (50% weight)
    # An abuse score of 100 adds 50 points to risk
    score += abuse_score * 0.5
    
    # 2. VPN/Proxy/Tor Detection
    # Using an anonymizer adds 20 points
    if is_anonymous:
        score += 20
        
    # 3. Slow Speed Penalties
    # Very slow speeds can be indicative of a poor/congested proxy
    if download < 2.0:
        score += 10
        
    if upload < 1.0:
        score += 10
        
    # Ensure score is between 0 and 100
    final_score = max(0, min(score, 100))
    
    level = get_risk_level(final_score)
    recommendations = get_recommendations(final_score, is_anonymous, abuse_score)
    
    return {
        "score": int(final_score),
        "level": level,
        "recommendations": recommendations
    }

def get_risk_level(score):
    """Classifies the score into a human-readable level."""
    if score <= 30:
        return "Safe ✅"
    if score <= 60:
        return "Moderate ⚠️"
    return "High Risk 🔴"

def get_recommendations(score, is_anonymous, abuse_score):
    """Generates a list of recommendations."""
    recs = []
    
    if score <= 30:
        recs.append("Your connection appears secure and clean. No immediate action needed.")
    
    if is_anonymous:
        recs.append("You are using an anonymizing service (VPN, Proxy, or Tor). While this protects your privacy, be aware that some sites may block this traffic.")
    else:
        recs.append("Your public IP is visible. For enhanced privacy, consider using a reputable VPN service.")
        
    if abuse_score > 50:
        recs.append("Your IP has a high abuse score, indicating it has been reported for malicious activity. If this is your home IP, run a malware scan and secure your network.")
    elif abuse_score > 0:
        recs.append("Your IP has been reported for abuse. Monitor your network for suspicious activity.")

    if score > 60:
        recs.append("Your connection has multiple high-risk factors. Review all security warnings.")
        
    return recs