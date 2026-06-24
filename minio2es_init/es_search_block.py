'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/10 22:12
@Usage   ：ES查询用函数
'''
from elasticsearch import Elasticsearch
from config import settings
from minio import Minio
import json
import jieba
import time
from io import BytesIO
from data_processing import doc_process
from data_processing.split_doc_model import split_doc
from data_storage import es_handler
from utils.normalize_score import normalize_score, real_normalize_score
from utils.split_string import split_string
from minio2es_init.construct_parsed_url import construct_parsed_url

# 用于查询es数据库中的所有数据，返回json格式的结果，可以从对应字段取出文档信息
def searchALLBlockinES():
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_block_name')
    query = {"query": {"match_all": {}}}
    result = es.search(index=index_name, body=query, size=1000)
    items = [{"minio_object_name": hit['_source']['minio_object_name'],
              "minio_bucket_name": hit['_source']['minio_bucket_name'],
              "mysql_id": hit['_source']['mysql_id'],
              "block_id": hit['_source']['block_id'],
              "document_text_first_500": hit['_source']['document_text'][:500]} for hit in result['hits']['hits']]
    json_output = json.dumps(items, indent=4, ensure_ascii= False)

    return json_output

def diffBlockSortinES(bucket_name, object_name):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)
    result_all = []
    time_all = []
    object_names_list = []
    object_names_list.append(object_name)
    organized_json = construct_parsed_url(bucket_name, object_names_list)

    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']

        try:
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, subtitle, doc_type, _ = doc_process.process_all(path, document_stream)
            index_name = settings.TABLE_CONFIG.get('es_index_block_name')
            index_name_searched = settings.TABLE_CONFIG.get('es_index_searched_block_name')
            field = "document_text"
            max_length = 800
            assembled_segments = split_doc(text, doc_type)

            # 分段存储到ES_searched
            for block in assembled_segments:
                es_handler.es_insert_block_searched(es, block)

            for block in assembled_segments:
                time1 = time.time()
                block_result = []
                response = search_in_es(es, index_name, field, block, max_length)
                response_searched = search_in_es(es, index_name_searched, field, block, max_length)

                hits = response['hits']['hits']
                hits_searched = response_searched['hits']['hits']

                filtered_hits = [hit for hit in hits if hit['_source'].get('minio_object_name') != path]
                if hits:
                    max_score = hits_searched[0]['_score']
                    top_hits = sorted(filtered_hits, key=lambda x: x['_score'], reverse=True)[:100]

                    for hit in top_hits:
                        real_score = real_normalize_score(hit['_score'], max_score)
                        normalized_score = normalize_score(hit['_score'], real_score)
                        result = {
                            'category': hit['_source'].get('category'),
                            'object_name': hit['_source'].get('minio_object_name'),
                            'normalized_score': round(normalized_score, 2),
                            'bucket_name': hit['_source'].get('minio_bucket_name'),
                            'mysql_id': hit['_source'].get('mysql_id'),
                            "block_id": hit['_source']['block_id'],
                            "document_text": hit['_source']['document_text']
                        }
                        block_result.append(result)
                time2 = time.time()
                time_all.append(time2 - time1)
                result_all.append(block_result)

        except Exception as e:
            print(f"Error processing file {path}: {str(e)}")

    # 按照相似度阈值折叠
    # filtered_results = process_dup_results(results)

    return result_all, time_all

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

# 查询段落信息
def search_exact_es(mysql_id, block_id):
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_block_name')
    query_body = {
        "query": {
            "bool": {
                "must": [
                    {"match": {"mysql_id": mysql_id}},
                    {"match": {"block_id": block_id}}
                ]
            }
        },
        "size": 50
    }
    response = es.search(index=index_name, body=query_body, request_timeout=30, params={"request_cache": "false"})
    items = [{"minio_object_name": hit['_source']['minio_object_name'],
              "minio_bucket_name": hit['_source']['minio_bucket_name'],
              "mysql_id": hit['_source']['mysql_id'],
              "block_id": hit['_source']['block_id'],
              "document_text_first_500": hit['_source']['document_text'][:500]} for hit in response['hits']['hits']]
    json_output = json.dumps(items, indent=4, ensure_ascii=False)

    return json_output


if __name__ == "__main__":
    # json_output = searchALLinES()
    # print(json_output)
    # bucket_name = 'dianxin-test-haoxuan'
    # object_name = '01 文本相似度识别需求规格说明书.pdf'  # 对象名称列表
    # file_id = 1
    # material_id = 1
    # # parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)
    # response = diffBlockSortinES(bucket_name, object_name, file_id, material_id)
    # print(response)
    print(searchALLBlockinES())

