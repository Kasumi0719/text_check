#!/usr/bin/env python
# -*- coding: UTF-8 -*-
'''
@Author  ：haoxuan Zhang
@Date    ：2024/11/10 22:12 
@Usage   ：数据库初始化及Minio信息落库
'''

import pymysql
from config import settings

# 创建数据库
def create_database(new_database_name):
    # 连接数据库
    conn = pymysql.connect(**settings.Mysql_CONFIG);
    # 创建游标对象
    cursor = conn.cursor()
    cursor.execute( f"CREATE DATABASE {new_database_name}")

# 对应数据库中建表
def create_table():
    # 连接数据库
    connection = pymysql.connect(**settings.Mysql_CONFIG);

    try:
        with connection.cursor() as cursor:
            # 创建表的 SQL 语句
            create_table_sql = f"""
            CREATE TABLE IF NOT EXISTS {settings.TABLE_CONFIG.get('mysql_table')}(
                id INT AUTO_INCREMENT PRIMARY KEY,
                minio_bucket_name VARCHAR(100) NOT NULL,
                minio_object_name VARCHAR(100) NOT NULL,
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP                
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
            # 执行创建表的 SQL 语句
            cursor.execute(create_table_sql)
            print(f"表{settings.TABLE_CONFIG.get('mysql_table')}创建成功！")

        # 提交事务
        connection.commit()

    finally:
        # 关闭数据库连接
        connection.close()

# 将minio数据落库
def insert_table(parsed_url):
    # 连接数据库
    connection = pymysql.connect(**settings.Mysql_CONFIG);
    try:
        with connection.cursor() as cursor:
            # 插入数据的 SQL 语句，包含多个字段
            for item in parsed_url:
                # 使用新的键来访问数据
                bucket = item['minio_bucket_name']
                path = item['minio_object_name']

                insert_sql = f"""
                INSERT INTO {settings.TABLE_CONFIG.get('mysql_table')} (minio_bucket_name, minio_object_name, create_time)
                VALUES (%s, %s, NOW())
                """

                # 要插入的数据，包含多个字段的值
                data = (bucket, path)

                # 执行插入数据的 SQL 语句
                cursor.execute(insert_sql, data)

                # 获取自增主键的值
                last_id = cursor.lastrowid
                item.update({'mysql_id': last_id})

                print(f"插入成功，新记录的主键ID为: {last_id}")

        # 提交事务
        connection.commit()
    finally:
        # 关闭数据库连接
        connection.close()

    return parsed_url


def query_table():
    # 连接数据库
    connection = pymysql.connect(**settings.Mysql_CONFIG)
    try:
        with connection.cursor() as cursor:
            # 查询数据库的 SQL 语句
            query_sql = f"""
            SELECT * FROM {settings.TABLE_CONFIG.get('mysql_table')}
            """
            # 执行查询 SQL 语句
            cursor.execute(query_sql)

            # 获取所有查询结果
            results = cursor.fetchall()
            for row in results:
                print(row)  # 打印每一行结果

        # 如果有更新操作，需要提交事务
        # connection.commit()

    finally:
        # 关闭数据库连接
        connection.close()

def query_table_by_id(document_id):
    # 连接数据库
    connection = pymysql.connect(**settings.Mysql_CONFIG)
    try:
        with connection.cursor() as cursor:
            # 根据ID查询数据库的 SQL 语句
            query_sql = f"""
            SELECT * FROM {settings.TABLE_CONFIG.get('mysql_table')}
            WHERE id = %s
            """
            # 执行查询 SQL 语句
            cursor.execute(query_sql, (document_id,))  # 注意使用元组传递参数

            # 获取所有查询结果
            results = cursor.fetchall()
            return results[0]

        # 如果有更新操作，需要提交事务
        # connection.commit()

    finally:
        # 关闭数据库连接
        connection.close()

if __name__ == "__main__":
    # bucket_name = 'dianxin-test-haoxuan'
    # object_names = '/knowledgeBase/Knowledge Base White Paper.pdf'  # 对象名称列表
    # file_id = 1
    # material_id = 1
    # primary_key = insert_table(bucket_name, object_names, file_id, material_id)
    # print(primary_key)
    # query_table()
    create_database('haoxuan_test')



