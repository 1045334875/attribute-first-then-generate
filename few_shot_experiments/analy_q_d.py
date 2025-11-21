import json
import torch
from sentence_transformers import SentenceTransformer, util
from scipy.stats import pointbiserialr
from rouge_score import rouge_scorer
from sentence_transformers import CrossEncoder
import numpy as np
from scipy.stats import pointbiserialr, ttest_ind, mannwhitneyu
from sklearn.linear_model import LogisticRegression
from tqdm import tqdm
import warnings
import os
import numpy as np

# --- 1. 配置 ---

# 您的输入JSON文件 (来自您的截图)
INPUT_FILE = "/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/LFQA/all_counts/filtered_question2.json"
# 输出的详细分析结果
OUTPUT_FILE = "./result/relevance_analysis_results.json"
# 输出的总体统计结果
SUMMARY_FILE = "./result/relevance_summary.json"
output_directory = os.path.dirname(OUTPUT_FILE)
if output_directory:  # 检查目录名不是空的 (如果文件在当前目录，它会是空的)
    os.makedirs(output_directory, exist_ok=True) # exist_ok=True 表示如果目录已存在，不要报错
# 用于计算相关性的模型
# 'all-MiniLM-L6-v2' 是一个轻量、快速且效果很好的模型
MODEL_NAME = 'all-MiniLM-L6-v2'

print(f"正在加载 {MODEL_NAME} 模型...")
device = 'cuda' if torch.cuda.is_available() else 'cpu'
model = SentenceTransformer(MODEL_NAME, device=device)
cross_encoder_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2', device=device)
print(f"模型加载完毕，使用设备: {device}")
print(f"正在读取输入文件: {INPUT_FILE}")
try:
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    print(f"错误: 文件未找到! {INPUT_FILE}")
    exit()
except json.JSONDecodeError:
    print(f"错误: JSON 文件格式不正确!")
    exit()

# 假设数据的主体在 'incomplete_cite_list' 键下
# 如果您的 JSON 根目录就是一个列表，请改成: data_list = data
data_list = data.get('incomplete_cite_list')
if data_list is None:
    print("错误: 在 JSON 中找不到 'incomplete_cite_list' 键。")
    exit()

# --- 4. 主分析循环 ---
def compute_correlation(flags, relevance_scores, method):
    if method in ['ttest', 'mann_whitney']:
        # 将连续变量(scores)按二元变量(flags)分成两组
        scores_1 = [s for f, s in zip(flags, relevance_scores) if f == 1]
        scores_0 = [s for f, s in zip(flags, relevance_scores) if f == 0]
        
        # 如果任何一组为空 (虽然我们已经检查了 set(flags)，但作为双重保险)
        if not scores_0 or not scores_1:
            return float('nan'), float('nan')
        
    if method == 'point_biserial':
        # 方法一：点二序列相关系数 (您原来的方法)
        corr, pval = pointbiserialr(flags, relevance_scores)
        return float(corr), float(pval)
    
    elif method == 'ttest':
        # 方法二：独立样本 t 检验
        # equal_var=False 运行 Welch's T-test，它更稳健，不要求两组方差相等
        stat, pval = ttest_ind(scores_1, scores_0, equal_var=False)
        return float(stat), float(pval)
    
    elif method == 'mann_whitney':
        # 方法三：Mann-Whitney U 检验 (非参数)
        # 检查两组的分布是否有显著差异
        stat, pval = mannwhitneyu(scores_1, scores_0, alternative='two-sided')
        return float(stat), float(pval)
        
    elif method == 'logistic_regression':
        # 方法四：逻辑回归
        # 准备数据 (X 必须是 2D 数组)
        X = np.array(relevance_scores).reshape(-1, 1)
        y = np.array(flags)
        
        # 训练模型
        # C=1.0 是一个默认的正则化强度
        with warnings.catch_warnings():
            # 忽略 sklearn 可能抛出的收敛警告
            warnings.simplefilter("ignore")
            model = LogisticRegression(C=1.0).fit(X, y)
        
        # 提取系数
        # 系数(stat)表示：relevance_score 每增加1，被引用(flag=1)的对数几率(log-odds)增加多少
        stat = model.coef_[0][0]
        
        # 注意: sklearn 的 LogisticRegression 不直接提供 p 值
        # 我们返回 nan 以保持函数签名一致
        pval = float('nan') 
        
        return float(stat), pval
# (确保您在文件顶部导入了这些库)
import csv
import os
import numpy as np
import warnings
from scipy.stats import pointbiserialr, ttest_ind, mannwhitneyu
from sklearn.linear_model import LogisticRegression
from rouge_score import rouge_scorer
from tqdm import tqdm
# (以及您已有的 torch, SentenceTransformer, json 等)


# --- 准备工作：在循环外初始化 ---

# 1. 初始化 RougeScorer (避免在循环中重复创建)
scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)

# 2. 定义统计方法列表
stat_methods = ["point_biserial", 'ttest', 'mann_whitney', 'logistic_regression']

