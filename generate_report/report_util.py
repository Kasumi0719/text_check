'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/22 14:42
@Usage   ：查重报告
'''
from docx import Document
import difflib
from docx.shared import RGBColor
from elasticsearch import Elasticsearch

from config import settings
from generate_report.es_search_exact import diffSortExactinES
from generate_report.minhash_lsh_exact import Minhash_similarity_exact
from generate_report.semantic_search_exact import searchExactInMilvus


def fetch_document_content(es, file_id):
    try:
        result = es.get(index=settings.TABLE_CONFIG.get('es_index_name'), id=file_id)
        return result['_source']['document_text'], result['_source']['minio_object_name']
    except Exception as e:
        return str(e)

def highlight_duplicates(origin_id, target_id, min_match_length=3):
    invert_score = diffSortExactinES(origin_id, target_id)
    minhash_score = Minhash_similarity_exact(origin_id, target_id)
    semantic_score = searchExactInMilvus(origin_id, target_id)
    doc = Document()
    doc.add_heading('查重报告', 0)
    doc.add_heading(f'倒排索引相似度: {invert_score}%', level=1)
    doc.add_heading(f'MinHash相似度: {minhash_score}%', level=1)
    doc.add_heading(f'语义相似度: {semantic_score}%', level=1)

    es = Elasticsearch(**settings.ES_CONFIG)
    index_name = settings.TABLE_CONFIG.get('es_index_name')
    content_primary, origin_title = search_in_es_doc(es, index_name, origin_id)
    content_compared, target_title = search_in_es_doc(es, index_name, target_id)

    doc.add_heading(f'原文件: {origin_title}:', level=1)
    primary_paragraph = doc.add_paragraph()
    doc.add_heading(f'库文件: {target_title}:', level=1)
    compared_paragraph = doc.add_paragraph()
    matcher = difflib.SequenceMatcher(None, content_primary, content_compared)
    matches = matcher.get_matching_blocks()
    last_i, last_j = 0, 0
    for i, j, n in matches:
        if n >= min_match_length:
            primary_paragraph.add_run(content_primary[last_i:i])
            compared_paragraph.add_run(content_compared[last_j:j])
            run = primary_paragraph.add_run(content_primary[i:i + n])
            run.font.color.rgb = RGBColor(255, 0, 0)
            run = compared_paragraph.add_run(content_compared[j:j + n])
            run.font.color.rgb = RGBColor(255, 0, 0)
            last_i = i + n
            last_j = j + n
    primary_paragraph.add_run(content_primary[last_i:])
    compared_paragraph.add_run(content_compared[last_j:])
    return doc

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
    return response['hits']['hits'][0]['_source']['document_text'], response['hits']['hits'][0]['_source']['minio_object_name']