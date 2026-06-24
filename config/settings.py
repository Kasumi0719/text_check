ES_CONFIG = {'hosts':["http://10.112.44.157:9200/"]}

MINIO_CONFIG = {
    'endpoint': "10.112.44.157:9000",
    'access_key': "minioadmin",
    'secret_key': "minioadmin",
    'secure': False  # Set to True for https
}

Milvus_CONFIG = {
    'host': '10.112.44.157',
    'port': '19530',
    'name': 'test_0120_bge'
}

Mysql_CONFIG = {
    'host': '10.112.44.157',  # 主机名
    'port': 3306,  # 端口号，MySQL默认为3306
    'user': 'root',  # 用户名
    'password': 'root',  # 密码
    'database': 'haoxuan_test',  # 数据库名称
    'charset': 'utf8mb4'
}
#    'unix_socket': '/tmp/mysql.sock'

TABLE_CONFIG = {
    'mysql_table' : 'test_0120', # 数据库表名
    'es_index_name' : 'test_0120', # 存储ES全文的表（索引）名
    'es_index_searched_name' : 'test_0120_searched', # 存储ES文本块的表（索引）名
    'es_index_block_name' : 'test_0120_block', # 存储ES文本块的表（索引）名
    'es_index_searched_block_name' : 'test_0120_searched_block', # 存储ES文本块的表（索引）名
    'milvus_name' : 'test_0120_bge' ,# Milvus表名
    'milvus_name_m3e' : 'test_0120_m3e',
    'milvus_name_bge' : 'test_0120_bge',
    'milvus_name_rob' : 'test_0120_roberta'
}

results_summary = {
    "processing_status":False,
    "total_files": 0,
    "success_count": 0,
    "failures": []
}

BASE_ENV = {
    "base_dir": "/home/database/Milvus_DB"
}

Milvus_M3E_CONFIG = {
    'host': '10.112.44.157',
    'port': '19530',
    'name': 'test_0120_m3e'
}

Milvus_BGE_CONFIG = {
    'host': '10.112.44.157',
    'port': '19530',
    'name': 'test_0120_bge'
}

Milvus_ROB_CONFIG = {
    'host': '10.112.44.157',
    'port': '19530',
    'name': 'test_0120_roberta'
}

MODEL_BASE_DIR = {
    'base_path': "/home/database/Milvus_DB"
}

circuit_breaker_time = 600