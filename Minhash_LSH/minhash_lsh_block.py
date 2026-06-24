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
from config import settings
from data_processing import doc_process
from data_processing.split_doc_model import split_doc
from milvus_search.text_search_block import split_and_assemble
from minio2es_init import es_search, construct_parsed_url, es_search_block
import time
from minio2mysql.mysql_insert import query_table_by_id


def split_word(sentence):
    regex = re.compile("，|。|；|：|？|！")
    return [word for word in jieba.lcut(re.sub(regex, '', sentence)) if word.strip()]

def get_sentence(organized_json):
    minio_client = Minio(**settings.MINIO_CONFIG)
    results = []
    category = ''
    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']

        minio_object = minio_client.get_object(bucket, path)
        document_stream = BytesIO(minio_object.read())

        text, subtitle, category, _ = doc_process.process_all(path, document_stream)
        results.append(text)

    return results, category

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

def get_range_in_ES_block(bucket_name, object_names):
    # 首先在ES中进行粗查
    object_names_list = []
    object_names_list.append(object_names)
    data, _ = es_search_block.diffBlockSortinES(bucket_name, object_names)
    # data = result_in_es[0]['dup_results']
    idList = []
    contentList = []
    blockList = []
    for item in data:
        block_idList = []
        block_contentList = []
        block_blockList = []
        for block_result in item:
            block_idList.append(int(block_result['mysql_id']))
            block_contentList.append(block_result['document_text'])
            block_blockList.append(block_result['block_id'])
        idList.append(block_idList)
        contentList.append(block_contentList)
        blockList.append(block_blockList)

    return idList, contentList, blockList, data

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

def Minhash_similarity_block(bucket_name, object_names):
    num_perm = 128
    object_names_list = []
    object_names_list.append(object_names)
    # 获取文本段数据
    text_list, doc_type = get_sentence(construct_parsed_url.construct_parsed_url(bucket_name, object_names_list))
    text = text_list[0]
    blocks = split_doc(text, doc_type)
    time_all = []
    # 粗查
    id_List, sentence_target, block_List, data = get_range_in_ES_block(bucket_name, object_names)

    index = 0
    Minhash_result = []
    for sentence in blocks:
        time1 = time.time()
        sentence_cut = split_word(sentence)
        sentence_target_cut = [split_word(sentence) for sentence in sentence_target[index]]

        minhash_query = MinHash(num_perm=num_perm)
        minhash_query.update_batch([word.encode('utf-8') for word in sentence_cut])

        for mysql_id, sentence_lcut, item in zip(id_List[index], sentence_target_cut, data[index]):
            minhash = MinHash(num_perm=num_perm)
            minhash.update_batch([word.encode('utf-8') for word in sentence_lcut])
            item['normalized_score'] = minhash_query.jaccard(minhash) * 100
            # 测试时需要展示文本段，故注释
            # item.pop('document_text', None)
        sorted_data = sorted(data[index], key=lambda x: x['normalized_score'], reverse=True)
        Minhash_result.append(sorted_data)
        index = index + 1
        time2 = time.time()
        time_all.append(time2 - time1)

    return Minhash_result, time_all

if __name__ == "__main__":
    bucket_name = 'dianxin-test-haoxuan'
    object_names = '01 文本相似度识别需求规格说明书.pdf' # 对象名称列表
    file_id = 1
    material_id = 1

    results, _ = Minhash_similarity_block(bucket_name, object_names)

    print(results)