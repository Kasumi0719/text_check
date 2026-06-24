import base64

import streamlit as st

import minio2es_init.es_search as es_search
import minio2es_init.construct_parsed_url as construct_parsed_url
import pandas as pd
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer

from milvus_search.text_search_all import searchALLinMilvus
from Minhash_LSH.minhash_lsh import Minhash_similarity

@st.cache_resource()
def load_model():
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    return tokenizer_glm4

def run_query(similarity_mode, bucket_name, object_names, file_id, material_id, add_selectbox):
    if similarity_mode == '语义相似度查询':
        # 首先在ES中进行粗查
        object_names_list = []
        object_names_list.append(object_names)
        result_in_es = es_search.diffSortinES(
            construct_parsed_url.construct_parsed_url(bucket_name, object_names_list, int(file_id), int(material_id)))
        data = result_in_es[0]['dup_results']
        idList = []
        for item in data:
            idList.append(int(item['mysql_id']))
            item.pop('document_text', None)
        # 加载模型
        tokenizer_glm4 = load_model()
        parsed_url = construct_parsed_url.construct_parsed_url(bucket_name, object_names_list, file_id, material_id)
        similarity_result = searchALLinMilvus(parsed_url, idList, tokenizer_glm4)

        # if add_selectbox == "全文查询":
        for item in data:
            normalized_score = min(similarity_result[0][str(item['mysql_id'])], 1) if similarity_result[0][str(item['mysql_id'])] > 0.99 else similarity_result[0][str(item['mysql_id'])]
            item['normalized_score'] = normalized_score * 100


        sorted_data = sorted(data, key=lambda x: x['normalized_score'], reverse=True)

        df = pd.DataFrame(sorted_data)
        st.table(df)


    elif similarity_mode == '倒排索引查询':
        object_names_list = []
        object_names_list.append(object_names)

        # 假设es_search.searchALLinES是已经定义好的函数
        result = es_search.diffSortinES(
            construct_parsed_url.construct_parsed_url(bucket_name, object_names_list, int(file_id), int(material_id)))
        data = result[0]['dup_results']
        for item in data:
            item.pop('document_text', None)
        # 创建一个DataFrame
        df = pd.DataFrame(data)

        # 在Streamlit中输出表格
        st.table(df)
        # st.json(es_search.diffSortinES(
        #     construct_parsed_url.construct_parsed_url(bucket_name, object_names_list, int(file_id), int(material_id))))

    elif similarity_mode == 'MinHash':
        result = Minhash_similarity(bucket_name, object_names, file_id, material_id)

        df = pd.DataFrame(result)
        st.table(df)

def main():
    st.set_page_config(layout="wide")  # 设置屏幕展开方式，宽屏模式布局更好

    # Using object notation

    # Using "with" notation
    with st.sidebar:
        add_selectbox = st.sidebar.selectbox(
            "选择文件存储数据库",
            ("MinIO")
        )
        add_selectbox = st.sidebar.selectbox(
            "选择查询粒度",
            ("文本块查询", "全文查询")
        )

    # main_bg('/home/database/Milvus_DB/streamlit_background_pic/svg.jpg')

    st.title("NextGE文档智能查重系统")

    col1, col2, col3, col4 = st.columns(4)

    # 在第一个列中创建文本输入框
    with col1:
        bucket_name = st.text_input('请输入桶名称', max_chars=100, help='最大长度为100字符')

    # 在第二个列中创建文本输入框
    with col2:
        object_names = st.text_input('请输入文件名称', max_chars=100, help='最大长度为100字符')

    # 在第三个列中创建文本输入框
    with col3:
        file_id = st.text_input('请输入文件ID', max_chars=100, help='最大长度为100字符')

    # 在第四个列中创建文本输入框
    with col4:
        material_id = st.text_input('请输入物料ID', max_chars=100, help='最大长度为100字符')

    col5, col6 = st.columns([3, 1])

    # 在第一个列中创建选择框
    with col5:
        similarity_mode = st.selectbox(
            label='请选择查询方式：',
            options=('语义相似度查询', '倒排索引查询', 'MinHash'),
            index=1,
            format_func=str,
        )

    # 在第二个列中创建按钮
    with col6:
        submit_button = st.button("执行查询")

    if submit_button:
        run_query(similarity_mode, bucket_name, object_names, file_id, material_id, add_selectbox)



def main_bg(main_bg):
    main_bg_ext = "png"
    st.markdown(
        f"""
         <style>
         .stApp {{
             background: url(data:image/{main_bg_ext};base64,{base64.b64encode(open(main_bg, "rb").read()).decode()});
             background-size: cover
         }}
         </style>
         """,
        unsafe_allow_html=True
    )


# 调用

if __name__ == "__main__":
    main()