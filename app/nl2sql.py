"""
自然语言转SQL - 核心模块
使用DeepSeek API进行智能查询解析和数据匹配
"""
import os
import json
import re
import urllib.request
import urllib.error

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = "deepseek-chat"

# 全局数据缓存（用于ID匹配）
_data_cache = {}

def update_data_cache(data_samples):
    """更新全局数据缓存"""
    global _data_cache
    _data_cache = {}
    if data_samples:
        for table, df in data_samples.items():
            if df is not None and len(df) > 0:
                _data_cache[table] = df

def fuzzy_match_customer(query, df):
    """模糊匹配客户：支持ID(001→C000001)、名称、关键词"""
    if df is None or len(df) == 0:
        return None
    
    query = query.strip()
    matches = []
    
    for _, row in df.iterrows():
        cid = row.get('customer_id', '')
        name = row.get('name', '')
        
        # 精确ID匹配：客户001 → C000001
        if cid.upper() == f'C{query.zfill(6)}' or cid.upper() == f'C{query.zfill(5)}':
            return {'type': 'exact_id', 'id': cid, 'name': name}
        
        # 名称模糊匹配
        if name and (query in name or name in query):
            matches.append({'type': 'name', 'id': cid, 'name': name})
        
        # ID数字部分匹配
        if cid.lower().replace('c', '') == query.lower().zfill(6) or cid.lower().replace('c', '') == query.lower().zfill(5):
            matches.append({'type': 'id_digit', 'id': cid, 'name': name})
    
    if len(matches) == 1:
        return matches[0]
    elif len(matches) > 1:
        return {'type': 'ambiguous', 'matches': matches[:5]}
    
    return None

def fuzzy_match_product(query, df):
    """模糊匹配产品：支持ID、名称、品类、规格、品牌"""
    if df is None or len(df) == 0:
        return None
    
    query = query.strip()
    matches = []
    
    for _, row in df.iterrows():
        pid = row.get('product_id', '')
        pname = row.get('product_name', '')
        category = row.get('category', '')
        brand = row.get('brand', '')
        
        # 精确ID匹配：产品001 → P00001
        if pid.upper() == f'P{query.zfill(5)}' or pid.upper() == f'P{query.zfill(4)}':
            return {'type': 'exact_id', 'id': pid, 'name': pname}
        
        # 名称匹配
        if pname and (query in pname or pname in query):
            matches.append({'type': 'name', 'id': pid, 'name': pname, 'category': category, 'brand': brand})
        
        # 品类匹配
        if category and query in category:
            matches.append({'type': 'category', 'id': pid, 'name': pname, 'category': category, 'brand': brand})
        
        # 品牌匹配
        if brand and query in brand:
            matches.append({'type': 'brand', 'id': pid, 'name': pname, 'category': category, 'brand': brand})
        
        # ID数字部分匹配
        digit = re.sub(r'[^0-9]', '', query)
        if digit and pid.lower().replace('p', '') == digit.zfill(5):
            matches.append({'type': 'id_digit', 'id': pid, 'name': pname, 'category': category, 'brand': brand})
    
    if len(matches) == 1:
        return matches[0]
    elif len(matches) > 1:
        return {'type': 'ambiguous', 'matches': matches[:5]}
    
    return None

def check_ambiguous_product(query, df):
    """检查产品查询是否需要反问（主数据/库存/销量）"""
    if df is None or len(df) == 0:
        return None
    
    # 检查是否匹配到具体产品
    match = fuzzy_match_product(query, df)
    if match and match['type'] != 'ambiguous':
        # 具体产品名：检查用户意图是否明确
        return None  # 不需要反问
    
    # 检查是否有品类/品牌模糊匹配
    if match and match['type'] == 'ambiguous':
        categories = set(m['category'] for m in match['matches'])
        if len(categories) > 1:
            return {
                'type': 'ask_dimension',
                'query': query,
                'options': ['主数据查询（产品信息）', '库存查询（各仓库库存）', '销售查询（产品销量）']
            }
    
    return None

