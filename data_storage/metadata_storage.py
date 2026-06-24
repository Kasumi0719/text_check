import pymysql

def create_connection():
    """ 创建到MySQL的连接 """
    try:
        connection = pymysql.connect(
            host='10.112.44.157',
            user='root',
            password='123456',
            #database='your_database',
            charset='utf8mb4',
            port = 3307,
            cursorclass=pymysql.cursors.DictCursor
        )
        print("Connected to MySQL")
        return connection
    except Exception as e:
        print("Error while connecting to MySQL", e)
    return None

def create_database(connection, db_name):
    """ 在MySQL服务器上创建数据库 """
    try:
        with connection.cursor() as cursor:
            # 创建数据库的SQL语句
            create_db_query = f"CREATE DATABASE IF NOT EXISTS {db_name}"
            cursor.execute(create_db_query)
            print(f"Database '{db_name}' created successfully.")
    except Exception as e:
        print(f"Error while creating database '{db_name}':", e)
    finally:
        # 确保提交事务
        connection.commit()
def check_database_exists(connection, db_name):
    """ 检查数据库是否存在 """
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"SHOW DATABASES LIKE '{db_name}'")
            result = cursor.fetchone()
            if result:
                print(f"Database '{db_name}' exists.")
            else:
                print(f"Database '{db_name}' does not exist.")
    except Exception as e:
        print(f"Error while checking database existence:", e)
# 调用函数创建连接
conn = create_connection()
if conn:
    #create_database(conn, 'metadata')
    check_database_exists(conn, 'metadata')

