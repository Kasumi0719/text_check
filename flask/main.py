'''
@Author  ：haoxuan Zhang
@Date    ：2024/12/22 14:42
@Usage   ：服务启动入口
'''
from flask import Flask, request, jsonify, send_file
import threading
import sys, os
import io
from flask_restx import Api, Resource, fields, Namespace
from elasticsearch import Elasticsearch

import config.settings
from Minhash_LSH.minhash_lsh import Minhash_similarity
from Minhash_LSH.minhash_lsh_block import Minhash_similarity_block
from data_storage.es_initiate import create_es_index
from data_storage.es_initiate_block import create_es_index_block
from data_storage.es_initiate_searched_block import create_es_index_searched_block
from generate_report.report_util import fetch_document_content, highlight_duplicates
from milvus_search.createMilvus import create_milvus_collections
from milvus_search.text_search_all import semanticSimilarity
from milvus_search.text_search_block import searchBlockinMilvus
from minio2es_init.es_insert import minio2es
from minio2es_init.es_search import diffSortinES, searchALLinES
from minio2es_init.es_search_block import diffBlockSortinES
from minio2mysql.mysql_insert import create_table
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from utils.parse_json import url_parse, get_minio_info
from config import settings
from data_storage.es_handler import es_delete
from data_storage.minio_es_sync import minio_bulk_insert
from document_query.dup_check_tools import dup_check_insert

app = Flask(__name__)
api = Api(app, version='1.0', title='My API', description='API for my Flask application')

ns1 = api.namespace('read', description='用于文档读取等操作')

minio_sync_model = api.model('MinioSyncModel', {
    'total': fields.Integer(required=True, description='Total number of files'),
    'data': fields.List(fields.Nested(api.model('FileData', {
        'minioUrl': fields.String(required=True, description='Minio URL')
    })), required=True, description='File data list')
})

BASE_DIR = config.settings.BASE_ENV.get('base_dir')
tokenizer_glm4 = ChatGLM4Tokenizer(BASE_DIR + '/Milvus_DB/tokenizer/tokenizer.model')
es = Elasticsearch(**settings.ES_CONFIG)
@ns1.route('/minio_sync')
class MinioSync(Resource):
    @ns1.expect(minio_sync_model)
    def post(self):
        if not request.is_json:
            return jsonify({"error": "Request content type must be JSON."}), 400

        json_data = request.get_json()
        if 'total' not in json_data or 'data' not in json_data:
            return jsonify({"error": "Missing required fields 'total' or 'data'."}), 400

        file_num = json_data['total']
        file_data = json_data['data']

        minio_info_list = self.get_minio_info_list(file_data)
        if minio_info_list is None:
            return jsonify({"error": "One or more files are missing file_id, material_id, or minioUrl."}), 400

        results = url_parse(minio_info_list)
        self.start_minio_bulk_insert_thread(results)

        response_data = {
            "status": "开始运行录入流程",
            "minio_info": results
        }

        settings.results_summary["total_files"] = file_num
        return jsonify(response_data)

    def get_minio_info_list(self, file_data):
        minio_info_list = []
        for item in file_data:
            minio_info = get_minio_info(item)
            if not minio_info:
                return None
            minio_info_list.append(minio_info)
        return minio_info_list

    def start_minio_bulk_insert_thread(self, results):
        settings.results_summary["success_count"] = 0
        settings.results_summary["failures"] = []
        thread = threading.Thread(target=minio2es, args=(results, tokenizer_glm4), kwargs={'skip': True})
        thread.start()


minio_update_model = api.model('MinioUpdateModel', {
    'total': fields.Integer(required=True, description='Total number of files'),
    'data': fields.List(fields.Raw(required=True, description='File data list'))
})

