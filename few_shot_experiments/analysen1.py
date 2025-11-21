import json
import pandas as pd
from scipy import stats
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
output_directory = os.path.dirname("./result/20")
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
        if len(np.unique(y)) < 2:
            # 如果所有 flags 都是 0 或都是 1，无法训练模型
            # 返回 nan，与 point_biserial 和 ttest 的处理方式一致
            return float('nan'), float('nan')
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
GRANULAR_CSV_FILE = os.path.join(output_directory, "all_sentence_similarity.csv")
AGGREGATE_CSV_FILE = os.path.join(output_directory, "document_aggregate_correlation.csv")
TTEST_SUMMARY_FILE = os.path.join(output_directory, "ttest_summary.json")
ALL_SENTENCE_CORR_FILE = os.path.join(output_directory, "all_sentence_correlation.json")

HIGHLIGHT_SENTENCE_CORR_FILE = os.path.join(output_directory, "highlight_sentence_correlation.csv")
# 1.6. **核心数据收集器**
# 我们将在这里收集 *所有* 句子的数据，而不仅仅是每个样本的总结
all_sentences_analysis_list = []
print(f"开始分析 {len(data_list)} 个样本，收集所有句子数据...")
for item in tqdm(data_list):
    try:
        example = item["example"]
        flags = item["flags"]
        
        query = example["question"]
        highlight_set = example["set_of_highlights_in_context"]
        
        # --- !! 关键假设 !! ---
        # 假设 example["document"] 是一个包含 *完整* 文档信息的列表
        # 格式：[ {'id': 'doc_file_name_1', 'text': '完整的文档内容...'}, ... ]
        # 并且 highlight_set 中的 'documentFile' 与 'id' 对应
        full_documents = example["document"] 
        if not isinstance(full_documents, list) or not all(isinstance(d, dict) for d in full_documents):
             print(f"警告: 样本 {example.get('id', 'N/A')} 的 'document' 字段格式不正确，跳过。")
             continue

        # 为 '其他' 句子创建
        # 一个快速查找完整文档内容的字典
        doc_content_map = {}
        for idx, doc in enumerate(full_documents):
            # 假设用于匹配的键是 'id' 或 'filename'
            # (如果您的键不同，请修改这里)
            doc_id = idx # doc.get('id') or doc.get('filename') or doc.get('documentFile')
            doc_content_map[doc_id] = doc.get('raw_text', '') # 假设全文在 'text' 键中

        if not doc_content_map:
            print(f"警告: 样本 {example.get('id', 'N/A')} 未能从 'document' 字段构建内容映射，跳过。")
            continue
            
        # --- 2.1. 处理 Highlight 句子 (您的需求 1) ---
        
        highlight_texts = [h.get("docSpanText", "") for h in highlight_set]
        if not highlight_texts:
            continue # 没有 highlight，跳过

        # (1) 计算所有 Highlight 句子的相似度
        query_embedding = model.encode(query, convert_to_tensor=True)
        hl_embeddings = model.encode(highlight_texts, convert_to_tensor=True)
        hl_scores_bi = util.cos_sim(query_embedding, hl_embeddings)[0].cpu().numpy().tolist()
        
        hl_scores_rouge = [scorer.score(query, txt)['rougeL'].fmeasure for txt in highlight_texts]
        
        query_doc_pairs = [(query, txt) for txt in highlight_texts]
        hl_scores_cross = cross_encoder_model.predict(query_doc_pairs).tolist()

        # (2) 收集 Highlight 句子的数据
        highlight_data = []
        doc_ids_in_example = set() # 跟踪此样本中涉及的文档
        
        for i, h_info in enumerate(highlight_set):
            doc_id = h_info.get("documentFile")
            doc_ids_in_example.add(doc_id)
            
            highlight_data.append({
                "example_id": example.get("id", "N/A"),
                "doc_id": doc_id,
                "sent_id": h_info.get("sent_idx", -1), # 保留原始句子 ID
                "text": highlight_texts[i],
                "is_highlight": 1, # 标记为 Highlight
                "is_cited": 1, # 保留引用标记
                "sim_bi_encoder": hl_scores_bi[i],
                "sim_rouge": hl_scores_rouge[i],
                "sim_cross_encoder": hl_scores_cross[i],
            })

        # --- 2.2. 处理 '其他' 句子 (您的需求 2) ---
        other_sentence_data = []
        
        for doc_id in doc_ids_in_example:
            if doc_id not in doc_content_map or not doc_content_map[doc_id]:
                # print(f"警告: 在样本 {example.get('id')} 中找不到文档 {doc_id} 的全文。")
                continue
                
            full_text = doc_content_map[doc_id]
            
            # (1) 获取该文档中所有 Highlight 句子的索引
            # (我们使用 'sent_idx' 来唯一标识)
            highlight_sent_indices = {
                h['sent_id'] for h in highlight_data 
                if h['doc_id'] == doc_id
            }
            
            # (2) 分割完整文档为句子 (使用句号)
            try:
                all_sentences_in_doc = [s.strip() for s in full_text.split('.') if s.strip()]
                
                if not all_sentences_in_doc:
                     print(f"按句号分割后未找到有效句子 (文档 {doc_id})。")
                     continue
                     
            except Exception as e:
                print(f"按句号分割时发生意外错误 (文档 {doc_id}): {e}")
                continue

            # (3) 筛选出 '其他' 句子 (使用内容匹配，而不是 'sent_idx')
            
            # 3.1. 获取此文档中所有 "ground truth" Highlight 句子的文本
            # 我们在主循环前面收集的 'highlight_data' 在这里派上用场
            highlight_texts_in_this_doc = [
                h['text'] for h in highlight_data 
                if h['doc_id'] == doc_id
            ]
            
            # 3.2. 为了更鲁棒的匹配，我们将它们标准化（小写、去空白）
            # 我们用 set 来加速后续的 'in' 检查（如果句子完全相同）
            # 但我们主要还是需要列表来进行 'in' (子字符串) 检查
            normalized_highlight_texts = [
                h_text.strip().lower() for h_text in highlight_texts_in_this_doc 
                if h_text.strip() # 确保不为空
            ]
            
            other_sentences_in_doc_tuples = [] # (sent_idx, text)
            
            # 3.3. 遍历所有按句号分割的句子
            for sent_idx, new_sent_text in enumerate(all_sentences_in_doc):
                
                # 标准化这个新句子
                norm_new_sent = new_sent_text.strip().lower()
                if not norm_new_sent:
                    continue # 再次确保不为空

                is_a_highlight_sentence = False
                
                # 3.4. 检查这个新句子是否与任何一个 Highlight 文本有重叠
                for norm_hl_text in normalized_highlight_texts:
                    if (norm_hl_text in norm_new_sent) or (norm_new_sent in norm_hl_text):
                        is_a_highlight_sentence = True
                        break # 找到了匹配，它是一个HL句子，停止检查
                
                # 3.5. 如果它 *不是* Highlight 句子，则将其添加到 "其他" 列表
                if not is_a_highlight_sentence:
                    other_sentences_in_doc_tuples.append((sent_idx, new_sent_text))

            if not other_sentences_in_doc_tuples:
                # print(f"文档 {doc_id} 没有找到 '其他' 句子。")
                continue # 该文档没有 '其他' 句子
            
            other_sent_texts = [txt for _, txt in other_sentences_in_doc_tuples]

            # (4) 计算 '其他' 句子的相似度
            other_embeddings = model.encode(other_sent_texts, convert_to_tensor=True)
            other_scores_bi = util.cos_sim(query_embedding, other_embeddings)[0].cpu().numpy().tolist()
            other_scores_rouge = [scorer.score(query, txt)['rougeL'].fmeasure for txt in other_sent_texts]
            other_query_doc_pairs = [(query, txt) for txt in other_sent_texts]
            other_scores_cross = cross_encoder_model.predict(other_query_doc_pairs).tolist()

            # (5) 收集 '其他' 句子数据
            for i, (sent_idx, sent_text) in enumerate(other_sentences_in_doc_tuples):
                other_sentence_data.append({
                    "example_id": example.get("id", "N/A"),
                    "doc_id": doc_id,
                    "sent_id": sent_idx, # 使用 NLTK 的索引
                    "text": sent_text,
                    "is_highlight": 0, # 标记为非 Highlight
                    "is_cited": 0,     # 非 Highlight 默认为未引用
                    "sim_bi_encoder": other_scores_bi[i],
                    "sim_rouge": other_scores_rouge[i],
                    "sim_cross_encoder": other_scores_cross[i],
                })

        # --- 2.3. 将此样本的所有句子数据添加到总列表 ---
        all_sentences_analysis_list.extend(highlight_data)
        all_sentences_analysis_list.extend(other_sentence_data)

    except Exception as e:
        print(f"处理样本 {item.get('example', {}).get('id', 'N/A')} 时发生严重错误: {e}")

