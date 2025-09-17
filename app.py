from flask import Flask, render_template, request, jsonify, redirect, url_for
import os
import sys
import json
import pandas as pd
import threading
import time
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from functools import wraps
from database import connect_sqlite, fetch_job_data, get_crawl_records, get_next_crawl_id, get_crawl_records_with_info, update_crawl_remark, update_crawl_stop_reason
from chart_utils import generate_charts_data, generate_summary_stats
from scraper import init_driver, scrape_page
import config
from auth import AuthManager, generate_verification_code, verify_verification_code
from email_service import email_service

app = Flask(__name__, 
           template_folder='templates',
           static_folder='static')
app.secret_key = config.JWT_CONFIG['secret_key']

# 初始化认证管理器
auth_manager = AuthManager()

# 用户级状态管理字典
user_scraping_status = {}  # key: user_id, value: status_dict

# 用户级锁机制
import threading
user_locks = {}  # key: user_id, value: threading.Lock()

def get_user_lock(user_id):
    """获取用户级锁"""
    if user_id not in user_locks:
        user_locks[user_id] = threading.Lock()
    return user_locks[user_id]

def get_user_status(user_id):
    """获取用户的爬虫状态，如果不存在则创建默认状态"""
    import time
    if user_id not in user_scraping_status:
        user_scraping_status[user_id] = {
            'is_running': False,
            'current_crawl_id': None,
            'progress': 0,
            'current_page': 0,
            'total_pages': 0,
            'total_jobs': 0,
            'log': '',
            'error': None,
            'last_activity': time.time(),
            'config': {
                'city': '',
                'cityCode': '',
                'max_pages': 5,
                'keyword': '',
                'remark': '',
                'delay': 2
            }
        }
    # 更新活动时间
    user_scraping_status[user_id]['last_activity'] = time.time()
    return user_scraping_status[user_id]

def clear_user_status(user_id):
    """清空用户的爬虫状态配置"""
    if user_id in user_scraping_status:
        status = user_scraping_status[user_id]
        status['config'] = {
            'city': '',
            'cityCode': '',
            'max_pages': 5,
            'keyword': '',
            'remark': '',
            'delay': 2
        }

def cleanup_user_session(user_id):
    """清理用户会话状态"""
    if user_id in user_scraping_status:
        del user_scraping_status[user_id]
    if user_id in user_locks:
        del user_locks[user_id]

def cleanup_inactive_users():
    """清理非活跃用户的状态（定期调用）"""
    import time
    current_time = time.time()
    inactive_users = []
    
    for user_id, status in user_scraping_status.items():
        # 如果用户状态超过1小时未更新且不在运行中，则标记为非活跃
        if (not status.get('is_running', False) and 
            current_time - status.get('last_activity', current_time) > 3600):
            inactive_users.append(user_id)
    
    for user_id in inactive_users:
        cleanup_user_session(user_id)
    
    return len(inactive_users)

def update_user_activity(user_id):
    """更新用户活动时间"""
    import time
    if user_id in user_scraping_status:
        user_scraping_status[user_id]['last_activity'] = time.time()

# 登录验证装饰器
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

# 获取当前用户ID
def get_current_user_id():
    return session.get('user_id')

@app.route('/')
def landing_page():
    """营销页面 - 首页"""
    return render_template('landing.html')

@app.route('/dashboard')
@login_required
def index():
    """用户仪表板"""
    user_id = get_current_user_id()
    conn = connect_sqlite()
    if conn:
        crawl_records = get_crawl_records_with_info(conn, user_id)
        conn.close()
        return render_template('index.html', crawl_records=crawl_records)
    return render_template('index.html', crawl_records=[])

