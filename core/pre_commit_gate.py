import os
import re
import sys
import json
import subprocess

# 強制將輸出重設為 UTF-8 以防 Windows 終端機 (cp950) 因 Emoji 列印崩潰
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')


# 常見的金鑰/密鑰正規表達式
SECRET_PATTERNS = [
    r'sk_[live|test]_[0-9a-zA-Z]{24}',               # Stripe Key
    r'AIzaSy[0-9a-zA-Z\-_]{35}',                     # Google Gemini/Firebase API Key
    r'ghp_[0-9a-zA-Z]{36}',                           # GitHub Personal Access Token
    r'ey[A-Za-z0-9-_=]+\.ey[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*', # JWT Token
    r'(?:key|secret|password|passwd|token|credential|api_key|apikey)\s*=\s*[\'"][0-9a-zA-Z\-_!@#$%^&*()]{12,100}[\'"]' # 疑似硬編碼金鑰賦值
]

# 排除檢測的安全模式（如環境變數參照）
SAFE_PATTERNS = [
    r'process\.env\.',
    r'os\.(?:environ|getenv)',
    r'config\(',
    r'[\'"]\s*\+?\s*(?:process|env)\.',
    r'placeholder',
    r'your-',
    r'test_key',
    r'example'
]

def get_modified_files(project_dir):
    """
    獲取 Git 中已變更 (Staged + Unstaged) 的檔案清單
    """
    try:
        # 已暫存 (Staged)
        staged = subprocess.check_output(
            ['git', 'diff', '--cached', '--name-only'],
            cwd=project_dir, stderr=subprocess.DEVNULL
        ).decode('utf-8').splitlines()
        
        # 未暫存 (Unstaged)
        unstaged = subprocess.check_output(
            ['git', 'diff', '--name-only'],
            cwd=project_dir, stderr=subprocess.DEVNULL
        ).decode('utf-8').splitlines()
        
        return list(set(staged + unstaged))
    except Exception:
        # 如果不是 Git 倉庫，則遞迴掃描目錄下除了 node_modules 之外的所有檔案 (降級)
        files = []
        for root, dirs, filenames in os.walk(project_dir):
            dirs[:] = [d for d in dirs if d not in ['.git', 'node_modules', '.next', 'out']]
            for f in filenames:
                files.append(os.path.relpath(os.path.join(root, f), project_dir))
        return files

def scan_file_for_secrets(file_path):
    violations = []
    if not os.path.exists(file_path) or os.path.isdir(file_path):
        return violations
        
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line_no, line in enumerate(f, 1):
                # 掃描每一個 secret 規則
                for pattern in SECRET_PATTERNS:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        matched_str = match.group(0)
                        # 檢查是否命中排除的安全規則
                        is_safe = False
                        for safe_pat in SAFE_PATTERNS:
                            if re.search(safe_pat, line, re.IGNORECASE):
                                is_safe = True
                                break
                        
                        if not is_safe:
                            # 遮蔽部分字串保護隱私
                            masked = matched_str[:6] + "..." + matched_str[-4:] if len(matched_str) > 10 else "******"
                            violations.append({
                                "line": line_no,
                                "type": "🚨 疑似硬編碼密鑰/金鑰 (Hardcoded Secret)",
                                "detail": f"發現敏感文字 `{masked}`，請改用環境變數管理。"
                            })
    except Exception as e:
        print(f"讀取掃描檔案 {file_path} 失敗: {e}")
    return violations

