# Scrapy 配置文件
BOT_NAME = 'gdrc_spider'
SPIDER_MODULES = ['gdrc_spider.spiders']
NEWSPIDER_MODULE = 'gdrc_spider.spiders'

# 禁止遵守 robots.txt（避免被限制）
ROBOTSTXT_OBEY = False

# 请求头
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0'

DOWNLOAD_DELAY = 5          # 基础延迟5秒
RANDOMIZE_DOWNLOAD_DELAY = True  # 随机加0-1秒
CONCURRENT_REQUESTS = 1     # 单线程爬取（避免过快）
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_TIMEOUT = 20       # 超时时间

# 日志配置
LOG_LEVEL = 'INFO'          # 只显示关键日志
LOG_FILE = 'gdrc_spider.log'  # 日志保存到文件（可选）

# 禁用cookie调试（避免冲突）
COOKIES_DEBUG = False
#配置数据库连接
MYSQL_DB={
   "host": "localhost",
   "user":"root",
   "password":"Aa123456",
   "database":"gdrc_db"
}
