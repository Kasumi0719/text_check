from elasticsearch import Elasticsearch
from config import settings
from minio import Minio
import json
from io import BytesIO
from data_processing import doc_process
from data_storage import es_handler
from utils.normalize_score import normalize_score, real_normalize_score
from utils.split_string import split_string
from minio2es_init.construct_parsed_url import construct_parsed_url
import time

def diffSortExactinES(origin_id, target_id):
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_name')
    origin_text, _ = search_in_es_doc(es, index_name, origin_id)
    results = []
    try:
        field = "document_text"
        max_length = 800
        response = search_in_es_exact(es, index_name, field, target_id, origin_text, max_length)
        response_all = search_in_es(es, index_name, field, origin_text, max_length)

        file_results = {
            "dup_results": []
        }

        hits = response['hits']['hits']
        hits_max = response_all['hits']['hits']

        if hits:
            max_score = hits_max[0]['_score']
            top_hits = sorted(hits, key=lambda x: x['_score'], reverse=True)[:20]

            for hit in top_hits:
                real_score = real_normalize_score(hit['_score'], max_score)
                normalized_score = normalize_score(hit['_score'], real_score)
                result = {
                    'category': hit['_source'].get('category'),
                    'object_name': hit['_source'].get('minio_object_name'),
                    'normalized_score': round(normalized_score, 2),
                    'bucket_name': hit['_source'].get('minio_bucket_name'),
                    'mysql_id': hit['_source'].get('mysql_id'),
                    'document_text': hit['_source'].get('document_text')
                }
                file_results["dup_results"].append(result)
        results.append(file_results)

    except Exception as e:
        print(f"Error processing file: {str(e)}")

    return results[0]['dup_results'][0]['normalized_score']

# 查询函数
def search_in_es(es, index_name, field, s, max_length):
    segments = split_string(s, max_length)
    match_queries = [{"match": {field: segment}} for segment in segments]
    query_body = {
        "query": {
            "bool": {
                "should": match_queries
            }
        },
        "size": 50
    }
    response = es.search(index=index_name, body=query_body, request_timeout=30, params={"request_cache": "false"})
    return response

# 查询指定mysql_id的相似度
def search_in_es_exact(es, index_name, field, mysql_id, s, max_length):
    segments = split_string(s, max_length)
    match_queries = [{"match": {field: segment}} for segment in segments]
    query_body = {
        "query": {
            "bool": {
                "should": match_queries,
                "filter": {  # 添加过滤条件
                    "term": {
                        "mysql_id": mysql_id
                    }
                }
            }
        },
        "size": 50
    }
    response = es.search(index=index_name, body=query_body, request_timeout=30, params={"request_cache": "false"})
    return response

# 查询指定mysql_id的文档
def search_in_es_doc(es, index_name, mysql_id):
    query_body = {
        "query": {
            "term": {
                "mysql_id": mysql_id
            }
        },
        "size": 50
    }
    response = es.search(index=index_name, body=query_body, request_timeout=30, params={"request_cache": "false"})
    return response['hits']['hits'][0]['_source']['document_text'], response['hits']['hits'][0]['_source']['category']


if __name__ == "__main__":
    print(diffSortExactinES(555, 557))

