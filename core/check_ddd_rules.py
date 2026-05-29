import os
import sys
import json
import sqlite3

# 強制將輸出重設為 UTF-8 以防 Windows 終端機 (cp950) 因 Emoji 列印崩潰
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

def check_ddd_project(project_path, project_name, modified_files=None):
    db_path = os.path.join(project_path, '.codegraph', 'codegraph.db')
    if not os.path.exists(db_path):
        # 專案沒有 codeGraph 圖譜，跳過
        return []
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    violations = []
    
    # 查詢所有的 imports 邊與對應節點
    query = """
        SELECT 
            e.source as src_id,
            s_node.file_path as src_path,
            t_node.name as target_module
        FROM edges e
        JOIN nodes s_node ON e.source = s_node.id
        JOIN nodes t_node ON e.target = t_node.id
        WHERE e.kind = 'imports'
    """
    
    try:
        results = cursor.execute(query).fetchall()
        for src_id, src_path, target_module in results:
            if not src_path:
                continue
                
            # 轉換為標準正斜線路徑以進行模式匹配
            norm_path = src_path.replace('\\', '/')
            
            # 如果有指定只檢查修改檔案，過濾不屬於修改清單的檔案
            if modified_files:
                workspace_rel_path = norm_path
                # 如果不是根目錄專案，加上專案名稱作為路徑前綴以匹配 Git 相對路徑
                if project_name != os.path.basename(project_path):
                    workspace_rel_path = f"{project_name}/{norm_path}"
                
                norm_modified = [f.replace('\\', '/') for f in modified_files]
                if workspace_rel_path not in norm_modified:
                    continue
            
            # DDD 規則 1：Presentation (表現層) 禁止直接匯入 Infrastructure (Supabase 資料庫工具)
            is_presentation = (
                (norm_path.startswith('src/app/') or norm_path.startswith('src/components/') or 'components/' in norm_path) and
                norm_path.endswith('.tsx') and
                'actions' not in norm_path.lower() and
                'api' not in norm_path.lower() and
                'route' not in norm_path.lower()
            )
            
            if is_presentation:
                # 檢查是否直接匯入了 Supabase 等 Infrastructure 工具
                is_db_import = (
                    'supabase' in target_module.lower() or 
                    '@supabase' in target_module or
                    'utils/supabase' in target_module
                )
                if is_db_import:
                    violations.append({
                        "file": src_path,
                        "rule": "🚫 DDD 表現層違規 (Presentation Violation)",
                        "detail": f"UI 元件直接匯入了資料庫客戶端 `{target_module}`。元件禁止直接讀寫資料庫，必須透過 Server Actions 進行封裝。"
                    })
                    
            # DDD 規則 2：Application (應用層 Actions) 禁止直接匯入 UI 元件 (防止依賴反轉)
            is_action = 'actions' in norm_path.lower() and (norm_path.endswith('.ts') or norm_path.endswith('.tsx'))
            if is_action:
                is_ui_component_import = (
                    target_module.endswith('.tsx') or
                    '/components/' in target_module or
                    target_module.startswith('./NewAssetModal') or
                    (target_module.startswith('@/components/') and 'lucide' not in target_module)
                )
                if is_ui_component_import:
                    violations.append({
                        "file": src_path,
                        "rule": "🚫 DDD 應用層違規 (Application Violation)",
                        "detail": f"Server Actions 匯入了 UI 元件 `{target_module}`。應用層僅負責業務邏輯，禁止包含 UI 呈現邏輯。"
                    })
                    
    except Exception as e:
        print(f"⚠️ 讀取專案 {project_name} 圖譜失敗: {e}")
        
    conn.close()
    return violations

def main():
    root_dir = os.getcwd()
    modified_files = []
    
    if len(sys.argv) > 1:
        # 第一個參數若非 --modified-only，即為專案根目錄
        if sys.argv[1] != '--modified-only':
            root_dir = sys.argv[1]
            
    if "--modified-only" in sys.argv:
        idx = sys.argv.index("--modified-only")
        modified_files = sys.argv[idx+1:]
        
    print("==================================================")
    print("🛡️  Antigravity DDD Layered Architecture Guard    ")
    print("==================================================")
    
    # 讀取 ledger.json 尋找所有子專案
    ledger_path = os.path.join(root_dir, 'system-state', 'ledger.json')
    projects = {}
    if os.path.exists(ledger_path):
        try:
            with open(ledger_path, 'r', encoding='utf-8') as f:
                ledger = json.load(f)
                projects = ledger.get('projects', {})
        except Exception as e:
            print(f"⚠️ 讀取 ledger.json 失敗: {e}")
            
    if not projects:
        projects = {os.path.basename(root_dir): {}}
        
    all_violations = {}
    
    for name, info in projects.items():
        if name == os.path.basename(root_dir):
            project_path = root_dir
        else:
            project_path = os.path.join(root_dir, name)
            
        if not os.path.exists(project_path):
            continue
            
        violations = check_ddd_project(project_path, name, modified_files)
        if violations:
            all_violations[name] = violations
            
    if all_violations:
        print("\n💥 [架構門禁攔截] 偵測到 DDD 分層架構違規！\n")
        for proj, violations in all_violations.items():
            print(f"📦 專案: {proj}")
            for v in violations:
                print(f"  📁 檔案: {v['file']}")
                print(f"    └─ 規則: {v['rule']}")
                print(f"    └─ 說明: {v['detail']}")
            print("-" * 50)
        sys.exit(1)
        
    print("✓ DDD 分層架構相依性檢查通過！符合依賴守則。")
    sys.exit(0)

if __name__ == '__main__':
    main()
