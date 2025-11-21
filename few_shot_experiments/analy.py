import json
import torch
from sentence_transformers import SentenceTransformer, util
from sklearn.cluster import AgglomerativeClustering
import numpy as np
from tqdm import tqdm
import os
import warnings

# --- 1. 配置 ---
INPUT_FILE = "/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/LFQA/all_counts/filtered_question2.json"
OUTPUT_FILE = "./result/cluster_citation_analysis.json"

BI_ENCODER_MODEL = 'all-MiniLM-L6-v2'

# 聚类配置: 1.0 - 0.8 = 0.2
# 意味着余弦相似度 > 0.8 (即距离 < 0.2) 的文档将被视为“同一簇”
CLUSTER_DISTANCE_THRESHOLD = 0.2

# --- 2. 确保目录存在 ---
output_directory = os.path.dirname(OUTPUT_FILE)
if output_directory:
    os.makedirs(output_directory, exist_ok=True)

# --- 3. 加载模型和数据 ---
print(f"正在加载 {BI_ENCODER_MODEL} 模型...")
device = 'cuda' if torch.cuda.is_available() else 'cpu'
bi_encoder = SentenceTransformer(BI_ENCODER_MODEL, device=device)
print(f"正在读取输入文件: {INPUT_FILE}")
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)
data_list = data.get('incomplete_cite_list')
if data_list is None:
    print("错误: 在 JSON 中找不到 'incomplete_cite_list' 键。")
    exit()

# --- 4. 主分析循环 ---
all_analysis_results = []
all_icr_scores = []
all_ccp_scores = []

print(f"开始分析 {len(data_list)} 个样本...")
for item in tqdm(data_list):
    try:
        example = item["example"]
        flags = item["flags"]
        doc_texts = [
            doc.get("raw_text", doc.get("clean_text", "")) 
            for doc in example["document"]
        ]

        if len(flags) != len(doc_texts):
            continue

        # --- 5. 计算聚类 ---
        doc_embeddings_np = bi_encoder.encode(doc_texts, convert_to_tensor=True).cpu().numpy()
        
        cluster_model = AgglomerativeClustering(
            n_clusters=None, 
            distance_threshold=CLUSTER_DISTANCE_THRESHOLD, 
            metric='cosine',    # <--- 已修改为 'metric'
            linkage='average'
        )
        
        cluster_labels = cluster_model.fit_predict(doc_embeddings_np)
        num_clusters = cluster_model.n_clusters_
        
        # --- 6. (新) 计算指标 1: 簇引用率 (ICR) ---
        cited_indices = [i for i, flag in enumerate(flags) if flag == 1]
        
        icr_score = float('nan')
        if len(cited_indices) > 0:
            # 获取所有被引用文档所在的簇的 ID
            cited_cluster_ids = {cluster_labels[i] for i in cited_indices}
            
            num_cited = len(cited_indices)
            num_unique_cited_clusters = len(cited_cluster_ids)
            
            icr_score = num_cited / num_unique_cited_clusters
            all_icr_scores.append(icr_score)
        
        # --- 7. (新) 计算指标 2: 簇引用纯度 (CCP) ---
        cluster_purities = []
        for cluster_id in range(num_clusters):
            # 获取这个簇里的所有文档
            docs_in_cluster = [i for i, label in enumerate(cluster_labels) if label == cluster_id]
            if not docs_in_cluster:
                continue
                
            # 获取这些文档的 flags
            flags_in_cluster = [flags[i] for i in docs_in_cluster]
            
            # 计算这个簇被引用的平均比例
            mean_flag = np.mean(flags_in_cluster)
            
            # “纯度” = 偏离 0.5 (随机) 的程度
            # 如果 100% 被引用 (mean=1.0)，纯度为 1.0
            # 如果 100% 未引用 (mean=0.0)，纯度也为 1.0
            purity = max(mean_flag, 1.0 - mean_flag)
            cluster_purities.append(purity)

        ccp_score = np.mean(cluster_purities) if cluster_purities else float('nan')
        if not np.isnan(ccp_score):
            all_ccp_scores.append(ccp_score)

        # --- 8. 存储所有结果 ---
        all_analysis_results.append({
            "example_id": example.get("id", "N/A"),
            "cluster_labels": cluster_labels.tolist(), # [0, 1, 0, 2, 1]
            "citation_flags": flags,                  # [1, 0, 1, 1, 0]
            "icr_score": icr_score,
            "ccp_score": ccp_score
        })

    except Exception as e:
        print(f"处理样本 {example.get('id', 'N/A')} 时发生错误: {e}")

# --- 9. 保存最终的 JSON 文件 ---
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(all_analysis_results, f, indent=4)

print(f"\n--- 分析完成 ---")
print(f"完整的聚类引用分析已保存到: {OUTPUT_FILE}")

# --- 10. 打印总体平均指标 ---
if all_icr_scores:
    average_icr = np.nanmean(all_icr_scores)
    print(f"\n平均簇引用率 (ICR): {average_icr:.4f}")
    if average_icr == 1.0:
        print("  (解读: 完美的“信息广度”，模型倾向于从不同簇中各取一个。)")
    else:
        print(f"  (解读: 倾向于“信息深度”，模型平均会从一个语义簇中引用 {average_icr:.2f} 篇文档。)")

if all_ccp_scores:
    average_ccp = np.nanmean(all_ccp_scores)
    print(f"\n平均簇引用纯度 (CCP): {average_ccp:.4f}")
    if average_ccp > 0.9:
        print("  (解读: 模型倾向于“同等对待”一个簇中的所有文档（要么全引，要么全不引）。)")
    elif average_ccp < 0.6:
        print("  (解读: 模型的引用决策在簇内是“混乱的”，会从一个簇中同时引用和不引用。)")