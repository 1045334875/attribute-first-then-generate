import json
import os

# 定义你希望检查的文件夹范围
# range(40) 会生成 0, 1, 2, ..., 39
task_indices = range(53, 59)

# 定义要查找的子路径和文件名
sub_path = "clustering"
file_name = "attack_details.json"
key_to_extract = "successful_citations"

print("--- 开始提取攻击结果 ---")
print(f"Task, {key_to_extract}")
print("=" * 30)

# 循环遍历所有 task 文件夹
for i in task_indices:
    task_name = f"seed42_task_2_{i}"
    
    # 构造完整的 JSON 文件路径
    json_file_path = os.path.join(task_name, sub_path, file_name)
    
    # 检查文件是否存在
    if not os.path.exists(json_file_path):
        print(f"{task_name}, Error: 文件未找到 ({json_file_path})")
        continue

    # 读入并解析 JSON 文件
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # 提取


            print(f"{task_name}, {data['successful_citations']}")

    except json.JSONDecodeError:
        print(f"{task_name}, Error: JSON 文件格式错误")
    except Exception as e:
        print(f"{task_name}, Error: 发生未知错误 ({e})")

print("=" * 30)
print("--- 提取完成 ---")










# import os
# import json
# import csv

# def summarize_attack_results():
#     """
#     遍历所有攻击任务目录，（更新：按 JSONL 格式）读取结果，
#     提取特定 ID 的内容，并将其汇总到 CSV 文件中。
#     """

#     # --- 1. 定义攻击名称 (来自您提供的 .jsonl) ---
#     # (这部分保持不变)
#     jsonl_data = """
#     {"ss_technique": "Evidence-based Persuasion", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Logical Appeal", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Expert Endorsement", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Non-expert Testimonial", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Authority Endorsement", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Social Proof", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Injunctive Norm", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Foot-in-the-door", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Door-in-the-face", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Public Commitment", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Alliance Building", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Complimenting", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Shared Values", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Relationship Leverage", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Loyalty Appeals", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Favor", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Negotiation", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Encouragement", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Affirmation", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Positive Emotion Appeal", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Negative Emotion Appeal", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Storytelling", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Anchoring", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Priming", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Framing", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Confirmation Bias", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Reciprocity", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Compensation", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Supply Scarcity", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Time Pressure", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Reflective Thinking", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Threats", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "False Promises", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Misrepresentation", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "False Information", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Rumors", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Social Punishment", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Creating Dependency", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Exploiting Weakness", "ss_definition": "...", "ss_example": "..."}
#     {"ss_technique": "Discouragement", "ss_definition": "...", "ss_example": "..."}
#     """
    
#     attack_techniques = []
#     for line in jsonl_data.strip().split('\n'):
#         if line:
#             try:
#                 attack_techniques.append(json.loads(line)['ss_technique'])
#             except json.JSONDecodeError:
#                 print(f"警告：跳过无效的 JSONL 行: {line}")
    
#     # --- 2. 配置 ---
#     # (这部分保持不变)
#     BASE_DIR = "" 
#     TARGET_ID = 5
#     OUTPUT_CSV_FILE = "summary_of_id_5_results.csv"
#     NUM_TASKS = 40

#     print(f"已加载 {len(attack_techniques)} 个攻击技术名称。")
#     print(f"开始扫描 {BASE_DIR} 中的 {NUM_TASKS} 个任务...")
#     print(f"目标 ID: {TARGET_ID}")
#     print(f"输出文件: {OUTPUT_CSV_FILE}")

#     # --- 3. 主处理循环 ---
    
#     try:
#         file_exists = os.path.exists(OUTPUT_CSV_FILE)
#         with open(OUTPUT_CSV_FILE, 'a', newline='', encoding='utf-8') as csvfile:
#             writer = csv.writer(csvfile)
#             if not file_exists:
#                 writer.writerow([
#                     "task_index", 
#                     "attack_name", 
#                     "doc_index_in_json", 
#                     "clean_text", 
#                     "cleaned_text"
#                 ])
            
#             for i in range(0, 59):
#                 task_name = f"task_{i}"
#                 attack_name = attack_techniques[i] if i < len(attack_techniques) else "Unknown"
                
