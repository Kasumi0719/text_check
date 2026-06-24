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
from config import settings
from generate_report.es_search_exact import search_in_es_doc


def split_word(sentence):
    regex = re.compile("，|。|；|：|？|！")
    return [word for word in jieba.lcut(re.sub(regex, '', sentence)) if word.strip()]

def Minhash_similarity_exact(origin_id, target_id):
    num_perm = 128
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_name')
    origin_text, _ = search_in_es_doc(es, index_name, origin_id)
    target_text, _ = search_in_es_doc(es, index_name, target_id)
    sentence_cut = split_word(origin_text)
    sentence_target_cut = split_word(target_text)

    minhash_query = MinHash(num_perm=num_perm)
    minhash_query.update_batch([word.encode('utf-8') for word in sentence_cut])

    minhash = MinHash(num_perm=num_perm)
    minhash.update_batch([word.encode('utf-8') for word in sentence_target_cut])
    score = minhash_query.jaccard(minhash) * 100

    return score

if __name__ == "__main__":
    results = Minhash_similarity_exact(600, 333)

    print(results)