"""
工具函数
"""
from functools import wraps
from flask import session, jsonify


def api_response(success=True, data=None, message='操作成功', code=200):
    """统一API响应格式"""
    return jsonify({
        'success': success,
        'data': data,
        'message': message,
        'code': code
    }), code


def login_required(f):
    """登录验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return api_response(success=False, message='请先登录', code=401)
        return f(*args, **kwargs)
    return decorated_function


def calculate_portfolio_performance(holdings):
    """
    计算投资组合表现
    """
    total_cost = 0
    total_value = 0
    
    for holding in holdings:
        quantity = float(holding.quantity) if holding.quantity else 0
        average_cost = float(holding.average_cost) if holding.average_cost else 0
        current_price = float(holding.cryptocurrency.current_price) if holding.cryptocurrency else 0
        
        cost = quantity * average_cost
        current_value = quantity * current_price
        
        total_cost += cost
        total_value += current_value
    
    total_return = total_value - total_cost
    return_rate = (total_return / total_cost) * 100 if total_cost > 0 else 0
    
    return {
        'total_cost': round(total_cost, 2),
        'total_value': round(total_value, 2),
        'total_return': round(total_return, 2),
        'return_rate': round(return_rate, 2)
    }


def update_average_cost(current_quantity, current_avg_cost, new_quantity, new_price):
    """
    更新加权平均成本
    """
    current_quantity = float(current_quantity) if current_quantity else 0
    current_avg_cost = float(current_avg_cost) if current_avg_cost else 0
    new_quantity = float(new_quantity) if new_quantity else 0
    new_price = float(new_price) if new_price else 0
    
    if current_quantity == 0:
        return new_price
    
    total_cost = (current_quantity * current_avg_cost) + (new_quantity * new_price)
    total_quantity = current_quantity + new_quantity
    
    return total_cost / total_quantity if total_quantity > 0 else 0
