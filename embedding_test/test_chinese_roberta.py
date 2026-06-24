from sentence_transformers import SentenceTransformer
import os
import time

import config.settings

os.environ["CUDA_VISIBLE_DEVICES"] = "1"

sentences = [
    '* Moka 此文本嵌入模型由 MokaAI 训练并开源，训练脚本使用 uniem',
    '* Massive 此文本嵌入模型通过**千万级**的中文句对数据集进行训练',
    '* Mixed 此文本嵌入模型支持中英双语的同质文本相似度计算，异质文本检索等功能，未来还会支持代码检索，ALL in one'
]

# model = SentenceTransformer('hfl/chinese-roberta-wwm-ext', cache_folder= config.settings.MODEL_BASE_DIR.get('base_path') + "/chinese-roberta")
model_path = config.settings.MODEL_BASE_DIR.get('base_path') + "/chinese-roberta/models--hfl--chinese-roberta-wwm-ext/snapshots/5c58d0b8ec1d9014354d691c538661bf00bfdb44"  # 替换为你本地模型的实际路径
model = SentenceTransformer(model_path)

def chinese_roberta_embedding(chunks):
    embeddings = model.encode(chunks, normalize_embeddings=True)
    return embeddings

if __name__ == "__main__":
    sentence = '* Moka 此文本嵌入模型由 MokaAI 训练并开源，训练脚本使用 uniem'
    print(chinese_roberta_embedding(sentence))