import socket
from concurrent.futures import ThreadPoolExecutor

# Common ports to check.
# (Name, Port)
COMMON_PORTS = [
    ("FTP", 21),
    ("SSH", 22),
    ("Telnet", 23),
    ("SMTP", 25),
    ("HTTP", 80),
    ("POP3", 110),
    ("HTTPS", 443),
    ("SMB", 445),
    ("MySQL", 3306),
    ("RDP", 3389),
    ("PostgreSQL", 5432),
]

def check_port(ip, port, timeout=1.0):
    """
    Checks a single port on a given IP.
    Returns (port_number, port_name, is_open)
    """
    port_name = dict(COMMON_PORTS).get(port, "Unknown")
    
    try:
        # Create a new socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            # Try to connect
            s.connect((ip, port))
            # If connect succeeds, the port is open
            return (port, port_name, True)
    except (socket.timeout, socket.error):
        # If connect fails or times out, it's closed
        return (port, port_name, False)

def scan_ports(public_ip):
    """
    Scans a list of common ports on the user's public IP using threads.
    """
    results = []
    ports_to_scan = [port[1] for port in COMMON_PORTS]

    # Use a ThreadPoolExecutor to check ports in parallel
    # This makes it much faster
    with ThreadPoolExecutor(max_workers=10) as executor:
        # Create a list of future tasks
        futures = [executor.submit(check_port, public_ip, port) for port in ports_to_scan]
        
        for future in futures:
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"Error in port scan thread: {e}")
                
    # Sort results by port number
    results.sort(key=lambda x: x[0])
    
    # Format the results into a list of dictionaries
    formatted_results = []
    for port, name, is_open in results:
        formatted_results.append({
            "port": port,
            "name": name,
            "status": "Open" if is_open else "Closed"
        })
        
    return formatted_results
