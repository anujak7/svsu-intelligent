import paramiko
import time

SERVERS = [
    {"ip": "4.150.186.240", "user": "svsuuser", "pwd": "svsuindia@2026"},
]
REMOTE_DIR = "/home/svsuuser/svsu-intelligent"

def force_restart():
    for server in SERVERS:
        ip = server["ip"]
        print(f"\n=== FORCE RESTARTING ON {ip} ===")
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            ssh.connect(ip, username=server["user"], password=server["pwd"], timeout=8)
            
            # Aggressive kill
            print("  Killing all port 8000 processes...")
            ssh.exec_command("sudo fuser -k 8000/tcp || fuser -k 8000/tcp")
            ssh.exec_command("pkill -9 -f uvicorn")
            ssh.exec_command("pkill -9 -f api_server")
            time.sleep(5)
            
            # Double check if port is free
            _, out, _ = ssh.exec_command("netstat -tuln | grep :8000")
            if out.read().decode():
                print("   Port 8000 still in use! Retrying kill...")
                ssh.exec_command("fuser -k 8000/tcp")
                time.sleep(3)
            
            # Start new server
            print("  Starting new server with correct environment...")
            start_cmd = f"cd {REMOTE_DIR} && export PYTHONPATH={REMOTE_DIR}/BOT_BACKEND:{REMOTE_DIR} && nohup ./venv/bin/python3 -m uvicorn BOT_BACKEND.api_server:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &"
            ssh.exec_command(start_cmd)
            time.sleep(5)
            
            # Final check
            _, out, _ = ssh.exec_command("ps aux | grep uvicorn | grep -v grep")
            running = out.read().decode().strip()
            if running:
                print(f"  ✅ Server restarted successfully! PID: {running.split()[1]}")
            else:
                print("  ❌ Server failed to start. Check server.log")
            
            ssh.close()
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    force_restart()
