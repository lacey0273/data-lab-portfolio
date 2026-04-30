"""
路由蓝图初始化
"""
from .auth import auth_bp
from .crypto import crypto_bp
from .portfolio import portfolio_bp
from .transaction import transaction_bp

__all__ = ['auth_bp', 'crypto_bp', 'portfolio_bp', 'transaction_bp']
