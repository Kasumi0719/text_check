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


# model = SentenceTransformer('BAAI/bge-large-zh-v1.5', cache_folder= config.settings.MODEL_BASE_DIR.get('base_path') + "/bge-large")
model_path = config.settings.MODEL_BASE_DIR.get('base_path') + "/bge-large/models--BAAI--bge-large-zh-v1.5/snapshots/79e7739b6ab944e86d6171e44d24c997fc1e0116"  # 替换为你本地模型的实际路径
model = SentenceTransformer(model_path)

def bge_large_embedding(sentences):
    embeddings = model.encode(sentences, normalize_embeddings=True)
    return embeddings

if __name__ == "__main__":
    sentence = '* Moka 此文本嵌入模型由 MokaAI 训练并开源，训练脚本使用 uniem'
    bge_large_embedding(sentence)
