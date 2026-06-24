#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan zhang
@Date    ：2024/11/13 14:04
@Usage   ：文本切分模型
'''
from data_processing.doc_process import split_and_join

def split_doc(text, doc_type):
    if doc_type == "pdf":
        # 小于10000，500字切分
        if len(text) < 10000:
            assembled_segments = split_and_join(text, 500, 100)
        elif 10000 < len(text) < 100000:
            assembled_segments = split_and_join(text, 1000, 100)
        else:
            assembled_segments = split_and_join(text, 3000, 200)
    else:
        # 小于10000，500字切分
        if len(text) < 10000:
            assembled_segments = split_and_join(text, 500, 100)
        elif 10000 < len(text) < 100000:
            assembled_segments = split_and_join(text, 1000, 100)
        else:
            assembled_segments = split_and_join(text, 3000, 200)

    return assembled_segments