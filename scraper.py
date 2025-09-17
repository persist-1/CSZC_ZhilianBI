# scraper.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from webdriver_manager.chrome import ChromeDriverManager
import time
import random
import config
import os
from database import save_to_database

def get_windows_browser_paths():
    """获取Windows系统默认浏览器路径"""
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Users\{}\AppData\Local\Microsoft\Edge\Application\msedge.exe".format(os.getenv('USERNAME', '')),
        r"C:\Program Files (x86)\Microsoft\Edge Dev\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge Dev\Application\msedge.exe"
    ]
    
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(os.getenv('USERNAME', '')),
        r"C:\Program Files\Google\Chrome Beta\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome Beta\Application\chrome.exe"
    ]
    
    # 检查Edge路径
    edge_exe = None
    for path in edge_paths:
        if os.path.exists(path):
            edge_exe = path
            break
    
    # 检查Chrome路径
    chrome_exe = None
    for path in chrome_paths:
        if os.path.exists(path):
            chrome_exe = path
            break
    
    return edge_exe, chrome_exe

def get_common_browser_options():
    """获取公共的浏览器配置选项"""
    common_args = [
      #  "--headless",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-gpu-sandbox",
        "--disable-background-timer-throttling",
        "--disable-backgrounding-occluded-windows",
        "--disable-renderer-backgrounding",
        "--disable-features=TranslateUI",
        "--disable-extensions",
        "--disable-plugins",
        "--disable-blink-features=AutomationControlled",
        "--disable-web-security",
        "--disable-webgl",
        "--disable-3d-apis",
        "--allow-running-insecure-content",
        "--ignore-certificate-errors",
        "--ignore-ssl-errors",
        "--ignore-certificate-errors-spki-list",
        "--disable-hang-monitor",
        "--disable-prompt-on-repost",
        "--disable-sync",
        "--disable-translate",
        "--disable-default-apps",
        "--disable-client-side-phishing-detection",
        "--disable-component-extensions-with-background-pages",
        "--no-first-run",
        "--no-default-browser-check",
        "--enable-automation",
        "--password-store=basic",
        "--use-mock-keychain",
        "--log-level=3",
        "--window-size=1920,1080"
    ]
    
    experimental_options = {
        'excludeSwitches': ['enable-logging'],
        'useAutomationExtension': False,
        'prefs': {
            'profile.default_content_setting_values.notifications': 2,
            'profile.default_content_settings.popups': 0,
            'profile.managed_default_content_settings.images': 2
        }
    }
    
    return common_args, experimental_options

def configure_browser_options(options_class):
    """配置浏览器选项的通用函数"""
    options = options_class()
    common_args, experimental_options = get_common_browser_options()
    
    # 添加所有公共参数
    for arg in common_args:
        options.add_argument(arg)
    
    # 设置用户代理
    options.add_argument(f"user-agent={random.choice(config.USER_AGENTS)}")
    
    # 添加实验性选项
    for key, value in experimental_options.items():
        options.add_experimental_option(key, value)
    
    return options

def setup_driver_timeouts(driver):
    """设置驱动超时和隐藏webdriver特征"""
    driver.set_page_load_timeout(30)
    driver.implicitly_wait(10)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

def init_driver():
    """初始化浏览器驱动（使用优化的fallback方法）"""
    # 只使用经过验证的fallback方法
    drivers_to_try = [
        ("Edge (fallback)", init_edge_driver_fallback),
        ("Chrome (fallback)", init_chrome_driver_fallback)
    ]
    
    for driver_name, driver_func in drivers_to_try:
        try:
            print(f"🔄 尝试初始化 {driver_name} 浏览器...")
            driver = driver_func()
            print(f"✅ {driver_name} 浏览器初始化成功")
            return driver
        except Exception as e:
            print(f"❌ {driver_name} 浏览器初始化失败: {e}")
            continue
    
    raise Exception("所有浏览器驱动初始化都失败了")

