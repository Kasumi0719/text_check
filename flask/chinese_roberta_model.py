import json

from flask import Flask, request, jsonify, send_file
import threading
import sys, os
from flask_restx import Api, Resource, fields, Namespace
from elasticsearch import Elasticsearch
from milvus_search.func_text_embedding import Split_to_Chunks

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
from sentence_transformers import SentenceTransformer
os.environ["CUDA_VISIBLE_DEVICES"] = "1"
app = Flask(__name__)
api = Api(app, version='1.0', title='My API', description='API for my Flask application')

ns = api.namespace('api', description='API operations')

minio_sync_model = api.model('MinioSyncModel', {
    'total': fields.Integer(required=True, description='Total number of files'),
    'data': fields.List(fields.Nested(api.model('FileData', {
        'file_id': fields.String(required=True, description='File ID'),
        'material_id': fields.String(required=True, description='Material ID'),
        'minioUrl': fields.String(required=True, description='Minio URL')
    })), required=True, description='File data list')
})

model = SentenceTransformer('hfl/chinese-roberta-wwm-ext', cache_folder="/home/database/Milvus_DB/chinese-roberta")

# 部署本地模型
ns = Namespace('embedding-model', description='MinHash similarity operations')
@ns.route('/get-embedding')
class SearchSemanticResource(Resource):
    def post(self):
        result = []
        content = request.form.get('text')  # 对象名称列表
        chunks = Split_to_Chunks(content, 1000, 200)
        embeddings = model.encode(chunks, normalize_embeddings=True)
        for embedding in embeddings:
            result.append(embedding.tolist())
        # 将列表转换为JSON字符串
        #tensor_json = json.dumps(tensor_list)
        data = { 'embedding': result }
        return jsonify(data)

api.add_namespace(ns)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=6668)
