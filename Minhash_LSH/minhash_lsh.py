#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan zhang
@Date    ：2024/12/10 20:04
@Usage   ：用于Minhash-LSH查询
'''
from io import BytesIO

import jieba
import re  # 假设这里应该导入 re 而不是 ro
from datasketch import MinHash, MinHashLSH
from elasticsearch import Elasticsearch
from minio import Minio
from pymilvus import connections, Collection
import time
from config import settings
from data_processing import doc_process
from minio2es_init import es_search, construct_parsed_url
from minio2mysql.mysql_insert import query_table_by_id


def split_word(sentence):
    regex = re.compile("，|。|；|：|？|！")
    return [word for word in jieba.lcut(re.sub(regex, '', sentence)) if word.strip()]

def get_sentence(organized_json):
    minio_client = Minio(**settings.MINIO_CONFIG)

    results = []

    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']

        minio_object = minio_client.get_object(bucket, path)
        document_stream = BytesIO(minio_object.read())

        text, subtitle, category, _ = doc_process.process_all(path, document_stream)
        results.append(text)

    return results

def getAllText():
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = 'docs'
    query = {"query": {"match_all": {}}}
    result = es.search(index=index_name, body=query, size=1000)
    id_List = []
    sentence_List = []
    for hit in result['hits']['hits']:
        id_List.append(hit['_source']['mysql_id'])
        sentence_List.append(hit['_source']['document_text'])

    return id_List, sentence_List

def getAllText_block():
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = 'docs_block'
    query = {"query": {"match_all": {}}}
    result = es.search(index=index_name, body=query, size=1000)
    id_List = []
    block_List = []
    sentence_List = []
    for hit in result['hits']['hits']:
        id_List.append(hit['_source']['mysql_id'])
        sentence_List.append(hit['_source']['document_text'])
        block_List.append(hit['_source']['block_id'])

    return id_List, sentence_List, block_List

def get_range_in_ES(bucket_name, object_names):
    # 首先在ES中进行粗查
    result_in_es, _ = es_search.diffSortinES(bucket_name, object_names)
    data = result_in_es[0]['dup_results']
    idList = []
    contentList = []
    for item in data:
        idList.append(int(item['mysql_id']))
        contentList.append(item['document_text'])

    return idList, contentList, data

def Minhash_LSH_similarity(bucket_name, object_names, file_id, material_id):
    num_perm = 128
    threshold = 0.5
    object_names_list = []
    object_names_list.append(object_names)
    sentence = get_sentence(construct_parsed_url.construct_parsed_url(bucket_name, object_names_list, int(file_id), int(material_id)))[0]
    idList, sentence_target = getAllText()
    # idList, sentence_target = get_range_in_ES(bucket_name, object_names, file_id, material_id)
    sentence_cut = split_word(sentence)
    sentence_target_cut = [split_word(sentence) for sentence in sentence_target]

    lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
    for mysql_id, sentence_lcut in zip(idList, sentence_target_cut):
        minhash = MinHash(num_perm=num_perm)
        minhash.update_batch([word.encode('utf-8') for word in sentence_lcut])
        lsh.insert(mysql_id, minhash)

    minhash_query = MinHash(num_perm=num_perm)
    minhash_query.update_batch([word.encode('utf-8') for word in sentence_cut])
    simi_result = lsh.query(minhash_query)
    print("Jaccard相似度 > {} 的句子有：{}".format(threshold, simi_result))

    return results

def Minhash_similarity(bucket_name, object_names):
    num_perm = 128
    object_names_list = []
    time_all = []
    object_names_list.append(object_names)
    sentence = get_sentence(construct_parsed_url.construct_parsed_url(bucket_name, object_names_list))[0]
    time1 = time.time()
    id_List, sentence_target, data = get_range_in_ES(bucket_name, object_names)
    sentence_cut = split_word(sentence)
    sentence_target_cut = [split_word(sentence) for sentence in sentence_target]

    minhash_query = MinHash(num_perm=num_perm)
    minhash_query.update_batch([word.encode('utf-8') for word in sentence_cut])

    for mysql_id, sentence_lcut, item in zip(id_List, sentence_target_cut, data):
        minhash = MinHash(num_perm=num_perm)
        minhash.update_batch([word.encode('utf-8') for word in sentence_lcut])
        item['normalized_score'] = minhash_query.jaccard(minhash) * 100
        item.pop('document_text', None)
    sorted_data = sorted(data, key=lambda x: x['normalized_score'], reverse=True)
    time2 = time.time()
    time_all.append(time2 - time1)

    return sorted_data, time_all

if __name__ == "__main__":
    bucket_name = 'dianxin-test-haoxuan'
    object_names = '01 文本相似度识别需求规格说明书.pdf' # 对象名称列表
    file_id = 1
    material_id = 1

    results = Minhash_similarity(bucket_name, object_names)

    print(results)