@app.route('/data')
@login_required
def data_view():
    """数据查看页面"""
    crawl_id = request.args.get('crawl_id', type=int)
    page = request.args.get('page', 1, type=int)
    per_page = 20
    user_id = get_current_user_id()
    
    # 获取筛选参数
    filters = {
        'keyword': request.args.get('keyword', '').strip(),
        'salary_min': request.args.get('salary_min', '').strip(),
        'salary_max': request.args.get('salary_max', '').strip(),
        'education': request.args.get('education', '').strip(),
        'location': request.args.get('location', '').strip(),
        'company_type': request.args.get('company_type', '').strip(),
        'company_size': request.args.get('company_size', '').strip(),
    }
    
    # 移除空值
    filters = {k: v for k, v in filters.items() if v}
    
    conn = connect_sqlite()
    if not conn:
        return render_template('data.html', jobs=[], pagination={})
    
    # 获取数据（按用户ID和筛选条件过滤）
    all_jobs_raw = fetch_job_data(conn, crawl_id, user_id, filters)
    total = len(all_jobs_raw)
    
    # 将元组转换为字典对象
    all_jobs = []
    for job_tuple in all_jobs_raw:
        job_dict = {
            'job_name': job_tuple[0],
            'company_name': job_tuple[1],
            'salary_range': job_tuple[2],
            'location': job_tuple[3],
            'experience': job_tuple[4],
            'education': job_tuple[5],
            'company_type': job_tuple[6],  # 公司类型
            'company_size': job_tuple[7],  # 公司规模
            'company_main': job_tuple[8],  # 公司主营业务
            'job_info': job_tuple[9],      # 职位详细信息
            'job_url': job_tuple[10],      # 职位链接
            'crawl_id': job_tuple[11],     # 爬取记录ID
        }
        all_jobs.append(job_dict)
    
    # 分页处理
    start = (page - 1) * per_page
    end = start + per_page
    jobs = all_jobs[start:end]
    
    # 分页信息
    total_pages = (total + per_page - 1) // per_page
    
    # 生成页码列表（类似Flask-SQLAlchemy的iter_pages）
    def iter_pages(left_edge=2, left_current=2, right_current=3, right_edge=2):
        last = total_pages
        for num in range(1, last + 1):
            if num <= left_edge or \
               (page - left_current - 1 < num < page + right_current) or \
               num > last - right_edge:
                yield num
    
    pagination = {
        'page': page,
        'per_page': per_page,
        'total': total,
        'pages': total_pages,
        'has_prev': page > 1,
        'has_next': page * per_page < total,
        'prev_num': page - 1 if page > 1 else None,
        'next_num': page + 1 if page * per_page < total else None,
        'iter_pages': lambda: iter_pages()
    }
    
    # 计算统计数据
    stats = {}
    if all_jobs_raw:
        df = pd.DataFrame(all_jobs_raw, columns=['job_name', 'company_name', 'job_sal', 'job_loc', 'job_exp', 'job_edu', 'company_type', 'company_size', 'company_main', 'job_info', 'job_url', 'crawl_id'])
        stats = generate_summary_stats(df)
    
    crawl_records = get_crawl_records(conn, user_id)
    conn.close()
    
    return render_template('data.html', 
                         jobs=jobs, 
                         pagination=pagination,
                         crawl_records=crawl_records,
                         current_crawl_id=crawl_id,
                         unique_companies=stats.get('unique_companies', 0),
                         unique_cities=stats.get('unique_locations', 0),
                         avg_salary=f"{stats.get('avg_salary', 0)}K" if stats.get('avg_salary', 0) > 0 else "暂无数据")

@app.route('/analysis')
@login_required
def analysis():
    """数据分析页面"""
    crawl_id = request.args.get('crawl_id', type=int)
    user_id = get_current_user_id()
    
    conn = connect_sqlite()
    if not conn:
        return render_template('analysis.html', charts_data={}, stats={})
    
    # 获取数据（按用户ID过滤）
    jobs_data = fetch_job_data(conn, crawl_id, user_id)
    crawl_records = get_crawl_records(conn, user_id)
    
    # 生成图表数据和统计数据
    charts_data = {}
    stats = {}
    if jobs_data:
        df = pd.DataFrame(jobs_data, columns=['job_name', 'company_name', 'job_sal', 'job_loc', 'job_exp', 'job_edu', 'company_type', 'company_size', 'company_main', 'job_info', 'job_url', 'crawl_id'])
        charts_data = generate_charts_data(df)
        stats = generate_summary_stats(df)
    
    conn.close()
    
    return render_template('analysis.html', 
                         chart_data=json.dumps(charts_data),
                         crawl_records=crawl_records,
                         current_crawl_id=crawl_id,
                         stats=stats)

@app.route('/scraper')
@login_required
def scraper_page():
    """爬虫控制页面"""
    return render_template('scraper.html')

