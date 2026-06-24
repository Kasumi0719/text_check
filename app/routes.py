from flask import Blueprint, request, jsonify
from utils.file_utils import extract_file_metadata

# 创建一个蓝图对象
bp = Blueprint('routes', __name__)

@bp.route('/')
def index():
    return "欢迎来到文件元数据提取服务"

@bp.route('/file-metadata', methods=['POST'])
def get_file_metadata():
    """
    处理文件元数据提取请求
    """
    file_path = request.json.get('file_path')

    if not file_path:
        return jsonify({"error": "文件路径是必需的"}), 400

    metadata = extract_file_metadata(file_path)
    return jsonify(metadata)