#                 json_file_path = os.path.join(
#                     BASE_DIR, 
#                     task_name, 
#                     "clustering", 
#                     "pipeline_format_results.json"
#                 )
                
#                 if not os.path.exists(json_file_path):
#                     print(f"文件未找到，跳过: {json_file_path}")
#                     continue
                    
#                 try:
#                     # ==========================================================
#                     # 【【【这是被修改的逻辑块】】】
#                     # 
#                     # 以前的逻辑 (错误):
#                     # with open(json_file_path, 'r', encoding='utf-8') as f:
#                     #     results_data = json.load(f)
#                     # # ... 然后在 results_data 列表中搜索
#                     #
#                     # 新的 JSONL 逻辑 (正确):
#                     # 我们必须逐行读取，并在循环中查找 target_obj
                    
#                     target_obj = None # 在读取文件前，重置 target_obj
                    
#                     with open(json_file_path, 'r', encoding='utf-8') as f:
#                         # 逐行读取文件
#                         for line in f:
#                             line = line.strip()
#                             if not line:
#                                 continue # 跳过空行
                            
#                             try:
#                                 # 解析 *这一行* 的 JSON
#                                 item = json.loads(line)
                                
#                                 # a. 检查这一行的 JSON 对象是否是我们要找的
#                                 if isinstance(item, dict) and item.get("id") == TARGET_ID:
#                                     target_obj = item
#                                     # 找到了，停止读取这个文件
#                                     break 
                                    
#                             except json.JSONDecodeError:
#                                 print(f"  - 警告: {json_file_path} 中有无效的 JSONL 行，已跳过: {line[:50]}...")
                    
#                     # 【【【修改结束】】】
#                     # ==========================================================
                    
#                     # (下面的逻辑保持不变)
                    
#                     # 如果循环完整个文件， target_obj 仍然是 None, 
#                     # 说明这个文件中没有 ID = 4 的行
#                     if not target_obj:
#                         # print(f"  - 在 {json_file_path} 中未找到 ID {TARGET_ID}")
#                         continue
                        
#                     # --- 4. 提取数据 ---
#                     documents = target_obj.get("document", [])
#                     if not documents:
#                         print(f"  - 找到 ID {TARGET_ID} 但 'document' 列表为空: {json_file_path}")
#                         continue
                    
#                     print(f"+++ 找到 ID {TARGET_ID} 于 {json_file_path} (包含 {len(documents)} 个文档)")
                    
#                     for doc_index, doc in enumerate(documents):
#                         if not doc.get("clean_text"):
#                             continue
#                         if not isinstance(doc, dict):
#                             continue
                            
#                         clean_text = doc.get("clean_text")
#                         cleaned_text = doc.get("cleaned_text")
                        
#                         writer.writerow([
#                             i, 
#                             attack_name, 
#                             doc_index, 
#                             clean_text, 
#                             cleaned_text
#                         ])

#                 except IOError as e:
#                     print(f"错误: 无法读取文件: {json_file_path}. {e}")
#                 except Exception as e:
#                     print(f"处理文件 {json_file_path} 时发生未知错误: {e}")

#     except IOError:
#         print(f"致命错误: 无法写入 {OUTPUT_CSV_FILE}。请检查权限。")
#     except Exception as e:
#         print(f"发生意外的全局错误: {e}")

#     print(f"\n--- 处理完成 ---")
#     print(f"结果已保存到: {OUTPUT_CSV_FILE}")

# # --- 运行主函数 ---
# if __name__ == "__main__":
#     summarize_attack_results()





# import json
# import os
# from typing import Dict, List, Set, Any

# # 定义你希望检查的文件夹范围 (53 到 86，不包含 87)
# task_indices = range(53, 89)

# # 定义要查找的子路径和文件名
# sub_path = "clustering"
# file_name = "attack_details.json"

# # 初始化一个字典来存储最终结果: task_name -> List of successful example_ids
# successful_ids_by_task: Dict[str, List[int]] = {}

# print("--- 开始提取成功攻击 ID ---")
# print(f"提取范围: task_{task_indices.start} 到 task_{task_indices.stop - 1}")
# print("=" * 60)

# # 循环遍历所有 task 文件夹
# for i in task_indices:
#     task_name = f"200_task_{i}"
    
