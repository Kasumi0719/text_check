#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/9 13:02 
@Usage   ：创建Milvus数据库
'''

from pymilvus import connections, FieldSchema, CollectionSchema, DataType, Collection, utility
from config import settings

def initiate_milvus_collection(collection_name, dim, max_length):
    if utility.has_collection(collection_name):
        utility.drop_collection(collection_name)

    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="article_id", dtype=DataType.INT64),
        FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=dim),
        FieldSchema(name="article_name", dtype=DataType.VARCHAR, max_length=200),
        FieldSchema(name="block_id", dtype=DataType.INT64),
        FieldSchema(name="block_content", dtype=DataType.VARCHAR, max_length=max_length)
    ]
    schema = CollectionSchema(fields=fields, description='text search text')
    collection = Collection(name=collection_name, schema=schema)

    index_params = {
        'metric_type': "IP",
        'index_type': "IVF_FLAT",
        'params': {"nlist": 2048}
    }
    collection.create_index(field_name='vector', index_params=index_params)
    return collection

def create_milvus_collections():
    # 1.指定Milvus数据库地址、端口
    connections.connect(host=settings.Milvus_CONFIG.get('host'), port=settings.Milvus_CONFIG.get('port'))
    # 2.创建一个新的数据库（可选）
    collection_m3e = initiate_milvus_collection(settings.TABLE_CONFIG.get('milvus_name_m3e'), 1024, 30000)
    collection_bge = initiate_milvus_collection(settings.TABLE_CONFIG.get('milvus_name_bge'), 1024, 30000)
    collection_rob = initiate_milvus_collection(settings.TABLE_CONFIG.get('milvus_name_rob'), 768, 30000)


if __name__ == "__main__":
    # 1.指定Milvus数据库地址、端口
    connections.connect(host=settings.Milvus_CONFIG.get('host'), port=settings.Milvus_CONFIG.get('port'))
    # 2.创建一个新的数据库（可选）
    collection = initiate_milvus_collection(settings.TABLE_CONFIG.get('milvus_name'), 4096)