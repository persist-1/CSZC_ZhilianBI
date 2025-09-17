# visualization.py
import base64
from io import BytesIO
import matplotlib.pyplot as plt
import seaborn as sns
import webbrowser
import os
from collections import Counter
import re
from datetime import datetime
import data_processing
import config

# 应用图表设置
plt.rcParams.update(config.PLT_SETTINGS)


def plot_to_html_img(fig):
    """将matplotlib图形转换为HTML图像标签"""
    tmpfile = BytesIO()
    fig.savefig(tmpfile, format='png', bbox_inches='tight', dpi=100)
    encoded = base64.b64encode(tmpfile.getvalue()).decode('utf-8')
    plt.close(fig)
    return f'<img src="data:image/png;base64,{encoded}" style="max-width:100%;">'


def generate_salary_histogram(df, city_name):
    """生成薪资分布直方图"""
    plt.figure(figsize=(10, 6))
    sns.histplot(df['clean_salary'], bins=20, kde=True, color='#3498db')
    plt.title(f'{city_name}地区薪资分布')
    plt.xlabel('薪资(千元/月)')
    plt.ylabel('职位数量')
    return plot_to_html_img(plt.gcf())


def generate_experience_boxplot(df):
    """生成经验-薪资箱线图"""
    plt.figure(figsize=(10, 6))
    order = ['不限', '1年以下', '1-3年', '3-5年', '5-10年', '10年以上']
    existing_exp = [exp for exp in order if exp in df['experience'].unique()]
    if existing_exp:
        sns.boxplot(x='experience', y='clean_salary', data=df,
                    hue='experience', palette='Blues', order=existing_exp, legend=False)
        plt.title('不同经验要求的薪资比较')
        plt.xlabel('工作经验')
        plt.ylabel('薪资(千元/月)')
        plt.xticks(rotation=15)
        return plot_to_html_img(plt.gcf())
    return None


def generate_education_pie(df):
    """生成学历分布饼图"""
    plt.figure(figsize=(8, 8))
    edu_counts = df['education'].value_counts()
    if not edu_counts.empty:
        colors = ['#3498db', '#2ecc71', '#9b59b6', '#e74c3c', '#f39c12', '#1abc9c']
        edu_counts.plot.pie(autopct='%1.1f%%', startangle=90, colors=colors[:len(edu_counts)])
        plt.title('学历要求分布')
        plt.ylabel('')
        return plot_to_html_img(plt.gcf())
    return None


def generate_company_bar(df):
    """生成公司职位数量柱状图"""
    plt.figure(figsize=(10, 6))
    top_companies = df['company_name'].value_counts().head(10)
    if not top_companies.empty:
        sns.barplot(x=top_companies.values, y=top_companies.index,
                    hue=top_companies.index, palette='viridis', legend=False)
        plt.title('发布职位数量最多的公司TOP10')
        plt.xlabel('职位数量')
        plt.ylabel('公司名称')
        return plot_to_html_img(plt.gcf())
    return None


def generate_word_table(df):
    """生成热门职位关键词表格"""
    words = []
    for name in df['job_name'].dropna():
        words.extend(re.findall(r'[\w\u4e00-\u9fa5]+', name))

    word_counts = Counter(words).most_common(20)
    if word_counts:
        table_content = ""
        for idx, (word, count) in enumerate(word_counts, 1):
            table_content += f"""
                    <tr>
                        <td>{idx}</td>
                        <td>{word}</td>
                        <td>{count}</td>
                    </tr>
            """
        return table_content
    return ""


