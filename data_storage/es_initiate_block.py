'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/22 14:42
@Usage   ：ES文本段初始化文件
'''
from elasticsearch import Elasticsearch
import sys,os
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from config import settings

def es_initiate_docs_block(es):

    # 创建一个索引，其中一个字段使用IK分词器
    index_name = settings.TABLE_CONFIG.get('es_index_block_name')
    # es.indices.delete(index=index_name)
    index_body = {
        "settings": {
            "analysis": {
                "analyzer": {
                    "ik_analyzer": {
                        "type": "custom",
                        "tokenizer": "ik_max_word"
                    }
                }
            }
        },
        "mappings": {
            "properties": {
                "category": {
                    "type": "text"
                },
                #"subtitle": {
                    #"type": "text"
               # },
               #  "material_id": {
               #      "type": "text"
               #  },
               #  "file_id": {
               #      "type": "text"
               #  },
                "mysql_id": {
                    "type": "text"
                },
                "document_text": {
                    "type": "text",
                    "analyzer": "ik_analyzer",
                    "search_analyzer": "ik_smart"
                },
                "minio_bucket_name": {
                    "type": "keyword"
                },
                "minio_object_name": {
                    "type": "keyword"
                },
                "block_id": {
                    "type": "text"
                },
                "folded_ids": {
                    "type": "integer"
                }
            }
        }
    }

    # 创建索引
    if not es.indices.exists(index_name):
        es.indices.create(index=index_name, body=index_body)
    return 0



def all_initiate(es):

   # es.indices.delete(index='available_id')
    if not es.indices.exists(index=settings.TABLE_CONFIG.get('es_index_block_name')):
        es_initiate_docs_block(es)
    #if not es.indices.exists(index="available_id"):
        #es_initiate_id(es)
    return 0

def create_es_index_block():
    es = Elasticsearch(**settings.ES_CONFIG)

    if es.indices.exists(index=settings.TABLE_CONFIG.get('es_index_block_name')):
        es.indices.delete(index=settings.TABLE_CONFIG.get('es_index_block_name'))
        es_initiate_docs_block(es)
    if not es.indices.exists(index=settings.TABLE_CONFIG.get('es_index_block_name')):
        es_initiate_docs_block(es)
    print("ES索引创建成功")
    es.close()


if  __name__=="__main__":
    es = Elasticsearch(**settings.ES_CONFIG)

    if es.indices.exists(index=settings.TABLE_CONFIG.get('es_index_block_name')):
        es.indices.delete(index=settings.TABLE_CONFIG.get('es_index_block_name'))
        es_initiate_docs_block(es)
    if not  es.indices.exists(index=settings.TABLE_CONFIG.get('es_index_block_name')):
        es_initiate_docs_block(es)
    print("ES索引创建成功")
    es.close()