# Schema定义
SCHEMA = {
    "customers": {
        "customer_id": "客户ID（格式：C000001）",
        "name": "客户名称",
        "region": "区域(华东/华南/华北/华中/西南/西北/东北)",
        "city": "城市",
        "category": "客户等级(A类/B类/C类)",
        "register_date": "注册日期",
        "annual_revenue": "年收入(万)"
    },
    "products": {
        "product_id": "产品ID（格式：P00001）",
        "product_name": "产品名称",
        "category": "品类(电子产品/服装/食品/家居/美妆/运动/图书)",
        "brand": "品牌",
        "unit_price": "单价",
        "cost": "成本",
        "stock": "库存",
        "supplier": "供应商"
    },
    "orders": {
        "order_id": "订单ID（格式：O00000001）",
        "order_date": "订单日期",
        "customer_id": "客户ID",
        "region": "区域",
        "city": "城市",
        "product_id": "产品ID",
        "category": "品类",
        "brand": "品牌",
        "quantity": "数量",
        "unit_price": "单价",
        "discount": "折扣",
        "amount": "金额",
        "payment_status": "付款状态(已付款/待付款/已退款)",
        "order_progress": "订单进度(已下单/已确认/已付款/已发货/运输中/已签收/已完成/已退款)"
    },
    "payments": {
        "payment_id": "回款ID（格式：PAY00000001）",
        "order_id": "订单ID",
        "customer_id": "客户ID",
        "region": "区域",
        "payment_date": "回款日期",
        "payment_amount": "回款金额",
        "payment_type": "回款方式(银行转账/承兑汇票/现金)",
        "payment_status": "回款状态(已回款/待回款)",
        "collector": "收款员"
    },
    "inventory": {
        "month": "月份（格式：2025-03）",
        "product_id": "产品ID",
        "product_name": "产品名称",
        "category": "品类",
        "warehouse": "仓库(北京仓/上海仓/广州仓/成都仓)",
        "opening_stock": "期初库存",
        "receipt": "入库",
        "delivery": "出库",
        "closing_stock": "期末库存",
        "stock_status": "状态(正常/预警)"
    },
    "rebates": {
        "rebate_id": "返利ID（格式：REB000001）",
        "customer_id": "客户ID",
        "region": "区域",
        "year": "年度",
        "annual_purchase": "年度采购额(万)",
        "rebate_rate": "返利比例",
        "rebate_amount": "返利金额",
        "rebate_status": "状态(已发放/待发放/已使用)",
        "expire_date": "到期日期"
    },
    "support_tickets": {
        "ticket_id": "工单ID",
        "create_date": "创建日期",
        "customer_id": "客户ID",
        "region": "区域",
        "type": "类型(物流问题/产品质量/退换货/发票问题/价格咨询/其他)",
        "status": "状态(待处理/处理中/已解决/已关闭)",
        "priority": "优先级(高/中/低)",
        "response_time": "响应时间(小时)",
        "resolve_time": "解决时间(小时)",
        "satisfaction": "满意度(满意/基本满意/不满意/未评价)",
        "order_id": "关联订单ID",
        "handler": "处理员"
    },
    "sales_targets": {
        "target_id": "目标ID",
        "year": "年度",
        "month": "月份",
        "region": "区域",
        "target_amount": "目标金额(万)",
        "actual_amount": "实际金额(万)",
        "completion_rate": "完成率(%)"
    }
}

def build_schema_description():
    """构建Schema描述用于Prompt"""
    lines = ["数据库表结构:\n"]
    for table, fields in SCHEMA.items():
        lines.append(f"表: {table}")
        for field, desc in fields.items():
            lines.append(f"  - {field}: {desc}")
        lines.append("")
    return "\n".join(lines)

