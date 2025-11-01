import time
import speedtest
import math
import gevent
from collections import deque

def run_stability_test(socketio, sid, on_finish_callback=None): # <-- MODIFIED
    """
    Runs a 30-second stability test, emitting updates to the client.
    """
    print(f"Starting stability test for SID: {sid}")
    
    test_duration_sec = 30
    check_interval_sec = 3
    num_checks = test_duration_sec // check_interval_sec
    
    ping_history = deque(maxlen=num_checks)
    jitter_history = deque(maxlen=num_checks)
    download_history = deque(maxlen=num_checks)
    upload_history = deque(maxlen=num_checks)
    stability_score_history = deque(maxlen=num_checks) # <-- NEW

    try:
        st = speedtest.Speedtest(secure=True)
        st.get_best_server() 
        print(f"Using server: {st.results.server['host']} for stability test.")

        for i in range(1, num_checks + 1):
            start_time = time.time()
            
            # --- 1. Ping & Jitter ---
            pings = []
            for _ in range(3):
                st.get_best_server()
                pings.append(st.results.ping)
                gevent.sleep(0.1) 
                
            current_ping = sum(pings) / len(pings)
            jitters = [abs(pings[j] - pings[j+1]) for j in range(len(pings) - 1)]
            current_jitter = sum(jitters) / len(jitters) if jitters else 0

            # --- 2. Download ---
            st.download(threads=1) 
            current_download = st.results.download / 1_000_000

            # --- 3. Upload ---
            st.upload(threads=1)
            current_upload = st.results.upload / 1_000_000
            
            # --- Update History ---
            ping_history.append(current_ping)
            jitter_history.append(current_jitter)
            download_history.append(current_download)
            upload_history.append(current_upload)

            # --- Calculate Live Stability ---
            avg_jitter = sum(jitter_history) / len(jitter_history)
            avg_download = sum(download_history) / len(download_history)
            download_variance = sum([(d - avg_download) ** 2 for d in download_history]) / len(download_history)
            
            score = 100
            score -= (avg_jitter * 2.0)
            score -= (download_variance * 1.5)
            stability_score = max(0, min(100, int(score)))
            stability_score_history.append(stability_score) # <-- NEW

            # --- Emit Update ---
            progress = int((i / num_checks) * 100)
            socketio.emit('monitor_update', {
                'ping': round(current_ping, 2),
                'jitter': round(current_jitter, 2),
                'download': round(current_download, 2),
                'upload': round(current_upload, 2),
                'stability_score': stability_score,
                'progress': progress,
            }, to=sid)
            
            elapsed = time.time() - start_time
            if elapsed < check_interval_sec:
                gevent.sleep(check_interval_sec - elapsed)
        
        # --- Test Finished ---
        print(f"Stability test finished for SID: {sid}")
        
        # Calculate final averages
        final_avg_ping = sum(ping_history) / len(ping_history)
        final_avg_download = sum(download_history) / len(download_history)
        final_avg_upload = sum(upload_history) / len(upload_history)
        final_avg_jitter = sum(jitter_history) / len(jitter_history) # <-- NEW
        final_stability_score = sum(stability_score_history) / len(stability_score_history) # <-- NEW
        
        socketio.emit('monitor_finished', {
            'ping': round(final_avg_ping, 2),
            'download': round(final_avg_download, 2),
            'upload': round(final_avg_upload, 2)
        }, to=sid)
        
        # --- NEW: Run the callback to save to DB ---
        if on_finish_callback:
            on_finish_callback(
                round(final_avg_ping, 2), 
                round(final_avg_jitter, 2), 
                int(final_stability_score)
            )

    except Exception as e:
        print(f"Stability test failed in stability_monitor.py: {e}")
        socketio.emit('monitor_error', {'error': str(e)}, to=sid)