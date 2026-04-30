"""
加密货币数据相关API路由 - 使用币安(Binance) API
"""
from flask import Blueprint, current_app
import requests
import base64
from models import db, Cryptocurrency
from utils import api_response

crypto_bp = Blueprint('crypto', __name__, url_prefix='/api/crypto')

# 币安API基础URL
BINANCE_API_URL = 'https://api.binance.com/api/v3'

# 支持的加密货币映射 (币安交易对 -> 币种信息)
CRYPTO_INFO = {
    'BTCUSDT': {'id': 'bitcoin', 'symbol': 'BTC', 'name': 'Bitcoin', 'color': '#F7931A'},
    'ETHUSDT': {'id': 'ethereum', 'symbol': 'ETH', 'name': 'Ethereum', 'color': '#627EEA'},
    'BNBUSDT': {'id': 'binancecoin', 'symbol': 'BNB', 'name': 'BNB', 'color': '#F3BA2F'},
    'SOLUSDT': {'id': 'solana', 'symbol': 'SOL', 'name': 'Solana', 'color': '#00FFA3'},
    'XRPUSDT': {'id': 'ripple', 'symbol': 'XRP', 'name': 'XRP', 'color': '#23292F'},
    'ADAUSDT': {'id': 'cardano', 'symbol': 'ADA', 'name': 'Cardano', 'color': '#0033AD'},
    'DOGEUSDT': {'id': 'dogecoin', 'symbol': 'DOGE', 'name': 'Dogecoin', 'color': '#C2A633'},
    'DOTUSDT': {'id': 'polkadot', 'symbol': 'DOT', 'name': 'Polkadot', 'color': '#E6007A'},
    'AVAXUSDT': {'id': 'avalanche', 'symbol': 'AVAX', 'name': 'Avalanche', 'color': '#E84142'},
    'LINKUSDT': {'id': 'chainlink', 'symbol': 'LINK', 'name': 'Chainlink', 'color': '#375BD2'},
    'MATICUSDT': {'id': 'polygon', 'symbol': 'MATIC', 'name': 'Polygon', 'color': '#8247E5'},
    'LTCUSDT': {'id': 'litecoin', 'symbol': 'LTC', 'name': 'Litecoin', 'color': '#BFBBBB'},
    'UNIUSDT': {'id': 'uniswap', 'symbol': 'UNI', 'name': 'Uniswap', 'color': '#FF007A'},
    'ATOMUSDT': {'id': 'cosmos', 'symbol': 'ATOM', 'name': 'Cosmos', 'color': '#2E3148'},
    'ETCUSDT': {'id': 'ethereum-classic', 'symbol': 'ETC', 'name': 'Ethereum Classic', 'color': '#328332'},
    'XLMUSDT': {'id': 'stellar', 'symbol': 'XLM', 'name': 'Stellar', 'color': '#14B6E7'},
    'TRXUSDT': {'id': 'tron', 'symbol': 'TRX', 'name': 'TRON', 'color': '#FF0013'},
    'NEARUSDT': {'id': 'near', 'symbol': 'NEAR', 'name': 'NEAR Protocol', 'color': '#000000'},
    'AAVEUSDT': {'id': 'aave', 'symbol': 'AAVE', 'name': 'Aave', 'color': '#B6509E'},
    'SHIBUSDT': {'id': 'shiba-inu', 'symbol': 'SHIB', 'name': 'Shiba Inu', 'color': '#FFA409'},
}

# ID到交易对的反向映射
ID_TO_SYMBOL = {info['id']: symbol for symbol, info in CRYPTO_INFO.items()}

# 支持的加密货币ID列表
SUPPORTED_IDS = set(info['id'] for info in CRYPTO_INFO.values())


