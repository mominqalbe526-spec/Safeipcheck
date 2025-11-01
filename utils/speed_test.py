import speedtest
import math

def run_speed_test():
    """
    Runs a network speed test (download, upload, ping) using speedtest-cli.
    """
    try:
        # --- FIX ---
        # Removed the 'proxy=None' argument which caused the crash.
        st = speedtest.Speedtest(secure=True)
        # -----------
        
        # Get best server based on ping
        st.get_best_server() 
        
        # Perform download and upload tests
        st.download()
        st.upload()
        
        results = st.results.dict()
        
        # Convert bits per second to megabits per second
        download_mbps = results['download'] / 1_000_000
        upload_mbps = results['upload'] / 1_000_000
        ping_ms = results['ping']
        
        return {
            "download": download_mbps,
            "upload": upload_mbps,
            "ping": ping_ms
        }
        
    except Exception as e:
        # Print the specific error to the console for debugging
        print(f"Speed test failed in speed_test.py: {e}") 
        
        # Return 0s if speed test fails
        return {"error": "Speed test failed to run.", "download": 0, "upload": 0, "ping": 0}