import os
import io
# --- GEVENT CHANGES ---
from gevent import monkey
monkey.patch_all()  # <--- GEVENT'S MONKEY PATCH
# ----------------------

from flask import (
    Flask, render_template, jsonify, session, send_file, redirect, url_for, request
)
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv

# Import utility modules
from utils import (
    ip_lookup, reputation_check, vpn_check, speed_test, 
    risk_score, pdf_report, stability_monitor, app_advisor,
    database, port_scanner
)

load_dotenv()
async_mode = "gevent"

app = Flask(__name__)
app.secret_key = os.urandom(24) 
# You should set a permanent SECRET_KEY in Render's environment variables
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', os.urandom(24))

socketio = SocketIO(app, async_mode=async_mode)

# --- DATABASE INIT ---
with app.app_context():
    database.init_db()
# ---------------------

@app.route('/')
def index():
    """Serves the landing page."""
    return render_template('index.html')

@app.route('/analysis_page')
def analysis_page():
    """Serves the main results dashboard page."""
    return render_template('result.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Runs all security and network checks.
    """
    try:
        results = {}
        
        # 1. Get IP Information
        results['ip_info'] = ip_lookup.get_ip_info()
        public_ip = results['ip_info'].get('ip')
        if not public_ip:
            raise Exception(results['ip_info'].get('error', 'Could not fetch public IP.'))

        # 2. Check IP Reputation
        results['reputation'] = reputation_check.check_ip_reputation(public_ip)
        
        # 3. Check for VPN/Proxy/Tor
        results['vpn_proxy'] = vpn_check.check_vpn_proxy(public_ip)
        
        # 4. Run Speed Test
        results['speed'] = speed_test.run_speed_test()
        
        # 5. Calculate Risk Score
        results['risk'] = risk_score.calculate_risk(
            results['reputation'].get('abuseConfidenceScore', 0),
            results['vpn_proxy'],
            results['speed']
        )
        
        # CRITICAL: Store full results in session
        session['report_data'] = results
        
        # --- NEW: Save result to database ---
        database.save_speed_result(results['ip_info'], results['speed'])
        
        return jsonify(results)

    except Exception as e:
        app.logger.error(f"Analysis failed: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/report')
def download_report():
    """Generates and serves the main PDF report."""
    data = session.get('report_data')
    if not data:
        return redirect(url_for('index'))
    try:
        pdf_buffer = pdf_report.generate_pdf_report(data)
        pdf_buffer.seek(0)
        return send_file(
            pdf_buffer, as_attachment=True,
            download_name='SafeIPCheck_Report.pdf', mimetype='application/pdf'
        )
    except Exception as e:
        app.logger.error(f"PDF generation failed: {e}")
        return "Error generating PDF report.", 500

# --- UPDATED FEATURES ---

@app.route('/stability')
def stability():
    """Serves the stability monitor dashboard."""
    return render_template('stability.html')

@socketio.on('start_monitor')
def handle_start_monitor():
    """Handles the start monitor event from the client."""
    sid = request.sid
    print(f"Client connected and started monitor: {sid}")
    
    def on_finish_callback(ping, jitter, score):
        database.save_stability_result(ping, jitter, score)
        print("Stability result saved to database.")

    socketio.start_background_task(
        stability_monitor.run_stability_test, 
        socketio, 
        sid,
        on_finish_callback
    )

@app.route('/advisor', methods=['POST'])
def advisor():
    """Analyzes final network stats AND session security data."""
    performance_data = request.get_json()
    if not performance_data:
        return jsonify({"error": "Invalid performance data"}), 400

    security_data = session.get('report_data')
    if not security_data:
        return jsonify({"error": "No security report found. Please run a main analysis first from the home page."}), 400

    compatibility_results = app_advisor.get_app_compatibility(
        performance_data, 
        security_data
    )
    
    # --- NEW: Store data for the PDF report ---
    session['stability_report_data'] = {
        'performance': performance_data,
        'advisor': compatibility_results,
        'ip_info': security_data.get('ip_info', {}) # Grab IP info too
    }
    # ----------------------------------------
    
    return jsonify(compatibility_results)

# --- NEW FEATURES (History & Port Scan) ---

@app.route('/history')
def history():
    """Serves the history dashboard."""
    return render_template('history.html')

@app.route('/history_data')
def history_data():
    """Provides history data as JSON for the chart."""
    data = database.get_history_data(days=7)
    return jsonify(data)

@app.route('/scan_ports', methods=['POST'])
def scan_ports_route():
    """
    Runs the port scanner on the user's IP.
    """
    data = session.get('report_data')
    if not data or 'ip_info' not in data:
        return jsonify({"error": "No IP data found. Please run a main analysis first."}), 400
    
    public_ip = data['ip_info'].get('ip')
    if not public_ip:
        return jsonify({"error": "Could not find IP address."}), 400

    try:
        results = port_scanner.scan_ports(public_ip)
        return jsonify(results)
    except Exception as e:
        app.logger.error(f"Port scan failed: {e}")
        return jsonify({"error": str(e)}), 500

# --- NEW: STABILITY PDF REPORT ROUTE ---
@app.route('/stability_report')
def download_stability_report():
    """Generates and serves the Stability PDF report."""
    data = session.get('stability_report_data')
    
    if not data:
        return redirect(url_for('stability')) # Go back to stability page

    try:
        # Call the new PDF function
        pdf_buffer = pdf_report.generate_stability_pdf_report(data)
        pdf_buffer.seek(0)
        
        return send_file(
            pdf_buffer,
            as_attachment=True,
            download_name='SafeIPCheck_Stability_Report.pdf',
            mimetype='application/pdf'
        )
    except Exception as e:
        app.logger.error(f"Stability PDF generation failed: {e}")
        return "Error generating stability PDF report.", 500
# -------------------------------------------

if __name__ == '__main__':
    # --- CRITICAL CHANGE ---
    # Get port from environment variable for Render, default to 5000 for local
    port = int(os.environ.get("PORT", 5000))
    # Run in production mode (debug=False)
    print(f"Starting SafeIPCheck on http://0.0.0.0:{port}")
    socketio.run(app, debug=False, host='0.0.0.0', port=port)
    # ---------------------