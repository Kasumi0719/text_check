from data_processing.doc_process import extract_images_from_scan_pdf, split_and_join, split_and_join_doc
from data_processing.split_doc_model import split_doc
from pymilvus import connections, Collection
from config import settings
from io import BytesIO
from data_processing import doc_process
from minio import Minio
import time

from milvus_search.minio2milvus import get_m3e_embedding
from milvus_search.text_search_block import get_m3e_embedding_search, get_roberta_embedding_search, \
    get_bge_embedding_search


def searchBlockinMilvus_multi_model(bucket_name, object_name):
    # minio数据库初始配置
    minio_client = Minio(**settings.MINIO_CONFIG)
    # 指定Milvus数据库地址、端口
    connections.connect(**settings.Milvus_CONFIG)
    # 连接已有的Collection
    collection_m3e = Collection(**settings.Milvus_M3E_CONFIG)
    collection_bge = Collection(**settings.Milvus_BGE_CONFIG)
    collection_rob = Collection(**settings.Milvus_ROB_CONFIG)
    # 设置搜索参数
    search_params = {
        "metric_type": "IP",
        "params": {"nprobe": 10}
    }
    # 查询相似度
    bucket = bucket_name
    path = object_name
    # 文本数据加载
    minio_object = minio_client.get_object(bucket, path)
    document_stream = BytesIO(minio_object.read())
    text, subtitle, doc_type, _ = doc_process.process_all(path, document_stream)
    # 如果text长度为0，认为是扫描件，走OCR
    if len(text) == 0:
        minio_object = minio_client.get_object(bucket, path)
        document_stream = BytesIO(minio_object.read())
        text = extract_images_from_scan_pdf(document_stream)
    # 文本切分
    assembled_segments = split_doc(text, doc_type)
    similarity_block_list_m3e, m3e_embedding_time, m3e_time = m3e_search(assembled_segments, search_params, collection_m3e)
    similarity_block_list_bge, bge_embedding_time, bge_time = bge_search(assembled_segments, search_params, collection_bge)
    similarity_block_list_rob, rob_embedding_time, rob_time = roberta_search(assembled_segments, search_params, collection_rob)


    return (similarity_block_list_m3e, similarity_block_list_bge, similarity_block_list_rob, assembled_segments, m3e_embedding_time, bge_embedding_time
            , rob_embedding_time, m3e_time, bge_time, rob_time)

def m3e_search(assembled_segments, search_params, collection):
    # 段落embedding
    data, embedding_time = get_m3e_embedding_search(assembled_segments)
    similarity_block_list = []
    # 执行搜索，范围：查询库中所有文本段
    time1 = time.time()
    result = collection.search(
        data,
        "vector",
        param=search_params,
        limit=10,
        output_fields=["article_name", "block_id", "article_id", "block_content"]
    )
    # 待查询文档有几段
    for i in range(len(result)):
        block_list = []
        # 文本段的查询结果，写死10个
        for j in range(len(result[i])):
            similarity_result = result[i][j].fields
            if (result[i][j].distance > 0.99): result[i][j].distance = 1
            similarity_result.setdefault("score", result[i][j].distance * 100)
            block_list.append(result[i][j].entity.entity.fields)
        similarity_block_list.append(block_list)
    time2 = time.time()

    return similarity_block_list, embedding_time, (time2 - time1) / len(result)


def bge_search(assembled_segments, search_params, collection):
    # 段落embedding
    data, embedding_time = get_bge_embedding_search(assembled_segments)
    similarity_block_list = []
    # 执行搜索，范围：查询库中所有文本段
    time1 = time.time()
    result = collection.search(
        data,
        "vector",
        param=search_params,
        limit=10,
        output_fields=["article_name", "block_id", "article_id", "block_content"]
    )
    # 待查询文档有几段
    for i in range(len(result)):
        block_list = []
        # 文本段的查询结果，写死10个
        for j in range(len(result[i])):
            similarity_result = result[i][j].fields
            if (result[i][j].distance > 0.99): result[i][j].distance = 1
            similarity_result.setdefault("score", result[i][j].distance * 100)
            block_list.append(result[i][j].entity.entity.fields)
        similarity_block_list.append(block_list)
    time2 = time.time()

    return similarity_block_list, embedding_time, (time2 - time1) / len(result)


def roberta_search(assembled_segments, search_params, collection):
    # 段落embedding
    data, embedding_time = get_roberta_embedding_search(assembled_segments)
    similarity_block_list = []
    # 执行搜索，范围：查询库中所有文本段
    time1 = time.time()
    result = collection.search(
        data,
        "vector",
        param=search_params,
        limit=10,
        output_fields=["article_name", "block_id", "article_id", "block_content"]
    )
    # 待查询文档有几段
    for i in range(len(result)):
        block_list = []
        # 文本段的查询结果，写死10个
        for j in range(len(result[i])):
            similarity_result = result[i][j].fields
            if (result[i][j].distance > 0.99): result[i][j].distance = 1
            similarity_result.setdefault("score", result[i][j].distance * 100)
            block_list.append(result[i][j].entity.entity.fields)
        similarity_block_list.append(block_list)
    time2 = time.time()

    return similarity_block_list, embedding_time, (time2 - time1) / len(result)