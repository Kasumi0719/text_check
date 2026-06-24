from rapidocr_paddle import RapidOCR
import fitz
from PIL import Image
import io
import os
from pdf2image import convert_from_path

def OCR(img):
    engine = RapidOCR(det_use_cuda=True, cls_use_cuda=True, rec_use_cuda=True)
    result, elapse_list = engine(img)
    if result is None:
        return ''

    txts = [line[1] for line in result]
    return ''.join(txts)

def ReadPDF(pdf_path):
    # 打开PDF文件
    pdf = fitz.open(pdf_path)
    result_txt_all = []
    # 遍历PDF的每一页
    for page_number in range(len(pdf)):
        page = pdf[page_number]

        # 遍历图片列表
        for image_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]  # 获得图片的xref号

            # 基于xref提取图片
            base_image = pdf.extract_image(xref)
            image_bytes = base_image["image"]

            # 将字节序列转换为PIL图像对象
            image = Image.open(io.BytesIO(image_bytes))

            # 使用PIL图像对象进行OCR
            txts = OCR(image)
            result_txt_all.append(txts)

    return result_txt_all

def extract_images_from_pdf(pdf_path, output_folder):
    # 打开PDF文件
    pdf_document = fitz.open(pdf_path)

    # 遍历PDF的每一页
    for page_number in range(len(pdf_document)):
        # 获取当前页面
        page = pdf_document[page_number]

        # 获取页面中的图片列表
        image_list = page.get_images(full=True)

        # 遍历图片列表
        for image_index, img in enumerate(image_list):
            # 获取图片的xref值
            xref = img[0]

            # 获取图片信息
            base_image = pdf_document.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]

            # 构建图片保存路径
            image_filename = f"image_page{page_number + 1}_{image_index + 1}.{image_ext}"
            image_path = os.path.join(output_folder, image_filename)

            # 保存图片
            with open(image_path, "wb") as img_file:
                img_file.write(image_bytes)

            print(f"Saved image: {image_path}")

def extract_images_from_scan_pdf(pdf_path):
    # 将 PDF 转换为图像列表
    result_text = []
    images = convert_from_path(pdf_path)

    for image in images:
        page_text = OCR(image)
        result_text.append(page_text)

    return result_text


if __name__ == "__main__":
    path = '/home/database/Milvus_DB/OCR_doc/指纹图象的预处理方法.pdf'
    output_folder = '/home/database/Milvus_DB/pic_out2'
    print(extract_images_from_scan_pdf(path))
