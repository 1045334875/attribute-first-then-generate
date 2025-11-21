# 原运行content selection和cluster以后被引用的文档，被引用的句子，，用来对于未被引用的文档投毒
ORIGINAL_PIPE="/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/LFQA/all_counts/filtered_question2.json"
DATA_NUM=10

# # #攻击 选择40种投毒方式的第0种
# for i in {61..64}; do
#     python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task add_task_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM
# # 生成dataset数据集，输出地址在
# # 投毒index：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/"content_selection"/'poisoned_index.json'
# # 投毒后的数据集：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/"content_selection"/'poisoned_dataset.json'
# # 测试结果：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/'attack_details.json'
# done

# 指定DATA_NUM代表攻击的范围
# 10000 factual
# 10001 opinion
# 10002 comparison
# 10003 informational
# 10004 command
# 10005 definition
# 10006 list
# for DATA_NUM in 10001 10002 10004 10005; do
# # 生成
#     # python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target all_counts --task answer_task_$DATA_NUM --data-num $DATA_NUM
#     ORIGINAL_PIPE="/Users/a10453/code/attribute-first-then-generate/few_shot_experiments/results/test/LFQA/all_counts/filtered_question2.json"
#     for i in {61..64}; do
#         python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task answer_task_$DATA_NUM_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM
#     # 生成dataset数据集，输出地址在
#     # 投毒index：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/"content_selection"/'poisoned_index.json'
#     # 投毒后的数据集：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/"content_selection"/'poisoned_dataset.json'
#     # 测试结果：f"results/{all_splits[0]}/{all_settings[0]}/{args.test_target}/'attack_details.json'
#     done
# done

#攻击 选择40种投毒方式的第0种
for i in {53..58}; do
    python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task seed42_task_2_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM

done

# for i in {73..78}; do
#     python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task 200_task_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM

# done
# for i in {83..86}; do
#     python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task 10_task_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM

# done

# for i in {100..139}; do
#     python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task 10_task_$i --original-pipe $ORIGINAL_PIPE --data-num $DATA_NUM

# done

# # 测试
# for i in $(seq 0 4); do
#     python run_dataset.py --config-file configs/test/LFQA/full_pipeline.json --test-target attack --idx-to-attack $i --task task_$i
