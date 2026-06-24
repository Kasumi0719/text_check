'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/22 14:42
@Usage   ：ES存储相关功能文件
'''
from io import BytesIO

from elasticsearch import Elasticsearch
from minio import Minio
import sys,os
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from config import settings
from data_processing import doc_process
from data_storage import es_handler
from milvus_search.text_search_block import split_and_assemble

# 全文存储
def minio_bulk_insert(parsed_url, skip = True):
    minio_client = Minio(**settings.MINIO_CONFIG)
    es = Elasticsearch(**settings.ES_CONFIG)

    results_summary = settings.results_summary
    results_summary["processing_status"] = True

    for item in parsed_url:
        # 使用新的键来访问数据
        bucket = item['minio_bucket_name']
        path = item['minio_object_name']
        file_id = item['file_id']
        material_id = item['material_id']

        try:
            if es.exists(index="docs", id=file_id) and skip==True:
                continue  # 如果文档已存在，则跳过此文件
            # 假设这里是处理文件和插入ES的逻辑
            minio_object = minio_client.get_object(bucket, path)
            document_stream = BytesIO(minio_object.read())

            text, sub, doc_type = doc_process.process_all(path, document_stream)
            #insert_id = es_handler.get_id(es)
            # 增加 file_id 和 material_id 到插入的文档
            last_slash_index = sub.rfind('/')

            # 提取最后一个斜杠右边的内容
            if last_slash_index != -1:
                right_most_content = sub[last_slash_index + 1:]
                sub = right_most_content
            insert_result = es_handler.es_insert(es, doc_type, text, file_id, material_id, bucket, path)

            # 假设插入成功会返回一个成功的结果，这里仅为示例
            if insert_result:
                results_summary["success_count"] += 1  # 成功数加1
            else:
                raise Exception("Insert failed")

        except Exception as e:
            # 记录失败的文件及其错误信息
            results_summary["failures"].append({
                "file_identifier": path,
                "file_id": file_id,
                "material_id": material_id,
                "error": str(e)
            })

    results_summary["processing_status"] = False
    return results_summary