@ns1.route('/minio_update')
class MinioUpdate(Resource):
    @ns1.expect(minio_update_model)
    def post(self):
        if request.is_json:
            json_data = request.get_json()
            if 'total' in json_data:
                file_num = json_data['total']
            if 'data' in json_data:
                file_data = json_data['data']
                minio_info_list = []
                for item in file_data:
                    minio_info = get_minio_info(item)
                    if minio_info:
                        minio_info_list.append(minio_info)
                    else:
                        return jsonify({"error": "One or more files are missing file_id, material_id, or minioUrl."}), 400
                results = url_parse(minio_info_list)
                settings.results_summary["success_count"] = 0
                settings.results_summary["failures"] = []
                thread = threading.Thread(target=minio_bulk_insert, args=(results,), kwargs={'skip': False})
                thread.start()
                settings.results_summary["total_files"] = file_num
                response_data = {
                    "status": "开始运行更新流程",
                    "minio_info": results
                }

                return jsonify(response_data)
            else:
                return jsonify({"error": "Data is missing in the request."}),
        else:
            return jsonify({"error": "Request is not in JSON format."})

@ns1.route('/minio_api_progress')
class MinioApiProgress(Resource):
    def get(self):
        return settings.results_summary

@ns1.route('/es_backend')
class EsBackend(Resource):
    def get(self):
        es = Elasticsearch(**settings.ES_CONFIG)
        index_name = 'docs'
        query = {"query": {"match_all": {}}}
        result = es.search(index=index_name, body=query, size=1000)
        items = [{"file_id": hit['_id'], "minio_object_name": hit['_source']['minio_object_name'], "material_id": hit['_source']['material_id'], "minio_bucket_name": hit['_source']['minio_bucket_name'], "document_text_first_500": hit['_source']['document_text'][:500]} for hit in result['hits']['hits']]
        total_items = result['hits']['total']['value']
        return jsonify({"total_items": total_items, "items": items})
DeleteDocModel = api.model('DeleteDocModel', {
    'file_id': fields.String(required=True, description='File ID to delete')
})

@ns1.route('/delete_doc')
class DeleteDoc(Resource):
    @ns1.expect(DeleteDocModel)  # Correctly referencing the model
    def post(self):
        es = Elasticsearch(**settings.ES_CONFIG)
        file_id = request.json.get('file_id')
        es_delete(es, file_id)
        result = {'message': f'File with ID {file_id} processed successfully'}
        return jsonify(result)

search_doc_model = api.model('SearchDocModel', {
    'file_id': fields.String(required=True, description='File ID to search for')
})

@ns1.route('/search_doc')
class SearchDoc(Resource):
    @ns1.expect(search_doc_model)
    def post(self):
        data = request.get_json()
        file_id = data.get('file_id')
        es = Elasticsearch(**settings.ES_CONFIG)
        if not file_id:
            es.close()
            return jsonify({"error": "Missing file_id"}), 400
        try:
            result = es.get(index="docs", id=file_id)
            es.close()
            return jsonify(result['_source'])
        except Exception as e:
            es.close()
            return jsonify({"error": str(e)}), 404

dup_check_model = api.model('DupCheckModel', {
    'data': fields.List(fields.Raw(required=True, description='File data list'))
})

@ns1.route('/dup_check')
class DupCheck(Resource):
    @ns1.expect(dup_check_model)
    def post(self):
        if not request.is_json:
            return jsonify({"error": "Invalid request"}), 400

        json_data = request.get_json()
        if 'data' not in json_data:
            return jsonify({"error": "No data provided"}), 400

        file_data = json_data['data']
        minio_info_list = []

        # 获取 minio 信息
        for item in file_data:
            minio_info = get_minio_info(item)
            if not minio_info:
                return jsonify({"error": "One or more files are missing file_id, material_id, or minioUrl."}), 400
            minio_info_list.append(minio_info)

        organized_json = url_parse(minio_info_list)
        results = dup_check_insert(organized_json)
        threshold = 70

        # 处理相似度警告信息
        for file_result in results:
            warnings = self.generate_warnings(file_result, threshold)
            if warnings:
                file_result["warnings"] = warnings

        return jsonify(results)

    def generate_warnings(self, file_result, threshold):
        warnings = []
        for group in file_result["folded_groups"]:
            for doc in group:
                if doc["normalized_score"] > threshold:
                    warning_message = (
                        f"文档ID {file_result['file_id']} 和 文档ID {doc['file_id']} 的相似度 "
                        f"超过 {threshold}，具体相似度为 {doc['normalized_score']}。"
                    )
                    warnings.append(warning_message)
        return warnings

