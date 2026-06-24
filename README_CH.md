# 智能文本查重

### 快速开始
1. 创建环境
   ```bash
   conda create -n your_env python=3.9 && conda activate your_env
   ```
2. 参考requirements.txt安装必备的包；
3. 启动该项目前需参考数据库部署文档部署对应数据库（只需要部署即可，库表提供函数式构造方法）；
4. 将数据库配置写入config/settings.py文件中；
5. 初始化ES数据库
   ```bash
   python data_storage/es_initiate.py
   ```
6. 初始化Milvus数据库
   ```bash
   python milvus_search/createMilvus.py
   ```
7. 初始化Mysql数据库
   ```bash
   python minio2mysql/mysql_insert.py
   ```
8. 使用GLM4的分词器和词嵌入权重，这里已剥离放置于tokenizer目录下，其中词嵌入权重可于[此处](https://drive.google.com/file/d/1xhEqOz2mqyQd5AkbVrYoJvtSU4pgr00m/view?usp=sharing)下载；
9. 从MinIO导入数据(待完善)，使用minio2es_init/es_insert.py导入，后续提供快速导入接口
10. 现在可以直接运行streamlit来在前端使用本系统(确保端口开放)；
   ```bash
   streamlit run streamlit_hello.py --server.port 9006
   ```
   