from app import create_app  # 从 app 包导入创建应用的工厂函数

# 调用工厂函数创建应用实例
app = create_app()

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5002)
