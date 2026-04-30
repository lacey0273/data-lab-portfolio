"""
数据库初始化脚本 - 使用币安API
"""
import pymysql
import requests
import base64
from config import Config

CREATE_DATABASE_SQL = f"""
CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DATABASE} 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;
"""

# 币安API
BINANCE_API_URL = 'https://api.binance.com/api/v3'

# 支持的加密货币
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


def generate_logo_svg(symbol, color):
    """生成SVG logo"""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">
        <circle cx="20" cy="20" r="20" fill="{color}"/>
        <text x="20" y="26" text-anchor="middle" fill="white" font-size="14" font-weight="bold" font-family="Arial">{symbol[:3]}</text>
    </svg>'''
    svg_base64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{svg_base64}"


def create_database():
    """创建数据库"""
    try:
        connection = pymysql.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            charset='utf8mb4'
        )
        
        with connection.cursor() as cursor:
            cursor.execute(CREATE_DATABASE_SQL)
            print(f"✓ 数据库 '{Config.MYSQL_DATABASE}' 创建成功或已存在")
        
        connection.commit()
        connection.close()
        return True
    except Exception as e:
        print(f"✗ 创建数据库失败: {e}")
        return False


def init_tables():
    """初始化数据库表"""
    from app import create_app
    from models import db
    
    app = create_app()
    with app.app_context():
        db.create_all()
        print("✓ 数据库表创建成功")


def init_sample_data():
    """使用币安API初始化加密货币数据"""
    from app import create_app
    from models import db, Cryptocurrency
    
    app = create_app()
    with app.app_context():
        # 清理旧数据
        supported_ids = set(info['id'] for info in CRYPTO_INFO.values())
        deleted = Cryptocurrency.query.filter(~Cryptocurrency.id.in_(supported_ids)).delete(synchronize_session=False)
        if deleted > 0:
            print(f"✓ 清理了{deleted}条旧数据")
        
        # 从币安获取数据
        try:
            print("正在从币安获取加密货币数据...")
            response = requests.get(
                f'{BINANCE_API_URL}/ticker/24hr',
                timeout=30
            )
            
            if response.status_code == 200:
                all_tickers = response.json()
                ticker_map = {t['symbol']: t for t in all_tickers if t['symbol'] in CRYPTO_INFO}
                
                count = 0
                for symbol, ticker in ticker_map.items():
                    info = CRYPTO_INFO[symbol]
                    crypto_id = info['id']
                    
                    current_price = float(ticker.get('lastPrice', 0))
                    volume = float(ticker.get('quoteVolume', 0))
                    price_change = float(ticker.get('priceChangePercent', 0))
                    logo_url = generate_logo_svg(info['symbol'], info['color'])
                    
                    existing = Cryptocurrency.query.get(crypto_id)
                    if existing:
                        existing.symbol = info['symbol']
                        existing.name = info['name']
                        existing.current_price = current_price
                        existing.price_change_24h = price_change
                        existing.market_cap = int(volume * 10)
                        existing.image_url = logo_url
                    else:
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
                    count += 1
                
                db.session.commit()
                print(f"✓ 成功导入/更新{count}个加密货币数据")
            else:
                print(f"✗ 获取币安数据失败: HTTP {response.status_code}")
                _init_fallback_data(db)
        except requests.exceptions.RequestException as e:
            print(f"✗ 网络请求失败: {e}")
            print("提示: 请确保已开启代理/梯子")
            _init_fallback_data(db)
        except Exception as e:
            print(f"✗ 获取数据失败: {e}")
            _init_fallback_data(db)


def _init_fallback_data(db):
    """初始化备用数据（无需网络）"""
    from models import Cryptocurrency
    import random
    
    print("使用本地备用数据...")
    
    fallback_data = [
        {'id': 'bitcoin', 'symbol': 'BTC', 'name': 'Bitcoin', 'current_price': 100000, 'market_cap': 1900000000000, 'color': '#F7931A'},
        {'id': 'ethereum', 'symbol': 'ETH', 'name': 'Ethereum', 'current_price': 3800, 'market_cap': 450000000000, 'color': '#627EEA'},
        {'id': 'binancecoin', 'symbol': 'BNB', 'name': 'BNB', 'current_price': 700, 'market_cap': 100000000000, 'color': '#F3BA2F'},
        {'id': 'solana', 'symbol': 'SOL', 'name': 'Solana', 'current_price': 200, 'market_cap': 90000000000, 'color': '#00FFA3'},
        {'id': 'ripple', 'symbol': 'XRP', 'name': 'XRP', 'current_price': 2.5, 'market_cap': 130000000000, 'color': '#23292F'},
        {'id': 'cardano', 'symbol': 'ADA', 'name': 'Cardano', 'current_price': 1.0, 'market_cap': 35000000000, 'color': '#0033AD'},
        {'id': 'dogecoin', 'symbol': 'DOGE', 'name': 'Dogecoin', 'current_price': 0.4, 'market_cap': 55000000000, 'color': '#C2A633'},
        {'id': 'polkadot', 'symbol': 'DOT', 'name': 'Polkadot', 'current_price': 8, 'market_cap': 12000000000, 'color': '#E6007A'},
        {'id': 'avalanche', 'symbol': 'AVAX', 'name': 'Avalanche', 'current_price': 50, 'market_cap': 20000000000, 'color': '#E84142'},
        {'id': 'chainlink', 'symbol': 'LINK', 'name': 'Chainlink', 'current_price': 25, 'market_cap': 15000000000, 'color': '#375BD2'},
    ]
    
    for data in fallback_data:
        logo_url = generate_logo_svg(data['symbol'], data['color'])
        existing = Cryptocurrency.query.get(data['id'])
        if not existing:
            crypto = Cryptocurrency(
                id=data['id'],
                symbol=data['symbol'],
                name=data['name'],
                current_price=data['current_price'],
                market_cap=data['market_cap'],
                price_change_24h=round(random.uniform(-5, 5), 2),
                image_url=logo_url
            )
            db.session.add(crypto)
    
    db.session.commit()
    print(f"✓ 成功导入{len(fallback_data)}个备用加密货币数据")


if __name__ == '__main__':
    print("="*50)
    print("数据库初始化脚本 (使用币安API)")
    print("="*50)
    print(f"数据库主机: {Config.MYSQL_HOST}:{Config.MYSQL_PORT}")
    print(f"数据库名称: {Config.MYSQL_DATABASE}")
    print("注意: 需要开启代理/梯子才能访问币安API")
    print("="*50)
    
    if create_database():
        init_tables()
        init_sample_data()
        print("="*50)
        print("✓ 数据库初始化完成!")
        print("="*50)
