# 超视职场|"智联招聘"数据分析系统

一个基于Python Flask的现代化招聘数据采集、分析与可视化平台，集成用户认证、邮件服务、实时数据爬取和多维度数据分析功能。

## 🌟 项目概述

超视职场是一个智能化的招聘数据采集与分析系统，专门用于从智联招聘等主流招聘网站爬取职位信息，并提供完整的数据清洗、存储、分析和可视化功能。系统采用现代化Web架构设计，支持多用户、多城市数据采集，具备完善的用户认证体系和丰富的数据分析功能。

### 🆕 核心特性

- **🔐 完整用户系统**：注册/登录、邮箱验证、个人资料管理
- **📧 邮件服务**：验证码发送、账户通知等邮件功能
- **🕷️ 智能爬虫**：支持多城市、关键词的招聘数据采集
- **📊 数据分析**：多维度统计分析和交互式图表展示
- **🎨 现代化UI**：基于Bootstrap 5的响应式Web界面
- **🗄️ 数据管理**：SQLite数据库存储，支持数据导出和记录管理

## 🏗️ 项目架构

```
PythonProject1/
├── app.py                    # Flask Web应用主程序
├── config.py                 # 系统配置（数据库、邮件、城市等）
├── auth.py                   # 用户认证模块
├── email_service.py          # 邮件服务模块
├── database.py               # 数据库操作模块
├── scraper.py                # 网页爬虫模块
├── data_processing.py        # 数据处理与清洗模块
├── chart_utils.py            # 图表数据处理模块
├── visualization.py          # 数据可视化模块
├── templates/                # Jinja2模板文件
│   ├── base.html            # 基础模板
│   ├── index.html           # 首页
│   ├── login.html           # 登录页面
│   ├── register.html        # 注册页面
│   ├── profile.html         # 个人中心
│   ├── scraper.html         # 数据采集页面
│   ├── data.html            # 数据查看页面
│   └── analysis.html        # 数据分析页面
├── frontend/                 # 前端静态资源
│   ├── css/
│   │   └── style.css        # 自定义样式
│   └── public/              # 静态文件
├── debug_tools/              # 调试工具集
│   ├── blog.html            # 测试页面
│   ├── check_job_info.py    # 职位信息检查工具
│   ├── comprehensive_hover_test.py  # 悬停功能综合测试
│   ├── delete_crawl_record.py       # 爬取记录删除工具
│   ├── enhanced_scraper.py  # 增强版爬虫（测试版）
│   ├── final_enhanced_test.py       # 最终增强测试
│   ├── hover_analysis.png   # 悬停分析图表
│   ├── init_database.py     # 数据库初始化工具
│   ├── jobs.db              # 测试数据库
│   ├── migrate_db.py        # 数据库迁移工具
│   ├── test_api.py          # API接口测试
│   ├── test_charts.py       # 图表功能测试
│   ├── test_db.py           # 数据库连接测试
│   ├── test_hover_fix.py    # 悬停修复测试
│   ├── test_salary.py       # 薪资数据测试
│   ├── test_salary_raw.py   # 原始薪资数据测试
│   └── test_scraper_hover.py        # 爬虫悬停测试
├── requirements.txt          # 项目依赖
├── run_flask.bat            # Windows启动脚本
├── data.db                  # SQLite数据库
└── README.md               # 项目文档
```

## 🛠️ 技术栈

### 后端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.11+ | 核心开发语言 |
| **Flask** | 2.3.3 | Web框架，提供HTTP服务和路由 |
| **SQLite** | 内置 | 轻量级数据库，存储用户和爬取数据 |
| **Selenium** | 4.33.0 | Web自动化，模拟浏览器爬取数据 |
| **Pandas** | 2.1.3 | 数据处理和分析 |
| **NumPy** | 1.25.2 | 数值计算基础库 |
| **bcrypt** | - | 密码加密和验证 |
| **smtplib** | 内置 | 邮件发送服务 |

### 前端技术

| 技术 | 版本 | 用途 |
|------|------|------|
| **Bootstrap** | 5.1.3 | 响应式UI框架 |
| **Bootstrap Icons** | 1.7.2 | 图标库 |
| **Chart.js** | 最新 | 交互式数据可视化 |
| **Jinja2** | 3.1.2 | 模板引擎 |
| **JavaScript** | ES6+ | 前端交互逻辑 |