def generate_html_report(df, city_name, total_jobs):
    """生成HTML报告"""
    if df.empty:
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>招聘数据分析报告</title>
            <style>
                body { font-family: 'Microsoft YaHei', sans-serif; margin: 20px; }
                .container { max-width: 1200px; margin: 0 auto; }
                .header { text-align: center; margin-bottom: 30px; }
                .error { text-align: center; color: #d9534f; font-size: 24px; margin-top: 50px; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>招聘数据分析报告</h1>
                </div>
                <div class="error">
                    <h2>没有足够的数据进行可视化分析</h2>
                </div>
            </div>
        </body>
        </html>
        """

    # 数据准备
    df['clean_salary'] = df['salary'].apply(data_processing.clean_salary)
    valid_salary_df = df.dropna(subset=['clean_salary'])

    # 计算统计数据
    stats = {
        'total_jobs': total_jobs,
        'avg_salary': valid_salary_df['clean_salary'].mean() if not valid_salary_df.empty else 0,
        'max_salary': valid_salary_df['clean_salary'].max() if not valid_salary_df.empty else 0,
        'min_salary': valid_salary_df['clean_salary'].min() if not valid_salary_df.empty else 0,
        'valid_count': len(valid_salary_df)
    }

    # 创建HTML内容
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{city_name}招聘数据分析报告</title>
        <style>
            body {{ 
                font-family: 'Microsoft YaHei', sans-serif; 
                margin: 0; 
                padding: 20px; 
                background-color: #f5f5f5;
                color: #333;
            }}
            .container {{ 
                max-width: 1200px; 
                margin: 0 auto; 
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 0 15px rgba(0,0,0,0.1);
            }}
            .header {{ 
                text-align: center; 
                margin-bottom: 30px;
                padding-bottom: 20px;
                border-bottom: 1px solid #eee;
            }}
            .header h1 {{
                color: #2c3e50;
                margin-bottom: 10px;
            }}
            .stats-container {{
                display: flex;
                justify-content: space-around;
                flex-wrap: wrap;
                margin-bottom: 30px;
                background-color: #f8f9fa;
                padding: 15px;
                border-radius: 8px;
            }}
            .stat-card {{
                background-color: white;
                border-radius: 8px;
                padding: 15px;
                margin: 10px;
                flex: 1;
                min-width: 200px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.05);
                text-align: center;
            }}
            .stat-card h3 {{
                margin-top: 0;
                color: #6c757d;
                font-size: 16px;
            }}
            .stat-value {{
                font-size: 24px;
                font-weight: bold;
                color: #3498db;
            }}
            .chart-container {{
                margin-bottom: 30px;
                padding: 20px;
                background-color: white;
                border-radius: 8px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.05);
            }}
            .chart-container h2 {{
                color: #2c3e50;
                border-bottom: 2px solid #3498db;
                padding-bottom: 10px;
                margin-top: 0;
            }}
            .chart-img {{
                text-align: center;
                margin-top: 15px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 15px;
            }}
            th, td {{
                padding: 12px 15px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #f8f9fa;
                font-weight: bold;
            }}
            tr:hover {{
                background-color: #f1f7fd;
            }}
            .footer {{
                text-align: center;
                margin-top: 30px;
                padding-top: 20px;
                border-top: 1px solid #eee;
                color: #6c757d;
                font-size: 14px;
            }}
            @media (max-width: 768px) {{
                .stats-container {{
                    flex-direction: column;
                }}
                .stat-card {{
                    min-width: 100%;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>{city_name}招聘数据分析报告</h1>
                <p>基于{stats['total_jobs']}个职位数据的分析结果</p>
            </div>

            <div class="stats-container">
                <div class="stat-card">
                    <h3>有效薪资数据</h3>
                    <div class="stat-value">{stats['valid_count']}</div>
                </div>
                <div class="stat-card">
                    <h3>平均月薪 (千元)</h3>
                    <div class="stat-value">{stats['avg_salary']:.1f}</div>
                </div>
                <div class="stat-card">
                    <h3>最高月薪 (千元)</h3>
                    <div class="stat-value">{stats['max_salary']:.1f}</div>
                </div>
                <div class="stat-card">
                    <h3>最低月薪 (千元)</h3>
                    <div class="stat-value">{stats['min_salary']:.1f}</div>
                </div>
            </div>
    """

    # 只有有有效数据时才生成图表
    if not valid_salary_df.empty:
        # 薪资分布直方图
        salary_hist = generate_salary_histogram(valid_salary_df, city_name)
        html_content += f"""
            <div class="chart-container">
                <h2>薪资分布</h2>
                <div class="chart-img">{salary_hist}</div>
            </div>
        """

        # 经验-薪资箱线图
        exp_boxplot = generate_experience_boxplot(valid_salary_df)
        if exp_boxplot:
            html_content += f"""
                <div class="chart-container">
                    <h2>不同经验要求的薪资比较</h2>
                    <div class="chart-img">{exp_boxplot}</div>
                </div>
            """

    # 学历要求分布
    edu_pie = generate_education_pie(df)
    if edu_pie:
        html_content += f"""
            <div class="chart-container">
                <h2>学历要求分布</h2>
                <div class="chart-img">{edu_pie}</div>
            </div>
        """

    # 公司发布职位数量TOP10
    company_bar = generate_company_bar(df)
    if company_bar:
        html_content += f"""
            <div class="chart-container">
                <h2>发布职位数量最多的公司TOP10</h2>
                <div class="chart-img">{company_bar}</div>
            </div>
        """

    # 热门职位关键词
    word_table = generate_word_table(df)
    if word_table:
        html_content += f"""
            <div class="chart-container">
                <h2>热门职位关键词TOP20</h2>
                <table>
                    <tr>
                        <th>排名</th>
                        <th>关键词</th>
                        <th>出现次数</th>
                    </tr>
                    {word_table}
                </table>
            </div>
        """

    # 添加报告生成时间和页脚
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html_content += f"""
            <div class="footer">
                <p>报告生成时间: {current_time} | 数据来源: 智联招聘</p>
                <p>© 2023 招聘数据分析系统 | 本报告仅供参考</p>
            </div>
        </div>
    </body>
    </html>
    """

    return html_content


def save_and_open_report(html_content, city_name):
    """保存并打开HTML报告"""
    report_file = f"{city_name}_招聘数据分析报告.html"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    print(f"📊 已生成分析报告: {report_file}")

    # 在浏览器中打开报告
    try:
        abs_path = os.path.abspath(report_file)
        webbrowser.open('file://' + abs_path)
        print(f"🌐 在浏览器中打开报告: file://{abs_path}")
    except:
        print("⚠️ 无法自动打开浏览器，请手动打开报告文件")