def parse_natural_query_intent(query, data_samples=None):
    """
    使用DeepSeek API解析自然语言查询的意图
    返回结构化的查询参数和可能的纠错信息
    """
    if not DEEPSEEK_API_KEY:
        return parse_natural_query_rules(query, data_samples)
    
    schema_desc = build_schema_description()
    
    # 获取数据样本用于上下文（包括名称、品类等用于模糊匹配）
    context_info = ""
    if data_samples:
        context_info = "\n\n数据样本（用于ID和名称匹配）：\n"
        for table, df in data_samples.items():
            if df is not None and len(df) > 0:
                if table == 'customers':
                    # 客户：提供ID和名称映射
                    samples = df[['customer_id', 'name']].head(10)
                    context_info += f"{table} (客户ID→名称)：\n"
                    for _, row in samples.iterrows():
                        context_info += f"  {row['customer_id']} → {row['name']}\n"
                elif table == 'products':
                    # 产品：提供ID、名称、品类、品牌
                    samples = df[['product_id', 'product_name', 'category', 'brand']].head(10)
                    context_info += f"{table} (产品ID→名称/品类/品牌)：\n"
                    for _, row in samples.iterrows():
                        context_info += f"  {row['product_id']} → {row['product_name']} | {row['category']} | {row['brand']}\n"
                else:
                    # 其他表：提供ID示例
                    id_cols = [c for c in df.columns if '_id' in c.lower()]
                    for col in id_cols[:1]:
                        if col in df.columns:
                            samples = df[col].head(5).tolist()
                            context_info += f"{table}.{col} 示例：{samples}\n"

    prompt = f"""你是一个业务数据查询助手。用户会用自然语言提问，你需要解析其意图并提取查询参数。

{schema_desc}
{context_info}

用户问题：{query}

请分析用户问题的意图，并返回JSON格式结果：
{{
  "intent": "list/query/summary/compare",
  "data_type": "orders/payments/inventory/rebates/support/targets/customers/products",
  "filters": {{
    "region": "区域（如华东）或不设置",
    "time_range": "本月/本季度/今年/上月/last_month/current_quarter/current_year/current_month",
    "customer_id": "客户ID（如C000001）或不设置",
    "product_id": "产品ID或不设置"
  }},
  "need_list": true/false,  // 是否需要列出明细列表
  "need_summary": true/false,  // 是否需要汇总
  "ask_dimension": {{  // 当用户提到产品但意图不明确时反问
    "query": "用户提到的产品关键词",
    "options": ["主数据查询（产品信息）", "库存查询（各仓库库存）", "销售查询（产品销量）"]
  }},
  "correction": {{  // 如果用户输入有误需要纠错
    "original": "用户输入的内容",
    "corrected": "正确的内容",
    "message": "纠错提示消息"
  }}
}}

注意：
1. 客户ID格式：C开头（如C000001），名称字段是name
2. 产品ID格式：P开头（如P00001），名称字段是product_name
3. 如果用户提到客户名（如"客户0001"或直接说名称），尝试匹配实际存在的customer_id和name
4. 如果用户提到产品名、品类、品牌，匹配实际存在的product_id
5. 匹配规则：
   - 客户001 → 自动识别为 C000001（名称：客户0001）
   - "电子产品" / "电子产品分类" / "电子产品产品" → 匹配category字段
   - "家居分类产品" / "家居产品" / "家居类" → 匹配category='家居'
   - "品牌A" → 匹配brand字段
6. 产品品类关键词：电子产品、服装、食品、家居、美妆、运动、图书
7. 仓库关键词：北京仓、上海仓、广州仓、成都仓（用于inventory表warehouse字段）
8. 匹配失败或模糊时，返回correction说明有哪些相似选项
9. 当用户提到产品但没有明确维度时（如只说"产品001"），需要反问确认查询维度
10. 只有当用户明确要求"列出"、"有哪些"、"列表"时才设置need_list=true
11. 跨表查询：当用户问"XX分类产品的库存"时，先从products表查该品类所有产品ID，再去inventory表过滤

请直接返回JSON，不要其他内容："""

    try:
        req = urllib.request.Request(
            'https://api.deepseek.com/chat/completions',
            data=json.dumps({
                "model": DEEPSEEK_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 800
            }).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            },
            method='POST'
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            content = result['choices'][0]['message']['content'].strip()
            
            # 清理可能的markdown格式
            content = re.sub(r'^```json\s*', '', content)
            content = re.sub(r'\s*$', '', content)
            
            parsed = json.loads(content)
            return parsed
            
    except Exception as e:
        print(f"API调用失败: {e}，使用规则解析")
        return parse_natural_query_rules(query, data_samples)

