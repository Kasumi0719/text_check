'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/22 14:42
@Usage   ：ES的CRUD相关函数，包含文本块
'''
from config import settings
# 全文存储
def es_insert(es, category, text, bucket_name, mysql_id, object_name):
    return es.index(index=settings.TABLE_CONFIG.get('es_index_name'),
             id=mysql_id,
             body={"category": category,
                   "document_text": text,
                   "minio_bucket_name": bucket_name,
                   "minio_object_name": object_name,
                   "mysql_id": mysql_id})
# 全文删除
def es_delete(es,delete_id):
    es.delete(index='docs', id=delete_id)
    return delete_id

# 文本块存储
def es_insert_block(es, category, text, bucket_name, mysql_id, block_id, object_name):
    # 注意，使用的index是不一样的
    return es.index(index=settings.TABLE_CONFIG.get('es_index_block_name'),
             body={"category": category,
                   "document_text": text,
                   "minio_bucket_name": bucket_name,
                   "minio_object_name": object_name,
                   "mysql_id": mysql_id,
                   "block_id": block_id})

def es_delete_block(es,delete_id):
    es.delete(index='docs', id=delete_id)
    return delete_id


# 存储，搜索用的文本，不污染主库
def es_insert_searched(es, text):
    # 注意，使用的index是不一样的
    return es.index(index=settings.TABLE_CONFIG.get('es_index_searched_name'),
             body={"document_text": text})

def es_delete_searched(es,delete_id):
    es.delete(index='docs', id=delete_id)
    return delete_id


# 存储，搜索用的文本，不污染主库
def es_insert_block_searched(es, text):
    # 注意，使用的index是不一样的
    return es.index(index=settings.TABLE_CONFIG.get('es_index_searched_block_name'),
             body={"document_text": text})


def es_delete_block_searched(es,delete_id):
    es.delete(index='docs', id=delete_id)
    return delete_id