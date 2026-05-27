"""
生成完整的业务数据 - 优化版 (60,000条订单)
数据时间：2022-01-01 到 2026-05-27
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
import random
import os

np.random.seed(42)
random.seed(42)

DATA_DIR = "/home/ubuntu/ai-data-assistant/data"
os.makedirs(DATA_DIR, exist_ok=True)

print("开始生成数据...")

# ===== 1. 客户表 (500条) =====
print("生成客户表...")
customers = pd.DataFrame({
    'customer_id': [f'C{i:06d}' for i in range(1, 501)],
    'name': [f'客户{i:04d}' for i in range(1, 501)],
    'region': np.random.choice(['华东', '华南', '华北', '华中', '西南', '西北', '东北'], 500),
    'city': np.random.choice(['北京', '上海', '广州', '深圳', '杭州', '南京', '成都', '武汉', '西安', '苏州', '重庆', '天津', '青岛', '长沙', '郑州'], 500),
    'category': np.random.choice(['A类', 'B类', 'C类'], 500, p=[0.2, 0.5, 0.3]),
    'register_date': [
        (datetime(2020, 1, 1) + timedelta(days=random.randint(0, 1500))).strftime('%Y-%m-%d') 
        for _ in range(500)
    ],
    'annual_revenue': np.random.exponential(500, 500).clip(50, 5000).round(2)
})
customers.to_csv(f'{DATA_DIR}/customers.csv', index=False)
print(f"  客户表: {len(customers)} 条")

# ===== 2. 产品表 (280条) =====
print("生成产品表...")
products = pd.DataFrame({
    'product_id': [f'P{i:05d}' for i in range(1, 281)],
    'product_name': [f'产品{i:03d}' for i in range(1, 281)],
    'category': np.random.choice(['电子产品', '服装', '食品', '家居', '美妆', '运动', '图书'], 280),
    'brand': np.random.choice(['品牌A', '品牌B', '品牌C', '品牌D', '品牌E'], 280),
    'unit_price': np.random.exponential(500, 280).clip(50, 5000).round(2),
    'cost': np.random.exponential(300, 280).clip(30, 3000).round(2),
    'stock': np.random.randint(0, 1000, 280),
    'supplier': np.random.choice(['供应商1', '供应商2', '供应商3', '供应商4', '供应商5'], 280)
})
products.to_csv(f'{DATA_DIR}/products.csv', index=False)
print(f"  产品表: {len(products)} 条")

# ===== 3. 订单表 (60,000条) - 使用向量化生成 =====
print("生成订单表...")
print("  (这需要约30秒，请耐心等待...)")

# 日期范围
start_date = datetime(2022, 1, 1)
end_date = datetime(2026, 5, 27)
total_days = (end_date - start_date).days + 1  # 1608天

# 生成60,000个订单，随机分配日期
num_orders = 60000

# 随机生成订单日期（日期越近权重越高）
date_weights = np.array([1 + i/100 for i in range(total_days)])
date_weights = date_weights / date_weights.sum()

random_dates = np.random.choice(total_days, size=num_orders, p=date_weights)
order_dates = [start_date + timedelta(days=int(d)) for d in random_dates]

# 随机客户和产品
customer_ids = np.random.choice(customers['customer_id'].values, num_orders)
product_ids = np.random.choice(products['product_id'].values, num_orders)

# 构建订单数据
print("  构建订单数据...")
orders_df = pd.DataFrame({
    'order_id': [f'O{i:08d}' for i in range(1, num_orders + 1)],
    'order_date': [d.strftime('%Y-%m-%d') for d in order_dates],
    'customer_id': customer_ids,
    'product_id': product_ids
})

# 添加产品信息
orders_df = orders_df.merge(products[['product_id', 'category', 'brand', 'unit_price']], on='product_id', how='left')

# 添加客户区域和城市
orders_df = orders_df.merge(customers[['customer_id', 'region', 'city']], on='customer_id', how='left')

# 数量和金额
orders_df['quantity'] = np.random.randint(1, 10, num_orders)
orders_df['discount'] = np.random.choice([1.0, 0.95, 0.9, 0.85, 0.8], size=num_orders, p=[0.5, 0.2, 0.15, 0.1, 0.05])
orders_df['amount'] = (orders_df['quantity'] * orders_df['unit_price'] * orders_df['discount']).round(2)

# 付款状态
orders_df['payment_status'] = np.random.choice(['已付款', '待付款', '已退款'], size=num_orders, p=[0.85, 0.12, 0.03])

# 订单进度 (根据付款状态和日期生成)
progress_pool = ['已下单', '已确认', '已付款', '已发货', '运输中', '已签收', '已完成']
progress_weights_pool = [[0.8, 0.2, 0, 0, 0, 0, 0],   # 刚下单
                          [0.3, 0.5, 0.2, 0, 0, 0, 0],   # 已确认
                          [0, 0.1, 0.5, 0.3, 0.1, 0, 0], # 已付款
                          [0, 0, 0.1, 0.4, 0.4, 0.1, 0], # 已发货
                          [0, 0, 0, 0.2, 0.5, 0.3, 0],   # 运输中
                          [0, 0, 0, 0, 0.2, 0.6, 0.2],   # 已签收
                          [0, 0, 0, 0, 0, 0.1, 0.9]]     # 已完成

# 随机进度
order_progress_idx = np.random.randint(0, 7, num_orders)
orders_df['order_progress'] = [progress_pool[i] for i in order_progress_idx]

# 已退款的订单状态修正
refunded_mask = orders_df['payment_status'] == '已退款'
orders_df.loc[refunded_mask, 'order_progress'] = '已退款'

# 调整近期订单倾向于早期进度
recent_mask = orders_df['order_date'] >= '2026-05-01'
for idx in orders_df[recent_mask].index:
    if random.random() < 0.7:  # 70%概率是早期进度
        orders_df.loc[idx, 'order_progress'] = np.random.choice(['已下单', '已确认', '已付款'], p=[0.4, 0.4, 0.2])

# 调整顺序
orders_df = orders_df[['order_id', 'order_date', 'customer_id', 'region', 'city', 
                        'product_id', 'category', 'brand', 'quantity', 'unit_price', 
                        'discount', 'amount', 'payment_status', 'order_progress']]

orders_df.to_csv(f'{DATA_DIR}/orders.csv', index=False)
print(f"  订单表: {len(orders_df)} 条 (含订单进度)")
print(f"  数据日期: {orders_df['order_date'].min()} 到 {orders_df['order_date'].max()}")
print(f"  今日({datetime.now().strftime('%Y-%m-%d')})订单: {len(orders_df[orders_df['order_date'] == datetime.now().strftime('%Y-%m-%d')])}")

# ===== 4. 回款表 (70,000条) =====
print("生成回款表...")
num_payments = 70000

payment_dates = np.random.choice(total_days, size=num_payments, p=date_weights)
payment_date_list = [start_date + timedelta(days=int(d)) for d in payment_dates]

payments_df = pd.DataFrame({
    'payment_id': [f'PAY{i:08d}' for i in range(1, num_payments + 1)],
    'order_id': np.random.choice(orders_df['order_id'].values, num_payments),
    'customer_id': np.random.choice(customers['customer_id'].values, num_payments),
    'region': np.random.choice(['华东', '华南', '华北', '华中', '西南', '西北', '东北'], num_payments),
    'payment_date': [d.strftime('%Y-%m-%d') for d in payment_date_list],
    'payment_amount': np.random.exponential(5000, num_payments).clip(100, 50000).round(2),
    'payment_type': np.random.choice(['银行转账', '承兑汇票', '现金'], num_payments),
    'payment_status': np.random.choice(['已回款', '待回款'], num_payments, p=[0.9, 0.1]),
    'collector': [f'收款员{np.random.randint(1, 11):02d}' for _ in range(num_payments)]
})
payments_df.to_csv(f'{DATA_DIR}/payments.csv', index=False)
print(f"  回款表: {len(payments_df)} 条")

# ===== 5. 库存表 (1,500条) =====
print("生成库存表...")
inventory_data = []
for month_offset in range(52):
    month_date = datetime(2022, 1, 1) + relativedelta(months=month_offset)
    month_str = month_date.strftime('%Y-%m')
    
    for _ in range(30):
        product = products.sample(1).iloc[0]
        opening = random.randint(100, 2000)
        receipt = random.randint(50, 500)
        delivery = random.randint(50, 400)
        closing = opening + receipt - delivery
        
        inventory_data.append({
            'month': month_str,
            'product_id': product['product_id'],
            'product_name': product['product_name'],
            'category': product['category'],
            'warehouse': np.random.choice(['北京仓', '上海仓', '广州仓', '成都仓']),
            'opening_stock': opening,
            'receipt': receipt,
            'delivery': delivery,
            'closing_stock': closing,
            'stock_status': '预警' if closing < 200 else '正常'
        })

inventory_df = pd.DataFrame(inventory_data)
inventory_df.to_csv(f'{DATA_DIR}/inventory.csv', index=False)
print(f"  库存表: {len(inventory_df)} 条")

# ===== 6. 返利表 (500条) =====
print("生成返利表...")
rebates_data = []
for i in range(500):
    customer = customers.sample(1).iloc[0]
    annual_purchase = round(np.random.exponential(500, 1)[0], 2)
    
    if customer['category'] == 'A类':
        rebate_rate = np.random.choice([0.05, 0.06, 0.07, 0.08])
    elif customer['category'] == 'B类':
        rebate_rate = np.random.choice([0.03, 0.04, 0.05])
    else:
        rebate_rate = np.random.choice([0.01, 0.02, 0.03])
    
    rebates_data.append({
        'rebate_id': f'REB{i+1:06d}',
        'customer_id': customer['customer_id'],
        'region': customer['region'],
        'year': np.random.randint(2022, 2027),
        'annual_purchase': annual_purchase,
        'rebate_rate': rebate_rate,
        'rebate_amount': round(annual_purchase * rebate_rate, 2),
        'rebate_status': np.random.choice(['已发放', '待发放', '已使用'], p=[0.6, 0.3, 0.1]),
        'expire_date': f'{np.random.randint(2026, 2030)}-12-31'
    })

rebates_df = pd.DataFrame(rebates_data)
rebates_df.to_csv(f'{DATA_DIR}/rebates.csv', index=False)
print(f"  返利表: {len(rebates_df)} 条")

# ===== 7. 工单表 (1,000条) =====
print("生成工单表...")
tickets_data = []
for i in range(1000):
    customer = customers.sample(1).iloc[0]
    create_date = start_date + timedelta(days=random.randint(0, total_days))
    order_id = orders_df[orders_df['customer_id'] == customer['customer_id']].sample(1)['order_id'].values
    
    tickets_data.append({
        'ticket_id': f'TKT{i+1:06d}',
        'create_date': create_date.strftime('%Y-%m-%d'),
        'customer_id': customer['customer_id'],
        'region': customer['region'],
        'type': np.random.choice(['物流问题', '产品质量', '退换货', '发票问题', '价格咨询', '其他']),
        'status': np.random.choice(['待处理', '处理中', '已解决', '已关闭'], p=[0.1, 0.2, 0.5, 0.2]),
        'priority': np.random.choice(['高', '中', '低'], p=[0.2, 0.5, 0.3]),
        'response_time': round(np.random.exponential(4, 1)[0], 1),
        'resolve_time': round(np.random.exponential(24, 1)[0], 1),
        'satisfaction': np.random.choice(['满意', '基本满意', '不满意', '未评价'], p=[0.5, 0.3, 0.1, 0.1]),
        'order_id': order_id[0] if len(order_id) > 0 else '',
        'handler': f'处理员{np.random.randint(1, 11):02d}'
    })

tickets_df = pd.DataFrame(tickets_data)
tickets_df.to_csv(f'{DATA_DIR}/support_tickets.csv', index=False)
print(f"  工单表: {len(tickets_df)} 条")

# ===== 8. 销售目标表 =====
print("生成销售目标表...")
targets_data = []
for year in [2024, 2025, 2026]:
    for month in range(1, 13):
        if year == 2026 and month > 5:
            continue
        for region in ['华东', '华南', '华北', '华中', '西南', '西北', '东北']:
            target = random.randint(200, 1000)
            actual = target * random.uniform(0.6, 1.3)
            
            targets_data.append({
                'target_id': f'TGT{year}{month:02d}{region}',
                'year': year,
                'month': month,
                'region': region,
                'target_amount': target,
                'actual_amount': round(actual, 2),
                'completion_rate': round(actual / target * 100, 1)
            })

targets_df = pd.DataFrame(targets_data)
targets_df.to_csv(f'{DATA_DIR}/sales_targets.csv', index=False)
print(f"  目标表: {len(targets_df)} 条")

print("\n✅ 数据生成完成！")
print(f"数据时间范围: 2022-01-01 到 2026-05-27")
print(f"总订单数: {len(orders_df)} 条 (含订单进度)")
print(f"今日订单: {len(orders_df[orders_df['order_date'] == datetime.now().strftime('%Y-%m-%d')])} 条")