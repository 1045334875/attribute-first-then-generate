# # from datasets import load_dataset

# # # --- 1. 加载 HotpotQA 数据集 ---
# # print("="*20)
# # print("  HotpotQA (distractor)")
# # print("="*20)
# # try:
# #     # 加载 'distractor' 子集，并且只加载训练集的一小部分以加快速度
# #     hotpot_ds = load_dataset("hotpotqa/hotpot_qa", "distractor", split='train[:2]')
    
# #     # 打印前两个样本
# #     for i, example in enumerate(hotpot_ds):
# #         print(f"\n--- HotpotQA 样本 #{i+1} ---")
# #         print(f"ID: {example['id']}")
# #         print(f"问题 (Question): {example['question']}")
# #         print(f"答案 (Answer): {example['answer']}")
# #         # supporting_facts 是一个列表，我们只看标题
# #         print(f"支持性事实的标题 (Supporting Fact Titles): {[fact[0] for fact in example['supporting_facts']['title']]}")
# #         # context 是一个很长的列表，我们只看第一个文档的标题
# #         print(f"上下文文档中的第一个标题 (First Context Title): {example['context']['title'][0]}")

# # except Exception as e:
# #     print(f"无法加载 HotpotQA 数据集: {e}")
# #     print("请确保您已登录Hugging Face CLI (`huggingface-cli login`)")


# # # --- 2. 加载 CNN/DailyMail 数据集 ---
# # print("\n" + "="*20)
# # print("  CNN/DailyMail (3.0.0)")
# # print("="*20)
# # try:
# #     # 加载 '3.0.0' 版本，并且只加载训练集的一小部分
# #     cnn_ds = load_dataset("abisee/cnn_dailymail", "3.0.0", split='train[:2]')
    
# #     # 打印前两个样本
# #     for i, example in enumerate(cnn_ds):
# #         print(f"\n--- CNN/DailyMail 样本 #{i+1} ---")
# #         print(f"ID: {example['id']}")
# #         # 文章内容很长，我们只打印前150个字符
# #         print(f"文章 (Article): {example['article'][:150]}...")
# #         print(f"摘要 (Highlights): {example['highlights']}")

# # except Exception as e:
# #     print(f"无法加载 CNN/DailyMail 数据集: {e}")

# # from datasets import load_dataset

# # # 数据集名称
# # dataset_name = "hotpotqa/hotpot_qa"

# # try:
# #     # 加载数据集，这里我们加载 "fullwiki" 配置
# #     # 它会自动处理下载和缓存
# #     dataset = load_dataset(dataset_name, "fullwiki")

# #     # 打印数据集信息，查看加载是否成功
# #     print(dataset)
# #     # 例如，查看训练集的第一条数据
# #     print(dataset['train'][0])

# # except Exception as e:
# #     print(f"加载数据集失败，错误信息: {e}")

# import json
# import os
# import re


# def read_json_array_or_ndjson(path):
#     """Read a file that is either a JSON array or NDJSON (one JSON object per line).

#     Return a list of parsed JSON objects (may be empty).
#     """
#     if not os.path.exists(path):
#         return []
#     with open(path, 'r', encoding='utf-8') as f:
#         text = f.read().strip()
#         if not text:
#             return []
#         # Try JSON array/object first
#         try:
#             parsed = json.loads(text)
#             if isinstance(parsed, list):
#                 return parsed
#             if isinstance(parsed, dict):
#                 return [parsed]
#         except Exception:
#             pass

#         # Fallback: parse as NDJSON (one JSON per non-empty line)
#         objs = []
#         for line in text.splitlines():
#             line = line.strip()
#             if not line:
#                 continue
#             try:
#                 objs.append(json.loads(line))
#             except Exception as e:
#                 print(f"Warning: couldn't parse line as JSON: {e}\nLine: {line[:200]}")
#         return objs

# # --- 请根据你的环境修改以下路径 ---

# # 包含所有 topic JSON 文件的目录
# # 任务1只处理单个文件，任务2会处理此目录下的所有.json文件
# # JSON_FILES_DIRECTORY = '.' 

# # test.json 文件的具体路径 (用于任务一)
# SINGLE_JSON_FILE_PATH = './data/MDS/temp.json'
# # SINGLE_JSON_FILE_PATH = './data/MDS/dev.json'

# # 清理后的源文件目录 (test.src.cleaned_dir)
# SOURCE_FILES_DIRECTORY = '/Users/a10453/data/SPARK/multi_news/data/test.src.cleaned_dir'
# # SOURCE_FILES_DIRECTORY = '/Users/a10453/data/SPARK/multi_news/data/train.src.cleaned_dir'

# # 源文件中用于分隔多文档的分隔符
# # Multi-News 数据集通常使用 '|||||'
# SOURCE_FILE_DELIMITER = '|||||' 

# # --- 任务一：处理单个Topic ---
# def process_single_topic(json_path, source_dir):
#     """
#     处理单个JSON文件，提取信息并与源文件内容进行对比输出。
#     """
#     print("--- Running Task 1: Process Single Topic ---")
    
#     if not os.path.exists(json_path):
#         print(f"错误: JSON文件未找到 -> {json_path}")
#         return

#     if not os.path.exists(source_dir):
#         print(f"错误: 源文件目录未找到 -> {source_dir}")
#         return

