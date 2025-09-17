# database.py
import sqlite3
import os
import config


def connect_sqlite():
    try:
        # 确保数据库文件所在目录存在
        db_path = config.DB_CONFIG['database']
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row  # 使查询结果可以通过列名访问
        
        # 创建表（如果不存在）
        create_table_if_not_exists(conn)
        
        print("✅ 数据库连接成功")
        return conn
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        return None


def create_table_if_not_exists(conn):
    """创建数据表（如果不存在）"""
    try:
        cursor = conn.cursor()
        
        # 创建jobs表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                jid INTEGER PRIMARY KEY AUTOINCREMENT,
                job_name TEXT NOT NULL,
                company_name TEXT NOT NULL,
                job_sal TEXT,
                job_loc TEXT,
                job_exp TEXT,
                job_edu TEXT,
                company_type TEXT,
                company_size TEXT,
                company_main TEXT,
                job_info TEXT,
                job_url TEXT,
                crawl_id INTEGER NOT NULL,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # 创建用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 创建验证码表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS verification_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                code TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL
            )
        ''')
        
        # 创建爬取记录信息表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS crawl_info (
                crawl_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                city TEXT NOT NULL,
                pages INTEGER NOT NULL,
                keyword TEXT,
                remark TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (crawl_id) REFERENCES jobs (crawl_id)
            )
        ''')
        
        # 检查是否需要添加crawl_id字段（兼容旧数据）
        cursor.execute("PRAGMA table_info(jobs)")
        columns = [column[1] for column in cursor.fetchall()]
        if 'crawl_id' not in columns:
            cursor.execute('ALTER TABLE jobs ADD COLUMN crawl_id INTEGER DEFAULT 1')
            print("✅ 已为现有数据表添加crawl_id字段")
        
        # 检查是否需要添加user_id字段（兼容旧数据）
        if 'user_id' not in columns:
            cursor.execute('ALTER TABLE jobs ADD COLUMN user_id INTEGER')
            print("✅ 已为现有数据表添加user_id字段")
        
        # 检查是否需要添加company_type字段（兼容旧数据）
        if 'company_type' not in columns:
            cursor.execute('ALTER TABLE jobs ADD COLUMN company_type TEXT')
            print("✅ 已为现有数据表添加company_type字段")
        
        # 检查是否需要添加job_info字段（兼容旧数据）
        if 'job_info' not in columns:
            cursor.execute('ALTER TABLE jobs ADD COLUMN job_info TEXT')
            print("✅ 已为现有数据表添加job_info字段")
        
        # 检查是否需要添加job_url字段（兼容旧数据）
        if 'job_url' not in columns:
            cursor.execute('ALTER TABLE jobs ADD COLUMN job_url TEXT')
            print("✅ 已为现有数据表添加job_url字段")
        
        # 检查crawl_info表是否需要添加stop_reason字段
        cursor.execute("PRAGMA table_info(crawl_info)")
        crawl_info_columns = [column[1] for column in cursor.fetchall()]
        if 'stop_reason' not in crawl_info_columns:
            cursor.execute('ALTER TABLE crawl_info ADD COLUMN stop_reason INTEGER DEFAULT 0')
            print("✅ 已为crawl_info表添加stop_reason字段")
        
        conn.commit()
        print("✅ 数据表检查/创建完成")
    except Exception as e:
        print(f"❌ 创建数据表失败: {e}")

###########################################
def get_next_crawl_id(conn):
    """获取下一个爬取记录ID"""
    try:
        cursor = conn.cursor()
        
        # 同时检查jobs表和crawl_info表的最大crawl_id
        cursor.execute("SELECT MAX(crawl_id) FROM jobs")
        jobs_max = cursor.fetchone()[0] or 0
        
        cursor.execute("SELECT MAX(crawl_id) FROM crawl_info")
        info_max = cursor.fetchone()[0] or 0
        
        # 取两个表中的最大值，然后加1
        max_id = max(jobs_max, info_max)
        return max_id + 1
    except Exception as e:
        print(f"❌ 获取爬取ID失败: {e}")
        return 1
###########################################