@ns1.route('/generate_report_api/<string:file_id>/<string:compared_file_id>/<string:normalized_score>')
class GenerateReport(Resource):
    def get(self, file_id, compared_file_id, normalized_score):
        es = Elasticsearch(**settings.ES_CONFIG)

        content_primary, title_primary = fetch_document_content(es, file_id)
        content_compared, title_compared = fetch_document_content(es, compared_file_id)

        doc = highlight_duplicates(content_primary, title_primary, content_compared, title_compared, normalized_score)
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)

        return send_file(file_stream, as_attachment=True, download_name=f"查重报告_{file_id}_{compared_file_id}.docx",
                         mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')



ns2 = Namespace('similarity', description='全文相似度查询接口')
# Minhash-LSH查询（全文）
@ns2.route('/search-MinHash-similarity')
class SearchMinHashSimilarityResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        result = Minhash_similarity(bucket_name, object_name)
        data = {'similarity': result}
        return jsonify(data)

# 语义相似度查询（全文）
@ns2.route('/search-semantic-similarity')
class SearchSemanticResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        similarity_result = semanticSimilarity(bucket_name, object_name, tokenizer_glm4)
        data = {'similarity': similarity_result}
        return jsonify(data)

# 倒排索引相似度查询（全文）
@ns2.route('/search-invert-similarity')
class SearchInvertResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        results_all, _ = diffSortinES(bucket_name, object_name)
        similarity_results = results_all[0]['dup_results']
        for similarity_result in similarity_results:
            similarity_result.pop("document_text")
        data = {'similarity': similarity_results}
        return jsonify(data)
api.add_namespace(ns2)

ns3 = Namespace('block-similarity', description='文本段相似度查询接口')
# Minhash-LSH查询（文本段）
@ns3.route('/search-MinHash-similarity')
class SearchMinHashSimilarityResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        result, _ = Minhash_similarity_block(bucket_name, object_name)
        data = {'similarity': result}
        return jsonify(data)

# 语义相似度查询（文本段）
@ns3.route('/search-semantic-similarity')
class SearchBlockSemanticResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        similarity_result = searchBlockinMilvus(bucket_name, object_name)

        data = {'similarity': similarity_result}
        return jsonify(data)

# 倒排索引相似度查询（文本段）
@ns3.route('/search-invert-similarity')
class SearchBlockInvertResource(Resource):
    def post(self):
        bucket_name = request.form.get('bucket_name')
        object_name = request.form.get('object_name')  # 对象名称列表
        similarity_results, _ = diffBlockSortinES(bucket_name, object_name)
        for similarity_result in similarity_results:
            for block_result in similarity_result:
                block_result.pop("document_text")
        data = {'similarity': similarity_results}
        return jsonify(data)

api.add_namespace(ns3)

ns4 = Namespace('create', description='一键新建全部数据库（测试用）')
@ns4.route('')
class SearchBlockInvertResource(Resource):
    def get(self):
        create_table()
        create_es_index()
        create_es_index_block()
        create_es_index_searched_block()
        create_milvus_collections()
        data = {'code': 'success',
                'desc': '创建数据库成功'}
        return jsonify(data)

api.add_namespace(ns4)

ns5 = Namespace('search', description='数据库查询')
@ns5.route('/elastic')
class SearchBlockInvertResource(Resource):
    def get(self):
        data = {'desc': searchALLinES()}
        return jsonify(data)

api.add_namespace(ns5)

ns6 = Namespace('report', description='查重报告')
@ns6.route('/generate_report_api/<string:file_id>/<string:target_file_id>/<string:normalized_score>')
class SearchBlockInvertResource(Resource):
    def get(self, file_id, target_file_id, normalized_score):

        content_primary, title_primary = fetch_document_content(es, file_id)
        content_compared, title_compared = fetch_document_content(es, target_file_id)

        doc = highlight_duplicates(content_primary, title_primary, content_compared, title_compared, normalized_score)
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)

        return send_file(file_stream, as_attachment=True, download_name=f"查重报告_{file_id}_{target_file_id}.docx",
                         mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document')

api.add_namespace(ns6)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=3333)