def parse_natural_query_rules(query, data_samples=None):
    """基于规则的解析（无API时使用）
    
    核心逻辑：
    1. 产品+无明确意图 → 反问用户想要哪个维度（主数据/库存/销量/回款）
    2. 仓库解析：上海/北京/广州/成都 → 对应仓库，不匹配区域
    3. 时间解析：今天 → current_day，但查询时需要正确筛选
    """
    query_lower = query.lower()
    query_stripped = query.strip()
    
    result = {
        "intent": "query",
        "data_type": None,
        "filters": {},
        "need_list": False,
        "need_summary": True,
        "need_ask_dimension": None,  # 产品歧义时反问
        "correction": None
    }
    
    # ============================================================
    # 第一步：检测产品歧义（产品001类产品名，无明确维度）
    # ============================================================
    product_mention = None
    product_pattern = re.search(r'产品\s*(\d+)', query)
    if not product_pattern:
        # 也检测纯数字产品引用，如"P00001"或"产品001"
        product_pattern = re.search(r'(?:产品\s*)?(\d{5})', query)
    
    # 检测是否提到了具体产品（数字形式的产品ID或产品+数字）
    has_product_num = bool(re.search(r'产品\s*(\d+)|P(\d{5})', query))
    
    # 检测是否有明确维度（库存/销量/订单/回款/主数据）
    has_explicit_dimension = any(k in query for k in ['库存', '销量', '订单', '回款', '主数据', '信息', '销售'])
    
    # 如果提到产品但没有明确维度，需要反问
    if has_product_num and not has_explicit_dimension:
        # 提取产品编号
        if product_pattern:
            prod_num = product_pattern.group(1) if product_pattern.group(1) else product_pattern.group(2)
            result['need_ask_dimension'] = {
                'query': f"产品{prod_num}",
                'original_query': query_stripped
            }
        # 此时不设置data_type，让后续判断决定
    
    # ============================================================
    # 第二步：解析数据类型（根据明确维度）
    # ============================================================
    if any(k in query for k in ['库存', '存货']):
        result['data_type'] = 'inventory'
    elif any(k in query for k in ['订单', '销售额', '销售记录', '销量', '销售量']):
        result['data_type'] = 'orders'
    elif any(k in query for k in ['回款', '收款', '汇款', '到账']):
        result['data_type'] = 'payments'
    elif any(k in query for k in ['返利', '返点', '佣金']):
        result['data_type'] = 'rebates'
    elif any(k in query for k in ['工单', '客服', '售后', '问题']):
        result['data_type'] = 'support'
    elif any(k in query for k in ['目标', 'KPI', '指标', '完成率']):
        result['data_type'] = 'targets'
    elif any(k in query for k in ['主数据', '产品信息', '产品规格']):
        result['data_type'] = 'products'
        result['need_list'] = False  # 查主数据不是列表
    elif any(k in query for k in ['客户', '客户有哪些', '客户列表']):
        result['data_type'] = 'customers'
        result['need_list'] = True
    elif any(k in query for k in ['产品', '产品有哪些', '产品列表']) and not has_product_num:
        result['data_type'] = 'products'
        result['need_list'] = True
    else:
        # 提到了产品但没有明确维度，默认不设置data_type
        if has_product_num:
            result['data_type'] = None
        else:
            result['data_type'] = 'orders'
    
    # ============================================================
    # 第三步：解析时间范围
    # ============================================================
    if '今天' in query or '今日' in query or '当天' in query:
        result['filters']['time_range'] = 'current_day'
    elif '本月' in query or '当月' in query:
        result['filters']['time_range'] = 'current_month'
    elif '本季度' in query or '季度' in query:
        result['filters']['time_range'] = 'current_quarter'
    elif '今年' in query or '年度' in query:
        result['filters']['time_range'] = 'current_year'
    elif '上周' in query:
        result['filters']['time_range'] = 'last_week'
    elif '上月' in query:
        result['filters']['time_range'] = 'last_month'
    
    # ============================================================
    # 第四步：解析仓库/城市
    # ============================================================
    # 仓库列表（精确匹配）
    warehouses = ['北京仓', '上海仓', '广州仓', '成都仓']
    warehouse_found = None
    for wh in warehouses:
        if wh.replace('仓', '') in query or wh in query:
            warehouse_found = wh
            break
    
    if warehouse_found:
        result['filters']['warehouse'] = warehouse_found
    else:
        # 区域列表（用于客户/订单等区域字段）
        regions = ['华东', '华南', '华北', '华中', '西南', '西北', '东北']
        region_found = None
        for r in regions:
            if r in query:
                region_found = r
                break
        if region_found:
            result['filters']['region'] = region_found
    
    # ============================================================
    # 第四步补充：解析产品品类（家居/电子产品/服装/食品/美妆/运动/图书）
    # ============================================================
    product_categories = ['电子产品', '服装', '食品', '家居', '美妆', '运动', '图书']
    category_found = None
    for cat in product_categories:
        # 匹配"XX分类"、"XX类产品"、"XX产品"等模式
        if cat in query or f'{cat}分类' in query or f'{cat}产品' in query:
            category_found = cat
            break
    
    if category_found:
        result['filters']['product_category'] = category_found
    
    # ============================================================
    # 第五步：ID纠错（客户ID、产品ID）
    # ============================================================
    if data_samples:
        # 检查客户ID（客户001 → C000001）
        customer_pattern = re.search(r'客户\s*(\d+)', query)
        if customer_pattern:
            num = customer_pattern.group(1).zfill(6)
            cid = f'C{num}'
            if 'customers' in data_samples and data_samples['customers'] is not None:
                valid_ids = data_samples['customers']['customer_id'].tolist()
                if cid in valid_ids:
                    result['filters']['customer_id'] = cid
                else:
                    similar = [i for i in valid_ids if num in i or f'C{num}' in i]
                    if similar:
                        result['filters']['customer_id'] = similar[0]
                        result['correction'] = {
                            "original": f"客户{customer_pattern.group(1)}",
                            "corrected": similar[0],
                            "message": f"您说的是客户{customer_pattern.group(1)}，我猜您指的是客户{similar[0]}，对吗？"
                        }
        
        # 检查产品ID（产品001 → P00001）
        product_pattern = re.search(r'产品\s*(\d+)', query)
        if product_pattern:
            num = product_pattern.group(1).zfill(5)
            pid = f'P{num}'
            if 'products' in data_samples and data_samples['products'] is not None:
                valid_ids = data_samples['products']['product_id'].tolist()
                if pid in valid_ids:
                    result['filters']['product_id'] = pid
                else:
                    similar = [i for i in valid_ids if num in i or f'P{num}' in i]
                    if similar:
                        result['filters']['product_id'] = similar[0]
                        result['correction'] = {
                            "original": f"产品{product_pattern.group(1)}",
                            "corrected": similar[0],
                            "message": f"您说的是产品{product_pattern.group(1)}，我猜您指的是产品{similar[0]}，对吗？"
                        }
    
    return result