def run_scraper_task(city, max_pages, keyword, remark, delay, max_jobs, crawl_id, user_id, 
                     salary_min='', salary_max='', education='', experience_min='', experience_max='', 
                     job_type='', company_type='', company_size=''):
    """在后台运行爬虫任务"""
    # 获取用户级锁和状态
    user_lock = get_user_lock(user_id)
    
    try:
        with user_lock:
            user_status = get_user_status(user_id)
            user_status['is_running'] = True
            user_status['current_crawl_id'] = crawl_id
            user_status['current_page'] = 0
            user_status['total_pages'] = max_pages
            user_status['total_jobs'] = 0
            user_status['progress'] = 0
            user_status['error'] = None
            user_status['log'] = f'开始爬取 {city} 的招聘数据...{"关键词: " + keyword if keyword else "全部职位"}'
        
        if not city:
            with user_lock:
                user_status = get_user_status(user_id)
                user_status['error'] = '请选择城市或输入城市代码'
                user_status['is_running'] = False
            return
            
        # 判断是否为城市代码（纯数字）
        if city.isdigit():
            city_id = city  # 直接使用城市代码
        else:
            # 从配置中获取城市代码
            if city not in config.CITY:
                with user_lock:
                    user_status = get_user_status(user_id)
                    user_status['error'] = f'不支持的城市: {city}'
                    user_status['is_running'] = False
                return
            city_id = config.CITY[city]
        
        # 初始化浏览器驱动
        driver = init_driver()
        conn = connect_sqlite()
        
        if not conn:
            with user_lock:
                user_status = get_user_status(user_id)
                user_status['error'] = '数据库连接失败'
                user_status['is_running'] = False
            return
            
        try:
            total_saved = 0
            for page in range(1, max_pages + 1):
                # 检查是否被停止
                with user_lock:
                    user_status = get_user_status(user_id)
                    if not user_status['is_running']:
                        user_status['log'] = '爬取任务已被停止'
                        break
                    
                    # 更新当前页面和进度
                    user_status['current_page'] = page
                    user_status['progress'] = ((page - 1) / max_pages) * 100
                    user_status['log'] = f'正在爬取第 {page}/{max_pages} 页...'
                
                # 构建URL参数
                url_params = [f"jl={city_id}", f"p={page}"]
                
                # 添加关键词
                if keyword:
                    url_params.append(f"kw={keyword}")
                
                # 添加薪资范围
                if salary_min or salary_max:
                    min_sal = salary_min if salary_min else '0000'
                    max_sal = salary_max if salary_max else '9999999'
                    url_params.append(f"sl={min_sal},{max_sal}")
                
                # 添加学历要求
                if education:
                    url_params.append(f"el={education}")
                
                # 添加工作经验
                if experience_min or experience_max:
                    min_exp = experience_min.zfill(2) if experience_min else '00'
                    max_exp = experience_max.zfill(2) if experience_max else '99'
                    url_params.append(f"we={min_exp}{max_exp}")
                
                # 添加工作类型
                if job_type:
                    url_params.append(f"et={job_type}")
                
                # 添加公司性质
                if company_type:
                    url_params.append(f"ct={company_type}")
                
                # 添加公司规模
                if company_size:
                    url_params.append(f"cs={company_size}")
                
                url = f"https://sou.zhaopin.com/?{'&'.join(url_params)}"
                driver.get(url)
                saved_count = scrape_page(driver, conn, city, crawl_id, user_id, max_jobs)
                total_saved += saved_count
                
                with user_lock:
                    user_status = get_user_status(user_id)
                    user_status['total_jobs'] = total_saved
                    user_status['log'] = f'第 {page} 页完成，保存 {saved_count} 个职位'
                
                # 随机延迟
                if page < max_pages:  # 最后一页不需要延迟
                    with user_lock:
                        user_status = get_user_status(user_id)
                        user_status['log'] = f'延迟 {delay} 秒后继续...'
                    time.sleep(delay)
                    
                # 如果当前页没有数据，可能已经到达最后一页
                if saved_count == 0:
                    with user_lock:
                        user_status = get_user_status(user_id)
                        user_status['log'] = f'第 {page} 页没有数据，可能已到达最后一页'
                    break
            
            # 完成时更新进度为100%
            with user_lock:
                user_status = get_user_status(user_id)
                user_status['progress'] = 100
                user_status['log'] = f'爬取完成！共保存 {total_saved} 个职位到数据库'
                
                # 设置停止原因为1（完成全部任务）
                try:
                    update_crawl_stop_reason(conn, crawl_id, user_id, 1)
                    print(f"✅ 已将爬取记录 {crawl_id} 的停止原因设置为1（完成全部任务）")
                except Exception as e:
                    print(f"❌ 更新停止原因失败: {e}")
            
        except Exception as e:
            with user_lock:
                user_status = get_user_status(user_id)
                user_status['error'] = f'爬取过程中发生错误: {str(e)}'
                user_status['log'] = f'爬取失败: {str(e)}'
        finally:
            driver.quit()
            conn.close()
            
    except Exception as e:
        with user_lock:
            user_status = get_user_status(user_id)
            user_status['error'] = f'启动爬虫失败: {str(e)}'
            user_status['log'] = f'启动失败: {str(e)}'
    finally:
        with user_lock:
            user_status = get_user_status(user_id)
            user_status['is_running'] = False
            # 清空配置信息
            clear_user_status(user_id)

