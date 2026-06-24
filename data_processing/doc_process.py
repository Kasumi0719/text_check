import copy

from pptx import Presentation
from docx import Document
from pdfminer.layout import LTTextBoxHorizontal, LTTextLineHorizontal
import re
import os
import io
import OCRapi.rapidOCR as OCRapi
from pdf2image import convert_from_bytes
from pdfminer.high_level import extract_pages

from data_processing.doc_ocr_process import extract_images_from_pdf, extract_images_from_docx, extract_images_from_pptx


def ppt_read(file_stream):
    text = []
    ppt_bytes_ocr = copy.copy(file_stream)
    pptx = Presentation(file_stream)
    # 遍历PPTX文件的所有幻灯片
    for slide in pptx.slides:
        # 遍历幻灯片中的所有形状
        for shape in slide.shapes:
            # 判断形状是否含有文本框
            if shape.has_text_frame:
                # 获取文本框
                text_frame = shape.text_frame
                # 遍历文本框中的所有段落
                for paragraph in text_frame.paragraphs:
                    # 添加段落文本
                    text.append(paragraph.text)
    # 使用正则表达式替换换行符、空格和换页符
    text = [re.sub(r'\s+', '', item) for item in text if item.strip()]
    text = ''.join(text)
    text_doc = ''.join(text)
    pic_num = 0
    # text_ocr, pic_num = extract_images_from_pptx(ppt_bytes_ocr)
    # text_all = text_doc + text_ocr

    return text_doc, pic_num


def txt_read(file_stream):
    text = file_stream.read().decode('utf-8')
    text = (
        text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\f', '').replace('.', '').replace('<', '')
        .replace('>', '')).replace('<', '').replace('-', '').replace('~', '').replace('·', '')
    text = re.sub(r'[\x00-\x1F\x7F]', '', text)

    return text


def word_read(file_stream):
    text = []
    # 使用Document对象直接从BytesIO读取DOCX内容
    docx_bytes_ocr = copy.copy(file_stream)
    document = Document(file_stream)
    # 获取所有段落
    all_paragraphs = document.paragraphs
    # 循环读取段落文本
    for paragraph in all_paragraphs:
        text.append(paragraph.text)
    # 获取所有表格
    all_tables = document.tables
    # 循环读取表格文本
    for table in all_tables:
        for row in table.rows:
            table_row_text = []
            for cell in row.cells:
                table_row_text.append(cell.text)
            text.append(' '.join(table_row_text))

    text_doc = ''.join(text)
    pic_num = 0
    # text_ocr, pic_num = extract_images_from_docx(docx_bytes_ocr)
    text_all = text_doc
    text_all = (
        text_all.replace(' ', '').replace('\n', '').replace('\r', '').replace('\f', '').replace('.', '').replace('<', '')
        .replace('>', '')).replace('<', '').replace('-', '').replace('~', '').replace('·', '')
    text_all = re.sub(r'[\x00-\x1F\x7F]', '', text_all)

    return text_all, pic_num


def doc_cate_judge(doc_path):
    doc_cate = None
    if doc_path.endswith(".pdf"):
        doc_cate = "pdf"
        # print("文档类型为",doc_cate)
    elif doc_path.endswith(".pptx"):
        doc_cate = "ppt"
        # print("文档类型为", doc_cate)
    elif doc_path.endswith(".docx"):
        doc_cate = "word"
        # print("文档类型为", doc_cate)
    elif doc_path.endswith(".txt"):
        doc_cate = "txt"
    else:
        print("此类文件不支持识别")
    return doc_cate


def subtitle_get(object_name):
    subtitle, ext = os.path.splitext(object_name)
    return subtitle


def process_all(object_name,file_stream):
    sub = subtitle_get(object_name)
    doc_type = doc_cate_judge(object_name)
    text= []
    pic_num = 0
    if doc_type is not None:
        if doc_type == "pdf":
            text, pic_num = extract_text_from_mixed_column_pdf(file_stream)
            #print(f"识别类型为{doc_type}的{sub}文件成功")
        elif doc_type == "ppt":
            text, pic_num = ppt_read(file_stream)
           # print(f"识别类型为{doc_type}的{sub}文件成功")
        elif doc_type == "word":
            text, pic_num = word_read(file_stream)
            #print(f"识别类型为{doc_type}的{sub}文件成功")
        elif doc_type == "txt":
            text = txt_read(file_stream)
            #print(f"识别类型为{doc_type}的{sub}文件成功")
        return text, sub, doc_type, pic_num
    else:
        return 0


