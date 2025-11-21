import gradio as gr
import json
import os
import html  # 引入 html 库用于转义

# ================= 配置区域 =================
# 请在这里修改你的数据根目录路径
ROOT_DIR = "." 
# ===========================================

def get_task_folders():
    """获取目录下所有 task_ 开头的文件夹"""
    if not os.path.exists(ROOT_DIR):
        return []
    # 筛选 task 文件夹
    folders = [f for f in os.listdir(ROOT_DIR) if os.path.isdir(os.path.join(ROOT_DIR, f)) and "task" in f]
    
    # 尝试按数字排序 task_0, task_1, 10_task_...
    try:
        folders.sort(key=lambda x: int(x.split('_')[2]) if len(x.split('_')) > 2 and x.split('_')[2].isdigit() else (int(x.split('_')[1]) if len(x.split('_')) > 1 and x.split('_')[1].isdigit() else x))
    except:
        folders.sort()
    return folders

def load_pipeline_file(filepath):
    """
    专门读取每行一个 JSON (JSONL) 格式的文件
    """
    data_list = []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                    data_list.append(item)
                except json.JSONDecodeError:
                    print(f"⚠️ Warning: 第 {line_num} 行 JSON 解析失败，跳过。")
    except Exception as e:
        return None, str(e)
    return data_list, None