@app.route('/api/start_scraping', methods=['POST'])
@login_required
def start_scraping():
    """启动爬虫API"""
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({'error': '用户未登录'}), 401
    
    # 获取用户级锁
    user_lock = get_user_lock(user_id)
    
    with user_lock:
        user_status = get_user_status(user_id)
        
        try:
            # 检查是否已有爬虫在运行
            if user_status['is_running']:
                return jsonify({'success': False, 'message': '您的爬虫正在运行中，请等待完成'})
            
            data = request.get_json()
            city = data.get('city', '')
            city_code = data.get('cityCode', '')
            max_pages = int(data.get('maxPages', 5))
            keyword = data.get('keyword', '')
            remark = data.get('remark', '')
            delay = int(data.get('delay', 3))
            max_jobs = int(data.get('maxJobs', 30))
            
            # 新增的URL参数
            salary_min = data.get('salaryMin', '')
            salary_max = data.get('salaryMax', '')
            education = data.get('education', '')
            experience_min = data.get('experienceMin', '')
            experience_max = data.get('experienceMax', '')
            job_type = data.get('jobType', '')
            company_type = data.get('companyType', '')
            company_size = data.get('companySize', '')
            
            # 验证城市或城市代码
            if not city and not city_code:
                return jsonify({'success': False, 'message': '请选择城市或输入城市代码'})
            
            # 如果输入了城市代码，使用代码；否则使用城市名称
            if city_code:
                # 验证城市代码是否为数字
                if not city_code.isdigit():
                    return jsonify({'success': False, 'message': '城市代码必须为数字'})
                city_display = f'城市代码:{city_code}'
            else:
                city_display = city
                
            # 获取当前用户ID
            user_id = get_current_user_id()
            
            # 获取新的爬取记录ID
            conn = connect_sqlite()
            if not conn:
                return jsonify({'success': False, 'message': '数据库连接失败'})
                
            crawl_id = get_next_crawl_id(conn)
        ###########################################   
            # 保存爬取记录信息
            from database import save_crawl_info
            save_crawl_info(conn, crawl_id, user_id, city_display, max_pages, keyword, remark)
            
            conn.close()
            
        ###########################################
            # 保存爬取配置到用户状态
            user_status['config'] = {
                'city': city,
                'cityCode': city_code,
                'max_pages': max_pages,
                'keyword': keyword,
                'remark': remark,
                'delay': delay,
                'salary_min': salary_min,
                'salary_max': salary_max,
                'education': education,
                'experience_min': experience_min,
                'experience_max': experience_max,
                'job_type': job_type,
                'company_type': company_type,
                'company_size': company_size
            }
        
            # 确定实际使用的城市参数
            actual_city = city_code if city_code else city
            
            # 在后台线程中启动爬虫任务
            thread = threading.Thread(
                target=run_scraper_task, 
                args=(actual_city, max_pages, keyword, remark, delay, max_jobs, crawl_id, user_id, 
                      salary_min, salary_max, education, experience_min, experience_max, 
                      job_type, company_type, company_size)
            )
            thread.daemon = True
            thread.start()
            
            return jsonify({
                'success': True, 
                'message': f'爬虫任务已启动，爬取记录ID: {crawl_id}',
                'crawl_id': crawl_id
            })
            
        except Exception as e:
            return jsonify({'success': False, 'message': f'启动失败: {str(e)}'})

