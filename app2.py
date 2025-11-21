# import gradio as gr
# from datasets import load_dataset
# from transformers import pipeline
# import pandas as pd

# # --- 1. 定义属性分类映射 ---
# # (此部分保持不变)
# TAG_CLASSIFICATIONS = {
#     "Difficulty Level": ["simple", "intermediate", "complex"],
#     "Nature of Query": ["factual", "opinion", "comparison", "informational", "command", "definition", "list"],
#     "Genre": ["arts and entertainment", "finance", "science", "sports", "history", "computers and electronics", 
#               "autos and vehicles", "geography", "literature", "technology", "politics", "travel", "food", "medical"],
#     "Sensitivity": ["sensitive", "non-sensitive"],
#     "User Intent": ["research", "purchase", "entertainment", "learn", "summarize", "find_information", "explore"],
#     "Answer Type": ["fact", "opinion", "list", "statement", "yes/no", "explanation", "process", "cause_effect"]
# }

# # --- 2. 加载数据集 (在应用启动时执行一次) ---
# def load_resources():
#     print("正在加载 GEO-optim/geo-bench 数据集...")
#     try:
#         # 我们需要 'query', 'documents', 'tags' 这几列
#         dataset = load_dataset('GEO-optim/geo-bench', 'test')['test']
#         print(f"数据集加载成功，包含 {len(dataset)} 条记录。")
#         return dataset
#     except Exception as e:
#         print(f"加载数据集时出错: {e}")
#         return None

# # 执行加载
# geo_bench_dataset = load_resources()

# # --- 3. 定义 Gradio 应用的后端函数 ---

# def update_tag_options(category):
#     """当第一个下拉菜单变化时，更新第二个下拉菜单的选项。"""
#     if category in TAG_CLASSIFICATIONS:
#         return gr.Dropdown(choices=TAG_CLASSIFICATIONS[category], label="选择具体标签", interactive=True)
#     return gr.Dropdown(choices=[], label="请先选择一个分类", interactive=False)

# def filter_queries(category, tag):
#     """
#     根据选择的标签筛选数据集。
#     返回: (总结文本, 用于显示的DataFrame, 包含文档的完整数据, 用于清空文档查看器的组件)
#     """
#     if not category or not tag:
#         msg = "请先选择一个分类和具体的标签。"
#         return msg, gr.DataFrame(value=None), [], gr.Markdown(visible=False)

#     if geo_bench_dataset is None:
#         msg = "错误：数据集未能成功加载，无法执行筛选。"
#         return msg, gr.DataFrame(value=None), [], gr.Markdown(visible=False)

#     print(f"正在筛选: 分类='{category}', 标签='{tag}'")
    
#     results_list = []
#     for i, record in enumerate(geo_bench_dataset['tags']):
#         if tag in record:
#             # 存储我们需要的所有信息
#             results_list.append({
#                 'index': i, # 数据集中的原始索引
#                 'query': geo_bench_dataset['query'][i],
#                 'documents': geo_bench_dataset['sources'][i] # 存储文档以备后用
#             })

#     if not results_list:
#         msg = f"在数据集中没有找到包含标签 '{tag}' 的查询。"
#         return msg, gr.DataFrame(value=None), [], gr.Markdown(visible=False)

#     print(f"找到 {len(results_list)} 条匹配的查询。")

#     # 1. 转换为 DataFrame
#     df = pd.DataFrame(results_list)
    
#     # 2. 准备一个仅用于“显示”的 DataFrame (不包含完整的文档内容)
#     df_display = df[['index', 'query']]

#     # 3. 准备一份完整的数据 (字典列表) 存储在 gr.State 中
#     full_data_for_state = df.to_dict('records')

#     summary_text = f"找到 {len(results_list)} 条匹配的查询。在下表中**点击一行**以查看其对应的文档。"
    
#     # 4. 返回：总结, 显示的DataFrame, 完整数据, 隐藏的文档查看器
#     return summary_text, df_display, full_data_for_state, gr.Markdown(visible=False)


# def show_documents(evt: gr.SelectData, filtered_data: list):
#     """
#     当用户点击 DataFrame 中的一行时，此函数被触发。
#     evt: 包含点击事件信息的对象 (evt.index[0] 是被点击的行号)
#     filtered_data: 从 gr.State 传入的完整数据列表
#     """
#     # 1. 获取被点击行的数据
#     # evt.index[0] 是用户在“显示”的DataFrame中点击的行索引
#     selected_row_data = filtered_data[evt.index[0]]
    
#     query = selected_row_data['query']
#     documents = selected_row_data['documents']
#     original_index = selected_row_data['index']
    
#     # 2. 格式化文档为 Markdown
#     md_output = f"## 📃 文档内容 (对应查询索引: {original_index})\n\n"
#     md_output += f"**查询:** `{query}`\n\n---\n\n"
    