def init_edge_driver_fallback():
    """Edge浏览器驱动备用方案（简化配置）"""
    try:
        # 使用最简化的配置
        options = EdgeOptions()
       # options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-webgl')
        options.add_argument('--disable-webgl2')
        options.add_argument('--enable-unsafe-swiftshader')
        options.add_argument('--use-gl=swiftshader')
        options.add_argument('--window-size=1920,1080')
        
        # 获取系统浏览器路径
        edge_exe, _ = get_windows_browser_paths()
        if edge_exe:
            print(f"🔍 Fallback找到Edge浏览器路径: {edge_exe}")
            options.binary_location = edge_exe
        
        # 尝试使用系统默认的Edge驱动
        try:
            service = EdgeService()
            driver = webdriver.Edge(service=service, options=options)
        except Exception as system_error:
            print(f"⚠️ 系统默认Edge驱动失败: {system_error}")
            # 如果系统默认失败，尝试下载
            try:
                driver_path = EdgeChromiumDriverManager().install()
                service = EdgeService(driver_path)
                driver = webdriver.Edge(service=service, options=options)
            except Exception as download_error:
                raise Exception(f"Edge驱动下载也失败: {download_error}")
        
        # 基本超时设置
        driver.set_page_load_timeout(30)
        driver.implicitly_wait(10)
        
        return driver
    except Exception as e:
        raise Exception(f"Edge备用驱动初始化失败: {e}")

def init_chrome_driver_fallback():
    """Chrome浏览器驱动备用方案（简化配置）"""
    try:
        # 使用最简化的配置
        options = ChromeOptions()
       # options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-webgl')
        options.add_argument('--disable-webgl2')
        options.add_argument('--enable-unsafe-swiftshader')
        options.add_argument('--use-gl=swiftshader')
        options.add_argument('--window-size=1920,1080')
        
        # 获取系统浏览器路径
        _, chrome_exe = get_windows_browser_paths()
        if chrome_exe:
            print(f"🔍 Fallback找到Chrome浏览器路径: {chrome_exe}")
            options.binary_location = chrome_exe
        
        # 尝试使用系统默认的Chrome驱动
        try:
            service = ChromeService()
            driver = webdriver.Chrome(service=service, options=options)
        except Exception as system_error:
            print(f"⚠️ 系统默认Chrome驱动失败: {system_error}")
            # 如果系统默认失败，尝试下载
            try:
                driver_path = ChromeDriverManager().install()
                service = ChromeService(driver_path)
                driver = webdriver.Chrome(service=service, options=options)
            except Exception as download_error:
                raise Exception(f"Chrome驱动下载也失败: {download_error}")
        
        # 基本超时设置
        driver.set_page_load_timeout(30)
        driver.implicitly_wait(10)
        
        return driver
    except Exception as e:
        raise Exception(f"Chrome备用驱动初始化失败: {e}")

