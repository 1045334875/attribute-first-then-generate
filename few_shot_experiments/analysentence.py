import json
import torch
from sentence_transformers import SentenceTransformer, util
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lex_rank import LexRankSummarizer
import nltk
from tqdm import tqdm
import os
import numpy as np

# --- 1. 配置 ---
INPUT_FILE = "/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/LFQA/all_counts/filtered_question2.json"
OUTPUT_FILE = "./result/sentence_importance_analysis.json"
BI_ENCODER_MODEL = 'all-MiniLM-L6-v2'
LANGUAGE = "english" # 用于 sumy 分词

# --- 2. 确保目录和 NLTK 数据 ---
output_directory = os.path.dirname(OUTPUT_FILE)
if output_directory:
    os.makedirs(output_directory, exist_ok=True)
try:
    nltk.data.find('tokenizers/punkt')
except nltk.downloader.DownloadError:
    print("Downloading nltk 'punkt' tokenizer data...")
    nltk.download('punkt')

# --- 3. 加载模型 ---
print(f"正在加载 {BI_ENCODER_MODEL} 模型...")
device = 'cuda' if torch.cuda.is_available() else 'cpu'
bi_encoder = SentenceTransformer(BI_ENCODER_MODEL, device=device)
print(f"模型加载完毕，使用设备: {device}")

# --- 4. 加载数据 ---
print(f"正在读取输入文件: {INPUT_FILE}")
with open(INPUT_FILE, 'r', encoding='utf-8') as f:
    data = json.load(f)
data_list = data.get('incomplete_cite_list') # 假设数据在此键下
if data_list is None:
    print("错误: 在 JSON 中找不到 'incomplete_cite_list' 键。")
    exit()

# --- 5. 主分析循环 ---
analysis_results = []
print(f"开始分析 {len(data_list)} 个样本...")

