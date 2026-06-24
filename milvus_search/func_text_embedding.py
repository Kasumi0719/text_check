'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/9 13:02
@Usage   ：token + embedding相关功能
'''
import json
import time

import requests
import torch
import config
from embedding_test.test_bge_large import bge_large_embedding
from embedding_test.test_chinese_roberta import chinese_roberta_embedding
from embedding_test.test_m3e_large import m3e_large_embedding


def Split_to_Chunks(content, chunk_size, overlap_size):
    character_index = 0
    chunks = []
    while character_index + chunk_size <= len(content):
        chunks.append(content[character_index : character_index + chunk_size])
        character_index += chunk_size - overlap_size
    chunks.append(content[character_index:])
    return chunks


class VectorDB:
    def __init__(self, tokenizer: any, embedding_weight_path: str, chunks):
        self.chunks = chunks
        self.tokenizer = tokenizer
        self.vectors = torch.load(embedding_weight_path)
        self.vector_db = self.create_vector_db()
        self.chunk_nums = len(self.vector_db)

    def create_vector_db(self):
        vector_db = []
        for chunk in self.chunks:
            tokens = self.tokenizer._tokenize(chunk)
            token_ids = [self.tokenizer._convert_token_to_id(token) for token in tokens]
            vector_db.append(self.vectors[token_ids])
        return vector_db

    def _query_to_vectors(self, query, top_k):
        tokens = self.tokenizer._tokenize(query)
        token_ids = [self.tokenizer._convert_token_to_id(token) for token in tokens]
        query_vectors = self.vectors[token_ids]
        cosine_similarity_score = torch.ones(self.chunk_nums)
        for i in range(self.chunk_nums):
            cosine_similarity_score[i] = self.average_cosine_similarity(self.vector_db[i], query_vectors)
        similarity_score, chunk_indices = torch.topk(cosine_similarity_score, top_k)
        results = [self.vector_db[chunk_indice] for chunk_indice in chunk_indices]
        return results, chunk_indices, similarity_score

    def _query_to_text(self, query, top_k):
        _, chunk_indices, _ = self._query_to_vectors(query, top_k)
        results = [self.chunks[chunk_indice] for chunk_indice in chunk_indices]
        return results

    def average_cosine_similarity(self, chunk_vectors, query_vertors):
        chunk_vectors_norm = chunk_vectors / chunk_vectors.norm(dim=1, keepdim=True)
        query_vertors_norm = query_vertors / query_vertors.norm(dim=1, keepdim=True)
        cosine_sim = torch.mm(chunk_vectors_norm, query_vertors_norm.t())
        return cosine_sim.mean()

def func_text_embedding(content):
    #time1 = time.time()
    # chunks = Split_to_Chunks(content, 1000, 200)
    # time_m3e = 0
    # time_bge = 0
    # time_roberta = 0
    # for i in range(100):
    #     time_m3e += m3e_large_embedding(chunks)
    #     time_bge += bge_large_embedding(chunks)
    #     time_roberta += chinese_roberta_embedding(chunks)
    # time_m3e = time_m3e / 100
    # time_bge = time_bge / 100
    # time_roberta = time_roberta / 100
    # embeddings =
    # sum_emb = torch.zeros(4096)
    # #time1 = time.time()
    # # for i in range(10):
    # vectorDB = VectorDB(tokenizer_glm4, BASE_DIR + '/Milvus_DB/tokenizer/embedding_weight.pt', chunks)
    # sum_size = 0
    # for vector_emb in vectorDB.vector_db:
    #     sum_emb += vector_emb.sum(0)
    #     sum_size += vector_emb.size(0)
    # # time2 = time.time()
    # # time_all = (time2 - time1) / 10
    # emb_result = sum_emb / sum_size
    # norm = torch.norm(emb_result, p=2)
    # emb_result = emb_result / norm
    # print(emb_result)
    emb_result = bge_large_embedding(content)

    return emb_result

def func_text_embedding_remote(content):
    url = 'http://10.112.44.157:6666/embedding-model/get-embedding'
    # 要发送的表单数据
    data = {
        'text': content
    }
    time_step1 = 0
    time_step2 = 0
    time_sum = 0
    for i in range(10):
        time1 = time.time()
        # 发送POST请求
        response = requests.post(url, data=data)
        json_data = json.loads(response.text)
        # 打印响应内容
        sum_emb = torch.zeros(4096)
        sum_size = 0
        time2 = time.time()
        for vector_emb in json_data['embedding']:
            sum_emb += torch.tensor(vector_emb).sum(0)
            sum_size += len(vector_emb)
        time3 = time.time()
        time_step1 += time2 - time1
        time_step2 += time3 - time2
    time_step1 = time_step1 / 10
    time_step2 = time_step2 / 10
    time_sum = time_step1 + time_step2
    emb_result = sum_emb / sum_size
    norm = torch.norm(emb_result, p=2)
    emb_result = emb_result / norm

    # print(emb_result)
    # for vector_emb in response:
    #     sum_emb += vector_emb.sum(0)
    #     sum_size += vector_emb.size(0)
    #
    # emb_result = sum_emb / sum_size
    # norm = torch.norm(emb_result, p=2)
    # emb_result = emb_result / norm
    # print(emb_result)

    return emb_result

def func_text_embedding_m3e(content):
    emb_result_m3e = m3e_large_embedding(content)
    return emb_result_m3e

def func_text_embedding_bge(content):
    emb_result_bge = bge_large_embedding(content)
    return emb_result_bge

def func_text_embedding_roberta(content):
    emb_result_roberta = chinese_roberta_embedding(content)
    return emb_result_roberta


