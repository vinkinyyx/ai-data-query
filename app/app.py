"""
AI数据分析助手 - 智能版
支持自然语言理解、ID纠错、列表和汇总
"""
import streamlit as st
import pandas as pd
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from nl2sql import (
    parse_natural_query_intent, 
    generate_summary, 
    generate_list_result,
    get_chart_config,
    SCHEMA
)

st.set_page_config(
    page_title="AI数据分析助手",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 1.8rem;
        font-weight: 600;
        color: #3A6FA8;
        margin-bottom: 0.3rem;
    }
    .sub-header {
        color: #666;
        font-size: 0.9rem;
        margin-bottom: 1.5rem;
    }
    .summary-box {
        background: linear-gradient(135deg, #3A6FA8 0%, #3D8B8B 100%);
        color: white;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        font-size: 1.1rem;
        line-height: 1.6;
    }
    .correction-box {
        background: #fff3cd;
        border: 1px solid #ffc107;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 1rem;
    }
    .metric-card {
        background: white;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    .stButton>button {
        background: linear-gradient(135deg, #3A6FA8, #3D8B8B);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 2rem;
    }
</style>
""", unsafe_allow_html=True)

DATA_DIR = "/home/ubuntu/ai-data-assistant/data"

@st.cache_data
def load_all_data():
    """加载所有数据"""
    data = {}
    for f in os.listdir(DATA_DIR):
        if f.endswith('.csv'):
            name = f.replace('.csv', '')
            data[name] = pd.read_csv(f'{DATA_DIR}/{f}')
    return data

def get_time_filter(df, time_col, time_range):
    """根据时间范围生成过滤条件"""
    now = datetime.now()
    
    if time_range == 'current_month':
        start_date = datetime(now.year, now.month, 1)
        end_date = now
    elif time_range == 'current_quarter':
        quarter_month = (now.month - 1) // 3 * 3 + 1
        start_date = datetime(now.year, quarter_month, 1)
        end_date = now
    elif time_range == 'current_year':
        start_date = datetime(now.year, 1, 1)
        end_date = now
    elif time_range == 'last_week':
        start_date = now - timedelta(days=7)
        end_date = now
    elif time_range == 'last_month':
        start_date = (now - timedelta(days=30)).replace(day=1)
        end_date = now
    elif time_range == 'current_day':
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = now
    else:
        return slice(None)
    
    if time_col in df.columns:
        df[time_col] = pd.to_datetime(df[time_col], errors='coerce')
        mask = (df[time_col] >= start_date) & (df[time_col] <= end_date)
        return mask
    return slice(None)

def execute_query(parsed_result, all_data):
    """根据解析结果执行查询"""
    data_type = parsed_result.get('data_type', 'orders')
    filters = parsed_result.get('filters', {})
    time_range = filters.get('time_range', '') or ''
    region = filters.get('region', '') or ''
    warehouse = filters.get('warehouse', '') or ''
    customer_id = filters.get('customer_id', '') or ''
    product_id = filters.get('product_id', '') or ''
    
    # 处理'不设置'字符串
    if time_range in ['不设置', 'null', 'None', None]:
        time_range = ''
    if region in ['不设置', 'null', 'None', None]:
        region = ''
    if warehouse in ['不设置', 'null', 'None', None]:
        warehouse = ''
    if customer_id in ['不设置', 'null', 'None', None]:
        customer_id = ''
    if product_id in ['不设置', 'null', 'None', None]:
        product_id = ''
    
    # 产品品类过滤器（共用）
    product_category = filters.get('product_category', '') or ''
    cat_product_ids = []
    if product_category and 'products' in all_data:
        products_df = all_data['products']
        cat_products = products_df[products_df['category'] == product_category]
        cat_product_ids = cat_products['product_id'].tolist()
    
    time_col_map = {
        'orders': 'order_date',
        'payments': 'payment_date',
        'support': 'create_date',
        'inventory': 'month',
        'targets': None,
        'rebates': None,
        'customers': None,
        'products': None,
    }
    
    time_col = time_col_map.get(data_type, 'order_date')
    
    # 获取基础数据
    if data_type == 'orders':
        df = all_data['orders'].copy()
        if time_col and time_range:
            df = df[get_time_filter(df, time_col, time_range)]
        if region:
            df = df[df['region'] == region]
        # 产品品类过滤
        if cat_product_ids:
            df = df[df['product_id'].isin(cat_product_ids)]
        if customer_id:
            df = df[df['customer_id'] == customer_id]
        if product_id:
            df = df[df['product_id'] == product_id]
    
    elif data_type == 'payments':
        df = all_data['payments'].copy()
        if time_col and time_range:
            df = df[get_time_filter(df, time_col, time_range)]
        if region:
            df = df[df['region'] == region]
        # 产品品类过滤
        if cat_product_ids:
            df = df[df['product_id'].isin(cat_product_ids)]
        if customer_id:
            df = df[df['customer_id'] == customer_id]
        if product_id:
            df = df[df['product_id'] == product_id]
    
    elif data_type == 'customers':
        df = all_data['customers'].copy()
        if region:
            df = df[df['region'] == region]
        if customer_id:
            df = df[df['customer_id'] == customer_id]
    
    elif data_type == 'products':
        df = all_data['products'].copy()
        if product_id:
            df = df[df['product_id'] == product_id]
        if region and 'category' not in df.columns:
            pass
    
    elif data_type == 'inventory':
        df = all_data['inventory'].copy()
        if time_range:
            now = datetime.now()
            current_month = now.strftime('%Y-%m')
            if time_range == 'current_month':
                df = df[df['month'] == current_month]
        
        # 产品品类过滤（复用预计算的产品ID列表）
        if cat_product_ids:
            df = df[df['product_id'].isin(cat_product_ids)]
        
        if product_id:
            df = df[df['product_id'] == product_id]
        if warehouse:
            df = df[df['warehouse'] == warehouse]
    
    elif data_type == 'rebates':
        df = all_data['rebates'].copy()
        if region:
            df = df[df['region'] == region]
        if customer_id:
            df = df[df['customer_id'] == customer_id]
    
    elif data_type == 'support':
        df = all_data['support_tickets'].copy()
        if time_col and time_range:
            df = df[get_time_filter(df, time_col, time_range)]
        if region:
            df = df[df['region'] == region]
        if customer_id:
            df = df[df['customer_id'] == customer_id]
    
    elif data_type == 'targets':
        df = all_data['sales_targets'].copy()
        now = datetime.now()
        current_month = now.month
        current_year = now.year
        df = df[(df['year'] == current_year) & (df['month'] == current_month)]
        if region:
            df = df[df['region'] == region]
    
    else:
        df = all_data['orders'].copy()
    
    return df

def main():
    st.markdown('<p class="main-header">📊 AI数据分析助手</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">智能理解你的问题，支持客户、订单、回款、库存、返利、工单等查询 | 自动识别ID、纠错提示</p>', unsafe_allow_html=True)
    
    # ========== 快捷查询区域（可折叠） ==========
    with st.expander("**💡 快捷查询**（点击展开）", expanded=False):
        # 客户维度
        st.markdown("**👥 客户**")
        row_customer = [
            ("📋 客户列表", "我的客户有哪些"),
            ("🏆 大客户", "大客户有哪些"),
            ("📍 华东客户", "华东客户有哪些"),
            ("💰 客户回款", "客户0001的回款"),
        ]
        for i in range(0, len(row_customer), 2):
            cols = st.columns(2)
            for j in range(2):
                if i + j < len(row_customer):
                    label, query = row_customer[i + j]
                    if cols[j].button(label, key=f"cust_{i+j}", use_container_width=True):
                        st.session_state.current_query = query

        # 时间维度
        st.markdown("**📅 时间**")
        row_time = [
            ("🌞 今日订单", "今天订单情况"),
            ("📆 本周销售", "本周销售额多少"),
            ("🗓️ 本月回款", "本月回款多少"),
            ("📈 本季统计", "本季度销售汇总"),
        ]
        for i in range(0, len(row_time), 2):
            cols = st.columns(2)
            for j in range(2):
                if i + j < len(row_time):
                    label, query = row_time[i + j]
                    if cols[j].button(label, key=f"time_{i+j}", use_container_width=True):
                        st.session_state.current_query = query

        # 产品维度
        st.markdown("**📦 产品**")
        row_product = [
            ("📋 产品列表", "我的产品有哪些"),
            ("🏭 产品库存", "各仓库产品库存"),
            ("📊 产品销量", "本月产品销量排行"),
            ("🪑 家居库存", "家居分类产品库存"),
        ]
        for i in range(0, len(row_product), 2):
            cols = st.columns(2)
            for j in range(2):
                if i + j < len(row_product):
                    label, query = row_product[i + j]
                    if cols[j].button(label, key=f"prod_{i+j}", use_container_width=True):
                        st.session_state.current_query = query

        # 组合筛选
        st.markdown("**🔍 组合**")
        row_combo = [
            ("华东回款", "华东本月回款"),
            ("客户订单", "客户0001的订单"),
            ("产品库存", "产品001的库存"),
            ("销售排行", "本月销售前10名"),
        ]
        for i in range(0, len(row_combo), 2):
            cols = st.columns(2)
            for j in range(2):
                if i + j < len(row_combo):
                    label, query = row_combo[i + j]
                    if cols[j].button(label, key=f"combo_{i+j}", use_container_width=True):
                        st.session_state.current_query = query

    st.markdown("---")
    
    # 查询输入
    query = st.text_input(
        "🔍 请描述你的问题：",
        placeholder="例：家居分类产品上海仓库存 | 客户0001的订单 | 华东本月回款",
        value=st.session_state.get('current_query', ''),
        label_visibility="collapsed"
    )
    submitted = st.button("🚀 分析", use_container_width=True)
    
    if submitted and query:
        with st.spinner("🤖 智能分析中..."):
            all_data = load_all_data()
            
            # 构建数据样本用于ID匹配
            data_samples = {k: v for k, v in all_data.items() if v is not None}
            
            # 解析查询意图（调用DeepSeek API）
            parsed = parse_natural_query_intent(query, data_samples)
            
            # 执行查询
            df = execute_query(parsed, all_data)
            
            # 保存结果
            st.session_state.last_result = {
                'query': query,
                'parsed': parsed,
                'df': df,
                'all_data': all_data
            }
            
            st.session_state.current_query = ''
    
    # 显示结果
    if 'last_result' in st.session_state:
        result = st.session_state['last_result']
        parsed = result['parsed']
        df = result['df']
        
        st.markdown("---")
        
        # 纠错提示
        correction = parsed.get('correction')
        if correction:
            st.markdown(f"""
            <div class="correction-box">
                <b>🤔 您说的是"{correction['original']}"</b><br>
                {correction['message']}
            </div>
            """, unsafe_allow_html=True)
        
        # 产品歧义反问（用户问产品001时，反问想要哪个维度）
        need_ask_dimension = parsed.get('need_ask_dimension')
        if need_ask_dimension:
            st.markdown("---")
            st.markdown(f"**🤔 您查询的是「{need_ask_dimension['query']}」，请选择查询维度：**")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("📋 主数据（产品信息）", key="dim_product"):
                    st.session_state.current_query = f"{need_ask_dimension['query']}的产品信息"
                    st.rerun()
            with col2:
                if st.button("📦 库存（各仓库库存）", key="dim_inventory"):
                    st.session_state.current_query = f"{need_ask_dimension['query']}的库存"
                    st.rerun()
            with col3:
                if st.button("💰 销量（产品销售）", key="dim_sales"):
                    st.session_state.current_query = f"{need_ask_dimension['query']}的销量"
                    st.rerun()
            
            st.markdown("---")
            return  # 暂停执行，等待用户选择
        
        # 如果data_type为None且没有产品歧义，可能是无效查询
        if parsed.get('data_type') is None:
            st.warning("🤔 我无法理解您的查询意图，请尝试更明确的描述，例如：")
            st.markdown("- 产品001的库存")
            st.markdown("- 产品001的销量")
            st.markdown("- 客户001的订单")
            return
        
        # 根据need_list决定展示方式
        if parsed.get('need_list', False):
            # 列表模式
            summary, list_df = generate_list_result(parsed['data_type'], df)
            
            if list_df is not None and len(list_df) > 0:
                st.markdown(f'<div class="summary-box">{summary}</div>', unsafe_allow_html=True)
                st.dataframe(list_df, use_container_width=True, hide_index=True)
                
                # 下载按钮
                csv = df.to_csv(index=False)
                st.download_button(
                    "📥 下载完整名单",
                    csv,
                    file_name=f"export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv"
                )
            else:
                st.warning("没有找到相关数据")
        else:
            # 汇总模式
            summary = generate_summary(parsed['data_type'], df, parsed)
            st.markdown(f'<div class="summary-box">{summary}</div>', unsafe_allow_html=True)
            
            # 关键指标
            if len(df) > 0:
                cols = st.columns(4)
                with cols[0]:
                    st.metric("记录数", len(df))
                
                # 根据数据类型显示额外指标
                if 'amount' in df.columns:
                    with cols[1]:
                        st.metric("总金额(万)", f"{df['amount'].sum()/10000:.1f}")
                elif 'payment_amount' in df.columns:
                    with cols[1]:
                        st.metric("总金额(万)", f"{df['payment_amount'].sum()/10000:.1f}")
                elif 'rebate_amount' in df.columns:
                    with cols[1]:
                        st.metric("总金额(万)", f"{df['rebate_amount'].sum()/10000:.1f}")
                
                if 'region' in df.columns:
                    with cols[2]:
                        st.metric("区域数", df['region'].nunique())
                
                if 'payment_status' in df.columns:
                    with cols[3]:
                        paid = len(df[df['payment_status'].isin(['已回款', '已付款'])])
                        st.metric("已完成", paid)
            
            # 可视化图表
            chart_config = get_chart_config(parsed['data_type'], df, parsed)
            if chart_config:
                st.markdown("---")
                st.markdown(f"**📈 {chart_config['title']}**")
                
                if chart_config['type'] == 'line':
                    st.line_chart(chart_config['data'].set_index(chart_config['data'].columns[0]))
                elif chart_config['type'] == 'bar':
                    st.bar_chart(chart_config['data'].set_index(chart_config['data'].columns[0]))
            
            # 数据明细（可折叠）
            with st.expander("📋 查看数据明细"):
                st.dataframe(df.head(20), use_container_width=True, hide_index=True)
                
                csv = df.to_csv(index=False)
                st.download_button(
                    "📥 下载CSV",
                    csv,
                    file_name=f"export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv"
                )
    
    # 侧边栏 - 数据表说明
    with st.sidebar:
        st.markdown("### 📖 数据表")
        schema_desc = {
            'customers': '客户表 - 500条',
            'products': '产品表 - 280条',
            'orders': '订单表 - 53,731条',
            'payments': '回款表 - 65,843条',
            'inventory': '库存表 - 1,200条',
            'rebates': '返利表 - 500条',
            'support_tickets': '工单表 - 800条',
            'sales_targets': '目标表 - 105条',
        }
        for name, desc in schema_desc.items():
            st.markdown(f"- **{name}**: {desc}")
        
        st.markdown("---")
        st.markdown("### 💡 查询示例")
        st.markdown("""
        - **客户列表**：我的客户有哪些
        - **客户订单**：客户0001的订单
        - **销售汇总**：本月销售额多少
        - **回款查询**：华东本季度回款
        - **目标完成**：本月目标完成率
        - **库存查询**：各仓库库存
        """)

if __name__ == "__main__":
    main()