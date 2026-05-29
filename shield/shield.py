import os
import sys
import json
import time
import sqlite3
import hashlib
import subprocess
import threading
from datetime import datetime

# Reconfigure stdout/stderr to avoid crash on encoding issues (e.g. CP950/CP1252)
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(errors='replace')
    except Exception:
        pass

# ANSI colors for beautiful terminal output
COLOR_RESET = "\033[0m"
COLOR_BOLD = "\033[1m"
COLOR_RED = "\033[31m"
COLOR_GREEN = "\033[32m"
COLOR_YELLOW = "\033[33m"
COLOR_BLUE = "\033[34m"
COLOR_CYAN = "\033[36m"

def log_info(msg):
    print(f"{COLOR_BLUE}[SHIELD]{COLOR_RESET} {msg}")

def log_warn(msg):
    print(f"{COLOR_YELLOW}[SHIELD] [!] {msg}{COLOR_RESET}")

def log_error(msg):
    print(f"{COLOR_RED}[SHIELD] [X] {msg}{COLOR_RESET}")

def load_config():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "shield_config.json")
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log_warn(f"Error loading config: {e}. Using defaults.")
    
    # Defaults if config is missing or invalid
    return {
        "loop_check": {
            "enabled": True,
            "max_executions": 3,
            "window_seconds": 60,
            "check_similarity": True
        },
        "consecutive_failures": {
            "enabled": True,
            "max_failures": 5
        },
        "output_limit": {
            "enabled": True,
            "max_characters": 100000,
            "keep_head_chars": 20000,
            "keep_tail_chars": 20000
        },
        "timeout": {
            "enabled": True,
            "default_timeout_seconds": 30
        },
        "ignored_commands": [
            "shield", "git status", "git branch", "git log", "dir", "ls", "ps"
        ]
    }

def init_db():
    db_dir = os.path.expanduser("~/.agent_shield")
    os.makedirs(db_dir, exist_ok=True)
    db_path = os.path.join(db_dir, "history.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cwd TEXT,
            command TEXT,
            timestamp REAL,
            exit_code INTEGER,
            output_size INTEGER,
            output_hash TEXT,
            blocked INTEGER,
            saved_tokens INTEGER
        )
    """)
    conn.commit()
    return conn, db_path

class OutputBuffer:
    """Buffers stream output and dynamically truncates middle if limit exceeded."""
    def __init__(self, dest_stream, keep_head, keep_tail):
        self.dest_stream = dest_stream
        self.keep_head = keep_head
        self.keep_tail = keep_tail
        self.buffer = []
        self.total_len = 0
        self.truncated = False
        self.printed_warning = False
        self.lock = threading.Lock()

    def write(self, text):
        with self.lock:
            self.buffer.append(text)
            self.total_len += len(text)
            
            # Print head characters in real-time
            if self.total_len <= self.keep_head:
                self.dest_stream.write(text)
                self.dest_stream.flush()
            else:
                self.truncated = True
                if not self.printed_warning:
                    self.dest_stream.write(
                        f"\n\n{COLOR_YELLOW}[!] [AGENT-TOKEN-SHIELD] Output limit reached. Truncating middle section to save tokens...{COLOR_RESET}\n\n"
                    )
                    self.dest_stream.flush()
                    self.printed_warning = True

    def finalize(self):
        with self.lock:
            if self.truncated:
                full_text = "".join(self.buffer)
                # Extract the tail section
                tail_start = max(self.keep_head, len(full_text) - self.keep_tail)
                tail_text = full_text[tail_start:]
                
                self.dest_stream.write(
                    f"\n{COLOR_CYAN}... [TRUNCATED {len(full_text) - self.keep_head - len(tail_text)} CHARACTERS] ...{COLOR_RESET}\n\n"
                )
                self.dest_stream.write(tail_text)
                self.dest_stream.write(
                    f"\n\n{COLOR_GREEN}[!] [AGENT-TOKEN-SHIELD] Truncation completed. Total raw output: {len(full_text)} characters.{COLOR_RESET}\n"
                )
                self.dest_stream.flush()
            return "".join(self.buffer)

def stream_and_capture(cmd_args, keep_head, keep_tail, timeout_seconds=None):
    """Executes a command, streams stdout/stderr, handles timeouts, and captures full output."""
    p = subprocess.Popen(
        cmd_args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        shell=True,
        encoding='utf-8',
        errors='replace'
    )
    
    stdout_buf = OutputBuffer(sys.stdout, keep_head, keep_tail)
    stderr_buf = OutputBuffer(sys.stderr, keep_head, keep_tail)
    
    def read_stream(stream, buffer_obj):
        try:
            for line in iter(stream.readline, ''):
                buffer_obj.write(line)
        except Exception:
            pass
        finally:
            stream.close()
            
    t1 = threading.Thread(target=read_stream, args=(p.stdout, stdout_buf))
    t2 = threading.Thread(target=read_stream, args=(p.stderr, stderr_buf))
    
    t1.start()
    t2.start()
    
    try:
        p.wait(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        # Force terminate process tree
        if os.name == 'nt':
            subprocess.run(f"taskkill /F /T /PID {p.pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            p.kill()
        t1.join(timeout=1.0)
        t2.join(timeout=1.0)
        raise TimeoutError(f"Command execution timed out after {timeout_seconds} seconds.")
        
    t1.join()
    t2.join()
    
    full_stdout = stdout_buf.finalize()
    full_stderr = stderr_buf.finalize()
    
    return p.returncode, full_stdout, full_stderr

def is_ignored(command, ignored_list):
    """Checks if a command is whitelisted."""
    cmd_lower = command.lower().strip()
    for ignored in ignored_list:
        if cmd_lower.startswith(ignored.lower()):
            return True
    return False

def calculate_sha256(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()

def check_circuit_breaker(conn, cwd, command, config):
    """Runs rules checks to see if circuit breaker should trip."""
    loop_cfg = config.get("loop_check", {})
    if not loop_cfg.get("enabled", True):
        return False, None

    max_execs = loop_cfg.get("max_executions", 3)
    window = loop_cfg.get("window_seconds", 60)
    check_sim = loop_cfg.get("check_similarity", True)
    
    cursor = conn.cursor()
    cutoff_time = time.time() - window
    
    # Query matching non-blocked executions in the same directory
    cursor.execute("""
        SELECT exit_code, output_size, output_hash, timestamp 
        FROM commands 
        WHERE cwd = ? AND command = ? AND timestamp > ? AND blocked = 0
        ORDER BY timestamp DESC
    """, (cwd, command, cutoff_time))
    
    history = cursor.fetchall()
    
    # If the execution count exceeds limits
    if len(history) >= max_execs:
        if not check_sim:
            # Simple loop count trip
            return True, f"Command run {len(history)} times in the last {window} seconds."
            
        # Check similarity (e.g., all failed or outputs are identical)
        all_failed = all(row[0] != 0 for row in history)
        hashes = set(row[2] for row in history if row[2])
        outputs_identical = len(hashes) <= 1 and len(history) >= max_execs
        
        if all_failed or outputs_identical:
            reason = "Outputs are identical" if outputs_identical else "All attempts failed continuously"
            return True, f"Detected loop ({reason}). Executed {len(history)} times in the last {window}s."
            
    return False, None

def check_consecutive_failures(conn, cwd, config):
    """Checks for general context failure warning."""
    fail_cfg = config.get("consecutive_failures", {})
    if not fail_cfg.get("enabled", True):
        return
        
    max_fails = fail_cfg.get("max_failures", 5)
    cursor = conn.cursor()
    
    # Query last N commands run in this directory
    cursor.execute("""
        SELECT exit_code 
        FROM commands 
        WHERE cwd = ? AND blocked = 0
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (cwd, max_fails))
    
    results = cursor.fetchall()
    if len(results) >= max_fails and all(row[0] != 0 for row in results):
        log_warn(f"Detected {max_fails} consecutive command failures in this workspace. Environment may be unstable!")