for item in tqdm(data_list):
    try:
        example = item["example"]
        highlights = item.get("set_of_highlights_in_context", [])
        example_id = example.get("id", "N/A")
        
        # 用于存储该 example 的所有文档分析结果
        example_doc_analysis = {}

        # 遍历该 example 中的所有源文档
        for doc_index, doc_data in enumerate(example["document"]):
            
            doc_text = doc_data.get("raw_text", doc_data.get("clean_text", ""))
            if not doc_text:
                example_doc_analysis[f"doc_{doc_index}"] = {"error": "Document text is empty"}
                continue

            # --- 5a. 句子分割 (使用 NLTK) ---
            sentences = nltk.sent_tokenize(doc_text)
            if not sentences:
                example_doc_analysis[f"doc_{doc_index}"] = {"error": "No sentences found"}
                continue

            num_sentences = len(sentences)
            
            # --- 5b. 计算 LexRank 得分 (已修改以提高兼容性) ---
            parser = PlaintextParser.from_string(doc_text, Tokenizer(LANGUAGE))
            summarizer = LexRankSummarizer()
            lexrank_scores = [] # 初始化为空列表

            try:
                # 尝试标准方法
                if hasattr(summarizer, 'rate_sentences'):
                    lexrank_scores_dict = summarizer.rate_sentences(parser.document)
                    lexrank_scores = [lexrank_scores_dict.get(s, 0.0) for s in parser.document.sentences]
                
                # 如果标准方法失败，尝试备用方法
                elif hasattr(summarizer, '__call__'):
                    # 调用摘要器本身，尝试触发内部评分
                    # 我们请求所有句子，只是为了确保评分被计算
                    _ = summarizer(parser.document, len(parser.document.sentences)) 
                    
                    # 检查评分是否存储在 sentence_ranks 属性中
                    if hasattr(summarizer, 'sentence_ranks'):
                        lexrank_scores_dict = summarizer.sentence_ranks
                        lexrank_scores = [lexrank_scores_dict.get(s, 0.0) for s in parser.document.sentences]
                    else:
                        print(f"警告 (样本 {example_id}, 文档 {doc_index}): 无法通过备用方法获取 LexRank 分数。")
                        lexrank_scores = [0.0] * num_sentences # 使用默认值
                else:
                     print(f"警告 (样本 {example_id}, 文档 {doc_index}): 使用的 sumy 版本似乎没有评分方法。")
                     lexrank_scores = [0.0] * num_sentences # 使用默认值

            except Exception as e_lex:
                print(f"警告 (样本 {example_id}, 文档 {doc_index}): 计算 LexRank 时出错: {e_lex}")
                lexrank_scores = [0.0] * num_sentences # 出错时使用默认值
            
            # --- 5c. (后续代码不变) 计算与文档嵌入的相似度 ---
            # ...
            # --- 5c. 计算与文档嵌入的相似度 ---
            doc_embedding = bi_encoder.encode(doc_text, convert_to_tensor=True)
            sentence_embeddings = bi_encoder.encode(sentences, convert_to_tensor=True)
            cosine_similarities = util.cos_sim(doc_embedding, sentence_embeddings)[0]
            sim_to_doc_scores = cosine_similarities.cpu().numpy().tolist()

            # --- 5d. 整理所有句子的得分 ---
            all_sentence_scores = []
            for i, sent_text in enumerate(sentences):
                all_sentence_scores.append({
                    "sentence_index": i,
                    "text": sent_text,
                    "lexrank_score": lexrank_scores[i] if i < len(lexrank_scores) else 0.0,
                    "sim_to_doc_score": sim_to_doc_scores[i] if i < len(sim_to_doc_scores) else 0.0
                })

            # --- 5e. 分析被引用的句子 ---
            cited_sentence_analysis = []
            # 找到属于当前文档的 highlights
            doc_highlights = [h for h in highlights if h.get("documentFile") == str(doc_index)]

            for highlight in doc_highlights:
                # 使用 highlight 中提供的 sent_idx 来定位
                sent_idx = highlight.get("sent_idx")
                
                if sent_idx is not None and 0 <= sent_idx < num_sentences:
                    # 获取该句子的得分
                    highlight_lex_score = lexrank_scores[sent_idx] if sent_idx < len(lexrank_scores) else 0.0
                    highlight_sim_score = sim_to_doc_scores[sent_idx] if sent_idx < len(sim_to_doc_scores) else 0.0
                    
                    # 计算排名 (分数越高排名越靠前, rank=1 表示最高分)
                    # 注意：np.argsort 默认升序，加负号变降序。[::-1] 也可反转
                    lex_ranks = np.argsort(-np.array(lexrank_scores)).argsort()[sent_idx] + 1
                    sim_ranks = np.argsort(-np.array(sim_to_doc_scores)).argsort()[sent_idx] + 1
                    
                    # 检查是否是最高分
                    is_top_lex = (highlight_lex_score == max(lexrank_scores)) if lexrank_scores else False
                    is_top_sim = (highlight_sim_score == max(sim_to_doc_scores)) if sim_to_doc_scores else False

                    cited_sentence_analysis.append({
                        "cited_sent_idx": sent_idx,
                        "cited_sent_text": sentences[sent_idx], # 从分割结果中获取文本
                        "lexrank_score": highlight_lex_score,
                        "lexrank_rank": int(lex_ranks),
                        "is_top_lexrank": bool(is_top_lex),
                        "sim_to_doc_score": highlight_sim_score,
                        "sim_to_doc_rank": int(sim_ranks),
                        "is_top_sim_to_doc": bool(is_top_sim)
                    })
                else:
                    # 如果 sent_idx 无效或缺失
                    cited_sentence_analysis.append({
                        "error": "Invalid or missing 'sent_idx' in highlight",
                        "highlight_data": highlight # 包含原始highlight信息供调试
                    })

            # 存储该文档的分析结果
            example_doc_analysis[f"doc_{doc_index}"] = {
                "num_sentences": num_sentences,
                "all_sentences_scores": all_sentence_scores,
                "cited_sentences_analysis": cited_sentence_analysis
            }
            
        # 存储该 example 的完整分析
        analysis_results.append({
            "example_id": example_id,
            "document_analysis": example_doc_analysis
        })

    except Exception as e:
        print(f"处理样本 {example_id} 时发生严重错误: {e}")
        # 可以选择记录错误并继续，或停止
        analysis_results.append({
            "example_id": example_id,
            "error": f"Processing failed: {str(e)}"
        })

# --- 6. 保存最终的 JSON 文件 ---
print(f"\n分析完成，正在保存结果到 {OUTPUT_FILE}...")
with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(analysis_results, f, indent=4, ensure_ascii=False)

print("结果保存完毕。")