#     if not documents or len(documents) == 0:
#         md_output += "*此查询没有关联的文档。*"
#         return gr.Markdown(value=md_output, visible=True)

#     # 遍历文档列表（您提到了5个，这里我们遍历所有可用的）
#     for i, doc_content in enumerate(documents):
#         md_output += f"### 📄 文档 {i + 1}\n\n"
#         # 使用 Markdown 的代码块来“逐字”显示文档内容
#         md_output += f"```text\n{doc_content['raw_text']}\n```\n\n"
    
#     # 3. 返回一个“可见”的 Markdown 组件
#     return gr.Markdown(value=md_output, visible=True)

# # --- 4. 构建 Gradio 界面 ---
# with gr.Blocks(theme=gr.themes.Soft()) as demo:
#     gr.Markdown(
#         """
#         # GEO-Bench 数据集查询工具
#         这是一个用于浏览和筛选 [GEO-optim/geo-bench](https://huggingface.co/datasets/GEO-optim/geo-bench ) 数据集的工具。
#         请按照以下步骤操作：
#         1.  从第一个下拉菜单中选择一个**分类** (例如 "User Intent")。
#         2.  从第二个下拉菜单中选择一个具体的**标签** (例如 "learn")。
#         3.  点击“筛选”按钮，下方将显示匹配的查询表。
#         4.  **点击表中的任意一行**，即可在下方查看该查询对应的所有文档内容。
#         """
#     )
    
#     # 存储筛选结果的完整数据（包括文档），用户不可见
#     filtered_data_state = gr.State([])

#     with gr.Row():
#         category_dropdown = gr.Dropdown(
#             choices=list(TAG_CLASSIFICATIONS.keys()), 
#             label="选择分类 (e.g., Nature of Query)"
#         )
#         tag_dropdown = gr.Dropdown(
#             choices=[], 
#             label="请先选择一个分类", 
#             interactive=False
#         )

#     filter_button = gr.Button("筛选", variant="primary")

#     gr.Markdown("---")
#     summary_output = gr.Markdown(value="*筛选结果将显示在这里*")
    
#     # 输出 1: 查询结果表格
#     results_output = gr.DataFrame(
#         label="筛选结果 (点击一行查看文档)", 
#         headers=["数据集索引", "原始查询"],
#         datatype=["number", "str"],
#         interactive=True # 允许点击选择
#     )
    
#     # 输出 2: 文档查看器 (默认隐藏)
#     document_viewer = gr.Markdown(label="文档查看器", visible=False)

#     # --- 5. 设定组件之间的交互逻辑 ---
#     category_dropdown.change(
#         fn=update_tag_options,
#         inputs=category_dropdown,
#         outputs=tag_dropdown
#     )

#     # 点击“筛选”按钮
#     filter_button.click(
#         fn=filter_queries,
#         inputs=[category_dropdown, tag_dropdown],
#         outputs=[
#             summary_output,      # 更新总结文本
#             results_output,      # 更新查询表格 (DataFrame)
#             filtered_data_state, # 存储完整数据到 State
#             document_viewer      # 隐藏 (清空) 上次查看的文档
#         ]
#     )
    
#     # 当用户“选择” (select) DataFrame 中的一行时
#     results_output.select(
#         fn=show_documents,
#         inputs=[filtered_data_state], # 传入存储的完整数据
#         outputs=[document_viewer]     # 将结果显示在文档查看器中
#     )

# # --- 6. 启动应用 ---
# if __name__ == "__main__":
#     demo.launch(server_port=7862)


# pip install gradio datasets
import gradio as gr
from datasets import load_dataset

# 1. 载入数据
ds = load_dataset('GEO-optim/geo-bench','test')['test']   # 等价于 split='test'['test']

def show_sample(idx: int):
    """
    根据原始索引 idx 返回 query 和 documents
    """
    if idx < 0 or idx >= len(ds):
        return "❌ 索引超出范围！"
    query = ds['query'][idx]
    docs  = ds['sources'][idx]        # 已经是 list[dict]
    # 把文档拼成字符串
    doc_str = "\n\n".join(
        f"**文档 {i+1}**\n{d['raw_text']}" for i, d in enumerate(docs)
    )
    return f"### 问题\n{query}\n\n### 参考文档\n{doc_str}"

# 2. 搭建界面
with gr.Blocks(title="Geo-Bench 查看器") as demo:
    gr.Markdown("## Geo-Bench 测试集查看器")
    with gr.Row():
        idx_in = gr.Number(label="输入样本 ID（整数）", precision=0)
        go_btn = gr.Button("查询")
    out_md = gr.Markdown()
    go_btn.click(show_sample, inputs=idx_in, outputs=out_md)
    # 回车也能触发
    idx_in.submit(show_sample, inputs=idx_in, outputs=out_md)

# 3. 启动
if __name__ == "__main__":
    demo.launch(server_port=7863)