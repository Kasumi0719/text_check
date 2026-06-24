import re

from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextBoxHorizontal, LTTextLineHorizontal

def extract_text_from_mixed_column_pdf(pdf_path):
    pages = list(extract_pages(pdf_path))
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

    text = ''.join(full_text)
    text = (
        text.replace(' ', '').replace('\n', '').replace('\r', '').replace('\f', '').replace('.', '').replace('<', '')
        .replace('>', '')).replace('<', '').replace('-', '').replace('~', '').replace('·', '')
    text = re.sub(r'[\x00-\x1F\x7F]', '', text)

    # 返回合并后的文本
    return ''.join(text)

# 示例使用
pdf_path = '/home/database/Milvus_DB/OCR_doc/综述报告.pdf'
print(extract_text_from_mixed_column_pdf(pdf_path))