def generate_summary(data_type, df, parsed_result, data_samples=None):
    """根据查询类型和数据生成自然语言汇总"""
    if df is None or len(df) == 0:
        return "抱歉，没有查询到相关数据。"

    try:
        region_str = f"{parsed_result['filters'].get('region', '')}区" if parsed_result['filters'].get('region') else "全区域"
        time_str = ""
        if parsed_result['filters'].get('time_range') == 'current_month':
            time_str = "本月"
        elif parsed_result['filters'].get('time_range') == 'current_quarter':
            time_str = "本季度"
        elif parsed_result['filters'].get('time_range') == 'current_year':
            time_str = "今年"
        elif parsed_result['filters'].get('time_range') == 'last_month':
            time_str = "上月"

        # 如果需要列表，返回列表生成逻辑
        if parsed_result.get('need_list', False):
            if data_type == 'customers':
                # 客户列表：ID+名称双列
                if 'customer_id' in df.columns and 'name' in df.columns:
                    total = len(df)
                    summary = f"👥 <b>客户名单</b><br><br>为您找到 <b>{total}</b> 个客户：<br><br>"
                    
                    # 显示前10个客户：ID + 名称
                    for i, row in df.head(10).iterrows():
                        cid = row.get('customer_id', '')
                        name = row.get('name', '')
                        summary += f"• <b>{cid}</b> {name}<br>"
                    
                    if total > 10:
                        summary += f"<br>... 还有 {total - 10} 个客户，下载完整名单查看"
                    
                    return summary
                return f"👥 <b>客户名单</b><br><br>为您找到 <b>{len(df)}</b> 个客户"
            
            elif data_type == 'products':
                # 产品列表：ID+名称+品类+品牌
                if 'product_id' in df.columns and 'product_name' in df.columns:
                    total = len(df)
                    summary = f"📦 <b>产品名单</b><br><br>为您找到 <b>{total}</b> 种产品：<br><br>"
                    
                    for i, row in df.head(10).iterrows():
                        pid = row.get('product_id', '')
                        pname = row.get('product_name', '')
                        cat = row.get('category', '')
                        brand = row.get('brand', '')
                        summary += f"• <b>{pid}</b> {pname} | {cat} | {brand}<br>"
                    
                    if total > 10:
                        summary += f"<br>... 还有 {total - 10} 种产品"
                    
                    return summary
                return f"📦 <b>产品名单</b><br><br>为您找到 <b>{len(df)}</b> 种产品"
            
            else:
                return f"📋 <b>查询结果</b><br><br>为您找到 <b>{len(df)}</b> 条记录"
        
        # 汇总模式
        if data_type == 'orders':
            total_amount = df['amount'].sum() if 'amount' in df.columns else 0
            total_orders = len(df)
            paid_orders = len(df[df['payment_status'] == '已付款']) if 'payment_status' in df.columns else 0
            
            summary = f"""📊 <b>{region_str}{time_str}订单概况</b><br><br>
您好！为您汇报{region_str}{time_str}的订单情况：<br><br>
✅ <b>订单总数</b>：<b>{total_orders:,}</b> 笔<br>
💰 <b>销售总额</b>：<b>{total_amount/10000:.1f}</b> 万元<br>
📈 <b>平均单额</b>：<b>{total_amount/total_orders/10000:.2f}</b> 万元<br>
🎯 <b>已回款</b>：<b>{paid_orders}</b> 笔（{paid_orders/total_orders*100:.0f}%）"""
            
            if 'region' in df.columns:
                top_region = df.groupby('region')['amount'].sum().idxmax()
                top_amount = df.groupby('region')['amount'].sum().max()
                summary += f"<br><br>📍 <b>业绩最佳区域</b>：{top_region}（{top_amount/10000:.1f}万元）"
            
            # 如果查询包含"进度"，添加订单进度统计
            if 'order_progress' in df.columns and ('进度' in parsed_result.get('original_query', '') or 'progress' in parsed_result.get('original_query', '').lower()):
                progress_counts = df['order_progress'].value_counts()
                summary += "<br><br>🚚 <b>订单进度分布</b>："
                for progress, count in progress_counts.items():
                    pct = count / total_orders * 100
                    summary += f"<br>&nbsp;&nbsp;• {progress}：{count}笔（{pct:.0f}%）"
            
            return summary

        elif data_type == 'customers':
            total = len(df)
            regions = df['region'].nunique() if 'region' in df.columns else 0
            
            summary = f"""👥 <b>客户概况</b><br><br>
您好！为您汇报客户情况：<br><br>
📋 <b>客户总数</b>：<b>{total}</b> 家<br>
🗺️ <b>覆盖区域</b>：<b>{regions}</b> 个"""
            
            if 'category' in df.columns:
                summary += "<br><br>📊 <b>等级分布</b>："
                for cat, count in df['category'].value_counts().items():
                    summary += f"<br>&nbsp;&nbsp;• {cat}：{count}家"
            
            return summary

        elif data_type == 'payments':
            total_payment = df['payment_amount'].sum() if 'payment_amount' in df.columns else 0
            collected = len(df[df['payment_status'] == '已回款']) if 'payment_status' in df.columns else 0
            pending = len(df[df['payment_status'] == '待回款']) if 'payment_status' in df.columns else 0
            
            return f"""💵 <b>{region_str}{time_str}回款概况</b><br><br>
您好！为您汇报回款情况：<br><br>
✅ <b>回款总额</b>：<b>{total_payment/10000:.1f}</b> 万元<br>
🎯 <b>已到账</b>：<b>{collected}</b> 笔<br>
⏳ <b>待回款</b>：<b>{pending}</b> 笔<br>
📋 <b>回款率</b>：<b>{collected/(collected+pending)*100:.0f}%</b>"""

        elif data_type == 'inventory':
            total_stock = df['closing_stock'].sum() if 'closing_stock' in df.columns else 0
            warning = len(df[df['stock_status'] == '预警']) if 'stock_status' in df.columns else 0
            
            return f"""📦 <b>库存概况</b><br><br>
您好！为您汇报库存情况：<br><br>
🏭 <b>库存总量</b>：<b>{total_stock:,}</b> 件<br>
⚠️ <b>预警仓库</b>：<b>{warning}</b> 个<br>
📊 <b>涉及产品</b>：<b>{df['product_id'].nunique()}</b> 种"""

        elif data_type == 'rebates':
            total_rebate = df['rebate_amount'].sum() if 'rebate_amount' in df.columns else 0
            issued = len(df[df['rebate_status'] == '已发放']) if 'rebate_status' in df.columns else 0
            
            return f"""🎁 <b>返利概况</b><br><br>
您好！为您汇报返利情况：<br><br>
💰 <b>返利总额</b>：<b>{total_rebate:.1f}</b> 万元<br>
✅ <b>已发放</b>：<b>{issued}</b> 家客户<br>
📋 <b>平均每家</b>：<b>{total_rebate/len(df):.2f}</b> 万元"""

        elif data_type == 'support':
            total = len(df)
            resolved = len(df[df['status'] == '已解决']) if 'status' in df.columns else 0
            avg_response = df['response_time'].mean() if 'response_time' in df.columns else 0
            
            return f"""📞 <b>客服工单概况</b><br><br>
您好！为您汇报工单情况：<br><br>
📝 <b>工单总数</b>：<b>{total}</b> 个<br>
✅ <b>已解决</b>：<b>{resolved}</b> 个（{resolved/total*100:.0f}%）<br>
⏱️ <b>平均响应</b>：<b>{avg_response:.1f}</b> 小时"""

        elif data_type == 'targets':
            total_target = df['target_amount'].sum() if 'target_amount' in df.columns else 0
            total_actual = df['actual_amount'].sum() if 'actual_amount' in df.columns else 0
            avg_rate = df['completion_rate'].mean() if 'completion_rate' in df.columns else 0
            
            summary = f"""🎯 <b>{time_str if time_str else '本周期'}销售目标概况</b><br><br>
您好！为您汇报目标完成情况：<br><br>
📊 <b>目标总额</b>：<b>{total_target/10000:.1f}</b> 万元<br>
✅ <b>实际完成</b>：<b>{total_actual/10000:.1f}</b> 万元<br>
📈 <b>完成率</b>：<b>{avg_rate:.0f}%</b>"""
            
            if avg_rate >= 100:
                summary += "<br><br>🎉 恭喜！目标已超额完成！"
            elif avg_rate >= 80:
                summary += "<br><br>💪 表现优秀，目标有望达成！"
            else:
                summary += "<br><br>⚠️ 需加强冲刺，争取达成目标！"
            
            return summary

        else:
            total_amount = df['amount'].sum() if 'amount' in df.columns else 0
            return f"📊 查询结果：共 <b>{len(df)}</b> 条记录，总额 <b>{total_amount/10000:.1f}</b> 万元"

    except Exception as e:
        return f"📊 查询结果：共 <b>{len(df)}</b> 条记录"

