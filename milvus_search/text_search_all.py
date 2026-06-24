#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/1 13:03
@Usage   ：milvus查全文语义相似度
'''
from data_processing.doc_process import extract_images_from_scan_pdf
from data_processing.split_doc_model import split_doc
from milvus_search.func_text_embedding import func_text_embedding
from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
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
    collection = Collection(**settings.Milvus_CONFIG)

    # 3.设置搜索参数
    search_params = {
        "metric_type": "IP",
        "params": {"nprobe": 10}
    }

    bucket = bucket_name
    path = object_name

    minio_object = minio_client.get_object(bucket, path)
    document_stream = BytesIO(minio_object.read())

    text, subtitle, category, _ = doc_process.process_all(path, document_stream)
    # if len(text) == 0:
    #     minio_object = minio_client.get_object(bucket, path)
    #     document_stream = BytesIO(minio_object.read())
    #     text = extract_images_from_scan_pdf(document_stream)

    # 文本切分
    assembled_segments = split_doc(text, category)
    data = get_embedding(assembled_segments)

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
            group_by_field = "article_id",
            output_fields = ["article_name", "article_id"]
        )
        # 全文语义相似度
        similarity = 0
        block_num = 0

        for res in result:
            similarity += res.distances[0]
            block_num += 1

        similarity_result = {}
        similarity_result.setdefault("article_name", result[0][0].fields['article_name'])
        similarity_result.setdefault("article_id", ID)
        similarity_result.setdefault("score", similarity / block_num)
        similarity_idList.append(similarity_result)

    return similarity_idList


def get_embedding(contents):
    all_embeddings = []
    for content in contents:
        all_embeddings.append(func_text_embedding(content).tolist())
    return all_embeddings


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
    similarity_results = searchALLinMilvus(bucket_name, object_name, idList)
    for similarity_result in similarity_results:
        if similarity_result['score'] > 0.99 :
            similarity_result['score'] = 1
        similarity_result['score'] = similarity_result['score'] * 100

    sorted_result = sorted(similarity_results, key=lambda x: x['score'], reverse=True)

    return sorted_result


if __name__ == "__main__":
    bucket_name = 'dianxin-test-haoxuan'
    object_names = 'SecXOps安全智能分析技术白皮书.pdf'  # 对象名称列表

    # 构造parsed_url
    # parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)

    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    similarity_result = semanticSimilarity(bucket_name, object_names, tokenizer_glm4)

    print(similarity_result)