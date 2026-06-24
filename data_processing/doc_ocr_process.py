import io

import docx
import fitz
from docx import Document
from pptx import Presentation
from PIL import Image
from rapidocr_paddle import RapidOCR

def extract_images_from_pdf(pdf_bytes):
    # 将字节流转换为类文件对象
    # pdf_stream = io.BytesIO(pdf_bytes)
    # 使用 PyMuPDF 打开 PDF 文件
    doc = fitz.open(stream=pdf_bytes)
    # 存储提取的图片
    images = []
    # 遍历每一页
    for page in doc:
        # 提取页面中的图片
        image_list = page.get_images(full=True)
        for image_index, img in enumerate(image_list):
            # 获取图片的 XREF
            xref = img[0]
            # 提取图片
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            # 将字节流转换为 PIL 图片
            image = Image.open(io.BytesIO(image_bytes))
            images.append(image)

    ocr_text = OCR_for_doc(images)
    # 关闭文档
    doc.close()

    return ocr_text, len(images)


def extract_images_from_docx(file_stream):
    # 存储提取的图片
    images = []
    # 使用Document对象直接从BytesIO读取DOCX内容
    document = Document(file_stream)

    # 提取图片
    for rel in document.part.rels.values():
        if rel.reltype == docx.opc.constants.RELATIONSHIP_TYPE.IMAGE:
            image = rel._target
            image_bytes = image.blob
            # 将字节流转换为 PIL 图片
            img = Image.open(io.BytesIO(image_bytes))
            images.append(img)

    ocr_text = OCR_for_doc(images)
    return ocr_text, len(images)


def extract_images_from_pptx(file_stream):
    # 存储提取的图片
    images = []
    # 使用Presentation对象直接从BytesIO读取PPTX内容
    pptx = Presentation(file_stream)
    # 遍历PPTX文件的所有幻灯片
    for slide in pptx.slides:
        # 遍历幻灯片中的所有形状
        for shape in slide.shapes:
            # 判断形状是否是图片
            if shape.shape_type == 13:  # 13 是图片的形状类型
                image = shape.image
                image_bytes = image.blob
                # 将字节流转换为 PIL 图片
                img = Image.open(io.BytesIO(image_bytes))
                images.append(img)

    ocr_text = OCR_for_doc(images)
    return ocr_text, len(images)


def OCR_for_doc(images):
    ocr_results = []
    # 初始化 OCR 引擎
    engine = RapidOCR(det_use_cuda=True, cls_use_cuda=True, rec_use_cuda=True)
    for image in images:
        result, elapse_list = engine(image)
        if result is None:
            ocr_results.append('')
        else:
            txts = [line[1] for line in result]
            ocr_results.append(''.join(txts))

    return ''.join(ocr_results)

if __name__ == "__main__":
    pdf_file_path = '/home/database/Milvus_DB/OCR_doc/接口说明.pdf'
    # docx_file_path = '/home/database/Milvus_DB/OCR_doc/第2章 HiveSQL 数据定义语言（DDL）.docx'
    # 打开PDF文件并读取其内容到字节流中
    with open(pdf_file_path, 'rb') as pdf_file:
        pdf_bytes = pdf_file.read()

    # with open(docx_file_path, 'rb') as docx_file:
    #     docx_bytes = docx_file.read()

    # 将字节内容转换为BytesIO对象
    pdf_bytes_io = io.BytesIO(pdf_bytes)

    text = extract_images_from_pdf(pdf_bytes_io)
    # text = word_read(pdf_bytes_io)
    print(text)

