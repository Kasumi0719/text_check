#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/13 14:48 
@Usage   ：落库数据包装
'''

# 构建mysql落库数据类型
def construct_parsed_url(bucket_name, object_name):
    """
    构造parsed_url列表，每个元素是一个包含文件信息字典的列表。
    """
    parsed_url = []
    for obj_name in object_name:  # 假设object_name是一个列表
        item = {
            'minio_bucket_name': bucket_name,
            'minio_object_name': obj_name
        }
        parsed_url.append(item)
    return parsed_url
