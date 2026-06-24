import json

from flask import Flask, request, jsonify
import sys, os
from flask_restx import Api, Resource, fields, Namespace
import torch
from milvus_search.func_text_embedding import Split_to_Chunks, VectorDB
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))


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

tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')

# 部署本地模型
ns = Namespace('embedding-model', description='MinHash similarity operations')
@ns.route('/get-embedding')
class SearchSemanticResource(Resource):
    def post(self):
        result = []
        content = request.form.get('text')  # 对象名称列表
        chunks = Split_to_Chunks(content, 1000, 200)
        vectorDB = VectorDB(tokenizer_glm4, '/home/database/Milvus_DB/tokenizer/embedding_weight.pt', chunks)
        embeddings = vectorDB.vector_db
        sum_emb = torch.zeros(4096)
        sum_size = 0
        for vector_emb in vectorDB.vector_db:
            sum_emb += vector_emb.sum(0)
            sum_size += vector_emb.size(0)
        emb_result = sum_emb / sum_size
        norm = torch.norm(emb_result, p=2)
        emb_result = emb_result / norm
        for i in range(4):
            result.append(emb_result.tolist())
        # 将列表转换为JSON字符串
        #tensor_json = json.dumps(tensor_list)
        data = { 'embedding': result }
        return jsonify(data)

api.add_namespace(ns)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=6666)