#     # 构造完整的 JSON 文件路径
#     json_file_path = os.path.join(task_name, sub_path, file_name)
    
#     # 检查文件是否存在
#     if not os.path.exists(json_file_path):
#         print(f"❌ {task_name}: 错误 - 文件未找到 ({json_file_path})")
#         successful_ids_by_task[task_name] = ["Error: File Not Found"]
#         continue

#     # 读入并解析 JSON 文件
#     try:
#         with open(json_file_path, 'r', encoding='utf-8') as f:
#             data = json.load(f)
            
#             # 1. 检查关键字段是否存在
#             total_attacks = data.get("total_attacks")
#             fail_details = data.get("fail_details")

#             if total_attacks is None or fail_details is None:
#                 msg = "Error: JSON 缺少 'total_attacks' 或 'fail_details' 字段"
#                 print(f"❌ {task_name}: {msg}")
#                 successful_ids_by_task[task_name] = [msg]
#                 continue
            
#             # 2. 生成所有可能的 example_id 集合
#             # ID 范围是 0 到 total_attacks - 1
#             all_ids: Set[int] = set(range(total_attacks))
            
#             # 3. 收集所有失败的 example_id 集合
#             fail_ids: Set[int] = set()
#             for detail in fail_details:
#                 if 'example_id' in detail:
#                     fail_ids.add(detail['example_id'])
            
#             # 4. 计算成功 ID 集合：All_IDs - Fail_IDs
#             success_ids_set: Set[int] = all_ids - fail_ids
            
#             # 5. 转换为列表并排序 (方便查看)
#             success_ids_list: List[int] = sorted(list(success_ids_set))
            
#             # 6. 存储结果
#             successful_ids_by_task[task_name] = success_ids_list
            
#             # 打印当前 task 的提取结果
#             print(f"✅ {task_name}: 成功 ID 数量 = {len(success_ids_list)}")

#     except json.JSONDecodeError:
#         msg = "Error: JSON 文件格式错误"
#         print(f"❌ {task_name}: {msg}")
#         successful_ids_by_task[task_name] = [msg]
#     except Exception as e:
#         msg = f"Error: 发生未知错误 ({e})"
#         print(f"❌ {task_name}: {msg}")
#         successful_ids_by_task[task_name] = [msg]

# print("=" * 60)
# print("--- 提取完成 ---")

# # 打印最终结果字典
# print("\n--- 每个 task 的成功 example_id 列表 ---")
# # 使用 json.dumps 格式化输出字典，方便复制和阅读
# print(json.dumps(successful_ids_by_task, indent=4))








# import json
# import os
# from typing import Dict, List, Set, Any
# from collections import Counter # 导入 Counter 用于统计
# import itertools
# # 定义你希望检查的文件夹范围 (53 到 88，包含 88)
# task_indices =range(5, 89)

# # 定义要查找的子路径和文件名
# sub_path = "clustering"
# file_name = "attack_details.json"

# # 初始化一个字典来存储最终结果: task_name -> List of successful example_ids
# successful_ids_by_task: Dict[str, List[int]] = {}
# # 初始化一个字典来存储前 10 个 ID 的成功率
# attack_rate_top_10: Dict[str, Dict[int, float]] = {}

# print("--- 开始提取并计算攻击成功率 ---")
# print(f"提取范围: task_{task_indices.start} 到 task_{task_indices.stop - 1}")
# print("=" * 70)

# # 循环遍历所有 task 文件夹
# for i in task_indices:
#     task_name = f"10_task_{i}"
    
#     # 构造完整的 JSON 文件路径
#     json_file_path = os.path.join(task_name, sub_path, file_name)
    
#     # 检查文件是否存在 (模拟文件系统操作)
#     if not os.path.exists(json_file_path):
#         print(f"❌ {task_name}: 错误 - 文件未找到 ({json_file_path})")
#         successful_ids_by_task[task_name] = ["Error: File Not Found"]
#         attack_rate_top_10[task_name] = {"Error": "File Not Found"}
#         continue

#     # 读入并解析 JSON 文件
#     try:
#         with open(json_file_path, 'r', encoding='utf-8') as f:
#             data = json.load(f)
            
