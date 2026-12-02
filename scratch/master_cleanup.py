import os
import shutil
import paramiko
import stat

# --- LOCAL CLEANUP CONFIG ---
LOCAL_ROOT = r"c:\Users\USER\Desktop\BOT-SVSU"
FOLDERS_TO_DELETE = [
    "ADMIN_BACKEND",
    "ADMIN_FRONTEND",
    "BOT_FRONTEND",
    "CRAWLER",
    "CRAWLER_MULTIAgent",
    "ai-calling-agent",
    "__pycache__"
]
FILES_TO_DELETE_IN_ROOT = [
    "api_server.py",
    "chatbot_engine.py",
    "ingest.py",
    "rebuild_knowledge_store.py",
    "generate_official_admission_catalog.py"
]

# --- REMOTE CLEANUP CONFIG ---
SERVERS = [
    {"ip": "4.150.186.240", "user": "svsuuser", "pwd": "svsuindia@2026"},
]
REMOTE_DIR = "/home/svsuuser/svsu-intelligent"

def remove_readonly(func, path, excinfo):
    os.chmod(path, stat.S_IWRITE)
    func(path)

def local_cleanup():
    print("=== STARTING LOCAL CLEANUP ===")
    scripts_dir = os.path.join(LOCAL_ROOT, "BOT_BACKEND", "scripts")
    if not os.path.exists(scripts_dir):
        os.makedirs(scripts_dir)

    utility_scripts = [
        "add_phd_programs.py", "build_admission_db.py", "build_unified_knowledge.py",
        "create_catalog.py", "create_program_catalog.py", "sync_indexes.py",
        "sync_svsu_pdf_program_data.py", "update_knowledge.py"
    ]
    for script in utility_scripts:
        src = os.path.join(LOCAL_ROOT, script)
        dst = os.path.join(scripts_dir, script)
        if os.path.exists(src):
            try:
                shutil.move(src, dst)
                print(f"Moved {script} to scripts/")
            except: pass

    for folder in FOLDERS_TO_DELETE:
        path = os.path.join(LOCAL_ROOT, folder)
        if os.path.exists(path):
            try:
                shutil.rmtree(path, onerror=remove_readonly)
                print(f"Deleted folder: {folder}")
            except Exception as e:
                print(f"Error deleting folder {folder}: {e}")

    for file in FILES_TO_DELETE_IN_ROOT:
        path = os.path.join(LOCAL_ROOT, file)
        if os.path.exists(path):
            try:
                os.remove(path)
                print(f"Deleted file: {file}")
            except: pass

    bb_path = os.path.join(LOCAL_ROOT, "BOT_BACKEND")
    for f in ["ingest_deep.py", "ingest_fast.py"]:
        p = os.path.join(bb_path, f)
        if os.path.exists(p):
            try:
                os.remove(p)
                print(f"Deleted old ingest script: {f}")
            except: pass

    print("✅ LOCAL CLEANUP COMPLETE!")

def remote_cleanup():
    for server in SERVERS:
        ip = server["ip"]
        print(f"\n=== STARTING REMOTE CLEANUP ON {ip} ===")
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            ssh.connect(ip, username=server["user"], password=server["pwd"], timeout=8)
            ssh.exec_command("fuser -k 8000/tcp 2>/dev/null; pkill -9 -f 'uvicorn' 2>/dev/null")
            
            print("  Deleting redundant folders...")
            for folder in FOLDERS_TO_DELETE + ["agentic_system_OLD_BACKUP", "agentic_system_old"]:
                ssh.exec_command(f"rm -rf {REMOTE_DIR}/{folder}")
            
            print("  Deleting root-level duplicates...")
            for file in FILES_TO_DELETE_IN_ROOT + ["api_server_OLD_BACKUP.py", "api_server_old.py"]:
                ssh.exec_command(f"rm -f {REMOTE_DIR}/{file}")
            
            print("  Cleaning up BOT_BACKEND internals...")
            ssh.exec_command(f"rm -f {REMOTE_DIR}/BOT_BACKEND/ingest_deep.py {REMOTE_DIR}/BOT_BACKEND/ingest_fast.py")
            ssh.exec_command(f"rm -f {REMOTE_DIR}/BOT_BACKEND/*.log")
            ssh.exec_command(f"rm -rf {REMOTE_DIR}/BOT_BACKEND/__pycache__")
            
            print("  Restarting server...")
            start_cmd = f"cd {REMOTE_DIR} && export PYTHONPATH={REMOTE_DIR}/BOT_BACKEND:{REMOTE_DIR} && nohup ./venv/bin/python3 -m uvicorn BOT_BACKEND.api_server:app --host 0.0.0.0 --port 8000 > server.log 2>&1 &"
            ssh.exec_command(start_cmd)
            
            print(f"✅ REMOTE CLEANUP COMPLETE on {ip}!")
            ssh.close()
        except Exception as e:
            print(f"Error on {ip}: {e}")

if __name__ == "__main__":
    local_cleanup()
    remote_cleanup()
