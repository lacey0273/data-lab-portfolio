"""
交易记录管理相关API路由
"""
from flask import Blueprint, request, session
from datetime import datetime
from models import db, Portfolio, PortfolioHolding, Transaction, Cryptocurrency
from utils import api_response, login_required, update_average_cost

transaction_bp = Blueprint('transaction', __name__)


@transaction_bp.route('/api/portfolios/<int:portfolio_id>/transactions', methods=['GET'])
@login_required
def get_transactions(portfolio_id):
    """获取投资组合的交易记录"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    transactions = Transaction.query.filter_by(portfolio_id=portfolio_id)\
        .order_by(Transaction.transaction_date.desc(), Transaction.created_at.desc()).all()
    
    return api_response(success=True, data=[t.to_dict() for t in transactions])


@transaction_bp.route('/api/portfolios/<int:portfolio_id>/transactions', methods=['POST'])
@login_required
def add_transaction(portfolio_id):
    """添加交易记录"""
    user_id = session['user_id']
    portfolio = Portfolio.query.filter_by(id=portfolio_id, user_id=user_id).first()
    
    if not portfolio:
        return api_response(success=False, message='投资组合不存在', code=404)
    
    data = request.get_json()
    crypto_id = data.get('crypto_id')
    transaction_type = data.get('transaction_type')
    quantity = float(data.get('quantity', 0))
    price = float(data.get('price', 0))
    transaction_date = data.get('transaction_date')
    
    # 验证输入
    if not crypto_id:
        return api_response(success=False, message='请选择加密货币', code=400)
    if transaction_type not in ['buy', 'sell']:
        return api_response(success=False, message='交易类型无效', code=400)
    if quantity <= 0:
        return api_response(success=False, message='数量必须大于0', code=400)
    if price <= 0:
        return api_response(success=False, message='价格必须大于0', code=400)
    if not transaction_date:
        return api_response(success=False, message='请选择交易日期', code=400)
    
    # 验证加密货币是否存在
    crypto = Cryptocurrency.query.get(crypto_id)
    if not crypto:
        return api_response(success=False, message='加密货币不存在', code=404)
    
    try:
        # 解析日期
        if isinstance(transaction_date, str):
            transaction_date = datetime.strptime(transaction_date, '%Y-%m-%d').date()
        
        # 获取或创建持仓记录
        holding = PortfolioHolding.query.filter_by(
            portfolio_id=portfolio_id,
            crypto_id=crypto_id
        ).first()
        
        if transaction_type == 'buy':
            # 买入：更新持仓数量和平均成本
            if holding:
                new_avg_cost = update_average_cost(
                    float(holding.quantity),
                    float(holding.average_cost),
                    quantity,
                    price
                )
                holding.quantity = float(holding.quantity) + quantity
                holding.average_cost = new_avg_cost
            else:
                holding = PortfolioHolding(
                    portfolio_id=portfolio_id,
                    crypto_id=crypto_id,
                    quantity=quantity,
                    average_cost=price
                )
                db.session.add(holding)
        else:
            # 卖出：检查持仓数量是否足够
            if not holding or float(holding.quantity) < quantity:
                return api_response(success=False, message='持仓数量不足', code=400)
            holding.quantity = float(holding.quantity) - quantity
        
        # 创建交易记录
        transaction = Transaction(
            portfolio_id=portfolio_id,
            crypto_id=crypto_id,
            transaction_type=transaction_type,
            quantity=quantity,
            price=price,
            transaction_date=transaction_date
        )
        db.session.add(transaction)
        db.session.commit()
        
        return api_response(success=True, data=transaction.to_dict(), message='交易添加成功', code=201)
    
    except ValueError as e:
        return api_response(success=False, message=f'日期格式错误: {str(e)}', code=400)
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'添加失败: {str(e)}', code=500)


@transaction_bp.route('/api/transactions/<int:transaction_id>', methods=['DELETE'])
@login_required
def delete_transaction(transaction_id):
    """删除交易记录"""
    user_id = session['user_id']
    
    # 查找交易记录并验证权限
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return api_response(success=False, message='交易记录不存在', code=404)
    
    portfolio = Portfolio.query.filter_by(id=transaction.portfolio_id, user_id=user_id).first()
    if not portfolio:
        return api_response(success=False, message='无权限删除此交易记录', code=403)
    
    try:
        # 回滚持仓变更
        holding = PortfolioHolding.query.filter_by(
            portfolio_id=transaction.portfolio_id,
            crypto_id=transaction.crypto_id
        ).first()
        
        if holding:
            quantity = float(transaction.quantity)
            if transaction.transaction_type == 'buy':
                # 买入交易删除：减少持仓
                holding.quantity = max(0, float(holding.quantity) - quantity)
            else:
                # 卖出交易删除：增加持仓
                holding.quantity = float(holding.quantity) + quantity
        
        db.session.delete(transaction)
        db.session.commit()
        
        return api_response(success=True, message='删除成功')
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'删除失败: {str(e)}', code=500)
