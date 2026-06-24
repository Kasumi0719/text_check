from flask import Flask
from config import settings  # 导入配置文件
from app.routes import bp as routes_bp  # 导入路由蓝图

def create_app(config_class=settings):
    """
    创建 Flask 应用实例的工厂函数。
    :param config_class: 应用的配置类
    :return: 初始化后的 Flask 应用实例
    """
    # 创建 Flask 应用实例
    app = Flask(__name__)
    app.config.from_object(config_class)

    # 注册蓝图
    app.register_blueprint(routes_bp)

    return app
