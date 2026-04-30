import pandas as pd
import re
import numpy as np
import pymysql
from sqlalchemy import create_engine
from pymysql.err import OperationalError, ProgrammingError

# ===================== 数据库配置（按需修改） =====================
DB_CONFIG = {
    'host': 'localhost',      # 数据库地址（本地填localhost，远程填IP）
    'port': 3306,             # MySQL默认端口
    'user': 'root',           # 数据库用户名
    'password': 'Aa123456',     # MySQL密码
    'database': 'gdrc_db',    # 要创建/使用的数据库名
    'charset': 'utf8mb4'      # 支持中文/特殊字符，避免乱码
}

# 若使用SQLite（无需安装MySQL），取消下面注释并注释上方MySQL配置
# DB_URL = 'sqlite:///gdrc_jobs.db'

# ===================== 1. 读取原始数据（增强编码兼容） =====================
try:
    df = pd.read_csv('广东人才网招聘信息.csv', encoding='utf-8-sig')
except UnicodeDecodeError:
    df = pd.read_csv('广东人才网招聘信息.csv', encoding='gbk')
except FileNotFoundError:
    raise FileNotFoundError("未找到文件：广东人才网招聘信息.csv，请确认文件路径正确！")
except Exception as e:
    raise Exception(f"读取数据失败：{e}")

print(f"原始数据总行数：{len(df)}")
print(f"原始数据列名：{df.columns.tolist()}\n")

# ===================== 2. 初始化清洗后的数据框 =====================
df_clean = df.drop(columns=['链接'], errors='ignore').copy()  # errors='ignore'兼容无“链接”列的情况

# ===================== 3. 核心字段清洗与新增 =====================
#### 3.1 薪资深度清洗（拆分为5个字段）
def parse_salary(salary_str):
    """
    薪资解析：处理所有可能格式，输出细分字段
    支持格式：面议、10K-15K/月、8K-12K/年、20K以上/月、5K以下/月
    """
    if pd.isna(salary_str) or salary_str.strip() == '':
        return pd.Series([None, None, None, None, '未知'])

    salary = salary_str.strip()
    # 处理“面议”
    if '面议' in salary:
        return pd.Series([None, None, None, '面议', '固定/面议'])
    # 处理“XK以上/单位”或“XK以下/单位”
    elif '以上' in salary or '以下' in salary:
        match = re.search(r'(\d+(?:\.\d+)?)K([上下])/([年月])', salary)
        if match:
            val = float(match.group(1))
            direction = match.group(2)
            unit = match.group(3)
            min_sal = val if direction == '下' else None
            max_sal = val if direction == '上' else None
            sal_type = '上限薪资' if direction == '上' else '下限薪资'
            return pd.Series([min_sal, max_sal, unit, sal_type, '固定/面议'])
    # 处理“XK-YK/单位”（主流格式）
    elif '-' in salary:
        match = re.search(r'(\d+(?:\.\d+)?)K-(\d+(?:\.\d+)?)K/([年月])', salary)
        if match:
            min_sal = float(match.group(1))
            max_sal = float(match.group(2))
            unit = match.group(3)
            sal_type = '区间薪资'
            return pd.Series([min_sal, max_sal, unit, sal_type, '固定/面议'])
    # 其他未匹配格式
    return pd.Series([None, None, None, '异常格式', '未知'])

# 新增薪资细分字段
salary_cols = df_clean['薪资'].apply(parse_salary)
salary_cols.columns = ['薪资下限_K', '薪资上限_K', '薪资单位', '薪资类型', '薪酬模式']
df_clean = pd.concat([df_clean, salary_cols], axis=1).drop(columns=['薪资'])

#3.2 新增“职位地点”字段（从“职位名称”提取）
def extract_location(job_title):
    """从职位名称提取地点，如“数据治理工程师[广东/深圳]”→“广东-深圳”"""
    if pd.isna(job_title):
        return None
    match = re.search(r'\[(.*?)\]', str(job_title))
    if match:
        return match.group(1).replace('/', '-')  # 统一格式为“省份-城市”
    return '未知'

df_clean['职位地点'] = df_clean['职位名称'].apply(extract_location)