def fetch_job_data(conn, crawl_id=None, user_id=None, filters=None):
    """从数据库获取职位数据"""
    try:
        cursor = conn.cursor()
        
        # 基础SQL查询
        sql = "SELECT job_name, company_name, job_sal, job_loc, job_exp, job_edu, company_type, company_size, company_main, job_info, job_url, crawl_id FROM jobs WHERE 1=1"
        params = []
        
        # 添加基础筛选条件
        if crawl_id:
            sql += " AND crawl_id = ?"
            params.append(crawl_id)
        if user_id:
            sql += " AND user_id = ?"
            params.append(user_id)
            
        # 添加筛选条件
        if filters:
            # 关键词搜索（职位名称或公司名称）
            if filters.get('keyword'):
                sql += " AND (job_name LIKE ? OR company_name LIKE ?)"
                keyword_param = f"%{filters['keyword']}%"
                params.extend([keyword_param, keyword_param])
            
            # 薪资范围筛选
            if filters.get('salary_min') or filters.get('salary_max'):
                # 提取薪资数字进行比较（假设薪资格式为"6-12K"或"面议"等）
                if filters.get('salary_min'):
                    sql += " AND job_sal NOT LIKE '%面议%' AND job_sal NOT LIKE '%薪资面议%'"
                    # 这里需要更复杂的薪资解析逻辑，暂时使用简单的字符串匹配
                if filters.get('salary_max'):
                    sql += " AND job_sal NOT LIKE '%面议%' AND job_sal NOT LIKE '%薪资面议%'"
            
            # 学历要求
            if filters.get('education'):
                sql += " AND job_edu LIKE ?"
                params.append(f"%{filters['education']}%")
            
            # 工作地点
            if filters.get('location'):
                sql += " AND job_loc LIKE ?"
                params.append(f"%{filters['location']}%")
            
            # 公司性质
            if filters.get('company_type'):
                sql += " AND company_type LIKE ?"
                params.append(f"%{filters['company_type']}%")
            
            # 公司规模
            if filters.get('company_size'):
                sql += " AND company_size LIKE ?"
                params.append(f"%{filters['company_size']}%")
        
        cursor.execute(sql, params)
        results = cursor.fetchall()
        # 将sqlite3.Row对象转换为元组列表
        return [tuple(row) for row in results]
    except Exception as e:
        print(f"❌ 获取数据失败: {e}")
        return []


def get_crawl_records(conn, user_id=None):
    """获取爬取记录"""
    try:
        cursor = conn.cursor()
        if user_id:
            cursor.execute("SELECT DISTINCT crawl_id, COUNT(*) as job_count FROM jobs WHERE user_id = ? GROUP BY crawl_id ORDER BY crawl_id DESC", (user_id,))
        else:
            cursor.execute("SELECT DISTINCT crawl_id, COUNT(*) as job_count FROM jobs GROUP BY crawl_id ORDER BY crawl_id DESC")
        return cursor.fetchall()
    except Exception as e:
        print(f"❌ 获取爬取记录失败: {e}")
        return []


def save_to_database(data, conn, crawl_id=1, user_id=None):
    """将数据保存到数据库"""
    try:
        cursor = conn.cursor()
        # 添加唯一性检查，避免重复数据（同一爬取记录中）
        check_sql = """SELECT COUNT(*) 
                       FROM jobs
                       WHERE job_name = ? 
                         AND company_name = ?
                         AND job_sal = ? 
                         AND job_loc = ?
                         AND crawl_id = ?
                         AND user_id = ?"""
        cursor.execute(check_sql, (
            data['job_name'],
            data['company_name'],
            data['salary'],
            data['location'],
            crawl_id,
            user_id
        ))
        exists = cursor.fetchone()[0]

        if exists > 0:
            print(f"⏭️ 跳过重复数据: {data['job_name']}@{data['company_name']} (爬取记录:{crawl_id})")
            return False

        # 插入新数据
        sql = """INSERT INTO jobs
                     (job_name, company_name, job_sal, job_loc, job_exp, job_edu, company_type, company_size, company_main, job_info, job_url, crawl_id, user_id)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
        cursor.execute(sql, (
            data['job_name'],
            data['company_name'],
            data['salary'],
            data['location'],
            data['experience'],
            data['education'],
            data.get('company_type', ''),
            data.get('company_size', ''),
            data.get('company_main', ''),
            data.get('job_info', ''),
            data.get('job_url', ''),
            crawl_id,
            user_id
        ))
        conn.commit()
        print(f"✅ 保存成功: {data['job_name']}@{data['company_name']} (爬取记录:{crawl_id})")
        return True
    except Exception as e:
        print(f"❌ 数据保存失败: {e}")
        conn.rollback()
        return False


# 用户管理相关函数
def create_user(conn, username, email, password_hash):
    """创建新用户"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError as e:
        if 'username' in str(e):
            raise ValueError("用户名已存在")
        elif 'email' in str(e):
            raise ValueError("邮箱已被注册")
        else:
            raise ValueError("用户创建失败")
    except Exception as e:
        print(f"❌ 创建用户失败: {e}")
        conn.rollback()
        raise ValueError("用户创建失败")


