# config.py
import os

# 数据库配置
DB_CONFIG = {
    'database': os.path.join(os.path.dirname(__file__), 'data.db')
}

# JWT配置
JWT_CONFIG = {
    'secret_key': 'your-secret-key-change-in-production',
    'algorithm': 'HS256',
    'access_token_expire_minutes': 30,
    'refresh_token_expire_days': 7
}

# 邮箱服务配置
EMAIL_CONFIG = {
    'smtp_server': 'smtp.qq.com',
    'smtp_port': 587,
    'use_tls': True,
    'use_ssl': False,
    'username': 'xxx', # 发送者名称
    'password': 'xxx', # 发送邮箱的鉴权码
    'from_email': 'xxx', # 发送邮箱
    'from_name': '超视职场'
}

# 验证码配置
VERIFICATION_CONFIG = {
    'code_length': 6,
    'expire_minutes': 10,
    'max_attempts': 3
}

# 城市字典
CITY = {
    '北京': '530', '上海': '538', '广州': '763', '深圳': '765',
    '天津': '531', '武汉': '736', '西安': '854', '成都': '801',
    '沈阳': '599', '南京': '635', '杭州': '653', '苏州': '639',
    '重庆': '551', '长沙': '749', '厦门': '682', '南昌': '691',
    '大连': '600', '青岛': '703', '郑州': '719', '哈尔滨': '622',
    '沈阳': '599', '济南': '702', '合肥': '664'
}

# 内置User-Agent列表
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36 Edg/91.0.864.59"
]

# 图表设置
PLT_SETTINGS = {
    'font.sans-serif': ['SimHei'],
    'axes.unicode_minus': False
}

# 爬虫设置
SCRAPER_SETTINGS = {
    'max_pages': 30,
    'max_jobs_per_page': 100,
    'min_delay': 1,
    'max_delay': 3,
    'scroll_times': 3,
    'scroll_delay': (1, 3)
}