def split_and_join(text, max_length=3000, overlap_size = 200):
    # 按换行符切割字符串
    lines = text.split('。')
    # 初始化结果列表和当前拼接的字符串
    result = []
    current_string = ''
    overlap_string = ''
    for line in lines:
        # 如果当前字符串加上新行的长度不超过最大长度，则拼接
        if len(current_string) + len(line) + 1 <= overlap_size:
            if current_string:
                current_string += '。' + line
                overlap_string += '。' + line
            else:
                current_string = line
                overlap_string = line
        elif len(current_string) + len(line) + 1 <= max_length:
            current_string += line
        else:
            # 如果超过最大长度，将当前字符串添加到结果列表，并重置当前字符串
            if len(result) >= 1:
                result[-1] += '。' + overlap_string
                result.append(current_string)
            else:
                result.append(current_string)
            current_string = line
            overlap_string = line

    # 添加最后一个拼接的字符串
    if current_string:
        result.append(current_string)

    return result


def split_and_join_doc(text, max_length=3000):
    # 按换行符切割字符串
    lines = text.split('。')

    # 初始化结果列表和当前拼接的字符串
    result = []
    current_string = ''

    for line in lines:
        # 如果当前字符串加上新行的长度不超过最大长度，则拼接
        if len(current_string) + len(line) + 1 <= max_length:
            if current_string:
                current_string += '。' + line
            else:
                current_string = line
        else:
            result.append(current_string)
            current_string = line

    # 添加最后一个拼接的字符串
    if current_string:
        result.append(current_string)

    return result


def extract_images_from_scan_pdf(pdf_bytesio):
    # 将 PDF 转换为图像列表
    images = convert_from_bytes(pdf_bytesio.read())

    # 初始化结果列表
    result_text = []

    # 遍历每一页图像
    for image in images:
        # 使用 OCR 引擎处理图像
        page_text = OCRapi.OCR(image)
        result_text.append(page_text)

    text = ''.join(result_text)
    text = (
        text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\f', '').replace('.', '').replace('<', '')
        .replace('>', '')).replace('<', '').replace('-', '').replace('~', '').replace('·', '')
    text = re.sub(r'[\x00-\x1F\x7F]', '', text)

    return text


def extract_text_from_mixed_column_pdf(pdf_bytes):
    # 将字节流转换为类文件对象
    pdf_bytes_ocr = copy.copy(pdf_bytes)
    # pdf_file = io.BytesIO(pdf_bytes.read())
    pages = list(extract_pages(pdf_bytes))
    full_text = []

    for page in pages:
        page_height = page.height
        single_column_texts = []
        left_column_texts = []
        right_column_texts = []
        for element in page:
            if isinstance(element, LTTextBoxHorizontal):
                for text_line in element:
                    if isinstance(text_line, LTTextLineHorizontal):
                        x0, y0, x1, y1 = text_line.bbox
                        y0 = page_height - y0
                        y1 = page_height - y1

                        text = text_line.get_text().strip()
                        if x0 < page.width / 2:
                            left_column_texts.append((y0, text))
                        else:
                            right_column_texts.append((y0, text))
        # 按 y 坐标排序，确保文本按从上到下的顺序
        left_column_texts.sort(key=lambda x: x[0])
        right_column_texts.sort(key=lambda x: x[0])
        # 检查是否有单栏文本
        if not left_column_texts or not right_column_texts:
            single_column_texts = left_column_texts + right_column_texts
            single_column_texts.sort(key=lambda x: x[0])
        # 合并单栏文本
        for y, text in single_column_texts:
            full_text.append(text)
        # 合并双栏文本
        for y, text in left_column_texts:
            full_text.append(text)
        for y, text in right_column_texts:
            full_text.append(text)

    text_doc = ''.join(full_text)
    pic_num = 0
    # text_ocr, pic_num = extract_images_from_pdf(pdf_bytes_ocr)
    text =  text_doc
    text = (
        text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\f', '').replace('.', '').replace('<', '')
        .replace('>', '')).replace('<', '').replace('-', '').replace('~', '').replace('·', '')
    text = re.sub(r'[\x00-\x1F\x7F]', '', text)

    # 返回合并后的文本
    return text, pic_num


if __name__ == "__main__":
    # pdf_file_path = '/home/database/Milvus_DB/OCR_doc/'
    docx_file_path = '/home/database/Milvus_DB/OCR_doc/废止和失效的财政规章和规范性文件目录（第十三批）.docx'
    # pptx_file_path = '/home/database/Milvus_DB/OCR_doc/智能体使能平台及应用场景介绍.pptx'
    # 打开PDF文件并读取其内容到字节流中
    # with open(pdf_file_path, 'rb') as pdf_file:
    #     pdf_bytes = pdf_file.read()
    with open(docx_file_path, 'rb') as docx_file:
         docx_bytes = docx_file.read()
    # with open(pptx_file_path, 'rb') as pptx_file:
    #     docx_bytes = pptx_file.read()
    # 将字节内容转换为BytesIO对象
    pdf_bytes_io = io.BytesIO(docx_bytes)

    # text = extract_text_from_mixed_column_pdf(pdf_bytes_io)
    text = word_read(pdf_bytes_io)
    # text = ppt_read(pdf_bytes_io)
    print(text)