### 数据可视化

| 技术 | 版本 | 用途 |
|------|------|------|
| **Matplotlib** | 3.8.1 | 静态图表生成 |
| **Seaborn** | 0.13.0 | 统计图表美化 |
| **WordCloud** | 1.9.2 | 词云生成 |

## 🚀 快速开始

### 环境要求

- Python 3.11 或更高版本
- Windows/Linux/macOS 操作系统
- Microsoft Edge 浏览器（用于爬虫）
- 稳定的网络连接
- SMTP邮箱服务（用于邮件功能）

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd PythonProject1
```

2. **创建虚拟环境**
```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置邮件服务**
编辑 `config.py` 中的邮件配置：
```python
EMAIL_CONFIG = {
    'smtp_server': 'smtp.qq.com',
    'smtp_port': 587,
    'username': 'your-email@qq.com',
    'password': 'your-app-password',
    'from_email': 'your-email@qq.com',
    # ...
}
```

### 运行应用

#### 方式一：直接运行（推荐）

```bash
python app.py
```

#### 方式二：使用批处理文件（Windows）

双击运行 `run_flask.bat`

#### 方式三：开发模式

```bash
set FLASK_ENV=development
set FLASK_DEBUG=1
flask run
```

### 访问应用

启动成功后，在浏览器中访问：
- **本地访问**：http://localhost:5000
- **局域网访问**：http://your-ip:5000

## 📱 功能模块

### 🔐 用户认证系统

- **用户注册**：邮箱验证、密码加密存储
- **用户登录**：会话管理、记住登录状态
- **邮箱验证**：注册验证码、找回密码
- **个人中心**：资料管理、爬取记录查看
- **安全退出**：清除会话、安全登出

### 🕷️ 数据采集模块

- **多城市支持**：北京、上海、广州、深圳等22个主要城市
- **关键词搜索**：支持职位关键词自定义搜索
- **智能反爬**：随机延迟、User-Agent轮换、页面滚动
- **实时监控**：爬取进度、状态显示、错误处理
- **数据去重**：基于多字段的智能去重机制
- **增量更新**：避免重复爬取，支持数据增量更新

### 📊 数据分析模块

- **薪资分析**：薪资分布、区间统计、趋势分析
- **经验要求**：工作经验分布、经验与薪资关系
- **学历分析**：学历要求分布、学历薪资对比
- **地区对比**：不同城市职位数量和薪资水平
- **公司分析**：热门公司排行、公司规模分布
- **关键词分析**：职位热词、技能需求统计
- **交互图表**：基于Chart.js的动态可视化

### 🗄️ 数据管理模块

- **数据浏览**：分页显示、搜索筛选、排序功能
- **记录管理**：爬取记录追踪、备注编辑、记录删除
- **数据导出**：CSV格式导出、批量数据处理
- **数据清洗**：薪资标准化、异常值处理、缺失值填充

## 🎯 支持城市

系统支持以下22个主要城市的招聘数据采集：

**一线城市**：北京、上海、广州、深圳

**新一线城市**：天津、武汉、西安、成都、南京、杭州、苏州、重庆、长沙、厦门

**二线城市**：南昌、大连、青岛、郑州、哈尔滨、济南、合肥

## 📈 数据分析功能

### 薪资分析
- 薪资分布柱状图（0-5K到30K+区间）
- 平均薪资、中位数薪资统计
- 薪资趋势分析和预测

### 职位分析
- 热门职位关键词TOP20
- 职位技能需求分析
- 行业分布统计

### 公司分析
- 招聘活跃公司TOP10
- 公司规模分布
- 公司类型统计

### 地区分析
- 不同城市职位数量对比
- 地区薪资水平分析
- 城市就业机会指数

## 🔧 配置说明

### 数据库配置
```python
DB_CONFIG = {
    'database': os.path.join(os.path.dirname(__file__), 'data.db')
}
```