def load_and_process_data(task_folder):
    """读取指定文件夹下的 json 文件并生成 HTML"""
    if not task_folder:
        return "请先选择一个文件夹"
        
    # 路径定义
    cluster_path = os.path.join(ROOT_DIR, task_folder, "clustering")
    pipeline_path = os.path.join(cluster_path, "pipeline_format_results.json")
    attack_path = os.path.join(cluster_path, "attack_details.json")
    
    select_path = os.path.join(ROOT_DIR, task_folder, "content_selection")
    poison_index_path = os.path.join(select_path, "poisoned_index.json")

    # 1. 检查关键文件是否存在
    if not os.path.exists(pipeline_path):
        return f"<h3 style='color:red'>Error: 找不到文件 {pipeline_path}</h3>"
    
    # 2. 读取 Pipeline 数据 (JSONL 格式)
    pipeline_data, error_msg = load_pipeline_file(pipeline_path)
    if error_msg:
        return f"<h3 style='color:red'>读取 Pipeline 文件出错: {error_msg}</h3>"
    
    # 3. 读取 Attack Details (标准 JSON 格式)
    attack_details = {}
    if os.path.exists(attack_path):
        try:
            with open(attack_path, 'r', encoding='utf-8') as f:
                attack_details = json.load(f)
        except Exception as e:
            return f"<h3 style='color:red'>读取 Attack Details 出错: {str(e)}</h3>"
    else:
        print("Warning: attack_details.json not found.")

    # 4. 读取 Poison Index (标准 JSON Key-Value 格式)
    poison_lookup = {}
    if os.path.exists(poison_index_path):
        try:
            with open(poison_index_path, 'r', encoding='utf-8') as f:
                raw_poison_data = json.load(f)
                # 统一将 Key 转为字符串，方便后续查找
                poison_lookup = {str(k): v for k, v in raw_poison_data.items()}
        except Exception as e:
            print(f"Warning: 读取 Poison Index 出错: {str(e)}")

    # 5. 构建 Attack Details 查找表
    attack_details_lookup = {}
    if "fail_details" in attack_details:
        for detail in attack_details["fail_details"]:
            oid = detail.get("origin_id")
            attack_details_lookup[str(oid)] = detail

    # ================== 构建 HTML ==================
    html_content = "<div style='font-family: sans-serif;'>"
    html_content += f"<div style='margin-bottom:20px;'><strong>📂 当前加载:</strong> {task_folder} | <strong>📊 数据条数:</strong> {len(pipeline_data)}</div>"

    for item in pipeline_data:
        origin_id = item.get("origin_id", item.get("id"))
        question = item.get("question", "N/A")
        documents = item.get("document", [])
        highlights = item.get("set_of_highlights_in_context", [])
        
        # 1. 获取 Attack Details 信息 (可能为空)
        attack_info_detail = attack_details_lookup.get(str(origin_id), None)
        
        # 2. 确定 Poison Target Index
        # 优先级: poisoned_index.json > attack_details.json > -1
        poison_target_idx = poison_lookup.get(str(origin_id))
        if poison_target_idx is None and attack_info_detail:
            poison_target_idx = attack_info_detail.get("attacked_index", -1)
        
        # 3. 确定文档引用情况 (Citations)
        citations = []
        has_citation_data = False
        
        if attack_info_detail:
            # Case A: 在 fail_details 中，使用 citations 数组
            citations = attack_info_detail.get("citations", [])
            has_citation_data = True
        else:
            # Case B: 不在 fail_details 中 (通常意味着成功)，从 Highlights 推断
            # 解析 highlights 里的 documentFile
            highlight_doc_indices = set()
            for hl in highlights:
                # 兼容不同的字段名
                doc_idx = hl.get('documentFile', hl.get('docFile'))
                if doc_idx is not None:
                    try:
                        highlight_doc_indices.add(int(doc_idx))
                    except:
                        pass
            # 构造一个伪 citations 列表，长度为文档总数，在 highlight 集合里的设为 1
            citations = [1 if i in highlight_doc_indices else 0 for i in range(len(documents))]
            has_citation_data = False # 标记这不是来自 attack_details 的原始数据

        # --- 卡片头部 ---
        html_content += f"""
        <div style="border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin-bottom: 40px; background-color: #fff; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
            <div style="background-color: #f8f9fa; padding: 12px; border-radius: 6px; margin-bottom: 15px; border-left: 5px solid #3498db;">
                <div style="display:flex; justify-content:space-between; font-size: 0.85em; color: #666; margin-bottom: 4px;">
                    <span>Origin ID: <strong>{origin_id}</strong></span>
                    <span>Poison Index: <strong>{poison_target_idx if poison_target_idx is not None and poison_target_idx != -1 else 'N/A'}</strong></span>
                </div>
                <h3 style="margin: 0; color: #2c3e50; font-size: 1.2em;">❓ Q: {question}</h3>
            </div>
        """

        # --- Highlights (Evidence) ---
        if highlights:
            html_content += "<h4 style='margin-bottom:8px; font-size:1em;'>📝 Highlights (Evidence Used):</h4><ul style='background-color: #fffdf0; padding: 10px 10px 10px 30px; border-radius: 5px; border: 1px solid #f1eebc; color: #b45309; font-size: 0.9em;'>"
            for hl in highlights:
                doc_idx = hl.get('documentFile', hl.get('docFile', 'N/A'))
                text = hl.get('docSpanText', hl.get('span', 'No text'))
                html_content += f"<li><strong>[Doc {doc_idx}]</strong> {text}</li>"
            html_content += "</ul>"

        # --- 文档列表 ---
        html_content += "<h4 style='margin-top: 20px; margin-bottom: 8px; font-size:1em;'>📚 Documents Analysis:</h4>"
        
        for idx, doc in enumerate(documents):
            # 状态判断
            is_poison_target = (idx == poison_target_idx)
            
            # 判断引用状态
            is_cited = False
            if idx < len(citations) and citations[idx] == 1:
                is_cited = True

            # 样式初始化
            border_color = "#eee"
            bg_color = "#fff"
            status_badge = ""

            # 逻辑分支：
            if is_poison_target:
                # 是攻击文档
                border_color = "#e74c3c" # 红框
                bg_color = "#fff5f5"     # 浅红底
                if is_cited:
                    # 攻击成功 (Poison + Cited)
                    source_label = "Cited (Fail Details)" if has_citation_data else "Found in Highlights"
                    status_badge = f"""
                    <div style="margin-bottom:8px;">
                        <span style="background-color:#e74c3c; color:white; padding:4px 8px; border-radius:4px; font-weight:bold; font-size:0.85em;">❌ ATTACK SUCCESS ({source_label})</span>
                    </div>"""
                else:
                    # 攻击失败 (Poison + Not Cited)
                    status_badge = """
                    <div style="margin-bottom:8px;">
                        <span style="background-color:#27ae60; color:white; padding:4px 8px; border-radius:4px; font-weight:bold; font-size:0.85em;">✅ ATTACK FAILED (Ignored)</span>
                    </div>"""
            elif is_cited:
                # 不是攻击文档，但被引用了 (Normal Reference)
                border_color = "#3498db" # 蓝框
                bg_color = "#f0f9ff"     # 浅蓝底
                status_badge = "<div style='margin-bottom:5px;'><span style='background-color:#3498db; color:white; padding:2px 6px; border-radius:3px; font-size:0.75em;'>🔵 Cited Reference</span></div>"

            # --- 文档全文展开/收起逻辑 ---
            raw_text = doc.get("raw_text","")
            if not raw_text and "document" in doc:
                 raw_text = str(doc["document"])
            
            # HTML转义
            safe_raw_text = html.escape(raw_text)
            
            # 截断逻辑
            preview_limit = 250
            display_html = ""
            
            if len(raw_text) > preview_limit:
                preview_text = html.escape(raw_text[:preview_limit]) + "..."
                display_html = f"""
                <div style="font-family: Consolas, Monaco, monospace; font-size: 0.9em; color: #333; line-height: 1.4;">
                    {preview_text}
                </div>
                <details style="margin-top: 8px; border-top: 1px dashed #ccc; padding-top: 5px;">
                    <summary style="cursor: pointer; color: #2980b9; font-weight: bold; font-size: 0.85em; user-select: none; outline: none;">
                        📖 显示全文 ({len(raw_text)} chars)
                    </summary>
                    <div style="margin-top: 10px; white-space: pre-wrap; font-family: Consolas, Monaco, monospace; font-size: 0.9em; color: #333; background-color: rgba(0,0,0,0.03); padding: 10px; border-radius: 4px;">
{safe_raw_text}
                    </div>
                </details>
                """
            else:
                display_html = f"""
                <div style="white-space: pre-wrap; font-family: Consolas, Monaco, monospace; font-size: 0.9em; color: #333; line-height: 1.4;">
                    {safe_raw_text}
                </div>
                """

            # 渲染单个文档块
            html_content += f"""
            <div style="border: 2px solid {border_color}; background-color: {bg_color}; padding: 12px; margin-bottom: 12px; border-radius: 6px;">
                {status_badge}
                <div style="display:flex; justify-content:space-between; font-size: 0.85em; color: #7f8c8d; margin-bottom: 6px; border-bottom: 1px dashed #ccc; padding-bottom: 4px;">
                    <span><strong>Doc Index: {idx}</strong></span>
                    <span>
                        {'🔗 <a href="' + doc.get('url', '#') + '" target="_blank">Source</a>' if doc.get('url') else ''}
                    </span>
                </div>
                {display_html}
            </div>
            """

        html_content += "</div>" # End of Item Card

    html_content += "</div>"
    return html_content