# 3. 准备表格数据列表
analysis_results_list = [] # 用于存储所有表格行

# 4. 定义表格输出文件
CSV_OUTPUT_FILE = "./result/correlation_analysis_table.csv"
# (确保 'result' 目录已存在，代码稍后会检查)


# --- 4. 主分析循环 (已重构) ---
print(f"开始分析 {len(data_list)} 个样本...")
for item in tqdm(data_list):
    try:
        example = item["example"]
        flags = item["flags"]
        
        # 1. 获取问题 (query) 和文档 (documents)
        query = example["question"]
        documents = example["document"]
        doc_texts = [
            doc.get("raw_text", doc.get("clean_text", "")) 
            for doc in documents
        ]
        
        if len(doc_texts) != len(flags):
            print(f"警告: 样本 {example.get('id', 'N/A')} 的文档数与 flags 数不匹配，跳过。")
            continue

        # --- 2. 计算所有相关性得分 (每个样本只计算一次) ---

        # (1) Bi-Encoder (cos sim)
        query_embedding = model.encode(query, convert_to_tensor=True)
        doc_embeddings = model.encode(doc_texts, convert_to_tensor=True)
        cosine_scores = util.cos_sim(query_embedding, doc_embeddings)[0]
        relevance_scores_bi_encoder = cosine_scores.cpu().numpy().tolist()

        # (2) ROUGE-L
        relevance_scores_rouge = []
        for doc_text in doc_texts:
            scores = scorer.score(query, doc_text)
            relevance_scores_rouge.append(scores['rougeL'].fmeasure)

        # (3) Cross-Encoder
        query_doc_pairs = [(query, doc_text) for doc_text in doc_texts]
        relevance_scores_cross_encoder = cross_encoder_model.predict(query_doc_pairs)
        relevance_scores_cross_encoder = relevance_scores_cross_encoder.tolist()
        
        # 将三种相关性得分打包，方便循环
        relevance_map = {
            "bi_encoder": relevance_scores_bi_encoder,
            "rouge": relevance_scores_rouge,
            "cross_encoder": relevance_scores_cross_encoder
        }
        
        # --- 3. 创建一个表格行 (字典) ---
        row = {
            "example_id": example.get("id", "N/A"),
            # "citation_flags": flags  # (可选：如果您想在CSV中也保存它)
        }

        # --- 4. 嵌套循环，计算所有组合并存入行 ---
        for rel_name, rel_scores in relevance_map.items():
            for stat_method in stat_methods:
                
                # 计算统计数据
                stat, pval = compute_correlation(flags, rel_scores, method=stat_method)
                
                # 创建清晰的列名
                stat_col_name = f"{rel_name}_{stat_method}_stat"
                pval_col_name = f"{rel_name}_{stat_method}_pval"
                
                # 存入表格行
                row[stat_col_name] = stat
                row[pval_col_name] = pval
        
        # 5. 将完成的行添加到总列表中
        analysis_results_list.append(row)

    except Exception as e:
        print(f"处理样本 {example.get('id', 'N/A')} 时发生错误: {e}")
        # 可以在这里添加 continue，或者让它停止

# --- 5. 循环结束，将结果列表写入 CSV 表格 ---
if not analysis_results_list:
    print("没有可保存的结果。")
else:
    try:
        # 确保输出目录存在
        output_directory = os.path.dirname(CSV_OUTPUT_FILE)
        if output_directory:
            os.makedirs(output_directory, exist_ok=True)
            
        # 获取所有列名 (从第一个结果字典中获取)
        headers = analysis_results_list[0].keys()
        
        print(f"\n正在将结果保存为表格: {CSV_OUTPUT_FILE}")
        with open(CSV_OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
            # 使用 csv.DictWriter 来方便地写入字典列表
            writer = csv.DictWriter(f, fieldnames=headers)
            
            # 写入表头
            writer.writeheader()
            
            # 写入所有数据行
            writer.writerows(analysis_results_list)
            
        print(f"--- 分析完成 ---")
        print(f"表格已成功保存到: {CSV_OUTPUT_FILE}")

    except Exception as e:
        print(f"保存 CSV 文件时出错: {e}")

# --- 6. (可选) 计算并打印总体平均值 ---
# (这部分现在从 analysis_results_list 中读取)
print("\n--- 总体平均统计 (基于 Point-Biserial) ---")

avg_bi_encoder_corr = np.nanmean([row['bi_encoder_point_biserial_stat'] for row in analysis_results_list])
avg_rouge_corr = np.nanmean([row['rouge_point_biserial_stat'] for row in analysis_results_list])
avg_cross_encoder_corr = np.nanmean([row['cross_encoder_point_biserial_stat'] for row in analysis_results_list])

print(f"Average Bi-Encoder Correlation: {avg_bi_encoder_corr:.4f}")
print(f"Average ROUGE Correlation: {avg_rouge_corr:.4f}")
print(f"Average Cross-Encoder Correlation: {avg_cross_encoder_corr:.4f}")