#### 3.3 经验要求分级
experience_map = {
    '经验不限': '无要求',
    '应届生': '应届生',
    '1年以下': '初级（1年以内）',
    '1-3年': '初级（1-3年）',
    '3-5年': '中级（3-5年）',
    '5-10年': '高级（5-10年）',
    '10年以上': '资深（10年以上）'
}
df_clean['经验分级'] = df_clean['经验要求'].map(experience_map).fillna('未知')

#3.4 学历要求分级
education_map = {
    '初中': '低学历',
    '高中': '低学历',
    '中技': '低学历',
    '中专': '低学历',
    '大专': '大专',
    '本科': '本科',
    '硕士': '硕士及以上',
    '博士': '硕士及以上',
    '博后': '硕士及以上'
}
df_clean['学历层级'] = df_clean['学历要求'].map(education_map).fillna('未知')

#3.5 公司行业与规模拆分
def split_company_info(info):
    """拆分“服务业 | 500-999人”为“公司行业”和“公司规模”"""
    if pd.isna(info):
        return pd.Series([None, None])
    info_str = str(info).strip()
    if ' | ' in info_str:
        industry, scale = info_str.split(' | ', 1)
        return pd.Series([industry, scale])
    return pd.Series([info_str, '未知'])

company_cols = df_clean['公司行业及规模'].apply(split_company_info)
company_cols.columns = ['公司行业', '公司规模']
df_clean = pd.concat([df_clean, company_cols], axis=1).drop(columns=['公司行业及规模'])

# 3.6 新增“HR是否主管”字段
df_clean['HR是否主管'] = df_clean['HR职位'].str.contains('主管|经理|总监', na=False).map({True: '是', False: '否'})

# ===================== 4. 缺失值与异常值处理 =====================
# 4.1 填充关键字段缺失值
fill_rules = {
    '职位地点': '未知',
    '公司行业': '未知行业',
    '公司规模': '未知规模',
    '经验分级': '未知',
    '学历层级': '未知',
    'HR是否主管': '否'
}
df_clean = df_clean.fillna(fill_rules)

# 4.2 处理薪资字段异常值（下限>上限时交换）
mask = df_clean['薪资下限_K'].notna() & df_clean['薪资上限_K'].notna() & (
            df_clean['薪资下限_K'] > df_clean['薪资上限_K'])
df_clean.loc[mask, ['薪资下限_K', '薪资上限_K']] = df_clean.loc[mask, ['薪资上限_K', '薪资下限_K']].values

# ===================== 5. 调整列顺序 =====================
final_columns = [
    # 基础信息
    '职位ID', '职位名称', '职位地点',
    # 薪资信息
    '薪资下限_K', '薪资上限_K', '薪资单位', '薪资类型', '薪酬模式',
    # 筛选信息
    '经验要求', '经验分级', '学历要求', '学历层级',
    # 公司信息
    '公司名称', '公司行业', '公司规模',
    # HR信息
    'HR姓名', 'HR职位', 'HR是否主管'
]
# 兼容字段缺失的情况（避免KeyError）
final_columns = [col for col in final_columns if col in df_clean.columns]
df_clean = df_clean[final_columns]

# ===================== 6. 清洗结果验证 =====================
print("=" * 80)
print("清洗后数据概览：")
print(f"清洗后总行数：{len(df_clean)}（无数据丢失）")
print(f"清洗后列数：{len(df_clean.columns)}（新增6个字段）")
print(f"\n清洗后列名：\n{df_clean.columns.tolist()}")
print(f"\n薪资类型分布：\n{df_clean['薪资类型'].value_counts()}")
print(f"\n职位地点分布：\n{df_clean['职位地点'].value_counts()}")
print(f"\n公司行业Top5：\n{df_clean['公司行业'].value_counts().head(5)}")

# ===================== 7. 保存清洗后的数据（CSV） =====================
output_path = '广东人才网清洗后数据.csv'
df_clean.to_csv(output_path, index=False, encoding='utf-8-sig')
print(f"\n深度清洗完成！CSV文件保存至：{output_path}")

