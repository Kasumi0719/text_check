import time

from sentence_transformers import SentenceTransformer
import os

import config.settings

os.environ["CUDA_VISIBLE_DEVICES"] = "1"
# model = SentenceTransformer('moka-ai/m3e-large', cache_folder= config.settings.MODEL_BASE_DIR.get('base_path') + "/m3e-large")
model_path = config.settings.MODEL_BASE_DIR.get('base_path') + "/m3e-large/models--moka-ai--m3e-large/snapshots/12900375086c37ba5d83d1e417b21dc7d1d1f388"  # 替换为你本地模型的实际路径
model = SentenceTransformer(model_path)
#Our sentences we like
sentences = [
    '* Moka 此文本嵌入模型由 MokaAI 训练并开源，训练脚本使用 uniem',
    '* Massive 此文本嵌入模型通过**千万级**的中文句对数据集进行训练',
    '* Mixed 此文本嵌入模型支持中英双语的同质文本相似度计算，异质文本检索等功能，未来还会支持代码检索，ALL in one'
]
def m3e_large_embedding(chunks):
    embeddings = model.encode(chunks, normalize_embeddings=True)
    return embeddings

if __name__ == "__main__":
    sentence = '* Moka 此文本嵌入模型由 MokaAI 训练并开源，训练脚本使用 uniem'
    print(m3e_large_embedding(sentence))
