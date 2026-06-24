#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan zhang
@Date    ：2024/11/13 14:04 
@Usage   ：将数据写入elasticsearch数据库
'''
from io import BytesIO
from pymilvus import connections, Collection

from data_processing.doc_process import split_and_join, split_and_join_doc
from minio2es_init.construct_parsed_url import construct_parsed_url
from elasticsearch import Elasticsearch
from minio import Minio
import sys,os
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from config import settings
from data_processing import doc_process
from data_storage import es_handler
from minio2mysql.mysql_insert import insert_table
from milvus_search.minio2milvus import minio2milvus, get_embedding
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer
from milvus_search.text_search_block import split_and_assemble

def minio_bulk_insert(parsed_url, skip = True):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)

    results_summary = settings.results_summary
    results_summary["processing_status"] = True

    for item in parsed_url:
        # 使用新的键来访问数据
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        file_id = item['file_id']
        material_id = item['material_id']
        mysql_id = item['mysql_id']

        try:
            if es.exists(index="docs", id=mysql_id) and skip==True:
                continue  # 如果文档已存在，则跳过此文件
            # 假设这里是处理文件和插入ES的逻辑
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, sub, doc_type = doc_process.process_all(path, document_stream)
            #insert_id = es_handler.get_id(es)
            # 增加 file_id 和 material_id 到插入的文档
            last_slash_index = sub.rfind('/')

            # 提取最后一个斜杠右边的内容
            if last_slash_index != -1:
                right_most_content = sub[last_slash_index + 1:]
                sub = right_most_content
            #全文存储
            insert_result = es_handler.es_insert(es, doc_type, text, file_id, material_id, bucket, mysql_id, path)

            # 分段存储，先分段，再对每一段存储，分段和Milvus相同，保证一致性
            assembled_segments = split_and_assemble(text, 3000)
            block_id = 1
            for block in assembled_segments:
                result = es_handler.es_insert_block(es, doc_type, block, file_id, material_id, bucket, mysql_id,
                                                    block_id, path)
                insert_result = result and insert_result
                block_id += 1

            # 假设插入成功会返回一个成功的结果，这里仅为示例
            if insert_result:
                results_summary["success_count"] += 1  # 成功数加1
            else:
                raise Exception("Insert failed")

        except Exception as e:
            # 记录失败的文件及其错误信息
            results_summary["failures"].append({
                "file_identifier": path,
                "file_id": file_id,
                "material_id": material_id,
                "error": str(e)
            })

    results_summary["processing_status"] = False
    return results_summary


# 文本段存储
def minio_bulk_insert_block(parsed_url, skip=True):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)

    results_summary = settings.results_summary
    results_summary["processing_status"] = True

    for item in parsed_url:
        # 使用新的键来访问数据
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        file_id = item['file_id']
        material_id = item['material_id']
        mysql_id = item['mysql_id']

        try:
            if es.exists(index="docs_block", id=file_id) and skip == True:
                continue  # 如果文档已存在，则跳过此文件
            # 假设这里是处理文件和插入ES的逻辑
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, sub, doc_type = doc_process.process_all(path, document_stream)
            # insert_id = es_handler.get_id(es)
            # 增加 file_id 和 material_id 到插入的文档
            last_slash_index = sub.rfind('/')

            # 提取最后一个斜杠右边的内容
            if last_slash_index != -1:
                right_most_content = sub[last_slash_index + 1:]
                sub = right_most_content
            # 该部分用于全文存储

            # 先分段，再对每一段存储，分段和Milvus相同，保证一致性
            assembled_segments = split_and_assemble(text, 3000)
            block_id = 1
            insert_result = True
            for block in assembled_segments:
                result = es_handler.es_insert_block(es, doc_type, block, file_id, material_id, bucket, mysql_id, block_id, path)
                insert_result = result and insert_result
                block_id += 1

            # 假设插入成功会返回一个成功的结果，这里仅为示例
            if insert_result:
                results_summary["success_count"] += 1  # 成功数加1
            else:
                raise Exception("Insert failed")

        except Exception as e:
            # 记录失败的文件及其错误信息
            results_summary["failures"].append({
                "file_identifier": path,
                "file_id": file_id,
                "material_id": material_id,
                "error": str(e)
            })

    results_summary["processing_status"] = False
    return results_summary


def minio_insert_all(parsed_url, tokenizer_glm4, skip=True):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)
    # 1.指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)

    # 2.连接已有的Collection
    collection = Collection(**settings.Milvus_CONFIG)

    results_summary = settings.results_summary
    results_summary["processing_status"] = True

    for item in parsed_url:
        # 使用新的键来访问数据
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        mysql_id = item['mysql_id']

        try:
            if es.exists(index=settings.TABLE_CONFIG.get('es_index_name'), id=mysql_id) and skip == True:
                continue  # 如果文档已存在，则跳过此文件
            # 假设这里是处理文件和插入ES的逻辑
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, sub, doc_type = doc_process.process_all(path, document_stream)
            # insert_id = es_handler.get_id(es)
            # 增加 file_id 和 material_id 到插入的文档
            last_slash_index = sub.rfind('/')

            # 提取最后一个斜杠右边的内容
            if last_slash_index != -1:
                right_most_content = sub[last_slash_index + 1:]
                sub = right_most_content
            # 全文存储
            insert_result = es_handler.es_insert(es, doc_type, text, bucket, mysql_id, path)

            # 分段存储，先分段，再对每一段存储，分段和Milvus相同，保证一致性
            if doc_type == "pdf":
                assembled_segments = split_and_join(text, 3000, 200)
            else:
                assembled_segments = split_and_join_doc(text, 3000)

            block_id = 1
            for block in assembled_segments:
                result = es_handler.es_insert_block(es, doc_type, block, bucket, mysql_id, block_id, path)
                insert_result = result and insert_result
                block_id += 1
            # Milvus存储
            emb = get_embedding([assembled_segments], [path.split('/')[-1]], mysql_id, tokenizer_glm4)
            for save_one in emb:
                collection.insert(save_one)

            collection.load()
            # 假设插入成功会返回一个成功的结果，这里仅为示例
            if insert_result:
                results_summary["success_count"] += 1  # 成功数加1
            else:
                raise Exception("Insert failed")

        except Exception as e:
            #记录失败的文件及其错误信息
            results_summary["failures"].append({
                "file_identifier": path,
                "error": str(e)
            })

    results_summary["processing_status"] = False
    return results_summary

def minio2es(parsed_url, tokenizer_glm4, skip=True):
    parsed_url_update = insert_table(parsed_url)
    minio_insert_all(parsed_url_update, tokenizer_glm4)



if __name__ == "__main__":
    bucket_name = 'dianxin-test-haoxuan'
    object_names = ['第2章 HiveSQL 数据定义语言（DDL）.docx']  # 对象名称列表
    parsed_url = construct_parsed_url(bucket_name, object_names)
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    minio2es(parsed_url, tokenizer_glm4)