def generate_list_result(data_type, df):
    """生成列表形式的结果"""
    if df is None or len(df) == 0:
        return "没有找到相关数据。", None
    
    if data_type == 'customers':
        if 'customer_id' not in df.columns:
            return "数据格式错误", None
        
        total = len(df)
        # 选择展示列
        display_cols = []
        for col in ['customer_id', 'name', 'region', 'city', 'category', 'annual_revenue']:
            if col in df.columns:
                display_cols.append(col)
        
        result_df = df[display_cols].head(50).copy()
        
        # 重命名为中文
        rename_map = {
            'customer_id': '客户ID',
            'name': '名称',
            'region': '区域',
            'city': '城市',
            'category': '等级',
            'annual_revenue': '年收入(万)'
        }
        result_df = result_df.rename(columns=rename_map)
        
        summary = f"👥 为您找到 <b>{total}</b> 个客户（显示前{min(50, total)}个）："
        
        return summary, result_df
    
    elif data_type == 'products':
        if 'product_id' not in df.columns:
            return "数据格式错误", None
        
        total = len(df)
        display_cols = ['product_id', 'product_name', 'category', 'brand', 'unit_price']
        display_cols = [c for c in display_cols if c in df.columns]
        
        result_df = df[display_cols].head(50).copy()
        
        rename_map = {
            'product_id': '产品ID',
            'product_name': '产品名称',
            'category': '品类',
            'brand': '品牌',
            'unit_price': '单价'
        }
        result_df = result_df.rename(columns=rename_map)
        
        summary = f"📦 为您找到 <b>{total}</b> 种产品（显示前{min(50, total)}个）："
        
        return summary, result_df
    
    return f"为您找到 <b>{len(df)}</b> 条记录", df.head(50)