@app.route('/api/scraping_status', methods=['GET'])
@login_required
def get_scraping_status():
    """获取爬虫状态API"""
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({'error': '用户未登录'}), 401
    
    user_status = get_user_status(user_id)
    return jsonify(user_status)

@app.route('/api/stop_scraping', methods=['POST'])
@login_required
def stop_scraping():
    """停止爬虫API"""
    user_id = get_current_user_id()
    if user_id is None:
        return jsonify({'error': '用户未登录'}), 401
    
    # 获取用户级锁
    user_lock = get_user_lock(user_id)
    
    with user_lock:
        user_status = get_user_status(user_id)
        
        if not user_status['is_running']:
            return jsonify({'success': False, 'message': '没有正在运行的爬虫任务'})
        
        # 获取当前爬取记录ID
        crawl_id = user_status.get('current_crawl_id')
        if crawl_id:
            # 连接数据库并设置停止原因为2（人工结束）
            conn = connect_sqlite()
            if conn:
                try:
                    update_crawl_stop_reason(conn, crawl_id, user_id, 2)
                    print(f"🛑 已将爬取记录 {crawl_id} 的停止原因设置为2（人工结束）")
                except Exception as e:
                    print(f"❌ 更新停止原因失败: {e}")
                finally:
                    conn.close()
        
        # 设置停止标志
        user_status['is_running'] = False
        user_status['log'] = '爬虫已被用户停止'
        user_status['progress'] = 100  # 设置进度为100%表示完成
        user_status['error'] = None
        
        print(f"🛑 用户 {user_id} 请求停止爬虫任务")
        
        return jsonify({'success': True, 'message': '爬虫已停止'})

# 认证相关路由
@app.route('/login')
def login_page():
    """登录页面"""
    return render_template('login.html')

@app.route('/register')
def register_page():
    """注册页面"""
    return render_template('register.html')

@app.route('/profile')
@login_required
def profile_page():
    """用户信息页面"""
    user_id = get_current_user_id()
    
    # 获取用户信息
    conn = connect_sqlite()
    if not conn:
        return redirect(url_for('login_page'))
    
    try:
        from database import get_user_by_id
        user = get_user_by_id(conn, user_id)
        if not user:
            session.clear()
            return redirect(url_for('login_page'))
        
        # 获取用户的爬取记录
        crawl_records = get_crawl_records_with_info(conn, user_id)
        
        return render_template('profile.html', user=user, crawl_records=crawl_records)
        
    except Exception as e:
        print(f"获取用户信息失败: {e}")
        return redirect(url_for('index'))
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def api_login():
    """用户登录API"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
            return jsonify({'success': False, 'message': '用户名和密码不能为空'})
        
        # 验证用户
        user = auth_manager.authenticate_user(username, password)
        if not user:
            return jsonify({'success': False, 'message': '用户名或密码错误'})
        
        # 设置session
        session['user_id'] = user['id']
        session['username'] = user['username']
        
        # 生成令牌
        access_token = auth_manager.generate_access_token(user['id'])
        refresh_token = auth_manager.generate_refresh_token(user['id'])
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email']
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'登录失败: {str(e)}'})

@app.route('/api/register', methods=['POST'])
def api_register():
    """用户注册API"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        verification_code = data.get('verification_code', '').strip()
        
        if not all([username, email, password, verification_code]):
            return jsonify({'success': False, 'message': '所有字段都不能为空'})
        
        # 验证邮箱验证码
        if not verify_verification_code(email, verification_code):
            return jsonify({'success': False, 'message': '验证码错误或已过期'})
        
        # 注册用户
        result = auth_manager.register_user(username, email, password)
        if result['success']:
            return jsonify({
                'success': True,
                'message': '注册成功，请登录'
            })
        else:
            return jsonify({'success': False, 'message': result['message']})
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'注册失败: {str(e)}'})

