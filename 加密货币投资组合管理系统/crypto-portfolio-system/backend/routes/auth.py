"""
用户认证相关API路由
"""
from flask import Blueprint, request, session
from models import db, User
from utils import api_response, login_required

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json()
    
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    
    # 验证输入
    if not username or len(username) < 3:
        return api_response(success=False, message='用户名至少3个字符', code=400)
    if not email or '@' not in email:
        return api_response(success=False, message='请输入有效的邮箱地址', code=400)
    if not password or len(password) < 6:
        return api_response(success=False, message='密码至少6个字符', code=400)
    
    # 检查用户名是否已存在
    if User.query.filter_by(username=username).first():
        return api_response(success=False, message='用户名已存在', code=400)
    
    # 检查邮箱是否已存在
    if User.query.filter_by(email=email).first():
        return api_response(success=False, message='邮箱已被注册', code=400)
    
    # 创建新用户
    try:
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        return api_response(success=True, data=user.to_dict(), message='注册成功', code=201)
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'注册失败: {str(e)}', code=500)


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return api_response(success=False, message='请输入用户名和密码', code=400)
    
    # 查找用户
    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return api_response(success=False, message='用户名或密码错误', code=401)
    
    # 设置session
    session['user_id'] = user.id
    session['username'] = user.username
    session.permanent = True
    
    return api_response(success=True, data=user.to_dict(), message='登录成功')


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """用户退出登录"""
    session.clear()
    return api_response(success=True, message='已退出登录')


@auth_bp.route('/status', methods=['GET'])
def status():
    """检查登录状态"""
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            return api_response(success=True, data=user.to_dict(), message='已登录')
    return api_response(success=False, message='未登录', code=401)


@auth_bp.route('/profile', methods=['GET'])
@login_required
def get_profile():
    """获取当前用户信息"""
    user = User.query.get(session['user_id'])
    if not user:
        return api_response(success=False, message='用户不存在', code=404)
    return api_response(success=True, data=user.to_dict())
