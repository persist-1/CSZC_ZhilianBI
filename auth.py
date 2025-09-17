import jwt
import bcrypt
import random
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import config
from database import (
    connect_sqlite, create_user, get_user_by_username, get_user_by_email, 
    get_user_by_id, save_verification_code, get_verification_code, 
    delete_verification_code, cleanup_expired_codes
)
from email_service import email_service

class AuthManager:
    def __init__(self):
        self.secret_key = config.JWT_CONFIG['secret_key']
        self.access_token_expire = config.JWT_CONFIG['access_token_expire_minutes']
        self.refresh_token_expire = config.JWT_CONFIG['refresh_token_expire_days']
        self.algorithm = config.JWT_CONFIG['algorithm']
    
    def init_database(self):
        """初始化用户数据库表"""
        conn = sqlite3.connect(DB_CONFIG['database'])
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                is_verified BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建验证码表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verification_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email VARCHAR(100) NOT NULL,
                code VARCHAR(10) NOT NULL,
                code_type VARCHAR(20) NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                attempts INTEGER DEFAULT 0,
                is_used BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _hash_password(self, password: str) -> str:
        """密码哈希"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def _verify_password(self, password: str, hashed_password: str) -> bool:
        """验证密码"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    def generate_verification_code(self) -> str:
        """生成验证码"""
        length = config.VERIFICATION_CONFIG['code_length']
        return ''.join(random.choices(string.digits, k=length))
    
    def generate_access_token(self, user_id: int) -> str:
        """生成访问令牌"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(minutes=self.access_token_expire),
            'type': 'access'
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def generate_refresh_token(self, user_id: int) -> str:
        """生成刷新令牌"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(days=self.refresh_token_expire),
            'type': 'refresh'
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """验证访问令牌"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            if payload.get('type') == 'access':
                return payload
            return None
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def verify_refresh_token(self, token: str) -> Optional[Dict[str, Any]]:
        """验证刷新令牌"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            if payload.get('type') == 'refresh':
                return payload
            return None
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
    
    def send_verification_code(self, email: str, code_type: str = 'register') -> bool:
        """发送验证码"""
        code = self.generate_verification_code()
        expires_at = datetime.now() + timedelta(minutes=VERIFICATION_CONFIG['expire_minutes'])
        
        conn = sqlite3.connect(DB_CONFIG['database'])
        cursor = conn.cursor()
        
        # 删除该邮箱的旧验证码
        cursor.execute(
            "DELETE FROM verification_codes WHERE email = ? AND code_type = ?",
            (email, code_type)
        )
        
        # 插入新验证码
        cursor.execute(
            "INSERT INTO verification_codes (email, code, code_type, expires_at) VALUES (?, ?, ?, ?)",
            (email, code, code_type, expires_at)
        )
        
        conn.commit()
        conn.close()
        
        # 发送邮件
        return email_service.send_verification_code(email, code)
    
    def verify_code(self, email: str, code: str, code_type: str = 'register') -> bool:
        """验证验证码"""
        conn = sqlite3.connect(DB_CONFIG['database'])
        cursor = conn.cursor()
        
        # 查找验证码
        cursor.execute(
            """SELECT id, attempts FROM verification_codes 
               WHERE email = ? AND code = ? AND code_type = ? 
               AND expires_at > ? AND is_used = FALSE""",
            (email, code, code_type, datetime.now())
        )
        
        result = cursor.fetchone()
        if not result:
            conn.close()
            return False
        
        code_id, attempts = result
        
        # 检查尝试次数
        if attempts >= VERIFICATION_CONFIG['max_attempts']:
            conn.close()
            return False
        
        # 标记验证码为已使用
        cursor.execute(
            "UPDATE verification_codes SET is_used = TRUE WHERE id = ?",
            (code_id,)
        )
        
        conn.commit()
        conn.close()
        return True
    
    def register_user(self, username: str, email: str, password: str) -> Dict[str, Any]:
        """用户注册"""
        conn = connect_sqlite()
        if not conn:
            return {'success': False, 'message': '数据库连接失败'}
        
        try:
            # 创建用户
            password_hash = self._hash_password(password)
            user_id = create_user(conn, username, email, password_hash)
            
            return {'success': True, 'message': '注册成功', 'user_id': user_id}
            
        except ValueError as e:
            return {'success': False, 'message': str(e)}
        except Exception as e:
            return {'success': False, 'message': f'注册失败: {str(e)}'}
        finally:
            conn.close()
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """用户认证"""
        conn = connect_sqlite()
        if not conn:
            return None
        
        try:
            # 先尝试用户名查找
            user = get_user_by_username(conn, username)
            if not user:
                # 再尝试邮箱查找
                user = get_user_by_email(conn, username)
            
            if user and self._verify_password(password, user['password_hash']):
                return {
                    'id': user['id'],
                    'username': user['username'],
                    'email': user['email']
                }
            return None
            
        except Exception as e:
            print(f"用户认证失败: {e}")
            return None
        finally:
            conn.close()
    
    def get_user_by_token(self, token: str) -> Optional[Dict[str, Any]]:
        """通过令牌获取用户信息"""
        payload = self.verify_access_token(token)
        if not payload:
            return None
        
        conn = connect_sqlite()
        if not conn:
            return None
        
        try:
            user = get_user_by_id(conn, payload['user_id'])
            return user
        except Exception:
            return None
        finally:
            conn.close()


# 验证码管理
def generate_verification_code(email: str) -> str:
    """生成验证码"""
    code = ''.join(random.choices(string.digits, k=config.VERIFICATION_CONFIG['code_length']))
    expires_at = datetime.now() + timedelta(minutes=config.VERIFICATION_CONFIG['expire_minutes'])
    
    conn = connect_sqlite()
    if conn:
        save_verification_code(conn, email, code, expires_at.isoformat())
        conn.close()
    
    return code

def verify_verification_code(email: str, code: str) -> bool:
    """验证验证码"""
    conn = connect_sqlite()
    if not conn:
        return False
    
    try:
        # 清理过期验证码
        cleanup_expired_codes(conn)
        
        # 获取验证码
        stored_data = get_verification_code(conn, email, code)
        
        if stored_data:
            # 检查是否过期
            expires_at = datetime.fromisoformat(stored_data['expires_at'])
            if datetime.now() <= expires_at:
                # 验证成功，删除验证码
                delete_verification_code(conn, email, code)
                return True
        
        return False
        
    finally:
        conn.close()