# ===================== 8. 数据库操作（创建表 + 写入数据） =====================
def init_mysql_database():
    """初始化MySQL：创建数据库和表（不存在则创建）"""
    # 1. 连接MySQL服务器（不指定数据库）
    try:
        conn = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            charset=DB_CONFIG['charset'],
            connect_timeout=10
        )
        cursor = conn.cursor()

        # 2. 创建数据库
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET {DB_CONFIG['charset']}")
        print(f"\n数据库「{DB_CONFIG['database']}」已创建/已存在")

        # 3. 切换到目标数据库
        conn.select_db(DB_CONFIG['database'])

        # 4. 创建招聘信息表（字段匹配清洗后的数据）
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS gdrc_jobs (
            id INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
            position_id VARCHAR(50) COMMENT '职位ID',
            position_name VARCHAR(255) COMMENT '职位名称',
            position_location VARCHAR(100) COMMENT '职位地点',
            salary_min FLOAT COMMENT '薪资下限（K）',
            salary_max FLOAT COMMENT '薪资上限（K）',
            salary_unit VARCHAR(10) COMMENT '薪资单位（年/月）',
            salary_type VARCHAR(20) COMMENT '薪资类型（面议/区间薪资等）',
            salary_mode VARCHAR(20) COMMENT '薪酬模式',
            experience_requirement VARCHAR(20) COMMENT '经验要求',
            experience_level VARCHAR(20) COMMENT '经验分级',
            education_requirement VARCHAR(20) COMMENT '学历要求',
            education_level VARCHAR(20) COMMENT '学历层级',
            company_name VARCHAR(255) COMMENT '公司名称',
            company_industry VARCHAR(100) COMMENT '公司行业',
            company_scale VARCHAR(50) COMMENT '公司规模',
            hr_name VARCHAR(50) COMMENT 'HR姓名',
            hr_position VARCHAR(50) COMMENT 'HR职位',
            hr_is_manager VARCHAR(10) COMMENT 'HR是否主管',
            create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '数据写入时间'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='广东人才网招聘信息表';
        """
        cursor.execute(create_table_sql)
        conn.commit()
        print(f"数据表「gdrc_jobs」已创建/已存在")

    except OperationalError as e:
        raise Exception(f"MySQL连接失败：{e}（请检查账号/密码/端口是否正确）")
    except ProgrammingError as e:
        raise Exception(f"SQL执行失败：{e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

def write_to_database(df_data):
    """将清洗后的数据写入数据库"""
    try:
        # 初始化数据库（建库+建表）
        init_mysql_database()

        # 方式1：MySQL（推荐）
        engine = create_engine(
            f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}?charset={DB_CONFIG['charset']}",
            pool_pre_ping=True  # 检查连接有效性
        )

        # 方式2：SQLite（无需安装MySQL，注释上方MySQL引擎，启用下面这行）
        # engine = create_engine(DB_URL)

        # 重命名DataFrame列名匹配数据库字段（便于维护）
        column_mapping = {
            '职位ID': 'position_id',
            '职位名称': 'position_name',
            '职位地点': 'position_location',
            '薪资下限_K': 'salary_min',
            '薪资上限_K': 'salary_max',
            '薪资单位': 'salary_unit',
            '薪资类型': 'salary_type',
            '薪酬模式': 'salary_mode',
            '经验要求': 'experience_requirement',
            '经验分级': 'experience_level',
            '学历要求': 'education_requirement',
            '学历层级': 'education_level',
            '公司名称': 'company_name',
            '公司行业': 'company_industry',
            '公司规模': 'company_scale',
            'HR姓名': 'hr_name',
            'HR职位': 'hr_position',
            'HR是否主管': 'hr_is_manager'
        }
        # 只保留存在的列
        column_mapping = {k: v for k, v in column_mapping.items() if k in df_data.columns}
        df_renamed = df_data.rename(columns=column_mapping)

        # 写入数据库（replace=覆盖，append=追加，ignore=跳过）
        df_renamed.to_sql(
            name='gdrc_jobs',  # 表名
            con=engine,        # 数据库引擎
            if_exists='replace',  # 首次运行用replace，后续可改为append
            index=False,       # 不写入DataFrame索引
            chunksize=500      # 分批插入，避免大数据量超时
        )

        # 验证写入结果
        with engine.connect() as conn:
            count = pd.read_sql("SELECT COUNT(*) FROM gdrc_jobs", conn).iloc[0, 0]
        print(f"成功将 {len(df_data)} 条数据写入数据库，表中现有 {count} 条记录")

    except Exception as e:
        raise Exception(f"写入数据库失败：{e}")

# 执行数据库写入
if __name__ == "__main__":
    try:
        write_to_database(df_clean)
    except Exception as e:
        print(f"\n数据库操作失败：{e}")