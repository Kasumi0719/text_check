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

# 用于查询es数据库中的所有数据，返回json格式的结果，可以从对应字段取出文档信息
def searchALLinES():
    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_name')
    query = {"query": {"match_all": {}}}
    result = es.search(index=index_name, body=query, size=1000)
    items = [{"minio_object_name": hit['_source']['minio_object_name'],
              "minio_bucket_name": hit['_source']['minio_bucket_name'],
              "mysql_id": hit['_source']['mysql_id'],
              "document_text_first_500": hit['_source']['document_text'][:500]} for hit in result['hits']['hits']]
    json_output = json.dumps(items, indent=4, ensure_ascii= False)

    return json_output

def diffSortinES(bucket_name, object_name):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)
    results = []
    object_names_list = []
    object_names_list.append(object_name)
    organized_json = construct_parsed_url(bucket_name, object_names_list)
    time_all = []
    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']

        try:
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, subtitle, category, _ = doc_process.process_all(path, document_stream)
            index_name = settings.TABLE_CONFIG.get('es_index_name')
            index_name_searched = settings.TABLE_CONFIG.get('es_index_searched_name')
            field = "document_text"
            max_length = 800
            es_handler.es_insert_searched(es, text)
            time1 = time.time()
            response = search_in_es(es, index_name, field, text, max_length)
            response_searched = search_in_es(es, index_name_searched, field, text, max_length)

            file_results = {
                "object_name": path,
                "dup_results": []
            }

            hits = response['hits']['hits']
            hits_searched = response_searched['hits']['hits']

            filtered_hits = [hit for hit in hits if hit['_source'].get('minio_object_name') != path]
            if hits:
                max_score = hits_searched[0]['_score']
                top_hits = sorted(filtered_hits, key=lambda x: x['_score'], reverse=True)[:20]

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
                        #'report_url': url_for('generate_report', file_id=file_id, compared_file_id=hit['_id'], normalized_score=round(normalized_score, 2), _external=True)

                        # 报告url------张浩轩在241013的修改中注释了
                        # 'report_url': url_for('api_generate_report', file_id=file_id, compared_file_id=hit['_id'],
                        #                       normalized_score=round(normalized_score, 2), _external=True)
                    }
                    file_results["dup_results"].append(result)
            time2 = time.time()
            time_all.append(time2 - time1)
            results.append(file_results)

        except Exception as e:
            print(f"Error processing file {path}: {str(e)}")

    # 按照相似度阈值折叠
    # filtered_results = process_dup_results(results)

    return results, time_all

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

# 查询指定mysql_id的文档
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

if __name__ == "__main__":
    # json_output = searchALLinES()
    # print(json_output)
    bucket_name = 'dianxin-test-haoxuan'
    object_names = '01 文本相似度识别需求规格说明书.pdf'  # 对象名称列表
    # file_id = 1
    # material_id = 1
    # parsed_url = construct_parsed_url(bucket_name, object_names, file_id, material_id)
    response = diffSortinES(bucket_name, object_names)
    # print(response)
    print(searchALLinES())
