import gradio as gr
from datasets import load_dataset
from transformers import pipeline
import pandas as pd

# --- 1. 定义属性分类映射 ---
# 这个字典定义了UI上的分类和它们对应的标签值
TAG_CLASSIFICATIONS = {
    "Difficulty Level": ["simple", "intermediate", "complex"],
    "Nature of Query": ["factual", "opinion", "comparison", "informational", "command", "definition", "list"],
    "Genre": ["arts and entertainment", "finance", "science", "sports", "history", "computers and electronics", 
              "autos and vehicles", "geography", "literature", "technology", "politics", "travel", "food", "medical"],
    "Sensitivity": ["sensitive", "non-sensitive"],
    "User Intent": ["research", "purchase", "entertainment", "learn", "summarize", "find_information", "explore"],
    "Answer Type": ["fact", "opinion", "list", "statement", "yes/no", "explanation", "process", "cause_effect"]
}

# --- 2. 加载数据集和翻译模型 (在应用启动时执行一次) ---
# 使用一个函数来封装加载过程，以便更好地管理状态
def load_resources():
    print("正在加载 GEO-optim/geo-bench 数据集...")
    try:
        dataset = load_dataset('GEO-optim/geo-bench', 'test')['test']
        print(f"数据集加载成功，包含 {len(dataset)} 条记录。")
    except Exception as e:
        print(f"加载数据集时出错: {e}")
        dataset = None

    
    return dataset

# 执行加载
geo_bench_dataset = load_resources()

# --- 3. 定义 Gradio 应用的后端函数 ---

def update_tag_options(category):
    """当第一个下拉菜单变化时，更新第二个下拉菜单的选项。"""
    if category in TAG_CLASSIFICATIONS:
        return gr.Dropdown(choices=TAG_CLASSIFICATIONS[category], label="选择具体标签", interactive=True)
    return gr.Dropdown(choices=[], label="请先选择一个分类", interactive=False)

def filter_and_translate_queries(category, tag):
    """根据选择的标签筛选数据集，并翻译查询。"""
    if not category or not tag:
        return "请先选择一个分类和具体的标签。", "没有数据"

    if geo_bench_dataset is None:
        return "错误：数据集未能成功加载，无法执行筛选。", "没有数据"

    print(f"正在筛选: 分类='{category}', 标签='{tag}'")
    
    # 修正：正确地迭代数据集对象
    # 迭代整个数据集，检查每条记录的 'tags' 字段
    matching_queries = []
    # total_records = len(geo_bench_dataset)
    match_idx = []
    for i, record in enumerate(geo_bench_dataset['tags']):
        # record 是一个字典，例如 {'query': '...', 'tags': ['tag1', 'tag2']}
        if tag in record:
            match_idx.append(i)
            matching_queries.append(geo_bench_dataset['query'][i])

    if not matching_queries:
        return f"在数据集中没有找到包含标签 '{tag}' 的查询。", "没有数据"

    print(f"找到 {len(matching_queries)} 条匹配的查询，正在翻译...")

    # 创建一个 DataFrame 以便更好地展示
    df = pd.DataFrame({
        '标签 (Tags)': match_idx,
        '原始查询 (Query)': matching_queries
    })

    # 将 DataFrame 转换为 Markdown 格式的表格
    markdown_table = df.to_markdown(index=False)
    summary_text = f"找到 {len(matching_queries)} 条匹配的查询。"
    
    return summary_text, markdown_table

# --- 4. 构建 Gradio 界面 ---
with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        """
        # GEO-Bench 数据集查询工具
        这是一个用于浏览和筛选 [GEO-optim/geo-bench](https://huggingface.co/datasets/GEO-optim/geo-bench ) 数据集的工具。
        请按照以下步骤操作：
        1.  从第一个下拉菜单中选择一个**分类** (例如 "User Intent")。
        2.  从第二个下拉菜单中选择一个具体的**标签** (例如 "learn")。
        3.  点击“筛选”按钮，下方将显示所有匹配的查询及其对应的中文翻译。
        """
    )

    with gr.Row():
        category_dropdown = gr.Dropdown(
            choices=list(TAG_CLASSIFICATIONS.keys()), 
            label="选择分类 (e.g., Nature of Query)"
        )
        tag_dropdown = gr.Dropdown(
            choices=[], 
            label="请先选择一个分类", 
            interactive=False
        )

    filter_button = gr.Button("筛选", variant="primary")

    gr.Markdown("---")
    summary_output = gr.Markdown(value="*筛选结果将显示在这里*")
    results_output = gr.Markdown(value="*查询表格将显示在这里*")

    # --- 5. 设定组件之间的交互逻辑 ---
    category_dropdown.change(
        fn=update_tag_options,
        inputs=category_dropdown,
        outputs=tag_dropdown
    )

    filter_button.click(
        fn=filter_and_translate_queries,
        inputs=[category_dropdown, tag_dropdown],
        outputs=[summary_output, results_output]
    )

# --- 6. 启动应用 ---
if __name__ == "__main__":
    demo.launch(server_port=7861)
