"""
Flask应用主入口
"""
import os
from flask import Flask
from flask_cors import CORS
from config import config
from models import db

def create_app(config_name=None):
    """创建Flask应用"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # 初始化扩展
    db.init_app(app)
    CORS(app, supports_credentials=True, origins=['http://localhost:5173', 'http://127.0.0.1:5173'])
    
    # 注册蓝图
    from routes import auth_bp, crypto_bp, portfolio_bp, transaction_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(crypto_bp)
    app.register_blueprint(portfolio_bp)
    app.register_blueprint(transaction_bp)
    
    # 创建数据库表
    with app.app_context():
        db.create_all()
    
    # 错误处理
    @app.errorhandler(404)
    def not_found(error):
        from utils import api_response
        return api_response(success=False, message='接口不存在', code=404)
    
    @app.errorhandler(500)
    def internal_error(error):
        from utils import api_response
        db.session.rollback()
        return api_response(success=False, message='服务器内部错误', code=500)
    
    return app


# 开发服务器入口
if __name__ == '__main__':
    app = create_app()
    print("="*50)
    print("加密货币投资组合管理系统 - 后端服务")
    print("="*50)
    print(f"数据库: {app.config['SQLALCHEMY_DATABASE_URI'].split('@')[1] if '@' in app.config['SQLALCHEMY_DATABASE_URI'] else 'N/A'}")
    print("API地址: http://127.0.0.1:5000")
    print("="*50)
    app.run(host='0.0.0.0', port=5000, debug=True)