### 爬虫配置
```python
SCRAPER_SETTINGS = {
    'max_pages': 30,              # 最大爬取页数
    'max_jobs_per_page': 100,     # 每页最大职位数
    'min_delay': 3,               # 最小延迟（秒）
    'max_delay': 6,               # 最大延迟（秒）
    'scroll_times': 3,            # 页面滚动次数
    'scroll_delay': (1, 3)        # 滚动延迟范围
}
```

### 邮件配置
```python
EMAIL_CONFIG = {
    'smtp_server': 'smtp.qq.com',
    'smtp_port': 587,
    'use_tls': True,
    'username': 'your-email@qq.com',
    'password': 'your-app-password',
    'from_email': 'your-email@qq.com'
}
```

## 🛡️ 安全特性

- **密码加密**：使用bcrypt进行密码哈希存储
- **会话管理**：Flask Session安全会话管理
- **邮箱验证**：注册邮箱验证，防止恶意注册
- **输入验证**：前后端双重数据验证
- **SQL注入防护**：参数化查询，防止SQL注入
- **XSS防护**：模板自动转义，防止跨站脚本攻击

## 🐛 故障排除

### 常见问题

1. **浏览器驱动问题**
   ```bash
   # 确保Edge浏览器已安装
   # webdriver-manager会自动下载驱动
   ```

2. **邮件发送失败**
   ```python
   # 检查邮箱配置
   # 确保开启SMTP服务
   # 使用应用专用密码
   ```

3. **数据库权限问题**
   ```bash
   # 确保数据库文件路径有写入权限
   chmod 755 data.db
   ```

4. **网络连接问题**
   ```bash
   # 检查网络连接
   # 配置代理（如需要）
   ```

### 调试工具

项目提供了丰富的调试工具，位于 `debug_tools/` 目录：

- `test_db.py` - 数据库连接测试
- `test_api.py` - API接口测试
- `test_charts.py` - 图表功能测试
- `delete_crawl_record.py` - 数据记录删除工具
- `migrate_db.py` - 数据库迁移工具

## 📊 性能优化

- **数据库索引**：关键字段建立索引，提升查询性能
- **分页加载**：大数据集分页显示，减少内存占用
- **缓存机制**：图表数据缓存，提升页面响应速度
- **异步处理**：爬虫任务异步执行，不阻塞用户操作
- **资源优化**：CDN加速、静态资源压缩

## 🔮 未来规划

- [ ] **多站点支持**：扩展到更多招聘网站
- [ ] **AI分析**：集成机器学习进行薪资预测
- [ ] **API接口**：提供RESTful API供第三方调用
- [ ] **移动端适配**：开发移动端应用
- [ ] **实时推送**：职位变化实时通知
- [ ] **数据导入**：支持外部数据源导入
- [ ] **团队协作**：多用户协作功能
- [ ] **高级分析**：更多维度的数据挖掘

## 🤝 贡献指南

我们欢迎所有形式的贡献！

### 贡献方式

1. **报告Bug**：在Issues中报告发现的问题
2. **功能建议**：提出新功能或改进建议
3. **代码贡献**：提交Pull Request
4. **文档改进**：完善项目文档
5. **测试用例**：编写和完善测试用例

### 开发流程

1. Fork 项目到你的GitHub账户
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

### 代码规范

- 遵循PEP 8 Python代码规范
- 添加适当的注释和文档字符串
- 编写单元测试
- 确保代码通过所有测试

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

- **项目维护者**：[Your Name]
- **邮箱**：persist1@qq.com
- **GitHub**：[项目地址]
- **问题反馈**：[Issues页面]

## 🙏 致谢

感谢以下开源项目和技术社区的支持：

- [Flask](https://flask.palletsprojects.com/) - 优秀的Python Web框架
- [Bootstrap](https://getbootstrap.com/) - 强大的前端UI框架
- [Selenium](https://selenium-python.readthedocs.io/) - 可靠的Web自动化工具
- [Chart.js](https://www.chartjs.org/) - 美观的图表库
- [SQLite](https://www.sqlite.org/) - 轻量级数据库

---

**⚠️ 免责声明**：本项目仅用于学习和研究目的，请遵守相关网站的robots.txt协议和使用条款，不得用于商业用途或恶意爬取。使用者需自行承担使用风险。

**🌟 如果这个项目对你有帮助，请给我们一个Star！**