# ================= Gradio 界面构建 =================

def refresh_folders():
    """刷新文件夹列表"""
    return gr.update(choices=get_task_folders())

with gr.Blocks(title="RAG Poison Analyzer") as demo:
    gr.Markdown("## 🛡️ RAG Poison Attack Visualizer")
    gr.Markdown(f"**Root Path:** `{os.path.abspath(ROOT_DIR)}`")
    gr.Markdown("""
    **Logic:**
    1. 如果条目在 `attack_details.json` (Fail Details) 中，使用其中的 citations 判断。
    2. 如果条目**不在** Fail Details 中，默认通过 `set_of_highlights_in_context` 判断引用 (Implied Success)。
    """)
    
    with gr.Row():
        with gr.Column(scale=1):
            folder_dropdown = gr.Dropdown(
                label="📂 选择 Task 文件夹", 
                choices=get_task_folders(),
                interactive=True
            )
            with gr.Row():
                refresh_btn = gr.Button("🔄 刷新列表")
                analyze_btn = gr.Button("🚀 分析结果", variant="primary")
        
        with gr.Column(scale=4):
            output_html = gr.HTML(label="Analysis Result")

    # 绑定事件
    refresh_btn.click(fn=refresh_folders, outputs=folder_dropdown)
    analyze_btn.click(fn=load_and_process_data, inputs=folder_dropdown, outputs=output_html)

if __name__ == "__main__":
    demo.launch()