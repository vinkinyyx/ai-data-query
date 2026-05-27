"""
生成更丰富的业务数据：回款、库存、返利、工单等
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

DATA_DIR = "/home/ubuntu/ai-data-assistant/data"

# 读取现有订单数据
df_orders = pd.read_csv(f'{DATA_DIR}/orders.csv')
df_customers = pd.read_csv(f'{DATA_DIR}/customers.csv')
df_products = pd.read_csv(f'{DATA_DIR}/products.csv')

# ========== 1. 回款表 (payments) ==========
payments = []
for _, order in df_orders[df_orders['payment_status'] == '已付款'].iterrows():
    num_payments = random.choice([1, 1, 2])
    order_date = datetime.strptime(order['order_date'], '%Y-%m-%d')
    sum_ratio = 0
    
    for i in range(num_payments):
        days_offset = random.randint(5, 30) * (i + 1)
        payment_date = order_date + timedelta(days=days_offset)
        
        if i == 0:
            sum_ratio = random.uniform(0.5, 0.8)
            ratio = sum_ratio
        elif i == num_payments - 1:
            ratio = 1 - sum_ratio
        else:
            ratio = random.uniform(0.2, 0.3)
            sum_ratio += ratio
        
        payment_amount = round(order['amount'] * ratio, 2)
        
        payments.append({
            'payment_id': f'PAY{str(len(payments)+1).zfill(8)}',
            'order_id': order['order_id'],
            'customer_id': order['customer_id'],
            'region': order['region'],
            'payment_date': payment_date.strftime('%Y-%m-%d'),
            'payment_amount': payment_amount,
            'payment_type': random.choice(['银行转账', '承兑汇票', '现金']),
            'payment_status': '已回款' if payment_date <= datetime.now() else '待回款',
            'collector': f'收款员{random.randint(1, 10)}',
        })

# 待付款订单的回款
for _, order in df_orders[df_orders['payment_status'] == '待付款'].sample(frac=0.3).iterrows():
    order_date = datetime.strptime(order['order_date'], '%Y-%m-%d')
    payment_date = order_date + timedelta(days=random.randint(30, 90))
    payments.append({
        'payment_id': f'PAY{str(len(payments)+1).zfill(8)}',
        'order_id': order['order_id'],
        'customer_id': order['customer_id'],
        'region': order['region'],
        'payment_date': payment_date.strftime('%Y-%m-%d'),
        'payment_amount': order['amount'],
        'payment_type': random.choice(['银行转账', '承兑汇票']),
        'payment_status': '待回款',
        'collector': f'收款员{random.randint(1, 10)}',
    })

df_payments = pd.DataFrame(payments)
df_payments.to_csv(f'{DATA_DIR}/payments.csv', index=False, encoding='utf-8-sig')
print(f"✓ payments.csv: {len(df_payments)} 行")

# ========== 2. 返利表 (rebates) ==========
rebates = []
for _, customer in df_customers.iterrows():
    annual_amount = random.uniform(50, 500)
    if annual_amount >= 400:
        rebate_rate = 0.05
    elif annual_amount >= 300:
        rebate_rate = 0.04
    elif annual_amount >= 200:
        rebate_rate = 0.03
    elif annual_amount >= 100:
        rebate_rate = 0.02
    else:
        rebate_rate = 0.01
    
    rebates.append({
        'rebate_id': f'REB{str(len(rebates)+1).zfill(6)}',
        'customer_id': customer['customer_id'],
        'region': customer['region'],
        'year': random.choice([2023, 2024, 2025]),
        'annual_purchase': round(annual_amount, 2),
        'rebate_rate': f'{int(rebate_rate*100)}%',
        'rebate_amount': round(annual_amount * rebate_rate, 2),
        'rebate_status': random.choice(['已发放', '待发放', '已使用']),
        'expire_date': '2026-12-31',
    })

df_rebates = pd.DataFrame(rebates)
df_rebates.to_csv(f'{DATA_DIR}/rebates.csv', index=False, encoding='utf-8-sig')
print(f"✓ rebates.csv: {len(df_rebates)} 行")

# ========== 3. 库存表 (inventory) ==========
inventory = []
products_sample = df_products.sample(min(80, len(df_products)))

for month in pd.date_range('2024-01-01', '2025-03-31', freq='MS'):
    for _, product in products_sample.iterrows():
        base_stock = random.randint(100, 1000)
        receipt = random.randint(50, 300)
        delivery = random.randint(30, 250)
        closing = base_stock + receipt - delivery
        
        inventory.append({
            'month': month.strftime('%Y-%m'),
            'product_id': product['product_id'],
            'product_name': product['product_name'],
            'category': product['category'],
            'warehouse': random.choice(['北京仓', '上海仓', '广州仓', '成都仓']),
            'opening_stock': base_stock,
            'receipt': receipt,
            'delivery': delivery,
            'closing_stock': max(closing, 50),
            'stock_status': '正常' if closing > 50 else '预警',
        })

df_inventory = pd.DataFrame(inventory)
df_inventory.to_csv(f'{DATA_DIR}/inventory.csv', index=False, encoding='utf-8-sig')
print(f"✓ inventory.csv: {len(df_inventory)} 行")

# ========== 4. 销售目标表 (sales_targets) ==========
sales_targets = []
for region in df_orders['region'].unique():
    for year in [2024, 2025]:
        for month in range(1, 13):
            if year == 2025 and month > 3:
                continue
            base_target = random.randint(200, 800)
            sales_targets.append({
                'target_id': f'TGT{str(len(sales_targets)+1).zfill(6)}',
                'year': year,
                'month': month,
                'region': region,
                'target_amount': base_target,
                'actual_amount': 0,
                'completion_rate': 0,
            })

# 填入实际完成
df_orders['year'] = pd.to_datetime(df_orders['order_date']).dt.year
df_orders['month'] = pd.to_datetime(df_orders['order_date']).dt.month
monthly_actual = df_orders.groupby(['year', 'month', 'region'])['amount'].sum().reset_index()

for target in sales_targets:
    match = monthly_actual[
        (monthly_actual['year'] == target['year']) & 
        (monthly_actual['month'] == target['month']) &
        (monthly_actual['region'] == target['region'])
    ]
    if len(match) > 0:
        target['actual_amount'] = round(match['amount'].values[0], 2)
        target['completion_rate'] = round(target['actual_amount'] / target['target_amount'] * 100, 1)

df_targets = pd.DataFrame(sales_targets)
df_targets.to_csv(f'{DATA_DIR}/sales_targets.csv', index=False, encoding='utf-8-sig')
print(f"✓ sales_targets.csv: {len(df_targets)} 行")

# ========== 5. 更新工单表 ==========
df_support = pd.read_csv(f'{DATA_DIR}/support_tickets.csv')

ticket_details = []
for _, ticket in df_support.iterrows():
    ticket_details.append({
        'ticket_id': ticket['ticket_id'],
        'create_date': ticket['create_date'],
        'customer_id': ticket['customer_id'],
        'region': ticket['region'],
        'type': ticket['type'],
        'status': ticket['status'],
        'priority': ticket['priority'],
        'response_time': ticket['response_time'],
        'resolve_time': ticket['resolve_time'],
        'satisfaction': random.choice(['满意', '基本满意', '不满意', '未评价']),
        'order_id': f'O{str(random.randint(1, 50000)).zfill(8)}',
        'handler': f'处理员{random.randint(1, 15)}',
    })

df_support_new = pd.DataFrame(ticket_details)
df_support_new.to_csv(f'{DATA_DIR}/support_tickets.csv', index=False, encoding='utf-8-sig')
print(f"✓ support_tickets.csv: {len(df_support_new)} 行")

print("\n" + "="*50)
print("数据文件生成完成!")
print("="*50)
print(f"\n📊 数据概览:")
for name in ['customers', 'products', 'orders', 'payments', 'rebates', 'inventory', 'sales_targets', 'support_tickets']:
    df = pd.read_csv(f'{DATA_DIR}/{name}.csv')
    print(f"  - {name}: {len(df)} 行")