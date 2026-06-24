def url_parse(minio_info_list):
    results = []  # 用于存储解析结果
    for item in minio_info_list:
        if 'minioUrl' in item:
            minio_url = item['minioUrl']
            if "http" in minio_url:
                # 从URL中解析出所需的部分
                parts = minio_url.split("/", 7)  # 分割成足够的部分以便提取bucket和路径

                # 根据新的需求提取bucket、路径、material_id 和 file_id
                bucket = parts[4]  # 'dev-file'作为bucket名称
                path = '/'.join(parts[5:])  # 拼接剩余部分为路径
                # material_id = item.get('material_id', '')  # 获取material_id，如果不存在则设为空字符串

                # file_id = item.get('file_id', '')  # 获取file_id，如果不存在则设为空字符串
                results.append({
                        # "material_id": material_id,
                        # "file_id": file_id,
                        "minio_bucket_name": bucket,
                        "minio_object_name": path
                })

    return results
def get_minio_info(data):
    # 检查 JSON 数据中是否存在必要的字段
    if 'minioUrl' in data:
        file_info = {
            "minioUrl": data['minioUrl']
        }
        return file_info
    else:
        return None