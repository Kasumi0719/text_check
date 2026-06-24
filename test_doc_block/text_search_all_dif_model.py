#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/1 13:03
@Usage   ：milvus查全文语义相似度
'''
from data_processing.split_doc_model import split_doc
from data_processing.doc_process import extract_images_from_scan_pdf
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
import time
from milvus_search.text_search_block import get_m3e_embedding_search, get_bge_embedding_search, \
    get_roberta_embedding_search
from minio2es_init import es_search
from config import settings
from io import BytesIO
from data_processing import doc_process
from minio import Minio

from minio2es_init.es_search import diffSortinES
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

# 用于查询指定文章与idList中文章的语义相似度
def searchALLinMilvus(bucket_name, object_name, idList):
    minio_client = Minio(**settings.MINIO_CONFIG)

    # 1.指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)

    # 2.连接已有的Collection
    collection_m3e = Collection(**settings.Milvus_M3E_CONFIG)
    collection_bge = Collection(**settings.Milvus_BGE_CONFIG)
    collection_rob = Collection(**settings.Milvus_ROB_CONFIG)

    # 3.设置搜索参数
    search_params = {
        "metric_type": "IP",
        "params": {"nprobe": 10}
    }

    bucket = bucket_name
    path = object_name

    # 文本数据加载
    minio_object = minio_client.get_object(bucket, path)
    document_stream = BytesIO(minio_object.read())
    text, subtitle, doc_type, _ = doc_process.process_all(path, document_stream)

    # 如果text长度为0，认为是扫描件，走OCR
    if len(text) == 0:
        minio_object = minio_client.get_object(bucket, path)
        document_stream = BytesIO(minio_object.read())
        text = extract_images_from_scan_pdf(document_stream)

    # 文本切分
    assembled_segments = split_doc(text, doc_type)
    similarity_list_m3e, m3e_recall_time = m3e_search(assembled_segments, search_params, collection_m3e, idList)
    similarity_list_bge, bge_recall_time = bge_search(assembled_segments, search_params, collection_bge, idList)
    similarity_list_rob, rob_recall_time = roberta_search(assembled_segments, search_params, collection_rob, idList)

    return similarity_list_m3e, similarity_list_bge, similarity_list_rob, m3e_recall_time, bge_recall_time, rob_recall_time


# 语义相似度查询完整流程
def semanticSimilarity(bucket_name, object_name):
    object_names_list = []
    object_names_list.append(object_name)
    result_in_es, _ = diffSortinES(bucket_name, object_name)
    data = result_in_es[0]['dup_results']
    idList = []
    for item in data:
        idList.append(int(item['mysql_id']))
        item.pop('document_text', None)
    similarity_list_m3e, similarity_list_bge, similarity_list_rob, m3e_recall_time, bge_recall_time, rob_recall_time = searchALLinMilvus(bucket_name, object_name, idList)

    for similarity_result in similarity_list_m3e:
        if similarity_result['score'] > 0.99 :
            similarity_result['score'] = 1
        similarity_result['score'] = similarity_result['score'] * 100

    sorted_result_m3e = sorted(similarity_list_m3e, key=lambda x: x['score'], reverse=True)

    for similarity_result in similarity_list_bge:
        if similarity_result['score'] > 0.99 :
            similarity_result['score'] = 1
        similarity_result['score'] = similarity_result['score'] * 100

    sorted_result_bge = sorted(similarity_list_bge, key=lambda x: x['score'], reverse=True)

    for similarity_result in similarity_list_rob:
        if similarity_result['score'] > 0.99 :
            similarity_result['score'] = 1
        similarity_result['score'] = similarity_result['score'] * 100

    sorted_result_rob = sorted(similarity_list_rob, key=lambda x: x['score'], reverse=True)

    return sorted_result_m3e, sorted_result_bge, sorted_result_rob, m3e_recall_time, bge_recall_time, rob_recall_time


def m3e_search(assembled_segments, search_params, collection, idList):
    data, _ = get_m3e_embedding_search(assembled_segments)
    time1 = time.time()
    similarity_idList = []
    for ID in idList:
        # 执行搜索，只查询指定article_id的结果
        expr = "article_id == {}".format(ID)
        result = collection.search(
            data,
            "vector",
            param=search_params,
            limit=10,
            expr=expr,
            group_by_field="article_id",
            output_fields=["article_name", "article_id"]
        )
        # 全文语义相似度
        similarity = 0
        block_num = 0

        for res in result:
            if len(res) > 0 and len(res.distances) > 0:
                similarity += res.distances[0]
            else:
                similarity += 0
            block_num += 1

        similarity_result = {}
        similarity_result.setdefault("article_name", result[0][0].fields['article_name'])
        similarity_result.setdefault("article_id", ID)
        similarity_result.setdefault("score", similarity / block_num)
        similarity_idList.append(similarity_result)
    time2 = time.time()

    return similarity_idList, time2 - time1


def bge_search(assembled_segments, search_params, collection, idList):
    # 段落embedding
    data, _ = get_bge_embedding_search(assembled_segments)
    time1 = time.time()
    similarity_idList = []
    for ID in idList:
        # 执行搜索，只查询指定article_id的结果
        expr = "article_id == {}".format(ID)
        result = collection.search(
            data,
            "vector",
            param=search_params,
            limit=10,
            expr=expr,
            group_by_field="article_id",
            output_fields=["article_name", "article_id"]
        )
        # 全文语义相似度
        similarity = 0
        block_num = 0

        for res in result:
            if len(res) > 0 and len(res.distances) > 0:
                similarity += res.distances[0]
            else:
                similarity += 0
            block_num += 1

        similarity_result = {}
        similarity_result.setdefault("article_name", result[0][0].fields['article_name'])
        similarity_result.setdefault("article_id", ID)
        similarity_result.setdefault("score", similarity / block_num)
        similarity_idList.append(similarity_result)
    time2 = time.time()

    return similarity_idList, time2 - time1


def roberta_search(assembled_segments, search_params, collection, idList):
    # 段落embedding
    data, _ = get_roberta_embedding_search(assembled_segments)
    time1 = time.time()
    similarity_idList = []
    for ID in idList:
        # 执行搜索，只查询指定article_id的结果
        expr = "article_id == {}".format(ID)
        result = collection.search(
            data,
            "vector",
            param=search_params,
            limit=10,
            expr=expr,
            group_by_field="article_id",
            output_fields=["article_name", "article_id"]
        )
        # 全文语义相似度
        similarity = 0
        block_num = 0

        for res in result:
            if len(res) > 0 and len(res.distances) > 0:
                similarity += res.distances[0]
            else:
                similarity += 0
            block_num += 1

        similarity_result = {}
        similarity_result.setdefault("article_name", result[0][0].fields['article_name'])
        similarity_result.setdefault("article_id", ID)
        similarity_result.setdefault("score", similarity / block_num)
        similarity_idList.append(similarity_result)
    time2 = time.time()

    return similarity_idList, time2 - time1


if __name__ == "__main__":
    bucket_name = 'dianxin-test-haoxuan'
    object_names = 'SecXOps安全智能分析技术白皮书.pdf'  # 对象名称列表

    # 构造parsed_url
    # parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)

    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    similarity_result = semanticSimilarity(bucket_name, object_names, tokenizer_glm4)

    print(similarity_result)