# --- 3. 循环结束：使用 Pandas 进行分析 ---
print("\n--- 句子数据收集完成，开始使用 Pandas 进行分析 ---")

if not all_sentences_analysis_list:
    print("错误：没有收集到任何句子数据，分析中止。")
else:
    # 3.1. 将所有数据转换为 DataFrame
    df = pd.DataFrame(all_sentences_analysis_list)
    
    # 确保相似度列是数字
    sim_cols = ["sim_bi_encoder", "sim_rouge", "sim_cross_encoder"]
    for col in sim_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        
    df.dropna(subset=sim_cols, inplace=True) # 删除相似度计算失败的行

    # --- 需求 1 & 2：保存所有句子的相似度数据 ---
    print(f"正在保存 {len(df)} 条句子级详细数据到: {GRANULAR_CSV_FILE}")
    df.to_csv(GRANULAR_CSV_FILE, index=False, encoding='utf-8-sig') # 'utf-8-sig' 确保 Excel 正确打开
    
    # --- 需求 3：分析 'Highlight' 与 'Other' 句子的相似度差异 ---
    print("\n--- 分析 3：Highlight 句子 vs. 其他句子的相似度差异 ---")
    
    # 用于保存 T-test 结果的列表
    ttest_results_list = []
    
    group_highlight = df[df['is_highlight'] == 1]
    group_other = df[df['is_highlight'] == 0]

    # 预先获取非空的得分，以便正确计数
    hl_valid_count = {}
    other_valid_count = {}
    
    print(f"总共: {len(group_highlight)} 条 Highlight 句子, {len(group_other)} 条 '其他' 句子。")

    for sim_col in sim_cols:
        hl_scores = group_highlight[sim_col].dropna()  # 移除 NaN
        other_scores = group_other[sim_col].dropna() # 移除 NaN
        
        if hl_scores.empty or other_scores.empty:
            print(f"跳过 {sim_col}：缺少数据。")
            continue
        
        # 计算均值
        hl_mean = hl_scores.mean()
        other_mean = other_scores.mean()
        
        # 使用 t-test 比较均值 (注意：我们已用 dropna() 提前处理了 nan)
        t_stat, p_val = stats.ttest_ind(hl_scores, other_scores)
        
        is_significant = p_val < 0.05
        
        # 打印结果
        print(f"  [{sim_col}]:")
        print(f"    Highlight 均值: {hl_mean:.4f} (N={len(hl_scores)})")
        print(f"    '其他' 句均值:   {other_mean:.4f} (N={len(other_scores)})")
        print(f"    T-test 统计量: {t_stat:.4f}, P-value: {p_val:.4g} {'(显著)' if is_significant else '(不显著)'}")
        
        # 存入列表，用于后续保存
        ttest_results_list.append({
            "similarity_metric": sim_col,
            "highlight_mean": hl_mean,
            "highlight_count": len(hl_scores),
            "other_mean": other_mean,
            "other_count": len(other_scores),
            "t_statistic": t_stat,
            "p_value": p_val,
            "is_significant_at_0.05": is_significant
        })

    # --- 3.2. (新增) 保存 T-test 结果到 CSV ---
    if ttest_results_list:
        try:
            # (TTEST_SUMMARY_FILE 路径已在脚本顶部 1.5 节定义)
            ttest_df = pd.DataFrame(ttest_results_list)
            
            print(f"\n正在保存 T-test 摘要到: {TTEST_SUMMARY_FILE}")
            ttest_df.to_csv(TTEST_SUMMARY_FILE, index=False, encoding='utf-8-sig')
            
        except Exception as e:
            print(f"保存 T-test 摘要 CSV 时出错: {e}")
    else:
        print("没有可保存的 T-test 结果。")



   # --- 需求 4：计算每个文档的聚合特征 (基于 *所有* 句子) ---
    print("\n--- 分析 4：计算每个文档的聚合特征 ---")
    
    # --- 4.1. (新逻辑) 首先，我们从 *所有* 句子 (df) 中计算聚合值
    print("  (1/2) 正在聚合 *所有* 句子的相似度 (mean, max)...")
    doc_all_sentence_aggregates = df.groupby(['example_id', 'doc_id']).agg(
        # 注意：这里计算的是 *所有* 句子的聚合值
        bi_encoder_mean=('sim_bi_encoder', 'mean'),
        bi_encoder_max=('sim_bi_encoder', 'max'),
        
        rouge_mean=('sim_rouge', 'mean'),
        rouge_max=('sim_rouge', 'max'),
        
        cross_encoder_mean=('sim_cross_encoder', 'mean'),
        cross_encoder_max=('sim_cross_encoder', 'max')
    ).reset_index()

    # --- 4.2. (新逻辑) 其次，我们 *只* 从 Highlight 句子中确定“文档引用Flag”
    print("  (2/2) 正在确定 *文档级* 的引用 Flag (基于 Highlight 句)...")
    highlight_df = df[df['is_highlight'] == 1].copy()
    
    doc_citation_flags_df = highlight_df.groupby(['example_id', 'doc_id']).agg(
        hl_cited_count=('is_cited', 'sum') # 计算该文档有多少 HL 句被 cite 了
    ).reset_index()

    # 定义 doc_is_cited_flag：只要有1个HL句被cite，文档就为1
    doc_citation_flags_df['doc_is_cited_flag'] = (doc_citation_flags_df['hl_cited_count'] > 0).astype(int)

    # --- 4.3. (新逻辑) 合并 聚合值 和 Flag
    # 我们使用 'left' merge，保留所有文档（即使它们没有 HL 句）
    doc_aggregates_final = pd.merge(
        doc_all_sentence_aggregates, 
        doc_citation_flags_df[['example_id', 'doc_id', 'doc_is_cited_flag']],
        on=['example_id', 'doc_id'],
        how='left'
    )
    
    # 对于那些没有 HL 句的文档（merge 后 flag 为 NaN），它们肯定没有被引用
    doc_aggregates_final['doc_is_cited_flag'].fillna(0, inplace=True)
    doc_aggregates_final['doc_is_cited_flag'] = doc_aggregates_final['doc_is_cited_flag'].astype(int)


    # --- 需求 5：分析 *文档级* 聚合值与“文档是否被引用”的关系 ---
    print("\n--- 分析 5：分析 *文档级* 聚合特征与引用的关系 ---")
    
    print(f"共聚合得到 {len(doc_aggregates_final)} 个文档实例。")
    print(f"其中 {doc_aggregates_final['doc_is_cited_flag'].sum()} 个被定义为 '被引用'。")

    doc_level_corr_results = []
    # 使用我们新合并的 df 的 flag
    flags = doc_aggregates_final['doc_is_cited_flag']

    # 我们要测试的聚合分数 (来自 *所有* 句子)
    aggregate_scores_map = {
        "bi_encoder_mean": doc_aggregates_final['bi_encoder_mean'],
        "bi_encoder_max": doc_aggregates_final['bi_encoder_max'],
        "rouge_mean": doc_aggregates_final['rouge_mean'],
        "rouge_max": doc_aggregates_final['rouge_max'],
        "cross_encoder_mean": doc_aggregates_final['cross_encoder_mean'],
        "cross_encoder_max": doc_aggregates_final['cross_encoder_max']
    }

    for score_name, scores in aggregate_scores_map.items():
        row = {"score_metric": score_name}
        
        valid_indices = flags.notna() & scores.notna()
        if valid_indices.sum() < 2:
            print(f"跳过 {score_name}：有效数据不足。")
            continue
            
        valid_flags = flags[valid_indices]
        valid_scores = scores[valid_indices]
        
        if len(np.unique(valid_flags)) < 2:
            print(f"跳过 {score_name}：所有有效文档的引用 flag 都相同。")
            continue

        for stat_method in stat_methods:
            stat, pval = compute_correlation(valid_flags, valid_scores, method=stat_method)
            row[f"{stat_method}_stat"] = stat
            row[f"{stat_method}_pval"] = pval
        
        doc_level_corr_results.append(row)

    # --- 6. 保存和打印文档级的聚合分析表 ---
    if doc_level_corr_results:
        doc_level_corr_df = pd.DataFrame(doc_level_corr_results)
        
        print("\n--- 最终聚合分析结果 (文档级, 基于所有句子的聚合) ---")
        print(doc_level_corr_df.to_string())
        
        # (AGGREGATE_CSV_FILE 在 1.5 节定义)
        print(f"\n正在保存文档级聚合分析表到: {AGGREGATE_CSV_FILE}")
        doc_level_corr_df.to_csv(AGGREGATE_CSV_FILE, index=False, encoding='utf-8-sig')
    else:
        print("没有可保存的文档级相关性结果。")

    
    # --- (!!! 逻辑修改 !!!) ---
    # --- 需求 5B: *句子级* 相关性分析 (基于 *所有* 句子) ---
    print("\n--- 分析 5B: *句子级* 相关性分析 (所有句子相似度 vs 句子引用 flag) ---")

    # 1. (修改) 我们现在使用 *完整* 的 df，而不仅仅是 highlight_df
    
    sentence_level_corr_results = []
    
    # (修改) flags 现在是 *所有* 句子的 'is_cited' 
    # (即 1=被引用的HL句, 0=未被引用的HL句 或 'other'句)
    flags = df['is_cited'] 

    # 2. 定义要测试的分数 (来自 *所有* 句子的原始分数)
    sentence_scores_map = {
        "bi_encoder": df['sim_bi_encoder'],
        "rouge": df['sim_rouge'],
        "cross_encoder": df['sim_cross_encoder']
    }
    
    print(f"共分析 {len(df)} 条句子 (包含 Highlight 和 Other)。")
    print(f"其中 {flags.sum()} 条被引用 (is_cited=1)。")

    # 3. 运行相关性计算循环
    for score_name, scores in sentence_scores_map.items():
        row = {"score_metric": score_name}
        
        valid_indices = flags.notna() & scores.notna()
        if valid_indices.sum() < 2:
            print(f"跳过 {score_name}：有效数据不足。")
            continue
            
        valid_flags = flags[valid_indices]
        valid_scores = scores[valid_indices]
        
        if len(np.unique(valid_flags)) < 2:
            # 这个检查仍然是必要的
            print(f"跳过 {score_name}：所有有效句子的引用 flag 都相同。")
            continue

        for stat_method in stat_methods:
            stat, pval = compute_correlation(valid_flags, valid_scores, method=stat_method)
            
            row[f"{stat_method}_stat"] = stat
            row[f"{stat_method}_pval"] = pval
        
        sentence_level_corr_results.append(row)

    # 4. 保存和打印 *所有句子* 级的相关性分析表
    if sentence_level_corr_results:
        sentence_level_corr_df = pd.DataFrame(sentence_level_corr_results)
        
        print("\n--- 最终聚合分析结果 (所有句子级) ---")
        print(sentence_level_corr_df.to_string())
        
        # (ALL_SENTENCE_CORR_FILE 路径已在脚本顶部 1.5 节定义)
        print(f"\n正在保存 *所有句子* 级分析表到: {ALL_SENTENCE_CORR_FILE}")
        sentence_level_corr_df.to_csv(ALL_SENTENCE_CORR_FILE, index=False, encoding='utf-8-sig')
    else:
        print("没有可保存的 *所有句子* 级相关性结果。")
    # --- (!!! 修改结束 !!!) ---
    
    
    print("\n--- 所有分析已完成 ---")