def generate_logo_svg(symbol, color):
    """生成SVG logo (data URI格式)"""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">
        <circle cx="20" cy="20" r="20" fill="{color}"/>
        <text x="20" y="26" text-anchor="middle" fill="white" font-size="14" font-weight="bold" font-family="Arial">{symbol[:3]}</text>
    </svg>'''
    svg_base64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{svg_base64}"


@crypto_bp.route('/list', methods=['GET'])
def get_crypto_list():
    """获取加密货币列表"""
    cryptos = Cryptocurrency.query.filter(Cryptocurrency.id.in_(SUPPORTED_IDS)).order_by(Cryptocurrency.market_cap.desc()).all()
    return api_response(success=True, data=[c.to_dict() for c in cryptos])


@crypto_bp.route('/<crypto_id>', methods=['GET'])
def get_crypto_detail(crypto_id):
    """获取单个加密货币详情"""
    if crypto_id not in SUPPORTED_IDS:
        return api_response(success=False, message='不支持的加密货币', code=404)
    
    crypto = Cryptocurrency.query.get(crypto_id)
    if not crypto:
        return api_response(success=False, message='加密货币不存在', code=404)
    
    # 从币安获取详细信息
    try:
        symbol = ID_TO_SYMBOL.get(crypto_id)
        if symbol:
            response = requests.get(
                f'{BINANCE_API_URL}/ticker/24hr',
                params={'symbol': symbol},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                detail = crypto.to_dict()
                detail['market_data'] = {
                    'high_24h': float(data.get('highPrice', 0)),
                    'low_24h': float(data.get('lowPrice', 0)),
                    'total_volume': float(data.get('quoteVolume', 0)),
                    'price_change_24h': float(data.get('priceChangePercent', 0)),
                }
                return api_response(success=True, data=detail)
    except Exception as e:
        current_app.logger.warning(f'获取加密货币详情失败: {e}')
    
    return api_response(success=True, data=crypto.to_dict())


@crypto_bp.route('/update', methods=['POST'])
def update_crypto_data():
    """从币安更新加密货币数据"""
    try:
        # 获取所有交易对的24小时数据
        response = requests.get(
            f'{BINANCE_API_URL}/ticker/24hr',
            timeout=30
        )
        
        if response.status_code != 200:
            return api_response(success=False, message=f'获取币安数据失败: HTTP {response.status_code}', code=503)
        
        all_tickers = response.json()
        
        # 过滤出我们支持的交易对
        ticker_map = {t['symbol']: t for t in all_tickers if t['symbol'] in CRYPTO_INFO}
        
        if not ticker_map:
            return api_response(success=False, message='未获取到有效数据', code=503)
        
        updated_count = 0
        
        for symbol, ticker in ticker_map.items():
            info = CRYPTO_INFO[symbol]
            crypto_id = info['id']
            
            current_price = float(ticker.get('lastPrice', 0))
            volume = float(ticker.get('quoteVolume', 0))
            price_change = float(ticker.get('priceChangePercent', 0))
            
            # 生成SVG logo
            logo_url = generate_logo_svg(info['symbol'], info['color'])
            
            crypto = Cryptocurrency.query.get(crypto_id)
            if crypto:
                # 更新现有记录
                crypto.symbol = info['symbol']
                crypto.name = info['name']
                crypto.current_price = current_price
                crypto.price_change_24h = price_change
                crypto.market_cap = int(volume * 10)
                crypto.image_url = logo_url
            else:
                # 创建新记录
                crypto = Cryptocurrency(
                    id=crypto_id,
                    symbol=info['symbol'],
                    name=info['name'],
                    current_price=current_price,
                    market_cap=int(volume * 10),
                    price_change_24h=price_change,
                    image_url=logo_url
                )
                db.session.add(crypto)
            updated_count += 1
        
        db.session.commit()
        return api_response(success=True, message=f'成功更新{updated_count}个加密货币数据')
    
    except requests.exceptions.Timeout:
        return api_response(success=False, message='请求超时，请稍后重试', code=503)
    except requests.exceptions.ConnectionError as e:
        current_app.logger.error(f'币安API连接失败: {e}')
        return api_response(success=False, message='网络连接失败，请检查网络或开启代理', code=503)
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f'币安API请求失败: {e}')
        return api_response(success=False, message='网络请求失败，请稍后重试', code=503)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'更新加密货币数据失败: {e}')
        return api_response(success=False, message=f'更新失败: {str(e)}', code=500)


@crypto_bp.route('/price-history/<crypto_id>', methods=['GET'])
def get_price_history(crypto_id):
    """获取加密货币价格历史（用于图表）- 使用币安K线数据"""
    try:
        symbol = ID_TO_SYMBOL.get(crypto_id)
        if not symbol:
            return api_response(success=False, message='不支持的加密货币', code=404)
        
        # 获取30天的日K线数据
        response = requests.get(
            f'{BINANCE_API_URL}/klines',
            params={
                'symbol': symbol,
                'interval': '1d',
                'limit': 30
            },
            timeout=30
        )
        
        if response.status_code != 200:
            return api_response(success=False, message='获取价格历史失败', code=503)
        
        klines = response.json()
        
        # 格式化数据
        formatted_prices = [
            {
                'timestamp': kline[0],
                'price': float(kline[4])
            }
            for kline in klines
        ]
        
        return api_response(success=True, data=formatted_prices)
    
    except requests.exceptions.RequestException as e:
        current_app.logger.error(f'获取价格历史失败: {e}')
        return api_response(success=False, message='网络请求失败', code=503)
    except Exception as e:
        current_app.logger.error(f'获取价格历史失败: {e}')
        return api_response(success=False, message=f'获取失败: {str(e)}', code=500)


@crypto_bp.route('/cleanup', methods=['POST'])
def cleanup_old_data():
    """清理不支持的旧加密货币数据"""
    try:
        deleted = Cryptocurrency.query.filter(~Cryptocurrency.id.in_(SUPPORTED_IDS)).delete(synchronize_session=False)
        db.session.commit()
        return api_response(success=True, message=f'成功清理{deleted}条旧数据')
    except Exception as e:
        db.session.rollback()
        return api_response(success=False, message=f'清理失败: {str(e)}', code=500)