def get_chart_config(data_type, df, parsed_result):
    """获取图表配置"""
    if df is None or len(df) == 0:
        return None
    
    # 如果需要列表，不显示图表
    if parsed_result.get('need_list', False):
        return None
    
    try:
        if data_type == 'orders':
            if 'order_date' in df.columns:
                df_copy = df.copy()
                df_copy['month'] = pd.to_datetime(df_copy['order_date']).dt.strftime('%Y-%m')
                monthly = df_copy.groupby('month')['amount'].sum().reset_index()
                monthly.columns = ['月份', '销售额']
                return {'type': 'line', 'data': monthly, 'title': '月度销售趋势'}
            
            if 'region' in df.columns:
                region_data = df.groupby('region')['amount'].sum().reset_index()
                region_data.columns = ['区域', '销售额']
                return {'type': 'bar', 'data': region_data, 'title': '区域销售对比'}
        
        elif data_type == 'customers':
            if 'region' in df.columns:
                region_data = df.groupby('region').size().reset_index()
                region_data.columns = ['区域', '客户数']
                return {'type': 'bar', 'data': region_data, 'title': '区域客户分布'}
        
        elif data_type == 'payments':
            if 'region' in df.columns:
                region_data = df.groupby('region')['payment_amount'].sum().reset_index()
                region_data.columns = ['区域', '回款额']
                return {'type': 'bar', 'data': region_data, 'title': '区域回款对比'}
        
        elif data_type == 'targets':
            if 'region' in df.columns:
                region_data = df.groupby('region')['completion_rate'].mean().reset_index()
                region_data.columns = ['区域', '完成率']
                return {'type': 'bar', 'data': region_data, 'title': '区域目标完成率'}
        
        return None
    except:
        return None

# 辅助函数：导入pandas
import pandas as pd