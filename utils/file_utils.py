# import os
# import mimetypes
# from datetime import datetime
#
# def extract_file_metadata(file_path):
#     """
#     提取文件的元数据，包括文件大小、创建日期、修改日期和文件类型。
#
#     :param file_path: 文件路径
#     :return: 一个包含文件元数据的字典
#     """
#     try:
#         if not os.path.exists(file_path):
#             raise FileNotFoundError(f"文件不存在: {file_path}")
#
#         # 获取文件大小（以字节为单位）
#         file_size = os.path.getsize(file_path)
#
#         # 获取文件创建和修改时间
#         creation_time = os.path.getctime(file_path)
#         modification_time = os.path.getmtime(file_path)
#
#         # 转换时间格式为人类可读
#         creation_time = datetime.fromtimestamp(creation_time).strftime('%Y-%m-%d %H:%M:%S')
#         modification_time = datetime.fromtimestamp(modification_time).strftime('%Y-%m-%d %H:%M:%S')
#
#         # 获取文件类型
#         file_type, _ = mimetypes.guess_type(file_path)
#         if not file_type:
#             file_type = "未知类型"
#
#         metadata = {
#             "file_size": file_size,
#             "creation_time": creation_time,
#             "modification_time": modification_time,
#             "file_type": file_type
#         }
#
#         return metadata
#
#     except Exception as e:
#         return {"error": str(e)}
import os
import mimetypes
from datetime import datetime

def extract_file_metadata(file_path):
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        # 获取文件状态信息
        file_stat = os.stat(file_path)

        # 获取文件大小（以字节为单位）
        file_size = file_stat.st_size

        # 获取文件创建和修改时间
        creation_time = datetime.fromtimestamp(file_stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
        modification_time = datetime.fromtimestamp(file_stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

        # 获取文件最后访问时间
        access_time = datetime.fromtimestamp(file_stat.st_atime).strftime('%Y-%m-%d %H:%M:%S')

        # 获取文件类型
        file_type, _ = mimetypes.guess_type(file_path)
        if not file_type:
            file_type = "未知类型"

        # 获取文件权限
        file_permissions = oct(file_stat.st_mode)[-3:]

        # 获取文件所有者和组信息
        file_owner = file_stat.st_uid
        file_group = file_stat.st_gid

        # 获取文件名、目录路径和完整路径
        file_name = os.path.basename(file_path)
        directory_path = os.path.dirname(file_path)
        full_path = os.path.abspath(file_path)

        # 获取inode号和链接数
        inode_number = file_stat.st_ino
        link_count = file_stat.st_nlink

        metadata = {
            "file_size": file_size,
            "creation_time": creation_time,
            "modification_time": modification_time,
            "access_time": access_time,
            "file_type": file_type,
            "file_permissions": file_permissions,
            "file_owner": file_owner,
            "file_group": file_group,
            "file_name": file_name,
            "directory_path": directory_path,
            "full_path": full_path,
            "inode_number": inode_number,
            "link_count": link_count
        }

        return metadata

    except Exception as e:
        return {"error": str(e)}
