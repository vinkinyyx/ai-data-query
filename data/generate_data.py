"""
生成真实感业务数据用于AI数据分析助手测试
模拟场景：零售公司2022-2025年销售数据
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

DATA_DIR = "/home/ubuntu/ai-data-assistant/data"

# ========== 1. 客户表 (customers) ==========
n_customers = 500
regions = ['华东', '华南', '华北', '华中', '西南', '西北', '东北']
cities = {
    '华东': ['上海', '杭州', '南京', '苏州', '宁波', '无锡'],
    '华南': ['广州', '深圳', '东莞', '佛山', '厦门', '福州'],
    '华北': ['北京', '天津', '青岛', '济南', '石家庄'],
    '华中': ['武汉', '长沙', '郑州', '南昌', '合肥'],
    '西南': ['成都', '重庆', '昆明', '贵阳', '拉萨'],
    '西北': ['西安', '兰州', '乌鲁木齐', '银川', '西宁'],
    '东北': ['沈阳', '大连', '哈尔滨', '长春', '吉林']
}

customers = []
for i in range(n_customers):
    region = random.choice(regions)
    city = random.choice(cities[region])
    customers.append({
        'customer_id': f'C{str(i+1).zfill(6)}',
        'name': f'客户{str(i+1).zfill(4)}',
        'region': region,
        'city': city,
        'category': random.choice(['A类', 'B类', 'C类']),  # 客户等级
        'register_date': (datetime(2020, 1, 1) + timedelta(days=random.randint(0, 1825))).strftime('%Y-%m-%d'),
        'annual_revenue': round(random.uniform(10, 500), 2),  # 年收入(万)
    })
df_customers = pd.DataFrame(customers)
df_customers.to_csv(f'{DATA_DIR}/customers.csv', index=False, encoding='utf-8-sig')
print(f"✓ customers.csv: {len(df_customers)} 行, {df_customers.columns.tolist()}")

# ========== 2. 产品表 (products) ==========
categories = ['电子产品', '服装', '食品', '家居', '美妆', '运动', '图书']
brands = {
    '电子产品': ['华为', '小米', '苹果', '三星', '戴尔', '联想'],
    '服装': ['优衣库', 'Nike', 'Adidas', '海澜之家', '森马'],
    '食品': ['蒙牛', '伊利', '农夫山泉', '康师傅', '三只松鼠'],
    '家居': ['宜家', '全友', '顾家', '喜临门', '索菲亚'],
    '美妆': ['完美日记', '花西子', '兰蔻', '雅诗兰黛', '珀莱雅'],
    '运动': ['小米', 'Keep', '迪卡侬', '探路者', '安踏'],
    '图书': ['中信', '机械工业', '人民文学', '商务印书馆']
}

products = []
product_id = 1
for cat in categories:
    for brand in brands[cat]:
        for j in range(8):  # 每个品类每个品牌8个产品
            price = round(random.uniform(20, 2000), 2)
            products.append({
                'product_id': f'P{str(product_id).zfill(5)}',
                'product_name': f'{brand}{cat[:2]}{random.choice(["Pro", "Plus", "标准版", "豪华版", "mini", ""])}',
                'category': cat,
                'brand': brand,
                'unit_price': price,
                'cost': round(price * random.uniform(0.4, 0.7), 2),  # 成本价
                'stock': random.randint(50, 2000),
                'supplier': f'供应商{random.randint(1, 30)}',
            })
            product_id += 1
df_products = pd.DataFrame(products)
df_products.to_csv(f'{DATA_DIR}/products.csv', index=False, encoding='utf-8-sig')
print(f"✓ products.csv: {len(df_products)} 行")

# ========== 3. 订单表 (orders) ==========
# 生成2022-2025年订单数据
start_date = datetime(2022, 1, 1)
end_date = datetime(2025, 3, 31)
dates = pd.date_range(start_date, end_date, freq='D')

orders = []
order_id = 1
# 每天订单量：工作日多，周末少，有季节性波动
for date in dates:
    is_weekend = date.weekday() >= 5
    base_orders = random.randint(30, 80) if not is_weekend else random.randint(10, 30)
    # 季节性调整：年末(11-12月)旺季 +30%，年初(1-2月)淡季 -20%
    month = date.month
    if month in [11, 12]:
        base_orders = int(base_orders * 1.3)
    elif month in [1, 2]:
        base_orders = int(base_orders * 0.8)
    
    for _ in range(base_orders):
        customer = df_customers.sample(1).iloc[0]
        product = df_products.sample(1).iloc[0]
        quantity = random.randint(1, 5)
        discount = random.choice([0, 0.05, 0.1, 0.15, 0.2])  # 折扣率
        amount = round(product['unit_price'] * quantity * (1 - discount), 2)
        
        # 随机付款状态
        payment_status = random.choices(
            ['已付款', '已付款', '已付款', '待付款', '已退款'],
            weights=[60, 20, 10, 8, 2]
        )[0]
        
        orders.append({
            'order_id': f'O{str(order_id).zfill(8)}',
            'order_date': date.strftime('%Y-%m-%d'),
            'customer_id': customer['customer_id'],
            'region': customer['region'],
            'city': customer['city'],
            'product_id': product['product_id'],
            'category': product['category'],
            'brand': product['brand'],
            'quantity': quantity,
            'unit_price': product['unit_price'],
            'discount': f'{int(discount*100)}%' if discount > 0 else '0%',
            'amount': amount,
            'payment_status': payment_status,
        })
        order_id += 1

df_orders = pd.DataFrame(orders)
df_orders.to_csv(f'{DATA_DIR}/orders.csv', index=False, encoding='utf-8-sig')
print(f"✓ orders.csv: {len(df_orders)} 行, 数据覆盖 {df_orders['order_date'].min()} 至 {df_orders['order_date'].max()}")

# ========== 4. 客服工单表 (support_tickets) ==========
ticket_status = ['待处理', '处理中', '已解决', '已关闭']
ticket_types = ['物流问题', '产品质量', '退换货', '发票问题', '价格咨询', '其他']

support = []
for _ in range(800):
    date = random.choice(dates)
    customer = df_customers.sample(1).iloc[0]
    support.append({
        'ticket_id': f'T{str(random.randint(10000, 99999))}',
        'create_date': date.strftime('%Y-%m-%d'),
        'customer_id': customer['customer_id'],
        'region': customer['region'],
        'type': random.choice(ticket_types),
        'status': random.choice(ticket_status),
        'priority': random.choice(['高', '中', '低']),
        'response_time': random.randint(1, 48),  # 响应时间(小时)
        'resolve_time': random.randint(2, 120),  # 解决时间(小时)
    })
df_support = pd.DataFrame(support)
df_support.to_csv(f'{DATA_DIR}/support_tickets.csv', index=False, encoding='utf-8-sig')
print(f"✓ support_tickets.csv: {len(df_support)} 行")

# ========== 5. 库存表 (inventory) ==========
inventory = []
for _, product in df_products.iterrows():
    # 模拟库存波动
    base_stock = product['stock']
    for month in range(1, 13):
        inventory.append({
            'month': f'2025-{str(month).zfill(2)}',
            'product_id': product['product_id'],
            'category': product['category'],
            'opening_stock': base_stock + random.randint(-200, 200),
            'receipts': random.randint(100, 500),
            'sales': random.randint(80, 400),
            'closing_stock': base_stock + random.randint(-300, 300),
        })
        base_stock = base_stock + random.randint(-100, 100)

df_inventory = pd.DataFrame(inventory)
df_inventory.to_csv(f'{DATA_DIR}/inventory.csv', index=False, encoding='utf-8-sig')
print(f"✓ inventory.csv: {len(df_inventory)} 行")

# ========== 6. 员工表 (employees) ==========
departments = ['销售部', '市场部', '技术部', '财务部', '人力资源', '物流部', '客服部']
positions = ['总监', '经理', '主管', '专员']

employees = []
for dept in departments:
    for i in range(random.randint(15, 40)):
        employees.append({
            'employee_id': f'E{str(len(employees)+1).zfill(4)}',
            'name': f'员工{str(len(employees)+1).zfill(4)}',
            'department': dept,
            'position': random.choice(positions),
            'hire_date': (datetime(2018, 1, 1) + timedelta(days=random.randint(0, 2555))).strftime('%Y-%m-%d'),
            'salary': round(random.uniform(5000, 50000), 0),
            'performance_score': round(random.uniform(2.0, 5.0), 1),
        })
df_employees = pd.DataFrame(employees)
df_employees.to_csv(f'{DATA_DIR}/employees.csv', index=False, encoding='utf-8-sig')
print(f"✓ employees.csv: {len(df_employees)} 行")

# ========== 数据汇总统计 ==========
print("\n" + "="*50)
print("数据文件生成完成!")
print("="*50)
print(f"\n📁 数据目录: {DATA_DIR}")
print(f"\n📊 数据概览:")
print(f"  - 客户数: {len(df_customers)}")
print(f"  - 产品数: {len(df_products)}")
print(f"  - 订单数: {len(df_orders)} (2022-2025年)")
print(f"  - 客服工单: {len(df_support)}")
print(f"  - 库存记录: {len(df_inventory)}")
print(f"  - 员工数: {len(df_employees)}")

# 生成数据字典
print(f"\n📖 Schema定义 (用于SQL生成):")
schemas = {
    'customers': df_customers.columns.tolist(),
    'products': ['product_id', 'product_name', 'category', 'brand', 'unit_price', 'cost', 'stock', 'supplier'],
    'orders': df_orders.columns.tolist(),
    'support_tickets': df_support.columns.tolist(),
    'inventory': df_inventory.columns.tolist(),
    'employees': df_employees.columns.tolist(),
}
for table, cols in schemas.items():
    print(f"\n  [{table}]")
    for c in cols:
        print(f"    - {c}")

# 保存Schema
import json
with open(f'{DATA_DIR}/schema.json', 'w', encoding='utf-8') as f:
    json.dump(schemas, f, ensure_ascii=False, indent=2)
print(f"\n✓ schema.json 已保存")