@app.route('/api/send-verification-code', methods=['POST'])
def api_send_verification_code():
    """发送邮箱验证码API"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        
        if not email:
            return jsonify({'success': False, 'message': '邮箱地址不能为空'})
        
        # 生成验证码
        code = generate_verification_code(email)
        
        # 发送邮件
        if email_service.send_verification_code(email, code):
            return jsonify({
                'success': True,
                'message': '验证码已发送到您的邮箱，请查收'
            })
        else:
            return jsonify({'success': False, 'message': '验证码发送失败，请稍后重试'})
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'发送验证码失败: {str(e)}'})

@app.route('/api/refresh-token', methods=['POST'])
def api_refresh_token():
    """刷新访问令牌API"""
    try:
        data = request.get_json()
        refresh_token = data.get('refresh_token', '')
        
        if not refresh_token:
            return jsonify({'success': False, 'message': '刷新令牌不能为空'})
        
        # 验证刷新令牌并生成新的访问令牌
        payload = auth_manager.verify_refresh_token(refresh_token)
        if not payload:
            return jsonify({'success': False, 'message': '刷新令牌无效或已过期'})
        
        user_id = payload['user_id']
        new_access_token = auth_manager.generate_access_token(user_id)
        
        return jsonify({
            'success': True,
            'access_token': new_access_token
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'刷新令牌失败: {str(e)}'})

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """用户登出API"""
    # 获取当前用户ID
    user_id = get_current_user_id()
    
    # 清理用户爬虫状态
    if user_id:
        cleanup_user_session(user_id)
    
    # 清除session
    session.clear()
    return jsonify({'success': True, 'message': '登出成功'})

@app.route('/api/admin/user-status', methods=['GET'])
@login_required
def admin_user_status():
    """管理员查看用户状态（仅供调试）"""
    user_id = get_current_user_id()
    # 简单的管理员检查（可以根据需要扩展）
    if user_id != 1:  # 假设用户ID为1的是管理员
        return jsonify({'error': '权限不足'}), 403
    
    status_info = {
        'total_users': len(user_scraping_status),
        'active_scrapers': sum(1 for status in user_scraping_status.values() if status.get('is_running', False)),
        'users': {}
    }
    
    for uid, status in user_scraping_status.items():
        status_info['users'][uid] = {
            'is_running': status.get('is_running', False),
            'progress': status.get('progress', 0),
            'total_jobs': status.get('total_jobs', 0),
            'last_activity': status.get('last_activity', 0)
        }
    
    return jsonify(status_info)

@app.route('/api/admin/cleanup', methods=['POST'])
@login_required
def admin_cleanup():
    """管理员手动清理非活跃用户"""
    user_id = get_current_user_id()
    if user_id != 1:  # 简单的管理员检查
        return jsonify({'error': '权限不足'}), 403
    
    cleaned_count = cleanup_inactive_users()
    return jsonify({
        'success': True, 
        'message': f'已清理 {cleaned_count} 个非活跃用户状态'
    })

@app.route('/api/update-remark', methods=['POST'])
@login_required
def api_update_remark():
    """更新爬取记录备注"""
    try:
        data = request.get_json()
        crawl_id = data.get('crawl_id')
        remark = data.get('remark', '')
        
        if not crawl_id:
            return jsonify({'success': False, 'message': '缺少爬取记录ID'})
        
        user_id = get_current_user_id()
        conn = connect_sqlite()
        if not conn:
            return jsonify({'success': False, 'message': '数据库连接失败'})
        
        try:
            # 更新备注
            success = update_crawl_remark(conn, crawl_id, user_id, remark)
            if success:
                return jsonify({'success': True, 'message': '备注更新成功'})
            else:
                return jsonify({'success': False, 'message': '更新失败，记录不存在或无权限'})
        finally:
            conn.close()
            
    except Exception as e:
        print(f"更新备注失败: {e}")
        return jsonify({'success': False, 'message': '服务器错误'})

@app.route('/api/delete-crawl-record', methods=['POST'])
@login_required
def api_delete_crawl_record():
    """删除爬取记录API"""
    try:
        data = request.get_json()
        crawl_id = data.get('crawl_id')
        user_id = get_current_user_id()
        
        if not crawl_id:
            return jsonify({'success': False, 'message': '爬取记录ID不能为空'})
        
        conn = connect_sqlite()
        if not conn:
            return jsonify({'success': False, 'message': '数据库连接失败'})
        
        try:
            cursor = conn.cursor()
            
            # 先检查记录是否存在且属于当前用户
            cursor.execute(
                "SELECT COUNT(*) FROM jobs WHERE crawl_id = ? AND user_id = ?",
                (crawl_id, user_id)
            )
            job_count = cursor.fetchone()[0]
            
            if job_count == 0:
                return jsonify({'success': False, 'message': '未找到要删除的记录'})
            
            # 删除jobs表中的记录
            cursor.execute(
                "DELETE FROM jobs WHERE crawl_id = ? AND user_id = ?",
                (crawl_id, user_id)
            )
            jobs_deleted = cursor.rowcount
            
            # 删除crawl_info表中的记录
            cursor.execute(
                "DELETE FROM crawl_info WHERE crawl_id = ? AND user_id = ?",
                (crawl_id, user_id)
            )
            info_deleted = cursor.rowcount
            
            conn.commit()
            
            return jsonify({
                'success': True, 
                'message': f'成功删除爬取记录 #{crawl_id}，共删除 {jobs_deleted} 条职位数据和 {info_deleted} 条爬取信息'
            })
                
        except Exception as e:
            conn.rollback()
            return jsonify({'success': False, 'message': f'删除失败: {str(e)}'})
        finally:
            conn.close()
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'删除爬取记录失败: {str(e)}'})

@app.route('/api/download-csv/<int:crawl_id>', methods=['GET'])
@login_required
def api_download_csv(crawl_id):
    """下载指定爬取记录的CSV文件"""
    try:
        user_id = get_current_user_id()
        
        conn = connect_sqlite()
        if not conn:
            return jsonify({'success': False, 'message': '数据库连接失败'})
        
        try:
            cursor = conn.cursor()
            
            # 查询指定crawl_id和user_id的数据
            cursor.execute("""
                SELECT job_name, company_name, job_sal, job_loc, job_exp, job_edu, company_type, company_size, company_main, job_info, job_url
                FROM jobs 
                WHERE crawl_id = ? AND user_id = ?
                ORDER BY jid
            """, (crawl_id, user_id))
            
            rows = cursor.fetchall()
            
            if not rows:
                return jsonify({'success': False, 'message': '未找到相关数据'})
            
            # 创建DataFrame
            df = pd.DataFrame(rows, columns=['job_name', 'company_name', 'job_sal', 'job_loc', 'job_exp', 'job_edu', 'company_type', 'company_size', 'company_main', 'job_info', 'job_url'])
            
            # 生成CSV文件内容
            from io import StringIO
            output = StringIO()
            df.to_csv(output, index=False, encoding='utf-8-sig')  # 使用utf-8-sig编码支持中文
            csv_content = output.getvalue()
            output.close()
            
            # 返回CSV文件
            from flask import Response
            response = Response(
                csv_content,
                mimetype='text/csv',
                headers={
                    'Content-Disposition': f'attachment; filename=crawl_data_{crawl_id}.csv'
                }
            )
            return response
            
        except Exception as e:
            print(f"生成CSV失败: {e}")
            return jsonify({'success': False, 'message': '生成CSV文件失败'})
        finally:
            conn.close()
            
    except Exception as e:
        print(f"下载CSV API错误: {e}")
        return jsonify({'success': False, 'message': '服务器错误'})

@app.route('/api/delete-account', methods=['POST'])
@login_required
def api_delete_account():
    """删除用户账户API"""
    try:
        user_id = get_current_user_id()
        
        conn = connect_sqlite()
        if not conn:
            return jsonify({'success': False, 'message': '数据库连接失败'})
        
        try:
            cursor = conn.cursor()
            
            # 删除用户的所有爬取记录
            cursor.execute("DELETE FROM jobs WHERE user_id = ?", (user_id,))
            cursor.execute("DELETE FROM crawl_info WHERE user_id = ?", (user_id,))
            
            # 删除用户账户
            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            
            conn.commit()
            
            # 清除session
            session.clear()
            
            return jsonify({'success': True, 'message': '账户删除成功'})
            
        except Exception as e:
            conn.rollback()
            print(f"删除账户失败: {e}")
            return jsonify({'success': False, 'message': '删除失败'})
        finally:
            conn.close()
            
    except Exception as e:
        print(f"删除账户API错误: {e}")
        return jsonify({'success': False, 'message': '服务器错误'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=60003)