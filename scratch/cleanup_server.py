import paramiko

SERVERS = [
    {"ip": "4.150.186.240", "user": "svsuuser", "pwd": "svsuindia@2026"},
]
REMOTE_DIR = "/home/svsuuser/svsu-intelligent"

def fix_startup():
    for server in SERVERS:
        ip = server["ip"]
        print(f"\n=== FIXING STARTUP ON {ip} ===")
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            ssh.connect(ip, username=server["user"], password=server["pwd"], timeout=8)
            
            # 1. Kill everything
            print("  Killing old server processes...")
            ssh.exec_command("fuser -k 8000/tcp 2>/dev/null; pkill -9 -f 'uvicorn' 2>/dev/null; pkill -9 -f 'api_server' 2>/dev/null")
            time.sleep(2)
            
            # 2. Start new server with BOT_BACKEND in PYTHONPATH
            print("  Starting new server with correct PYTHONPATH...")
            start_cmd = f"cd {REMOTE_DIR} && export PYTHONPATH=$PYTHONPATH:{REMOTE_DIR}/BOT_BACKEND && nohup ./venv/bin/python3 -m uvicorn api_server:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &"
            # Note: Since api_server.py is now inside BOT_BACKEND, and I added BOT_BACKEND to PYTHONPATH,
            # I can just run it as 'api_server:app' if uvicorn is inside the directory, OR I can stay in ROOT
            # and run 'BOT_BACKEND.api_server:app'.
            # Let's stay in ROOT and use 'BOT_BACKEND.api_server:app' but also add ROOT to PYTHONPATH.
            
            start_cmd = f"cd {REMOTE_DIR} && export PYTHONPATH={REMOTE_DIR}/BOT_BACKEND:{REMOTE_DIR} && nohup ./venv/bin/python3 -m uvicorn BOT_BACKEND.api_server:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &"
            
            ssh.exec_command(start_cmd)
            print("  ✅ Startup FIX COMPLETE!")
            ssh.close()
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    import time
    fix_startup()
