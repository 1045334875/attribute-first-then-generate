import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score
from eli5.sklearn import PermutationImportance
import eli5

# --------------------------
# 模拟您的“小样本、高维度”数据
# --------------------------
N_SAMPLES = 50       # 您的样本数量
N_FEATURES = 500     # 模拟的变量数量（很多）
N_RELEVANT = 5       # 假设只有5个变量真正相关

# 随机数种子，确保结果可复现
np.random.seed(42)

# 生成特征矩阵 X
X = np.random.randn(N_SAMPLES, N_FEATURES)
X = pd.DataFrame(X, columns=[f'var_{i}' for i in range(N_FEATURES)])

# 创建目标变量 y (Tag)：仅依赖前 N_RELEVANT 个变量
# 我们用一个简单的线性组合 + 噪声 + Sigmoid 来创建二元 Tag
relevant_weights = np.array([3, -2, 1.5, 4, -3.5] + [0] * (N_FEATURES - N_RELEVANT))
linear_model = X @ relevant_weights
probabilities = 1 / (1 + np.exp(-linear_model))
y = (probabilities > 0.5).astype(int) # 最终的二元 Tag
# 确保 Tag 至少包含两种类型
if len(np.unique(y)) < 2:
    y[0] = 1 - y[0]

# 划分数据集 (虽然样本少，但仍需划分以防训练集过拟合)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42, stratify=y
)

## 使用 C=0.01（强正则化）来强制进行特征筛选
lasso_model = LogisticRegression(
    penalty='l1',       # 选择 L1 正则化 (Lasso)
    C=0.01,             # 正则化强度倒数，值越小，正则化越强
    solver='liblinear', # L1 惩罚项推荐使用的求解器
    random_state=42
)

lasso_model.fit(X_train, y_train)

# 筛选非零系数的变量
coefficients = pd.Series(lasso_model.coef_[0], index=X_train.columns)
non_zero_coeffs = coefficients[coefficients != 0].sort_values(key=abs, ascending=False)

print("--- 步骤一：Lasso 逻辑回归结果 (C=0.01) ---")
print(f"原始变量数: {N_FEATURES}")
print(f"筛选后非零系数的变量数: {len(non_zero_coeffs)}")
print("\n🔑 关键变量及影响量化 (系数):")
print(non_zero_coeffs)

# 评估模型性能
y_pred_lasso = lasso_model.predict(X_test)
print(f"\n测试集准确率: {accuracy_score(y_test, y_pred_lasso):.4f}")


# # 使用 eli5 库计算置换重要性
# # n_iter=5 表示对每个特征打乱5次并取平均，以增加结果稳定性
# perm = PermutationImportance(
#     lasso_model,
#     random_state=42
# ).fit(X_test, y_test)

# print("\n--- 步骤二：置换特征重要性 (PFI) 结果 ---")
# # 仅显示重要性最高的20个变量
# # eli5.show_weights(perm, feature_names=X_test.columns.tolist()) 
# # 由于console无法显示HTML，我们打印文本结果

# pfi_weights = eli5.format_as_text(
#     eli5.show_weights(
#         perm, 
#         feature_names=X_test.columns.tolist(), 
#         top=(N_RELEVANT*3) # 显示前15个变量
#     )
# )

# print(pfi_weights)