def run_command(conn, cmd_args, config):
    """Executes command under proxy monitoring."""
    command_str = " ".join(cmd_args)
    cwd = os.getcwd()
    timestamp = time.time()
    
    if is_ignored(command_str, config.get("ignored_commands", [])):
        # Run directly without tracking or constraints
        p = subprocess.run(command_str, shell=True)
        sys.exit(p.returncode)
        
    # 1. Check Circuit Breaker
    tripped, reason = check_circuit_breaker(conn, cwd, command_str, config)
    if tripped:
        # Trip! Block execution
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO commands (cwd, command, timestamp, blocked, saved_tokens)
            VALUES (?, ?, ?, 1, ?)
        """, (cwd, command_str, timestamp, 2000))  # Default 2000 tokens saved per blocked loop
        conn.commit()
        
        print(f"\n{COLOR_RED}{COLOR_BOLD}[!] [AGENT-TOKEN-SHIELD] CIRCUIT BREAKER TRIPPED!{COLOR_RESET}")
        print(f"{COLOR_YELLOW}========================================================================")
        print(f"Blocked Execution of: `{command_str}`")
        print(f"Reason: {reason}")
        print(f"Directory: {cwd}")
        print("\nTo protect your API token quota, this command has been blocked.")
        print("If you believe this is correct, explain your reasoning to the USER")
        print(f"and ask them to run `shield reset` in the terminal to reset the shield.{COLOR_YELLOW}")
        print(f"========================================================================{COLOR_RESET}\n")
        
        sys.exit(911)
        
    # 2. Check Consecutive general warnings
    check_consecutive_failures(conn, cwd, config)
    
    # 3. Setup limits
    out_cfg = config.get("output_limit", {})
    max_chars = out_cfg.get("max_characters", 100000)
    keep_head = out_cfg.get("keep_head_chars", 20000)
    keep_tail = out_cfg.get("keep_tail_chars", 20000)
    
    timeout_cfg = config.get("timeout", {})
    timeout_val = timeout_cfg.get("default_timeout_seconds", 30) if timeout_cfg.get("enabled", True) else None
    
    # 4. Run process
    exit_code = 0
    full_output = ""
    saved_tokens = 0
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    rtk_bin = "rtk.exe" if os.name == "nt" else "rtk"
    rtk_path = os.path.join(script_dir, rtk_bin)
    
    exec_cmd = command_str
    if os.path.exists(rtk_path):
        exec_cmd = f'"{rtk_path}" {command_str}'
        
    try:
        exit_code, stdout_out, stderr_out = stream_and_capture(
            exec_cmd, 
            keep_head, 
            keep_tail, 
            timeout_seconds=timeout_val
        )
        full_output = stdout_out + stderr_out
    except TimeoutError as te:
        log_error(str(te))
        exit_code = 124  # Standard timeout exit code
        full_output = f"Execution Timed Out after {timeout_val} seconds."
    except Exception as e:
        log_error(f"Failed to execute command: {e}")
        exit_code = 1
        full_output = str(e)
        
    # Calculate Token savings from truncation
    if len(full_output) > max_chars:
        excess_chars = len(full_output) - keep_head - keep_tail
        if excess_chars > 0:
            saved_tokens = int(excess_chars / 4)
            
    # 5. Record execution in DB
    output_hash = calculate_sha256(full_output)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO commands (cwd, command, timestamp, exit_code, output_size, output_hash, blocked, saved_tokens)
        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
    """, (cwd, command_str, timestamp, exit_code, len(full_output), output_hash, saved_tokens))
    conn.commit()
    
    sys.exit(exit_code)

