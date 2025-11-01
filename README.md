# SafeIPCheck - Ultimate Version

SafeIPCheck is an all-in-one Flask web application that provides a professional-grade analysis of your network's security, performance, stability, and privacy.

## Features
* **IP Information:** Detects your public IP, ISP, organization, and full geolocation (city, country).
* **Geolocation Map:** Displays your IP's approximate location on an interactive map.
* **IP Reputation:** Checks the AbuseIPDB database for any abuse reports.
* **Anonymity Check:** Detects if you are using a VPN, Proxy, or Tor node.
* **Performance Test:** Measures your download speed, upload speed, and ping.
* **Live Stability Monitor:** Runs a 30-second live test to chart your ping, jitter, and speed fluctuations.
* **Smart App Advisor:** Recommends which apps (like Banking, Fiverr, or 4K Streaming) can run on your connection, based on both speed and security.
* **Security Port Scanner:** Scans your public IP for common open ports (like RDP or FTP) that could be a security risk.
* **Privacy Leak Detector:** Checks for WebRTC leaks that can expose your real IP even when using a VPN.
* **Historical Performance Log:** Automatically saves all test results to a local database and charts your performance over the last 7 days.
* **PDF Report:** Generates a downloadable PDF summary of your report.
* **Dark Mode:** Includes a theme toggle for light and dark modes.

## 🚀 Installation & Setup

### 1. Create Project Folder
Create a folder named `safeipcheck` and place all the provided files into their correct sub-folders (`templates/`, `static/js/`, `utils/`, etc.).

### 2. Create a Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate