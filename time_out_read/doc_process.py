import functools
import multiprocessing
import os
import threading

from functools import wraps
from openpyxl import load_workbook, Workbook

import config.settings
from minio2es_init.construct_parsed_url import construct_parsed_url
from minio2es_init.es_insert import minio2es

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


# 定义超时异常类
class TimeoutException(Exception):
    pass

# 定义超时装饰器
def timeout(seconds):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = [None]  # 用于存储函数返回值
            exception = [None]  # 用于存储异常

            def target():
                try:
                    result[0] = func(*args, **kwargs)
                except Exception as e:
                    exception[0] = e

            thread = threading.Thread(target=target)
            thread.start()
            thread.join(timeout=seconds)
            if thread.is_alive():
                print(f"Function {func.__name__} timed out after {seconds} seconds")
                raise TimeoutException(f"Function {func.__name__} timed out after {seconds} seconds")
            if exception[0]:
                raise exception[0]
            return result[0]
        return wrapper
    return decorator



# 将 minio2es 函数用超时装饰器装饰
@timeout(config.settings.circuit_breaker_time)
def minio2es_time(file_name, bucket_name, tokenizer_glm4, skip=True):
    if file_name.endswith(".pdf") or file_name.endswith(".docx") or file_name.endswith(".txt") or file_name.endswith(".pptx"):
        object_name = [file_name]
        parsed_url = construct_parsed_url(bucket_name, object_name)
        results_summary, assembled_segments, time_all, file_size, ocr_num, text_size = minio2es(parsed_url, tokenizer_glm4)
        if len(assembled_segments) > 0 and len(time_all) >= 2:
            meta_list = [
                file_name,
                file_name.split('.')[-1],
                file_size,
                time_all[0],
                time_all[1],
                ocr_num,
                text_size,
                len(assembled_segments)
            ]
            try:
                write_to_excel_meta(meta_list)
                write_to_excel_data(file_name, assembled_segments)
            except ValueError as e:
                print(f"An error occurred while writing to Excel: {e}")
