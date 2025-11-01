import sqlite3
import time
from contextlib import contextmanager
import os # <-- IMPORT OS

# --- CRITICAL CHANGE ---
# Render's "Disks" are mounted at '/data'
# We change the DB_FILE path to save it there.
DATA_DIR = os.environ.get('RENDER_DISK_PATH', '.') # Use /data on Render, or current folder locally
DB_FILE = os.path.join(DATA_DIR, 'safeipcheck.db')
# ---------------------

@contextmanager
def get_db_connection():
    """Context manager for a database connection."""
    conn = None
    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(DB_FILE), exist_ok=True) 
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row
        yield conn
    finally:
        if conn:
            conn.close()

def init_db():
    """Initializes the database and creates tables if they don't exist."""
    print(f"Initializing database at: {DB_FILE}") # Good for debugging
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Create table for main speed test results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS speed_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp INTEGER NOT NULL,
                ip_address TEXT,
                isp TEXT,
                download REAL,
                upload REAL,
                ping REAL
            )
        ''')
        
        # Create table for stability test results
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stability_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp INTEGER NOT NULL,
                avg_ping REAL,
                avg_jitter REAL,
                stability_score REAL
            )
        ''')
        conn.commit()
    print("Database initialized successfully.")

def save_speed_result(ip_info, speed_info):
    """Saves a main speed test result to the database."""
    try:
        with get_db_connection() as conn:
            conn.execute(
                '''INSERT INTO speed_history 
                   (timestamp, ip_address, isp, download, upload, ping)
                   VALUES (?, ?, ?, ?, ?, ?)''',
                (
                    int(time.time()),
                    ip_info.get('ip', 'N/A'),
                    ip_info.get('isp', 'N/A'),
                    speed_info.get('download', 0),
                    speed_info.get('upload', 0),
                    speed_info.get('ping', 0)
                )
            )
            conn.commit()
    except Exception as e:
        print(f"Error saving speed result to DB: {e}")

def save_stability_result(avg_ping, avg_jitter, stability_score):
    """Saves a stability test result to the database."""
    try:
        with get_db_connection() as conn:
            conn.execute(
                '''INSERT INTO stability_history
                   (timestamp, avg_ping, avg_jitter, stability_score)
                   VALUES (?, ?, ?, ?)''',
                (
                    int(time.time()),
                    avg_ping,
                    avg_jitter,
                    stability_score
                )
            )
            conn.commit()
    except Exception as e:
        print(f"Error saving stability result to DB: {e}")

def get_history_data(days=7):
    """Fetches combined history data for the last X days."""
    try:
        cutoff_time = int(time.time()) - (days * 24 * 60 * 60)
        
        with get_db_connection() as conn:
            speed_data = conn.execute(
                "SELECT * FROM speed_history WHERE timestamp >= ? ORDER BY timestamp ASC",
                (cutoff_time,)
            ).fetchall()
            
            stability_data = conn.execute(
                "SELECT * FROM stability_history WHERE timestamp >= ? ORDER BY timestamp ASC",
                (cutoff_time,)
            ).fetchall()
            
            # Convert to list of dicts
            return {
                "speed": [dict(row) for row in speed_data],
                "stability": [dict(row) for row in stability_data]
            }
    except Exception as e:
        print(f"Error fetching history data: {e}")
        return {"speed": [], "stability": []}