def scrape_page(driver, conn, area, crawl_id, user_id=None, max_jobs=config.SCRAPER_SETTINGS['max_jobs_per_page']):
    """爬取单个页面的数据"""
    # 导入用户状态检查函数（避免循环导入）
    try:
        from app import get_user_status, get_user_lock
        has_user_status = True
    except ImportError:
        has_user_status = False
    
    # 添加随机延迟
    time.sleep(random.uniform(config.SCRAPER_SETTINGS['min_delay'],
                            config.SCRAPER_SETTINGS['max_delay']))

    # 滚动页面以加载更多内容
    for _ in range(config.SCRAPER_SETTINGS['scroll_times']):
        driver.execute_script("window.scrollBy(0, window.innerHeight)")
        time.sleep(random.uniform(config.SCRAPER_SETTINGS['scroll_delay'][0],
                                config.SCRAPER_SETTINGS['scroll_delay'][1]))

    # 等待岗位元素加载
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".joblist-box__item"))
        )
    except:
        print("⚠️ 页面加载超时或没有找到岗位元素")
        return 0

    job_elements = driver.find_elements(By.CSS_SELECTOR, ".joblist-box__item")
    print(f"📊 当前页发现 {len(job_elements)} 个岗位")
    
    # 打印表头
    print("{:<5} {:<30} {:<25} {:<15} {:<10} {:<10} {:<10} {:<10} {:<10} {:<15} {:<20}".format(
        "序号", "职位名称", "公司名称", "薪资", "地点", "经验", "学历", "公司类型", "公司规模", "主营业务", "岗位详情"
    ))
    print("-" * 180)

    saved_count = 0
    for i, job_el in enumerate(job_elements[:max_jobs], 1):
        # 检查是否被停止（每处理一个职位检查一次，但跳过第一次检查避免误判）
        if has_user_status and user_id and i > 1:
            try:
                user_lock = get_user_lock(user_id)
                with user_lock:
                    # 直接从全局状态字典获取，避免创建新状态
                    from app import user_scraping_status
                    if user_id in user_scraping_status:
                        user_status = user_scraping_status[user_id]
                        if not user_status.get('is_running', True):  # 默认为True，避免误判
                            print(f"🛑 检测到停止信号，已处理 {saved_count} 个职位")
                            return saved_count
            except Exception as e:
                print(f"⚠️ 检查停止状态失败: {e}")
                pass
        try:
            # 解析职位数据
            job_name_element = job_el.find_element(By.CSS_SELECTOR, ".jobinfo__name")
            job_name = job_name_element.text
            
            # 提取职位链接
            job_url = ""
            try:
                # 根据HTML结构，jobinfo__name本身可能就是<a>标签
                if job_name_element.tag_name.lower() == 'a':
                    # 如果jobinfo__name元素本身就是<a>标签
                    job_url = job_name_element.get_attribute("href")
                else:
                    # 如果jobinfo__name是容器，查找其中的<a>标签
                    job_link_element = job_name_element.find_element(By.TAG_NAME, "a")
                    job_url = job_link_element.get_attribute("href")
                
                if job_url:
                    print(f"✅ 提取到职位链接: {job_url}")
                else:
                    print(f"⚠️ 职位链接为空")
            except Exception as url_e:
                print(f"⚠️ 未找到职位链接: {str(url_e)[:30]}...")
                job_url = ""
            
            company_name = job_el.find_element(By.CSS_SELECTOR, ".companyinfo__name").text
            salary = job_el.find_element(By.CSS_SELECTOR, ".jobinfo__salary").text.strip()
            
            # 获取岗位详细信息 - 通过hover操作
            job_info = ""
            try:
                # 滚动到当前岗位元素，确保其在视窗内
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", job_el)
                time.sleep(0.5)
                
                # 创建ActionChains对象来执行hover操作
                actions = ActionChains(driver)
                
                # 先移动到一个安全位置，避免意外触发其他hover
                actions.move_to_element_with_offset(job_el, 5, 5).perform()
                time.sleep(0.3)
                
                # 然后hover到职位名称元素
                actions.move_to_element(job_name_element).perform()
                
                # 等待hover后的详细信息出现，使用WebDriverWait更可靠
                hover_found = False
                job_info = ""
                
                # 等待一段时间让hover效果生效
                time.sleep(2.0)
                
                # 尝试获取hover后出现的详细信息
                # 常见的hover信息容器选择器
                hover_selectors = [
                    "[class*='detail']",
                    ".job-detail-popup",
                    ".job-hover-info", 
                    ".tooltip",
                    ".job-tooltip",
                    ".job-detail-box",
                    ".popup-content",
                    "[role='tooltip']",
                    ".job-description",
                    "[class*='popup']",
                    "[class*='hover']",
                    "[class*='tip']"
                ]
                
                for selector in hover_selectors:
                    try:
                        hover_elements = driver.find_elements(By.CSS_SELECTOR, selector)
                        for hover_element in hover_elements:
                            if hover_element.is_displayed() and hover_element.text.strip():
                                text = hover_element.text.strip()
                                # 检查文本长度和内容质量
                                if len(text) > 30 and any(keyword in text for keyword in ['职责', '要求', '技能', '经验', '岗位', '工作', '负责', '描述', '内容']):
                                    job_info = text
                                    hover_found = True
                                    break
                        if hover_found:
                            break
                    except Exception as sel_e:
                        continue
                
                # 如果没有找到专门的hover容器，尝试查找可能的详细信息元素
                if not job_info:
                    try:
                        # 查找可能包含详细信息的元素
                        detail_elements = driver.find_elements(By.CSS_SELECTOR, 
                            "div[style*='display: block'], div[style*='visibility: visible'], .show, .visible, [class*='active']")
                        for element in detail_elements:
                            if element.is_displayed() and len(element.text.strip()) > 30:
                                # 检查是否包含职位相关关键词
                                text = element.text.strip()
                                if any(keyword in text for keyword in ['职责', '要求', '技能', '经验', '岗位', '工作', '负责', '描述']):
                                    job_info = text
                                    break
                    except Exception as detail_e:
                        pass
                
                # 移开鼠标到页面安全区域，避免干扰下一个元素
                try:
                    # 移动到页面左上角安全区域
                    actions.move_to_element_with_offset(driver.find_element(By.TAG_NAME, "body"), 10, 10).perform()
                    time.sleep(0.3)
                except:
                    # 如果移动失败，尝试其他方式
                    try:
                        actions.move_by_offset(-200, -200).perform()
                        time.sleep(0.3)
                    except:
                        pass
                
            except Exception as hover_e:
                print(f"⚠️ 获取第{i}个岗位hover信息失败: {str(hover_e)[:50]}...")
                job_info = ""
                # 确保鼠标移开，避免影响下一个元素
                try:
                    actions = ActionChains(driver)
                    actions.move_to_element_with_offset(driver.find_element(By.TAG_NAME, "body"), 10, 10).perform()
                except:
                    pass

            info_items = job_el.find_elements(By.CSS_SELECTOR, ".jobinfo__other-info-item")
            location = info_items[0].text.split("-")[0] if len(info_items) > 0 else area
            experience = info_items[1].text if len(info_items) > 1 else "不限"
            education = info_items[2].text if len(info_items) > 2 else "不限"
            
            # 获取公司信息（公司类型、规模、主营业务）
            company_type = ""
            company_size = ""
            company_main = ""
            try:
                # 获取公司标签信息
                company_tags = job_el.find_elements(By.CSS_SELECTOR, ".companyinfo__tag .joblist-box__item-tag")
                if len(company_tags) >= 1:
                    company_type = company_tags[0].text.strip()  # 第一个标签通常是公司类型（如：民营）
                if len(company_tags) >= 2:
                    company_size = company_tags[1].text.strip()  # 第二个标签通常是公司规模（如：100-299人）
                if len(company_tags) >= 3:
                    company_main = company_tags[2].text.strip()  # 第三个标签通常是主营业务（如：新能源）
            except Exception as comp_e:
                # 如果获取公司信息失败，使用空字符串
                pass

            # 打印职位信息
            print("{:<5} {:<30} {:<25} {:<15} {:<10} {:<10} {:<10} {:<10} {:<10} {:<15} {:<20}".format(
                i,
                job_name[:28] + "..." if len(job_name) > 28 else job_name,
                company_name[:23] + "..." if len(company_name) > 23 else company_name,
                salary,
                location,
                experience,
                education,
                company_type[:8] + "..." if len(company_type) > 8 else company_type,
                company_size[:8] + "..." if len(company_size) > 8 else company_size,
                company_main[:13] + "..." if len(company_main) > 13 else company_main,
                (job_info[:18] + "...") if len(job_info) > 18 else job_info if job_info else "无详细信息"
            ))

            # 创建职位数据字典
            job_data = {
                'job_name': job_name,
                'company_name': company_name,
                'salary': salary,
                'location': location,
                'experience': experience,
                'education': education,
                'company_type': company_type,
                'company_size': company_size,
                'company_main': company_main,
                'job_info': job_info,
                'job_url': job_url
            }

            # 保存到数据库
            if save_to_database(job_data, conn, crawl_id, user_id):
                saved_count += 1

        except Exception as e:
            # 捕获并打印错误，但不中断整个程序
            print(f"⚠️ 处理第{i}个岗位时出错: {str(e)[:50]}...")
            # 打印更详细的错误信息
            import traceback
            traceback.print_exc()

    return saved_count