def check_syntax(file_path, project_dir):
    """
    根據副檔名進行靜態語法編譯檢查
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    # 1. Python 語法檢查
    if ext == '.py':
        try:
            # 使用 python 自帶的編譯模組檢驗語法
            subprocess.run(
                [sys.executable, '-m', 'py_compile', file_path],
                check=True, capture_output=True, text=True
            )
        except subprocess.CalledProcessError as e:
            err_msg = e.stderr.strip().split('\n')[-2:]
            return [{
                "line": "編譯錯誤",
                "type": "❌ Python 語法錯誤 (Syntax Error)",
                "detail": f"編譯失敗: {' | '.join(err_msg)}"
            }]
            
    # 2. JSON 格式校驗
    elif ext == '.json':
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json.load(f)
        except json.JSONDecodeError as e:
            return [{
                "line": e.lineno,
                "type": "❌ JSON 格式毀損 (Malformed JSON)",
                "detail": f"解析失敗: {e.msg} (在第 {e.lineno} 行，第 {e.colno} 欄)"
            }]
            
    # 3. JavaScript / TypeScript 語法檢查 (若本地有 eslint)
    elif ext in ['.js', '.ts', '.jsx', '.tsx']:
        # 檢查是否有 eslint 可用
        try:
            node_modules_bin = os.path.join(project_dir, 'node_modules', '.bin', 'eslint')
            eslint_cmd = node_modules_bin if os.path.exists(node_modules_bin) else 'eslint'
            
            # 只在本地有 eslint 安裝時運行
            result = subprocess.run(
                [eslint_cmd, file_path, '--quiet'],
                capture_output=True, text=True
            )
            if result.returncode != 0:
                # 簡化 eslint 輸出
                issues = result.stdout.strip().split('\n')[:3]
                return [{
                    "line": "Linter 警報",
                    "type": "⚠️ JavaScript/TypeScript Linter 警告",
                    "detail": f"ESLint 偵測到問題: {' | '.join(issues)}"
                }]
        except FileNotFoundError:
            pass # 未安裝 eslint，跳過
            
    return []

def check_affected_tests(modified_files, project_dir):
    """
    使用 codegraph affected 找出受影響的測試檔並執行
    """
    if not modified_files:
        return []
    
    print("\n🔍 CodeGraph 受影響測試分析中...")
    try:
        codegraph_cmd = 'codegraph'
        fallback_path = r"C:\Users\etrny\AppData\Roaming\npm\codegraph.cmd"
        if os.path.exists(fallback_path):
            codegraph_cmd = fallback_path
            
        cmd = [codegraph_cmd, 'affected', '--quiet']
        
        process = subprocess.Popen(
            cmd,
            cwd=project_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=True
        )
        
        stdout, stderr = process.communicate(input='\n'.join(modified_files))
        
        # 如果因為沒有圖譜 (例如未 init) 而失敗，在此只做日誌警告，不硬性攔截
        if process.returncode != 0:
            print(f"⚠️ CodeGraph 執行失敗 (若專案未初始化為 normal 狀態，請執行 codegraph init -i): {stderr.strip()}")
            return []
            
        affected_tests = [line.strip() for line in stdout.splitlines() if line.strip()]
        
        if not affected_tests:
            print("✓ 無受影響的測試檔案。")
            return []
            
        print(f"🎯 偵測到 {len(affected_tests)} 個受影響的測試檔案：")
        for test_file in affected_tests:
            print(f"  - {test_file}")
            
        failures = []
        js_tests = [t for t in affected_tests if os.path.splitext(t)[1] in ['.js', '.ts', '.jsx', '.tsx']]
        py_tests = [t for t in affected_tests if os.path.splitext(t)[1] == '.py']
        
        if js_tests:
            print("\n🚀 正在執行 JS/TS 受影響測試 (npx vitest run)...")
            try:
                test_cmd = ['npx', 'vitest', 'run'] + js_tests
                res = subprocess.run(test_cmd, cwd=project_dir, shell=True, capture_output=True, text=True)
                print(res.stdout)
                if res.returncode != 0:
                    failures.append(f"JS/TS 測試失敗: {res.stderr}")
            except Exception as e:
                print(f"⚠️ 無法執行 JS/TS 測試 (可能未安裝 vitest): {e}")
                
        if py_tests:
            print("\n🚀 正在執行 Python 受影響測試 (pytest)...")
            try:
                test_cmd = ['pytest'] + py_tests
                res = subprocess.run(test_cmd, cwd=project_dir, shell=True, capture_output=True, text=True)
                print(res.stdout)
                if res.returncode != 0:
                    failures.append(f"Python 測試失敗: {res.stderr}")
            except Exception as e:
                print(f"⚠️ 無法執行 Python 測試 (可能未安裝 pytest): {e}")
                
        return failures
    except Exception as e:
        print(f"⚠️ 檢查受影響測試時發生異常: {e}")
        return []

def check_ddd_architecture(project_dir, modified_files):
    """
    執行 check_ddd_rules.py 確保專案符合 DDD 架構規範
    """
    print("\n🔍 DDD 分層架構安全相依性檢查中...")
    try:
        # 呼叫 check_ddd_rules.py 并傳入已修改檔案
        cmd = [sys.executable, os.path.join(project_dir, 'scripts', 'check_ddd_rules.py'), project_dir, '--modified-only'] + modified_files
        res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
        # 如果失敗 (exit code != 0)，代表有違規
        if res.returncode != 0:
            return res.stdout.strip()
        else:
            print("✓ DDD 分層架構相依性檢查通過！")
            return None
    except Exception as e:
        print(f"⚠️ 無法執行 DDD 架構相依性檢查: {e}")
        return None

def main():
    project_dir = os.getcwd()
    if len(sys.argv) > 1:
        project_dir = sys.argv[1]
        
    print("==================================================")
    print("🛡️  Antigravity Pre-Commit Linter & Security Gate  ")
    print("==================================================")
    
    modified_files = get_modified_files(project_dir)
    if not modified_files:
        print("✓ 沒有偵測到任何變更檔案，安全門禁通過。")
        sys.exit(0)
        
    print(f"正在掃描變更檔案個數: {len(modified_files)} 個...")
    
    all_violations = {}
    
    for f in modified_files:
        full_path = os.path.join(project_dir, f)
        # 排除備份與環境變數檔案本身
        if '.env' in f or 'Antigravity_backup' in f or '.git' in f or 'node_modules' in f:
            continue
            
        secrets = scan_file_for_secrets(full_path)
        syntax = check_syntax(full_path, project_dir)
        
        file_issues = secrets + syntax
        if file_issues:
            all_violations[f] = file_issues
            
    if all_violations:
        print("\n💥 [門禁攔截] 發現以下語法或資安漏洞，禁止提交代碼！\n")
        for file, issues in all_violations.items():
            print(f"📁 檔案: {file}")
            for issue in issues:
                print(f"  [第 {issue['line']} 行] {issue['type']}")
                print(f"  └─ 說明: {issue['detail']}")
            print("-" * 50)
        print("\n請修正上述問題，或將金鑰移入 .env 中後再進行收工 Commit。")
        sys.exit(1)
        
    # 執行受影響測試檢驗
    test_failures = check_affected_tests(modified_files, project_dir)
    if test_failures:
        print("\n💥 [門禁攔截] 受影響的單元測試執行失敗，禁止提交代碼！\n")
        for fail in test_failures:
            print(f"❌ {fail}")
        sys.exit(1)
        
    # 執行 DDD 分層架構相依性檢查
    ddd_violation = check_ddd_architecture(project_dir, modified_files)
    if ddd_violation:
        print("\n💥 [門禁攔截] 發現 DDD 架構違規，禁止提交代碼！\n")
        print(ddd_violation)
        sys.exit(1)
        
    print("✓ 所有檔案語法編譯與測試驗證通過，未發現敏感金鑰。安全驗證成功！")
    sys.exit(0)

if __name__ == '__main__':
    main()
