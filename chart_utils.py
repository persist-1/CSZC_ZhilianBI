import pandas as pd
from collections import Counter
import re

def clean_salary_for_analysis(salary_str):
    """清理薪资数据用于分析"""
    if not salary_str or salary_str == '面议':
        return None
    
    # 提取数字（包括小数）
    numbers = re.findall(r'\d+(?:\.\d+)?', salary_str)
    if len(numbers) >= 2:
        # 取平均值
        avg_salary = (float(numbers[0]) + float(numbers[1])) / 2
        if '万' in salary_str:
            # 万元转换为千元
            avg_salary = avg_salary * 10
        elif '元' in salary_str:
            # 元转换为千元
            avg_salary = avg_salary / 1000
        return avg_salary
    elif len(numbers) == 1:
        salary = float(numbers[0])
        if '万' in salary_str:
            # 万元转换为千元
            salary = salary * 10
        elif '元' in salary_str:
            # 元转换为千元
            salary = salary / 1000
        return salary
    return None

def generate_charts_data(df):
    """生成图表数据"""
    charts_data = {}
    
    # 1. 薪资分布
    df['salary_clean'] = df['job_sal'].apply(clean_salary_for_analysis)
    salary_data = df['salary_clean'].dropna()
    
    if len(salary_data) > 0:
        # 薪资区间统计
        salary_ranges = ['0-5K', '5-10K', '10-15K', '15-20K', '20-30K', '30K+']
        salary_counts = [0] * 6
        
        for salary in salary_data:
            if salary < 5:
                salary_counts[0] += 1
            elif salary < 10:
                salary_counts[1] += 1
            elif salary < 15:
                salary_counts[2] += 1
            elif salary < 20:
                salary_counts[3] += 1
            elif salary < 30:
                salary_counts[4] += 1
            else:
                salary_counts[5] += 1
        
        charts_data['salary_distribution'] = {
            'labels': salary_ranges,
            'data': salary_counts
        }
    
    # 2. 经验要求分布
    exp_counts = df['job_exp'].value_counts().head(10)
    charts_data['experience_distribution'] = {
        'labels': exp_counts.index.tolist(),
        'data': exp_counts.values.tolist()
    }
    
    # 3. 学历要求分布
    edu_counts = df['job_edu'].value_counts().head(10)
    charts_data['education_distribution'] = {
        'labels': edu_counts.index.tolist(),
        'data': edu_counts.values.tolist()
    }
    
    # 4. 城市分布
    loc_counts = df['job_loc'].value_counts().head(10)
    charts_data['city_distribution'] = {
        'labels': loc_counts.index.tolist(),
        'data': loc_counts.values.tolist()
    }
    
    # 5. 热门职位关键词
    # 提取职位关键词
    job_keywords = []
    for job_name in df['job_name']:
        if pd.notna(job_name):
            # 提取常见职位关键词
            keywords = re.findall(r'[\u4e00-\u9fa5]+', str(job_name))
            for keyword in keywords:
                if len(keyword) >= 2:  # 只保留长度>=2的关键词
                    job_keywords.append(keyword)
    
    if job_keywords:
        keyword_counts = Counter(job_keywords).most_common(20)
        charts_data['top_jobs'] = {
            'labels': [item[0] for item in keyword_counts],
            'data': [item[1] for item in keyword_counts]
        }
    else:
        charts_data['top_jobs'] = {
            'labels': [],
            'data': []
        }
    
    # 6. 热门公司
    # 过滤掉空值和无效公司名
    valid_companies = df['company_name'].dropna()
    valid_companies = valid_companies[valid_companies.str.strip() != '']
    
    if len(valid_companies) > 0:
        company_counts = valid_companies.value_counts().head(10)
        charts_data['popular_companies'] = {
            'labels': company_counts.index.tolist(),
            'data': company_counts.values.tolist()
        }
    else:
        charts_data['popular_companies'] = {
            'labels': [],
            'data': []
        }
    
    # 7. 公司类型分布
    company_type_counts = df['company_type'].value_counts().head(10)
    charts_data['company_type_distribution'] = {
        'labels': company_type_counts.index.tolist(),
        'data': company_type_counts.values.tolist()
    }
    
    # 8. 公司规模分布
    company_size_counts = df['company_size'].value_counts().head(10)
    charts_data['company_size_distribution'] = {
        'labels': company_size_counts.index.tolist(),
        'data': company_size_counts.values.tolist()
    }
    
    # 9. 主营业务分布
    company_main_counts = df['company_main'].value_counts().head(10)
    charts_data['company_main_distribution'] = {
        'labels': company_main_counts.index.tolist(),
        'data': company_main_counts.values.tolist()
    }
    
    return charts_data

def generate_summary_stats(df):
    """生成汇总统计"""
    stats = {
        'total_jobs': len(df),
        'unique_companies': df['company_name'].nunique(),
        'unique_positions': df['job_name'].nunique(),
        'unique_locations': df['job_loc'].nunique()
    }
    
    # 薪资统计
    df['salary_clean'] = df['job_sal'].apply(clean_salary_for_analysis)
    salary_data = df['salary_clean'].dropna()
    
    if len(salary_data) > 0:
        stats['avg_salary'] = round(salary_data.mean(), 1)
        stats['median_salary'] = round(salary_data.median(), 1)
        stats['max_salary'] = round(salary_data.max(), 1)
        stats['min_salary'] = round(salary_data.min(), 1)
    else:
        stats['avg_salary'] = 0
        stats['median_salary'] = 0
        stats['max_salary'] = 0
        stats['min_salary'] = 0
    
    return stats