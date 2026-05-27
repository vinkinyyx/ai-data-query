"""
下载真实业务数据集用于AI数据分析助手测试
数据来源：Kaggle公开数据集 + 开源数据
"""
import urllib.request
import os
import zipfile
import pandas as pd

DATA_DIR = "/home/ubuntu/ai-data-assistant/data"

# 数据集URL（公开数据集）
DATASETS = {
    # 1. 电商销售数据（Kaggle: Brazilian E-Commerce）
    "orders": "https://raw.githubusercontent.com/nickchng/ecommerce-data/master/data/orders.csv",
    # 2. 客户数据
    "customers": "https://raw.githubusercontent.com/nickchng/ecommerce-data/master/data/customers.csv",
    # 3. 产品数据
    "products": "https://raw.githubusercontent.com/nickchng/ecommerce-data/master/data/products.csv",
}

def download_file(url, path):
    try:
        print(f"下载: {url[:60]}...")
        urllib.request.urlretrieve(url, path)
        print(f"  ✓ 保存到: {path}")
        return True
    except Exception as e:
        print(f"  ✗ 失败: {e}")
        return False

# 下载所有数据
for name, url in DATASETS.items():
    path = os.path.join(DATA_DIR, f"{name}.csv")
    if not os.path.exists(path):
        download_file(url, path)
    else:
        print(f"已存在: {path}")

print("\n下载完成，检查数据文件...")
for f in os.listdir(DATA_DIR):
    if f.endswith('.csv'):
        size = os.path.getsize(os.path.join(DATA_DIR, f))
        print(f"  {f}: {size/1024:.1f} KB")
