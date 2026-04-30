"""
数据库模型定义
"""
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import bcrypt

db = SQLAlchemy()


class User(db.Model):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联
    portfolios = db.relationship('Portfolio', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """设置加密密码"""
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def check_password(self, password):
        """验证密码"""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Cryptocurrency(db.Model):
    """加密货币模型"""
    __tablename__ = 'cryptocurrencies'
    
    id = db.Column(db.String(50), primary_key=True)  # CoinGecko ID
    symbol = db.Column(db.String(10), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    current_price = db.Column(db.Numeric(20, 8), default=0)
    market_cap = db.Column(db.BigInteger, default=0)
    price_change_24h = db.Column(db.Numeric(10, 4), default=0)
    image_url = db.Column(db.String(500), nullable=True)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联
    holdings = db.relationship('PortfolioHolding', backref='cryptocurrency', lazy=True)
    transactions = db.relationship('Transaction', backref='cryptocurrency', lazy=True)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'symbol': self.symbol,
            'name': self.name,
            'current_price': float(self.current_price) if self.current_price else 0,
            'market_cap': self.market_cap,
            'price_change_24h': float(self.price_change_24h) if self.price_change_24h else 0,
            'image_url': self.image_url,
            'last_updated': self.last_updated.isoformat() if self.last_updated else None
        }


class Portfolio(db.Model):
    """投资组合模型"""
    __tablename__ = 'portfolios'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联
    holdings = db.relationship('PortfolioHolding', backref='portfolio', lazy=True, cascade='all, delete-orphan')
    transactions = db.relationship('Transaction', backref='portfolio', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self, include_holdings=False):
        """转换为字典"""
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_holdings:
            data['holdings'] = [h.to_dict() for h in self.holdings]
        return data


class PortfolioHolding(db.Model):
    """投资组合持仓模型"""
    __tablename__ = 'portfolio_holdings'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    portfolio_id = db.Column(db.Integer, db.ForeignKey('portfolios.id', ondelete='CASCADE'), nullable=False)
    crypto_id = db.Column(db.String(50), db.ForeignKey('cryptocurrencies.id'), nullable=False)
    quantity = db.Column(db.Numeric(20, 8), nullable=False, default=0)
    average_cost = db.Column(db.Numeric(20, 8), nullable=False, default=0)
    
    __table_args__ = (
        db.UniqueConstraint('portfolio_id', 'crypto_id', name='unique_portfolio_crypto'),
    )
    
    def to_dict(self):
        """转换为字典"""
        current_price = float(self.cryptocurrency.current_price) if self.cryptocurrency else 0
        quantity = float(self.quantity) if self.quantity else 0
        average_cost = float(self.average_cost) if self.average_cost else 0
        current_value = quantity * current_price
        cost_basis = quantity * average_cost
        profit_loss = current_value - cost_basis
        profit_loss_percent = (profit_loss / cost_basis * 100) if cost_basis > 0 else 0
        
        return {
            'id': self.id,
            'portfolio_id': self.portfolio_id,
            'crypto_id': self.crypto_id,
            'crypto_name': self.cryptocurrency.name if self.cryptocurrency else '',
            'crypto_symbol': self.cryptocurrency.symbol if self.cryptocurrency else '',
            'crypto_image': self.cryptocurrency.image_url if self.cryptocurrency else '',
            'quantity': quantity,
            'average_cost': average_cost,
            'current_price': current_price,
            'current_value': current_value,
            'cost_basis': cost_basis,
            'profit_loss': profit_loss,
            'profit_loss_percent': profit_loss_percent
        }


class Transaction(db.Model):
    """交易记录模型"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    portfolio_id = db.Column(db.Integer, db.ForeignKey('portfolios.id', ondelete='CASCADE'), nullable=False)
    crypto_id = db.Column(db.String(50), db.ForeignKey('cryptocurrencies.id'), nullable=False)
    transaction_type = db.Column(db.Enum('buy', 'sell'), nullable=False)
    quantity = db.Column(db.Numeric(20, 8), nullable=False)
    price = db.Column(db.Numeric(20, 8), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'portfolio_id': self.portfolio_id,
            'crypto_id': self.crypto_id,
            'crypto_name': self.cryptocurrency.name if self.cryptocurrency else '',
            'crypto_symbol': self.cryptocurrency.symbol if self.cryptocurrency else '',
            'transaction_type': self.transaction_type,
            'quantity': float(self.quantity) if self.quantity else 0,
            'price': float(self.price) if self.price else 0,
            'total_value': float(self.quantity * self.price) if self.quantity and self.price else 0,
            'transaction_date': self.transaction_date.isoformat() if self.transaction_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
