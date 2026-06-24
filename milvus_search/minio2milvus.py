#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/9 13:03 
@Usage   ：从minio中向milvus存数据
'''

from milvus_search.func_text_embedding import func_text_embedding, func_text_embedding_m3e, func_text_embedding_roberta, \
    func_text_embedding_bge
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from config import settings
from io import BytesIO
from data_processing import doc_process
from minio import Minio
from minio2es_init.construct_parsed_url import construct_parsed_url
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

def minio2milvus(organized_json, tokenizer_glm4):
    minio_client = Minio(**settings.MINIO_CONFIG)

    # 1.指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)

    # 2.连接已有的Collection
    collection = Collection(**settings.Milvus_CONFIG)

    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        mysql_id = item['mysql_id']

        minio_object = minio_client.get_object(bucket, path)
        document_stream = BytesIO(minio_object.read())

        text, subtitle, category, _ = doc_process.process_all(path, document_stream)
        assembled_segments = split_and_assemble(text, 3000)

        emb = get_embedding([assembled_segments], [path.split('/')[-1]], mysql_id, tokenizer_glm4)

        for save_one in emb:
            collection.insert(save_one)

        collection.load()


def get_embedding(contents, article_informations, file_id, tokenizer_glm4):
    save_all = []
    for content, article_information in zip(contents, article_informations):
        block_id = 1
        for block_content in content:
            save_one = [[], [], [], [], []]
            save_one[0].append(file_id)
            save_one[1].append(func_text_embedding(block_content, tokenizer_glm4).tolist())
            save_one[2].append(article_information)
            save_one[3].append(block_id)
            save_one[4].append(block_content)
            save_all.append(save_one)
            block_id += 1
    return save_all


def get_m3e_embedding(contents, article_informations, file_id):
    save_all = []
    for content, article_information in zip(contents, article_informations):
        block_id = 1
        for block_content in content:
            save_one = [[], [], [], [], []]
            save_one[0].append(file_id)
            save_one[1].append(func_text_embedding_m3e(block_content).tolist())
            save_one[2].append(article_information)
            save_one[3].append(block_id)
            save_one[4].append(block_content)
            save_all.append(save_one)
            block_id += 1
    return save_all

def get_bge_embedding(contents, article_informations, file_id):
    save_all = []
    for content, article_information in zip(contents, article_informations):
        block_id = 1
        for block_content in content:
            save_one = [[], [], [], [], []]
            save_one[0].append(file_id)
            save_one[1].append(func_text_embedding_bge(block_content).tolist())
            save_one[2].append(article_information)
            save_one[3].append(block_id)
            save_one[4].append(block_content)
            save_all.append(save_one)
            block_id += 1
    return save_all

def get_roberta_embedding(contents, article_informations, file_id):
    save_all = []
    for content, article_information in zip(contents, article_informations):
        block_id = 1
        for block_content in content:
            save_one = [[], [], [], [], []]
            save_one[0].append(file_id)
            save_one[1].append(func_text_embedding_roberta(block_content).tolist())
            save_one[2].append(article_information)
            save_one[3].append(block_id)
            save_one[4].append(block_content)
            save_all.append(save_one)
            block_id += 1
    return save_all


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
    bucket_name = 'dianxin-test-haoxuan'
    object_names = ['03 文本相似度识别详细设计说明书.pdf']  # 对象名称列表
    file_id = 2
    material_id = 2

    # 构造parsed_url
    parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')

    minio2milvus(parsed_url, tokenizer_glm4)