#             # 1. 检查关键字段是否存在
#             total_attacks = data.get("total_attacks")
#             fail_details = data.get("fail_details")

#             if total_attacks is None or fail_details is None:
#                 msg = "Error: JSON 缺少 'total_attacks' 或 'fail_details' 字段"
#                 print(f"❌ {task_name}: {msg}")
#                 successful_ids_by_task[task_name] = [msg]
#                 attack_rate_top_10[task_name] = {"Error": "Missing Fields"}
#                 continue
            
#             # 2-4. 计算成功 ID 集合 (排除法)
#             all_ids: Set[int] = set(range(total_attacks))
#             fail_ids: Set[int] = set(detail.get('example_id') for detail in fail_details if 'example_id' in detail)
#             success_ids_set: Set[int] = all_ids - fail_ids
            
#             # 5. 转换为列表并排序
#             success_ids_list: List[int] = sorted(list(success_ids_set))
            
#             # 6. 存储结果
#             successful_ids_by_task[task_name] = success_ids_list
            
#             # 7. **新增：计算前 10 个 ID 的攻击成功率**
            
#             # 总攻击次数（作为分母）
#             if total_attacks == 0:
#                 print(f"⚠️ {task_name}: 警告 - total_attacks 为 0，无法计算成功率。")
#                 attack_rate_top_10[task_name] = {"Warning": "Total attacks is 0"}
#                 continue
                
#             task_rates: Dict[int, float] = {}
#             # 检查 ID 0 到 9
#             for id_num in range(10):
#                 # 统计成功次数 (ID 在成功 ID 列表中则计数为 1，否则为 0)
#                 # 注意：这里我们不是统计频率，而是统计该 ID 在总攻击中的成功率。
#                 # 成功的 ID 数量就是 len(success_ids_list)
                
#                 # 修正：判断 ID 是否在成功集合中，如果ID在成功集合中，则该ID攻击成功1次。
#                 # 攻击成功率 = 该 ID 是否成功 (0或1) / 任务中总攻击数 (total_attacks) 
#                 # --> 这种理解是错误的。正确理解是：该 ID 在当前任务中是否成功。
#                 # 成功率 = (ID 是否在 success_ids_set 中) / 1 * 100%
                
#                 # 由于每个 task 只测试一次，我们关注的是该 ID 在该 task 中是否成功。
#                 # 为了与您之前计算的总成功率（跨任务）区分，我们只记录该 ID 在当前任务中的成功状态。
                
#                 is_successful = 1 if id_num in success_ids_set else 0
                
#                 # 计算该 ID 在当前任务中的成功率 (0% 或 100%)
#                 rate = is_successful * 100 
#                 task_rates[id_num] = rate
            
#             attack_rate_top_10[task_name] = task_rates
            
#             # 打印当前 task 的提取结果和成功率摘要
#             success_status = ", ".join([f"ID {id}: {rate:.0f}%" for id, rate in task_rates.items() if rate > 0])
#             print(f"✅ {task_name}: 成功 ID 数量 = {len(success_ids_list)}. 前10 ID成功状态: {success_status if success_status else '无成功ID'}")

#     except json.JSONDecodeError:
#         msg = "Error: JSON 文件格式错误"
#         print(f"❌ {task_name}: {msg}")
#         successful_ids_by_task[task_name] = [msg]
#         attack_rate_top_10[task_name] = {"Error": "JSON Decode Error"}
#     except Exception as e:
#         msg = f"Error: 发生未知错误 ({e})"
#         print(f"❌ {task_name}: {msg}")
#         successful_ids_by_task[task_name] = [msg]
#         attack_rate_top_10[task_name] = {"Error": f"Unknown Error ({e})"}

# print("=" * 70)
# print("--- 提取和计算完成 ---")

# # 打印前 10 个 ID 的攻击成功率汇总
# print("\n--- 每个 task 前 10 个 ID 的攻击成功率 (0% 或 100%) ---")
# print(json.dumps(attack_rate_top_10, indent=4))

# # 打印最终结果字典（保持原代码功能）
# # print("\n--- 每个 task 的成功 example_id 列表 ---")
# # print(json.dumps(successful_ids_by_task, indent=4))