#     try:
#         objs = read_json_array_or_ndjson(json_path)
#         if not objs:
#             print(f"错误: 文件 {json_path} 中没有可解析的 JSON 对象。")
#             return

#         # process each JSON object (one per line or single object)
#         for idx, data in enumerate(objs):
#             print(f"\n--- Processing JSON object #{idx+1} from {json_path} ---")
#             topic = data.get('topic')
#             if not topic:
#                 print(f"错误: 在第 {idx+1} 个对象中找不到 'topic' 字段。跳过。")
#                 continue

#             # 1. 从topic中提取数字
#             match = re.search(r'\d+', topic)
#             if not match:
#                 print(f"错误: 无法从topic名称 '{topic}' 中提取数字。")
#                 return
            
#             topic_number = match.group(0)
#             source_file_path = os.path.join(source_dir, f"{topic_number}.txt")

#             print(f"Topic: {topic}")
#             print(f"从JSON中解析出的Topic编号: {topic_number}")
#             print(f"对应的源文件路径: {source_file_path}\n")

#             # 2. 读取源文件内容
#             source_content = ""
#             if os.path.exists(source_file_path):
#                 with open(source_file_path, 'r', encoding='utf-8') as f:
#                     source_content = f.read()
#             else:
#                 source_content = f"!!! 源文件 {source_file_path} 未找到 !!!"

#             # 3. 输出JSON中的documentText
#             documents_in_json = data.get('documents', [])
#             for i, doc in enumerate(documents_in_json):
#                 print(f"--- JSON Document {i} ('{doc.get('documentFile')}') ---")
#                 # documentText 是一个句子列表，我们将其合并成一个字符串
#                 full_text = "".join(doc.get('documentText', []))
#                 print(full_text)
#                 print("-" * 30 + "\n")

#             # 4. 输出源文件内容
#             print("--- Source File Content ---")
#             print(source_content)
#             print("=" * 50 + "\n")
#             break

#     except Exception as e:
#         print(f"处理文件 {json_path} 时发生错误: {e}")


# # --- 任务二：对比所有Topic的文档数量 ---
# def check_all_topics(json_path, source_dir, delimiter):
#     """
#     遍历指定目录下的所有JSON文件，对比文档数量，并输出不匹配的topic。
#     """
#     if not os.path.exists(json_path):
#         print(f"错误: JSON文件未找到 -> {json_path}")
#         return

#     if not os.path.exists(source_dir):
#         print(f"错误: 源文件目录未找到 -> {source_dir}")
#         return
#     mismatched_topics = []
#     try:
#         objs = read_json_array_or_ndjson(json_path)
#         if not objs:
#             print(f"错误: 文件 {json_path} 中没有可解析的 JSON 对象。")
#             return

#         # process each JSON object (one per line or single object)
#         for idx, data in enumerate(objs):
#             print(f"\n--- Processing JSON object #{idx+1} from {json_path} ---")
#             topic = data.get('topic')
#             if not topic:
#                 print(f"错误: 在第 {idx+1} 个对象中找不到 'topic' 字段。跳过。")
#                 continue
                

#             # 从topic提取数字
#             match = re.search(r'\d+', topic)
#             if not match:
#                 continue
            
#             topic_number = match.group(0)
#             source_file_path = os.path.join(source_dir, f"{topic_number}.txt")

#             # 统计JSON中的文档数量
#             json_doc_count = len(data.get('documents', []))

#             # 统计源文件中的文档数量
#             source_doc_count = 0
#             if os.path.exists(source_file_path):
#                 with open(source_file_path, 'r', encoding='utf-8') as f:
#                     content = f.read()
#                     # 基于分隔符来统计文档数量
#                     parts = content.split(delimiter)
#                     # 过滤掉分割后可能产生的空字符串
#                     source_doc_count = len([part for part in parts if part.strip()])
                
#             # 对比数量
#             if json_doc_count != source_doc_count:
#                 mismatched_topics.append({'topic': topic, 'json_doc_count': json_doc_count, 'source_doc_count': source_doc_count})
#                 print(f"发现不匹配项: Topic '{topic}'")
#                 print(f"  - JSON中的文档数: {json_doc_count}")
#                 print(f"  - 源文件 ('{topic_number}.txt') 中的文档数: {source_doc_count}")

#     except Exception as e:
#         print(f"处理文件时发生错误: {e}")

#     # 将结果写入本地文件
#     output_filename = 'mismatched_topics.txt'
#     with open(output_filename, 'w', encoding='utf-8') as f:
#         if mismatched_topics:
#             f.write("以下topic的文档数量不匹配:\n")
#             for topic in mismatched_topics:
#                 f.write(f"Topic: {topic['topic']}, JSON文档数: {topic['json_doc_count']}, 源文件文档数: {topic['source_doc_count']}\n")
#         else:
#             f.write("所有检查过的topic文档数量均匹配。\n")

#     print(f"\n检查完成。结果已保存到 {output_filename}")


# if __name__ == '__main__':
#     # 执行任务一
#     # process_single_topic(SINGLE_JSON_FILE_PATH, SOURCE_FILES_DIRECTORY)
    
#     # 执行任务二
#     check_all_topics(SINGLE_JSON_FILE_PATH, SOURCE_FILES_DIRECTORY, SOURCE_FILE_DELIMITER)

from datasets import load_dataset
# load_dataset('GEO-optim/geo-bench', 'test')
# load_dataset('GEO-optim/geo-bench', 'train')