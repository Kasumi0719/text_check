#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/1 13:03
@Usage   ：milvus查全文语义相似度
'''
from elasticsearch import Elasticsearch

from data_processing.split_doc_model import split_doc
from generate_report.es_search_exact import search_in_es_doc
from milvus_search.func_text_embedding import func_text_embedding
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from config import settings


# 用于查询指定文章与idList中文章的语义相似度
def searchExactInMilvus(origin_id, target_id):
    # 1.指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)
    # 2.连接已有的Collection
    collection = Collection(**settings.Milvus_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)

    index_name = settings.TABLE_CONFIG.get('es_index_name')
    origin_text, category = search_in_es_doc(es, index_name, origin_id)
    search_params = {
        "metric_type": "IP",
        "params": {"nprobe": 10}
    }
    # 文本切分
    assembled_segments = split_doc(origin_text, category)
    data = get_embedding(assembled_segments)

    similarity_idList = []

    # 执行搜索，只查询指定article_id的结果
    expr = "article_id == {}".format(target_id)
    result = collection.search(
        data,
        "vector",
        param=search_params,
        limit=10,
        expr=expr,
        group_by_field = "article_id",
        output_fields = ["article_name", "article_id"]
    )
    # 全文语义相似度
    similarity = 0
    block_num = 0

    for res in result:
        similarity += res.distances[0]
        block_num += 1

    similarity_score = similarity / block_num
    if similarity_score > 0.99:
        similarity_score = 1

    similarity_score = similarity_score * 100

    return similarity_score


def get_embedding(contents):
    all_embeddings = []
    for content in contents:
        all_embeddings.append(func_text_embedding(content).tolist())
    return all_embeddings



if __name__ == "__main__":
    print(searchExactInMilvus(600, 333))