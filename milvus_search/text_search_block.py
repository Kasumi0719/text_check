#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/18 13:03
@Usage   ：milvus查文本段语义相似度
'''
from data_processing.doc_process import extract_images_from_scan_pdf, split_and_join, split_and_join_doc
from data_processing.split_doc_model import split_doc
from milvus_search.func_text_embedding import func_text_embedding, func_text_embedding_m3e, func_text_embedding_bge, \
    func_text_embedding_roberta
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
import time
from config import settings
from io import BytesIO
from data_processing import doc_process
from minio import Minio
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

# 用于查询指定文章段落与数据库中全部文本段的语义相似度
def searchBlockinMilvus(bucket_name, object_name):
    # minio数据库初始配置
    minio_client = Minio(**settings.MINIO_CONFIG)
    # 指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)
    # 连接已有的Collection
    collection = Collection(**settings.Milvus_CONFIG)
    # 设置搜索参数
    search_params = {
        "metric_type": "IP",
        "params": {"nprobe": 10}
    }
    # 查询相似度
    similarity_block_list = []
    bucket = bucket_name
    path = object_name

    # 文本数据加载
    minio_object = minio_client.get_object(bucket, path)
    document_stream = BytesIO(minio_object.read())
    text, subtitle, doc_type, _ = doc_process.process_all(path, document_stream)

    # if len(text) == 0:
    #     minio_object = minio_client.get_object(bucket, path)
    #     document_stream = BytesIO(minio_object.read())
    #     text = extract_images_from_scan_pdf(document_stream)

    # 文本切分
    assembled_segments = split_doc(text, doc_type)

    # 段落embedding
    data = get_embedding(assembled_segments)
    # 执行搜索，范围：查询库中所有文本段
    result = collection.search(
        data,
        "vector",
        param=search_params,
        limit=10,
        output_fields=["article_name", "block_id", "article_id"]
    )
    # 待查询文档有几段
    for i in range(len(result)):
        block_list = []
        # 文本段的查询结果，写死10个
        for j in range(len(result[i])):
            similarity_result = result[i][j].fields
            if (result[i][j].distance > 0.99) : result[i][j].distance = 1
            similarity_result.setdefault("score", result[i][j].distance * 100)
            block_list.append(result[i][j].entity.entity.fields)
        similarity_block_list.append(block_list)

    return similarity_block_list


def get_embedding(contents):
    all_embeddings = []
    for content in contents:
        all_embeddings.append(func_text_embedding(content).tolist())
    return all_embeddings

def get_m3e_embedding_search(contents):
    all_embeddings = []
    embedding_time = []
    for content in contents:
        time1 = time.time()
        all_embeddings.append(func_text_embedding_m3e(content).tolist())
        time2 = time.time()
        embedding_time.append(time2 - time1)
    return all_embeddings, embedding_time

def get_bge_embedding_search(contents):
    all_embeddings = []
    embedding_time = []
    for content in contents:
        time1 = time.time()
        all_embeddings.append(func_text_embedding_bge(content).tolist())
        time2 = time.time()
        embedding_time.append(time2 - time1)
    return all_embeddings, embedding_time

def get_roberta_embedding_search(contents):
    all_embeddings = []
    embedding_time = []
    for content in contents:
        time1 = time.time()
        all_embeddings.append(func_text_embedding_roberta(content).tolist())
        time2 = time.time()
        embedding_time.append(time2 - time1)
    return all_embeddings, embedding_time

def split_and_assemble(text, max_length=3000):
    delimiter = "。"
    # 按照分段符分割字符串
    segments = text.split(delimiter)

    # 组装成段，每段不超过指定长度
    assembled_segments = []
    current_segment = ""

    for segment in segments:
        # 如果当前段加上新段的长度超过最大长度，则先添加当前段到结果中
        if len(current_segment) + len(segment) + len(delimiter) > max_length:
            if current_segment:
                assembled_segments.append(current_segment)
            current_segment = segment
        else:
            # 否则，将新段添加到当前段
            if current_segment:
                current_segment += delimiter + segment
            else:
                current_segment = segment

    # 添加最后一个段
    if current_segment:
        assembled_segments.append(current_segment)

    return assembled_segments

if __name__ == "__main__":
    bucket_name = 'test2025'
    object_name = '测试数据/软件供应链安全技术白皮书1_0_0_0_0.txt'  # 对象名称列表
    file_id = 1
    material_id = 1

    # 构造parsed_url
    # parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    # 查询相似度
    similarity_block_list = searchBlockinMilvus(bucket_name, object_name)

    print(similarity_block_list)