def get_user_by_username(conn, username):
    """根据用户名获取用户信息"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, email, password_hash FROM users WHERE username = ?",
            (username,)
        )
        row = cursor.fetchone()
        if row:
            return {
                'id': row[0],
                'username': row[1],
                'email': row[2],
                'password_hash': row[3]
            }
        return None
    except Exception as e:
        print(f"❌ 获取用户信息失败: {e}")
        return None


def get_user_by_email(conn, email):
    """根据邮箱获取用户信息"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, email, password_hash FROM users WHERE email = ?",
            (email,)
        )
        row = cursor.fetchone()
        if row:
            return {
                'id': row[0],
                'username': row[1],
                'email': row[2],
                'password_hash': row[3]
            }
        return None
    except Exception as e:
        print(f"❌ 获取用户信息失败: {e}")
        return None


def get_user_by_id(conn, user_id):
    """根据用户ID获取用户信息"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, username, email FROM users WHERE id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        if row:
            return {
                'id': row[0],
                'username': row[1],
                'email': row[2]
            }
        return None
    except Exception as e:
        print(f"❌ 获取用户信息失败: {e}")
        return None


# 验证码相关函数
def save_verification_code(conn, email, code, expires_at):
    """保存验证码"""
    try:
        cursor = conn.cursor()
        # 先删除该邮箱的旧验证码
        cursor.execute("DELETE FROM verification_codes WHERE email = ?", (email,))
        # 插入新验证码
        cursor.execute(
            "INSERT INTO verification_codes (email, code, expires_at) VALUES (?, ?, ?)",
            (email, code, expires_at)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ 保存验证码失败: {e}")
        conn.rollback()
        return False


def get_verification_code(conn, email, code):
    """获取验证码"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT code, expires_at FROM verification_codes WHERE email = ? AND code = ?",
            (email, code)
        )
        row = cursor.fetchone()
        if row:
            return {
                'code': row[0],
                'expires_at': row[1]
            }
        return None
    except Exception as e:
        print(f"❌ 获取验证码失败: {e}")
        return None


def delete_verification_code(conn, email, code):
    """删除验证码"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM verification_codes WHERE email = ? AND code = ?",
            (email, code)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ 删除验证码失败: {e}")
        conn.rollback()
        return False


def cleanup_expired_codes(conn):
    """清理过期的验证码"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM verification_codes WHERE expires_at < datetime('now')"
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"❌ 清理过期验证码失败: {e}")
        conn.rollback()
        return False


