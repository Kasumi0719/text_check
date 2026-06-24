from Minhash_LSH.minhash_lsh_block import Minhash_similarity_block
from batch_process.doc_process import get_all_file_Minio
from minio2es_init.es_search_block import diffBlockSortinES
from test_doc_block.searchBlockinMilvus_dif_model import searchBlockinMilvus_multi_model
import os
from openpyxl import load_workbook, Workbook

def write_to_excel_meta(file_name, data):
    # 文件路径
    extracted_name = file_name.split('/')[-1].split('.')[0]
    file_path = '/home/database/Milvus_DB/test_block_0120/' + extracted_name + '.xlsx'

    # 检查文件是否存在
    if not os.path.exists(file_path):
        # 文件不存在，创建一个新的工作簿
        wb = Workbook()
        ws = wb.active
        ws.title = "Sheet1"
    else:
        # 文件存在，加载已存在的工作簿
        wb = load_workbook(file_path)
        ws = wb.active

    # 找到第二列的第一个空行
    empty_row = None
    for row in range(1, ws.max_row + 2):  # 遍历到最后一行的下一行
        cell = ws.cell(row=row, column=2)  # 第二列
        if cell.value is None:
            empty_row = row
            break

    # 如果没有找到空行，则从最后一行的下一行开始
    if empty_row is None:
        empty_row = ws.max_row + 1

    # 将数据写入从第一个空行开始的位置
    for i, item in enumerate(data, start=1):  # 从第一列开始写入
        ws.cell(row=empty_row, column=i, value=item)  # 注意这里的变化

    # 保存工作簿
    wb.save(file_path)

def batch_process_all(bucket_name):
    file_list = get_all_file_Minio(bucket_name)
    filtered_paths = [file_path for file_path in file_list if file_path.startswith('文本块、文件测试/')]
    for file_name in filtered_paths:
        invert_similarity_results, time_invert = diffBlockSortinES(bucket_name, file_name)
        (similarity_block_list_m3e, similarity_block_list_bge, similarity_block_list_rob, assembled_segments, m3e_embedding_time, bge_embedding_time
            , rob_embedding_time, m3e_time, bge_time, rob_time) = searchBlockinMilvus_multi_model(
            bucket_name, file_name)
        minhash_result, time_minhash = Minhash_similarity_block(bucket_name, file_name)
        write_excel_title(file_name)
        invert_write_to_excel_data(file_name, assembled_segments, invert_similarity_results, time_invert)
        minHash_write_to_excel_data(file_name, assembled_segments, minhash_result, time_minhash)
        m3e_write_to_excel_data(file_name, assembled_segments, similarity_block_list_m3e, m3e_embedding_time, m3e_time)
        bge_write_to_excel_data(file_name, assembled_segments, similarity_block_list_bge, bge_embedding_time, bge_time)
        rob_write_to_excel_data(file_name, assembled_segments, similarity_block_list_rob, rob_embedding_time, rob_time)

def write_excel_title(file_name):
    meta_list = []
    meta_list.append('文件名称')
    meta_list.append('段落内容')
    meta_list.append('召回文件名')
    meta_list.append('召回段落')
    meta_list.append('embedding模型')
    meta_list.append('相似度算法')
    meta_list.append('相似度')
    meta_list.append('embedding时延')
    meta_list.append('召回时延')
    try:
        write_to_excel_meta(file_name, meta_list)
    except ValueError as e:
        print(f"An error occurred: {e}")

def invert_write_to_excel_data(file_name, assembled_segments, invert_similarity_results, time_invert):
    for i in range(len(assembled_segments)):
        meta_list = []
        meta_list.append(file_name)
        meta_list.append(assembled_segments[i])
        meta_list.append(invert_similarity_results[i][0].get('object_name'))
        meta_list.append(invert_similarity_results[i][0].get('document_text'))
        meta_list.append('')
        meta_list.append('倒排索引')
        meta_list.append(invert_similarity_results[i][0].get('normalized_score'))
        meta_list.append('')
        meta_list.append(time_invert[i])
        try:
            write_to_excel_meta(file_name, meta_list)
        except ValueError as e:
            print(f"An error occurred: {e}")

def minHash_write_to_excel_data(file_name, assembled_segments, minhash_result, time_minhash):
    for i in range(len(assembled_segments)):
        meta_list = []
        meta_list.append(file_name)
        meta_list.append(assembled_segments[i])
        meta_list.append(minhash_result[i][0].get('object_name'))
        meta_list.append(minhash_result[i][0].get('document_text'))
        meta_list.append('')
        meta_list.append('MinHash-LSH查询')
        meta_list.append(minhash_result[i][0].get('normalized_score'))
        meta_list.append('')
        meta_list.append(time_minhash[i])
        try:
            write_to_excel_meta(file_name, meta_list)
        except ValueError as e:
            print(f"An error occurred: {e}")

def m3e_write_to_excel_data(file_name, assembled_segments, similarity_block_list_m3e, embedding_time, search_time):
    for i in range(len(assembled_segments)):
        meta_list = []
        meta_list.append(file_name)
        meta_list.append(assembled_segments[i])
        meta_list.append(similarity_block_list_m3e[i][0].get('article_name'))
        meta_list.append(similarity_block_list_m3e[i][0].get('block_content'))
        meta_list.append('m3e-large')
        meta_list.append('语义相似度')
        meta_list.append(similarity_block_list_m3e[i][0].get('score'))
        meta_list.append(embedding_time[i])
        meta_list.append(search_time)
        try:
            write_to_excel_meta(file_name, meta_list)
        except ValueError as e:
            print(f"An error occurred: {e}")

def bge_write_to_excel_data(file_name, assembled_segments, similarity_block_list_bge, embedding_time, search_time):
    for i in range(len(assembled_segments)):
        meta_list = []
        meta_list.append(file_name)
        meta_list.append(assembled_segments[i])
        meta_list.append(similarity_block_list_bge[i][0].get('article_name'))
        meta_list.append(similarity_block_list_bge[i][0].get('block_content'))
        meta_list.append('bge-large-en-v1.5')
        meta_list.append('语义相似度')
        meta_list.append(similarity_block_list_bge[i][0].get('score'))
        meta_list.append(embedding_time[i])
        meta_list.append(search_time)
        try:
            write_to_excel_meta(file_name, meta_list)
        except ValueError as e:
            print(f"An error occurred: {e}")

def rob_write_to_excel_data(file_name, assembled_segments, similarity_block_list_rob, embedding_time, search_time):
    for i in range(len(assembled_segments)):
        meta_list = []
        meta_list.append(file_name)
        meta_list.append(assembled_segments[i])
        meta_list.append(similarity_block_list_rob[i][0].get('article_name'))
        meta_list.append(similarity_block_list_rob[i][0].get('block_content'))
        meta_list.append('hfl/chinese-roberta-wwm-ext')
        meta_list.append('语义相似度')
        meta_list.append(similarity_block_list_rob[i][0].get('score'))
        meta_list.append(embedding_time[i])
        meta_list.append(search_time)
        try:
            write_to_excel_meta(file_name, meta_list)
        except ValueError as e:
            print(f"An error occurred: {e}")

if __name__ == "__main__":
    bucket_name = "test2025"
    batch_process_all(bucket_name)