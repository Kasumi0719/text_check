from io import BytesIO
import sys, os
from flask import url_for
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from elasticsearch import Elasticsearch
from minio import Minio

from config import settings
from data_processing import doc_process
from data_storage.es_handler import es_insert
from utils.split_string import split_string
from utils.normalize_score import normalize_score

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

def dup_check_insert(organized_json):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)
    results = []

    for item in organized_json:
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        file_id = item['file_id']
        material_id = item['material_id']

        try:
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, subtitle, category = doc_process.process_all(path, document_stream)
            es_insert(es, category, text, file_id, material_id, bucket, path)
            es.indices.refresh(index='docs')
            index_name = "docs"
            field = "document_text"
            max_length = 800
            response = search_in_es(es, index_name, field, text, max_length)

            file_results = {
                "file_id": file_id,
                "material_id": material_id,
                "object_name": path,
                "dup_results": []
            }

            hits = response['hits']['hits']
            filtered_hits = [hit for hit in hits if hit['_id'] != file_id]
            if hits:
                max_score = hits[0]['_score']
                top_hits = sorted(filtered_hits, key=lambda x: x['_score'], reverse=True)[:100]

                for hit in top_hits:
                    normalized_score = normalize_score(hit['_score'], max_score)
                    result = {
                        'category': hit['_source'].get('category'),
                        'object_name': hit['_source'].get('minio_object_name'),
                        'normalized_score': round(normalized_score, 2),
                        'file_id': hit['_id'],
                        'bucket_name': hit['_source'].get('minio_bucket_name'),
                        'report_url': url_for('generate_report', file_id=file_id, compared_file_id=hit['_id'], normalized_score=round(normalized_score, 2), _external=True)

                        # 报告url------张浩轩在241013的修改中注释了
                        # 'report_url': url_for('api_generate_report', file_id=file_id, compared_file_id=hit['_id'],
                        #                       normalized_score=round(normalized_score, 2), _external=True)
                    }
                    file_results["dup_results"].append(result)

            results.append(file_results)

        except Exception as e:
            print(f"Error processing file {file_id}: {str(e)}")

    # 按照相似度阈值折叠
    # filtered_results = process_dup_results(results)

    return results

def process_dup_results(dup_results_list, threshold=5.0, max_groups=5):
    processed_results = []

    for results in dup_results_list:
        folded_groups = []
        current_group = []

        for result in results['dup_results']:
            if current_group and (current_group[0]['normalized_score'] - result['normalized_score']) <= threshold:
                current_group.append(result)
            else:
                if current_group:
                    folded_groups.append(current_group)
                current_group = [result]

        if current_group:
            folded_groups.append(current_group)

        folded_groups = folded_groups[:max_groups]

        processed_entry = {
            'file_id': results['file_id'],
            'material_id': results['material_id'],
            'object_name': results['object_name'],
            'folded_groups': folded_groups
        }
        processed_results.append(processed_entry)

    return processed_results
