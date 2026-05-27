"""
生成AI数据分析助手预览HTML
模拟Streamlit界面效果
"""
import os

html_content = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>AI数据分析助手 - 预览</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f8f7f4; 
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #3A6FA8, #3D8B8B);
            color: white;
            padding: 2rem;
            text-align: center;
        }
        .header h1 { font-size: 2rem; margin-bottom: 0.5rem; }
        .header p { opacity: 0.9; }
        
        .container { max-width: 1200px; margin: 0 auto; padding: 2rem; }
        
        .search-box {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        }
        .search-box h3 { color: #3A6FA8; margin-bottom: 1rem; }
        
        .examples { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1rem; }
        .example-btn {
            background: #e8f4f8;
            color: #3A6FA8;
            border: none;
            border-radius: 20px;
            padding: 0.5rem 1rem;
            cursor: pointer;
            font-size: 0.9rem;
        }
        .example-btn:hover { background: #3A6FA8; color: white; }
        
        .input-row { display: flex; gap: 1rem; }
        .input-row input {
            flex: 1;
            padding: 0.8rem 1rem;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1rem;
        }
        .input-row button {
            background: linear-gradient(135deg, #3A6FA8, #3D8B8B);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.8rem 2rem;
            font-size: 1rem;
            cursor: pointer;
        }
        
        .result-section {
            background: white;
            border-radius: 12px;
            padding: 1.5rem;
            box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        }
        
        .metrics { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-bottom: 1.5rem; }
        .metric-card {
            background: linear-gradient(135deg, #3A6FA8, #3D8B8B);
            color: white;
            border-radius: 8px;
            padding: 1.5rem;
            text-align: center;
        }
        .metric-value { font-size: 1.8rem; font-weight: 700; }
        .metric-label { font-size: 0.85rem; opacity: 0.9; }
        
        .data-table { width: 100%; border-collapse: collapse; margin-bottom: 1rem; }
        .data-table th { 
            background: #f8f7f4; 
            padding: 0.8rem; 
            text-align: left; 
            border-bottom: 2px solid #e0e0e0;
            color: #3A6FA8;
        }
        .data-table td { 
            padding: 0.8rem; 
            border-bottom: 1px solid #f0f0f0; 
        }
        
        .chart-placeholder {
            background: #f8f7f4;
            border-radius: 8px;
            padding: 2rem;
            text-align: center;
            color: #999;
        }
        
        .sidebar {
            position: fixed;
            right: 0;
            top: 0;
            width: 280px;
            background: white;
            height: 100vh;
            padding: 1.5rem;
            box-shadow: -2px 0 12px rgba(0,0,0,0.05);
            overflow-y: auto;
        }
        .sidebar h4 { color: #3A6FA8; margin-bottom: 1rem; }
        .schema-item { margin-bottom: 1rem; }
        .schema-item summary { 
            cursor: pointer; 
            padding: 0.5rem;
            background: #f8f7f4;
            border-radius: 6px;
            color: #555;
        }
        .schema-item ul { 
            margin-top: 0.5rem; 
            padding-left: 1.2rem; 
            font-size: 0.85rem;
            color: #666;
        }
        
        .main-content { margin-right: 300px; }
    </style>
</head>
<body>
    <div class="sidebar">
        <h4>📖 数据表结构</h4>
        <details class="schema-item">
            <summary>📋 customers (7字段)</summary>
            <ul>
                <li>customer_id - 客户ID</li>
                <li>name - 客户名称</li>
                <li>region - 区域</li>
                <li>city - 城市</li>
                <li>category - 客户等级</li>
                <li>register_date - 注册日期</li>
                <li>annual_revenue - 年收入(万)</li>
            </ul>
        </details>
        <details class="schema-item">
            <summary>📋 products (8字段)</summary>
            <ul>
                <li>product_id - 产品ID</li>
                <li>product_name - 产品名称</li>
                <li>category - 品类</li>
                <li>brand - 品牌</li>
                <li>unit_price - 单价</li>
                <li>cost - 成本</li>
                <li>stock - 库存</li>
                <li>supplier - 供应商</li>
            </ul>
        </details>
        <details class="schema-item">
            <summary>📋 orders (13字段)</summary>
            <ul>
                <li>order_id - 订单ID</li>
                <li>order_date - 订单日期</li>
                <li>customer_id - 客户ID</li>
                <li>region - 区域</li>
                <li>city - 城市</li>
                <li>product_id - 产品ID</li>
                <li>category - 品类</li>
                <li>brand - 品牌</li>
                <li>quantity - 数量</li>
                <li>unit_price - 单价</li>
                <li>discount - 折扣</li>
                <li>amount - 金额</li>
                <li>payment_status - 付款状态</li>
            </ul>
        </details>
        <details class="schema-item">
            <summary>📋 support_tickets (9字段)</summary>
            <ul>
                <li>ticket_id - 工单ID</li>
                <li>create_date - 创建日期</li>
                <li>customer_id - 客户ID</li>
                <li>region - 区域</li>
                <li>type - 类型</li>
                <li>status - 状态</li>
                <li>priority - 优先级</li>
                <li>response_time - 响应时间</li>
                <li>resolve_time - 解决时间</li>
            </ul>
        </details>
        <details class="schema-item">
            <summary>📋 inventory (7字段)</summary>
            <ul>
                <li>month - 月份</li>
                <li>product_id - 产品ID</li>
                <li>category - 品类</li>
                <li>opening_stock - 期初库存</li>
                <li>receipts - 入库</li>
                <li>sales - 销售</li>
                <li>closing_stock - 期末库存</li>
            </ul>
        </details>
        <details class="schema-item">
            <summary>📋 employees (7字段)</summary>
            <ul>
                <li>employee_id - 员工ID</li>
                <li>name - 姓名</li>
                <li>department - 部门</li>
                <li>position - 职位</li>
                <li>hire_date - 入职日期</li>
                <li>salary - 薪资</li>
                <li>performance_score - 绩效</li>
            </ul>
        </details>
    </div>
    
    <div class="main-content">
        <div class="header">
            <h1>📊 AI数据分析助手</h1>
            <p>用自然语言提问，5分钟内得到数据洞察</p>
        </div>
        
        <div class="container">
            <div class="search-box">
                <h3>💡 试试这些查询：</h3>
                <div class="examples">
                    <button class="example-btn">本月销售额多少</button>
                    <button class="example-btn">各区域订单数排名</button>
                    <button class="example-btn">TOP10客户</button>
                    <button class="example-btn">本月各区域销售趋势</button>
                    <button class="example-btn">各品类销售占比</button>
                </div>
                <div class="input-row">
                    <input type="text" placeholder="输入你的问题，例如：本月各区域销售额是多少？">
                    <button>🚀 查询</button>
                </div>
            </div>
            
            <div class="result-section">
                <h3 style="color:#3A6FA8;margin-bottom:1rem;">📊 查询结果: 各区域订单数排名</h3>
                
                <div class="metrics">
                    <div class="metric-card">
                        <div class="metric-value">53,731</div>
                        <div class="metric-label">总订单数</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">¥8.2M</div>
                        <div class="metric-label">总销售额</div>
                    </div>
                    <div class="metric-card">
                        <div class="metric-value">6</div>
                        <div class="metric-label">区域数量</div>
                    </div>
                </div>
                
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:1.5rem;">
                    <div>
                        <h4 style="margin-bottom:0.8rem;color:#555;">📋 数据明细</h4>
                        <table class="data-table">
                            <tr><th>区域</th><th>销售额</th></tr>
                            <tr><td>华东</td><td>¥1,856,234</td></tr>
                            <tr><td>华南</td><td>¥1,654,890</td></tr>
                            <tr><td>华北</td><td>¥1,432,567</td></tr>
                            <tr><td>华中</td><td>¥1,098,234</td></tr>
                            <tr><td>西南</td><td>¥987,654</td></tr>
                            <tr><td>西北</td><td>¥756,432</td></tr>
                        </table>
                    </div>
                    <div>
                        <h4 style="margin-bottom:0.8rem;color:#555;">📈 可视化图表</h4>
                        <div class="chart-placeholder">
                            <p>柱状图：各区域销售额对比</p>
                            <p style="font-size:2rem;margin-top:1rem;">📊</p>
                        </div>
                    </div>
                </div>
                
                <div style="margin-top:1rem;">
                    <button style="background:#3A6FA8;color:white;border:none;padding:0.6rem 1.5rem;border-radius:6px;cursor:pointer;">📥 下载CSV</button>
                </div>
            </div>
            
            <div style="margin-top:2rem;padding:1rem;background:#e8f4f8;border-radius:8px;">
                <h4 style="color:#3A6FA8;">📝 生成的SQL</h4>
                <pre style="background:#1e1e1e;color:#d4d4d4;padding:1rem;border-radius:6px;font-size:0.85rem;overflow-x:auto;">
SELECT region, SUM(amount) as total_amount 
FROM orders 
WHERE payment_status = '已付款' 
GROUP BY region 
ORDER BY total_amount DESC</pre>
            </div>
        </div>
    </div>
</body>
</html>
'''

with open('/home/ubuntu/ai-data-assistant/preview.html', 'w', encoding='utf-8') as f:
    f.write(html_content)

print("✓ preview.html 已生成: /home/ubuntu/ai-data-assistant/preview.html")
print("  用浏览器打开即可预览AI数据分析助手界面")