def show_status(conn, config):
    """Displays tracking status and analytics."""
    cursor = conn.cursor()
    
    # Get total stats
    cursor.execute("SELECT COUNT(*), SUM(blocked), SUM(saved_tokens) FROM commands")
    total_runs, total_blocked, total_saved = cursor.fetchone()
    
    total_runs = total_runs or 0
    total_blocked = total_blocked or 0
    total_saved = total_saved or 0
    
    # Estimate financial savings (assuming average $10 per million tokens)
    saved_dollars = (total_saved / 1000000.0) * 10.0
    
    print(f"\n{COLOR_GREEN}{COLOR_BOLD}[SHIELD] Agent-Token-Shield Status Hub{COLOR_RESET}")
    print("==================================================")
    print(f"Total Intercepted Runs:  {COLOR_BOLD}{total_runs}{COLOR_RESET}")
    print(f"Total Blocked Commands:  {COLOR_RED}{COLOR_BOLD}{total_blocked}{COLOR_RESET}")
    print(f"Estimated Tokens Saved:  {COLOR_GREEN}{COLOR_BOLD}{total_saved:,}{COLOR_RESET}")
    print(f"Estimated Cost Savings:  {COLOR_GREEN}{COLOR_BOLD}${saved_dollars:.4f} USD{COLOR_RESET}")
    print("==================================================")
    
    # Show last 5 executions
    print(f"\n{COLOR_CYAN}Recent Executions:{COLOR_RESET}")
    cursor.execute("""
        SELECT timestamp, cwd, command, exit_code, blocked, output_size 
        FROM commands 
        ORDER BY timestamp DESC 
        LIMIT 5
    """)
    rows = cursor.fetchall()
    if not rows:
        print("  No executions recorded yet.")
    for row in rows:
        dt = datetime.fromtimestamp(row[0]).strftime('%Y-%m-%d %H:%M:%S')
        status_str = f"{COLOR_RED}BLOCKED{COLOR_RESET}" if row[4] else (f"{COLOR_GREEN}OK{COLOR_RESET}" if row[3] == 0 else f"{COLOR_RED}FAIL ({row[3]}){COLOR_RESET}")
        cmd_truncated = row[2][:40] + "..." if len(row[2]) > 40 else row[2]
        cwd_base = os.path.basename(row[1]) or row[1]
        print(f"  [{dt}] [{cwd_base}] `{cmd_truncated}` -> {status_str} ({row[5]} chars)")
        
    print("\n==================================================")

def reset_shield(conn):
    """Resets tracking database."""
    cursor = conn.cursor()
    cursor.execute("DELETE FROM commands")
    conn.commit()
    log_info("Shield reset successful. All database histories cleared and fuse replaced.")

def main():
    config = load_config()
    conn, db_path = init_db()
    
    # Parse CLI commands
    args = sys.argv[1:]
    if not args:
        print("Usage: shield [run <command> | status | reset | config]")
        sys.exit(0)
        
    cmd_type = args[0]
    
    if cmd_type == "status":
        show_status(conn, config)
    elif cmd_type == "reset":
        reset_shield(conn)
    elif cmd_type == "config":
        print(json.dumps(config, indent=2))
    elif cmd_type == "run":
        if len(args) < 2:
            log_error("No command specified after 'run'.")
            sys.exit(1)
        run_command(conn, args[1:], config)
    else:
        # Implicit run
        run_command(conn, args, config)
        
    conn.close()

if __name__ == "__main__":
    main()
