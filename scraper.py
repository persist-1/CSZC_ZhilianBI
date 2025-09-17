# scraper.py
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from webdriver_manager.microsoft import EdgeChromiumDriverManager
import time
import random
import config
from database import save_to_database

def init_driver():
    """初始化浏览器驱动"""
    options = EdgeOptions()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument(f"user-agent={random.choice(config.USER_AGENTS)}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--log-level=3")  # 减少日志输出
    options.add_experimental_option('excludeSwitches', ['enable-logging'])

    service = EdgeService(EdgeChromiumDriverManager().install())
    driver = webdriver.Edge(service=service, options=options)
    return driver

def scrape_page(driver, conn, area, crawl_id, user_id=None, max_jobs=config.SCRAPER_SETTINGS['max_jobs_per_page']):
    """爬取单个页面的数据"""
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