def save_crawl_info(conn, crawl_id, user_id, city, pages, keyword, remark):
    """保存爬取记录信息"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            cursor = conn.cursor()
            
            # 检查crawl_id是否已存在
            cursor.execute("SELECT COUNT(*) FROM crawl_info WHERE crawl_id = ?", (crawl_id,))
            if cursor.fetchone()[0] > 0:
                print(f"⚠️ crawl_id {crawl_id} 已存在，尝试获取新的ID")
                # 获取新的crawl_id
                crawl_id = get_next_crawl_id(conn)
                print(f"🔄 使用新的crawl_id: {crawl_id}")
            
            cursor.execute(
                "INSERT INTO crawl_info (crawl_id, user_id, city, pages, keyword, remark) VALUES (?, ?, ?, ?, ?, ?)",
                (crawl_id, user_id, city, pages, keyword, remark)
            )
            conn.commit()
            print(f"✅ 保存爬取记录信息成功，crawl_id: {crawl_id}")
            return crawl_id  # 返回实际使用的crawl_id
            
        except Exception as e:
            print(f"❌ 保存爬取记录信息失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            conn.rollback()
            
            # 如果是UNIQUE约束错误且还有重试机会，获取新的crawl_id
            if "UNIQUE constraint failed" in str(e) and attempt < max_retries - 1:
                crawl_id = get_next_crawl_id(conn)
                print(f"🔄 重试使用新的crawl_id: {crawl_id}")
                continue
            
            # 最后一次尝试失败，返回False
            if attempt == max_retries - 1:
                return False
    
    return False


def get_crawl_info(conn, crawl_id):
    """获取爬取记录信息"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT crawl_id, user_id, city, pages, keyword, remark, created_at FROM crawl_info WHERE crawl_id = ?",
            (crawl_id,)
        )
        row = cursor.fetchone()
        if row:
            return {
                'crawl_id': row[0],
                'user_id': row[1],
                'city': row[2],
                'pages': row[3],
                'keyword': row[4],
                'remark': row[5],
                'created_at': row[6]
            }
        return None
    except Exception as e:
        print(f"❌ 获取爬取记录信息失败: {e}")
        return None


def update_crawl_remark(conn, crawl_id, user_id, remark):
    """更新爬取记录备注"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE crawl_info SET remark = ? WHERE crawl_id = ? AND user_id = ?",
            (remark, crawl_id, user_id)
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"❌ 更新爬取记录备注失败: {e}")
        conn.rollback()
        return False


def get_crawl_records_with_info(conn, user_id=None):
    """获取带详细信息的爬取记录"""
    try:
        cursor = conn.cursor()
        if user_id:
            cursor.execute("""
                SELECT ci.crawl_id, ci.city, ci.pages, ci.keyword, ci.remark, ci.created_at,
                       COUNT(j.jid) as job_count
                FROM crawl_info ci
                LEFT JOIN jobs j ON ci.crawl_id = j.crawl_id AND j.user_id = ci.user_id
                WHERE ci.user_id = ?
                GROUP BY ci.crawl_id
                ORDER BY ci.crawl_id DESC
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT ci.crawl_id, ci.city, ci.pages, ci.keyword, ci.remark, ci.created_at,
                       COUNT(j.jid) as job_count
                FROM crawl_info ci
                LEFT JOIN jobs j ON ci.crawl_id = j.crawl_id
                GROUP BY ci.crawl_id
                ORDER BY ci.crawl_id DESC
            """)
        
        rows = cursor.fetchall()
        records = []
        for row in rows:
            records.append({
                'crawl_id': row[0],
                'city': row[1],
                'pages': row[2],
                'keyword': row[3] or '',
                'remark': row[4] or '',
                'created_at': row[5],
                'job_count': row[6]
            })
        return records
    except Exception as e:
        print(f"❌ 获取爬取记录失败: {e}")
        return []


def update_crawl_stop_reason(conn, crawl_id, user_id, stop_reason):
    """更新爬取记录的停止原因"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE crawl_info SET stop_reason = ? WHERE crawl_id = ? AND user_id = ?",
            (stop_reason, crawl_id, user_id)
        )
        conn.commit()
        print(f"✅ 更新停止原因成功: crawl_id={crawl_id}, stop_reason={stop_reason}")
        return cursor.rowcount > 0
    except Exception as e:
        print(f"❌ 更新停止原因失败: {e}")
        conn.rollback()
        return False


def get_crawl_stop_reason(conn, crawl_id, user_id):
    """获取爬取记录的停止原因"""
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT stop_reason FROM crawl_info WHERE crawl_id = ? AND user_id = ?",
            (crawl_id, user_id)
        )
        row = cursor.fetchone()
        if row:
            return row[0]
        return 0  # 默认值：未知结束
    except Exception as e:
        print(f"❌ 获取停止原因失败: {e}")
        return 0