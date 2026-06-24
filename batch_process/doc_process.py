import os
from minio import Minio
from openpyxl import load_workbook, Workbook
from config import settings
from minio2es_init.construct_parsed_url import construct_parsed_url
from minio2es_init.es_insert import minio2es
from time_out_read.doc_process import TimeoutException
from tokenizer.tokenization_chatglm import ChatGLM4Tokenizer
from time_out_read.doc_process import minio2es_time

def list_files(directory):
    for root, dirs, files in os.walk(directory):
        for file in files:
            print(os.path.join(root, file))

def write_to_excel_meta(data):
    # 文件路径
    file_path = '/home/database/Milvus_DB/record/record_meta.xlsx'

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

def write_to_excel_data(file_name, data):
    # 文件路径
    extracted_name = file_name.split('/')[-1].split('.')[0]
    file_path = '/home/database/Milvus_DB/split_doc/' + extracted_name + '.xlsx'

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
        cell = ws.cell(row=row, column=1)  # 第二列
        if cell.value is None:
            empty_row = row
            break

    # 如果没有找到空行，则从最后一行的下一行开始
    if empty_row is None:
        empty_row = ws.max_row + 1

    # 将数据写入从第一个空行开始的位置
    for i, item in enumerate(data, start=empty_row):
        ws.cell(row=i, column=1, value=item)

    # 保存工作簿
    wb.save(file_path)


def get_all_file_Minio(bucket_name):
    minio_client = Minio(**settings.MINIO_CONFIG)
    objects = minio_client.list_objects(bucket_name, recursive=True)
    file_list = []

    # 遍历对象并下载
    for obj in objects:
        # 获取对象的完整路径
        object_path = obj.object_name
        file_list.append(object_path)

    return file_list

def batch_process_all(bucket_name):
    file_list = get_all_file_Minio(bucket_name)
    filtered_paths = [file_path for file_path in file_list if file_path.startswith('项目材料/')]
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    for file_name in filtered_paths:
        if file_name.endswith(".pdf") or file_name.endswith(".docx") or file_name.endswith(".txt") or file_name.endswith(".pptx"):
            object_name = []
            object_name.append(file_name)
            parsed_url = construct_parsed_url(bucket_name, object_name)
            results_summary, assembled_segments, time_all, file_size, ocr_num, text_size = minio2es(parsed_url, tokenizer_glm4)
            if len(assembled_segments) > 0 and len(time_all) >= 2 :
                meta_list = []
                meta_list.append(file_name)
                meta_list.append(file_name.split('.')[-1])
                meta_list.append(file_size)
                meta_list.append(time_all[0])
                meta_list.append(time_all[1])
                meta_list.append(ocr_num)
                meta_list.append(text_size)
                meta_list.append(len(assembled_segments))
                try:
                    write_to_excel_meta(meta_list)
                    write_to_excel_data(file_name, assembled_segments)
                except ValueError as e:
                    print(f"An error occurred: {e}")

# 定义 batch_process_all 函数
def batch_process_all_with_time(bucket_name):
    file_list = get_all_file_Minio(bucket_name)
    filtered_paths = [file_path for file_path in file_list if file_path.startswith('论文非扫描版/')]
    tokenizer_glm4 = ChatGLM4Tokenizer('/home/database/Milvus_DB/tokenizer/tokenizer.model')
    for file_name in filtered_paths:
        try:
            minio2es_time(file_name, bucket_name, tokenizer_glm4)
        except TimeoutException as e:
            print(f"Timeout occurred while processing {file_name}: {e}")
        except Exception as e:
            print(f"An error occurred while processing {file_name}: {e}")



if __name__ == "__main__":
    # 指定要遍历的目录
    # base_path = '/home/database/Milvus_DB'
    # directory_path = '/home/database/Milvus_DB/dpr-ctx_encoder-single-nq-base'
    # docx_file_path = '/home/database/Milvus_DB/OCR_doc/第2章 HiveSQL 数据定义语言（DDL）.docx'
    #
    # with open(docx_file_path, 'rb') as docx_file:
    #     docx_bytes = docx_file.read()
    #
    # # 将字节内容转换为BytesIO对象
    # time1 = time.time()
    # pdf_bytes_io = io.BytesIO(docx_bytes)
    # # text = pdf_read(pdf_bytes_io)
    # text = word_read(pdf_bytes_io)
    # time2 = time.time()
    #
    # text_list = split_and_join_doc(text, 3000)
    # relative_path = os.path.relpath(docx_file_path, base_path)
    #
    # meta_list = []
    # meta_list.append(relative_path)
    # meta_list.append(time2 - time1)
    # meta_list.append(len(text_list))
    #
    # write_to_excel_meta(meta_list)
    # write_to_excel_data(relative_path, text_list)
    #
    # print(text)
    bucket_name = "test2025"
    batch_process_all_with_time(bucket_name)

