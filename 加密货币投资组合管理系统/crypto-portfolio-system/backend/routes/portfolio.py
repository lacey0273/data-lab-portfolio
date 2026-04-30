"""
投资组合管理相关API路由
"""
from flask import Blueprint, request, session
from models import db, Portfolio, PortfolioHolding, Cryptocurrency
from utils import api_response, login_required, calculate_portfolio_performance

portfolio_bp = Blueprint('portfolio', __name__, url_prefix='/api/portfolios')


@portfolio_bp.route('', methods=['GET'])
@login_required
def get_portfolios():
    """获取用户的投资组合列表"""
    user_id = session['user_id']
    portfolios = Portfolio.query.filter_by(user_id=user_id).all()
    
    result = []
    for portfolio in portfolios:
        p_data = portfolio.to_dict()
        # 计算总价值和收益
        performance = calculate_portfolio_performance(portfolio.holdings)
        p_data.update(performance)
        result.append(p_data)
    
    return api_response(success=True, data=result)


@portfolio_bp.route('', methods=['POST'])
@login_required
def create_portfolio():
    """创建新投资组合"""
    user_id = session['user_id']
    data = request.get_json()
    
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()
    
    if not name:
        return api_response(success=False, message='请输入组合名称', code=400)
    
    try:
        portfolio = Portfolio(
            user_id=user_id,
            name=name,
            description=description
        )
        db.session.add(portfolio)
        db.session.commit()
        
        return api_response(success=True, data=portfolio.to_dict(), message='创建成功', code=201)
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'创建失败: {str(e)}', code=500)


@portfolio_bp.route('/<int:portfolio_id>', methods=['GET'])
@login_required
def get_portfolio_detail(portfolio_id):
    """获取投资组合详情"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    # 获取持仓信息
    holdings = [h.to_dict() for h in portfolio.holdings if float(h.quantity) > 0]
    
    # 计算组合表现
    performance = calculate_portfolio_performance(portfolio.holdings)
    
    result = portfolio.to_dict()
    result['holdings'] = holdings
    result.update(performance)
    
    # 计算资产分配比例
    if performance['total_value'] > 0:
        for holding in result['holdings']:
            holding['allocation'] = round(holding['current_value'] / performance['total_value'] * 100, 2)
    
    return api_response(success=True, data=result)


@portfolio_bp.route('/<int:portfolio_id>', methods=['PUT'])
@login_required
def update_portfolio(portfolio_id):
    """更新投资组合信息"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    data = request.get_json()
    
    if 'name' in data:
        name = data['name'].strip()
        if not name:
            return api_response(success=False, message='组合名称不能为空', code=400)
        portfolio.name = name
    
    if 'description' in data:
        portfolio.description = data['description'].strip()
    
    try:
        db.session.commit()
        return api_response(success=True, data=portfolio.to_dict(), message='更新成功')
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'更新失败: {str(e)}', code=500)


@portfolio_bp.route('/<int:portfolio_id>', methods=['DELETE'])
@login_required
def delete_portfolio(portfolio_id):
    """删除投资组合"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    try:
        db.session.delete(portfolio)
        db.session.commit()
        return api_response(success=True, message='删除成功')
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'删除失败: {str(e)}', code=500)


@portfolio_bp.route('/<int:portfolio_id>/holdings', methods=['POST'])
@login_required
def add_holding(portfolio_id):
    """添加持仓（直接添加，不通过交易）"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    data = request.get_json()
    crypto_id = data.get('crypto_id')
    quantity = data.get('quantity', 0)
    average_cost = data.get('average_cost', 0)
    
    if not crypto_id:
        return api_response(success=False, message='请选择加密货币', code=400)
    
    # 验证加密货币是否存在
    crypto = Cryptocurrency.query.get(crypto_id)
    if not crypto:
        return api_response(success=False, message='加密货币不存在', code=404)
    
    try:
        # 查找现有持仓
        holding = PortfolioHolding.query.filter_by(
            portfolio_id=portfolio_id,
            crypto_id=crypto_id
        ).first()
        
        if holding:
            holding.quantity = quantity
            holding.average_cost = average_cost
        else:
            holding = PortfolioHolding(
                portfolio_id=portfolio_id,
                crypto_id=crypto_id,
                quantity=quantity,
                average_cost=average_cost
            )
            db.session.add(holding)
        
        db.session.commit()
        return api_response(success=True, data=holding.to_dict(), message='添加成功')
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'添加失败: {str(e)}', code=500)
