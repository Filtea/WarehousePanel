"""WarehousePanel 后端入口。

基于 Flask 提供仓库库存管理页面与 JSON API：
- 四种补货策略模拟：(s, S)、(Q, r)、动态规划(DP)、和声搜索(HS)
- 策略计算结果写入 sales_data*.csv，策略参数持久化到 parameters.csv
- 所有页面与接口均在此文件中注册
"""
from flask import Flask, render_template, jsonify, request, abort
import datetime
import random
import csv
import os
import sys
import locale
import json
# 系统编码配置
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
if sys.platform.startswith('win'):
    locale.setlocale(locale.LC_ALL, 'chs')
    
# Flask 应用实例
app = Flask(__name__)

# 默认销量数据文件，格式：date,sales
DATA_FILE = 'sales_data.csv'

def load_sales_data(file_path=None):
    """加载销售数据的辅助函数"""
    sales_data = []
    file_to_use = file_path if file_path else DATA_FILE
    
    if os.path.exists(file_to_use):
        with open(file_to_use, mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                row['sales'] = int(row['sales'])
                sales_data.append(row)
    return sales_data

def calculate_ss_strategy(initial_stock=1500, s_param=500, S_param=2000, lead_time=3, data_file=None, holding_cost_rate=0.5, order_cost=50.0, shortage_cost=50.0):
    """计算(s,S)策略的库存数据

    逐日模拟：在途订单先到货 -> 扣减销量（不足部分记缺货）-> 期末库存 <= s 且无在途订单时
    下单补到 S，订单经 lead_time 天后到达。
    每日成本 = 平均库存 × 持有成本率 + 订货成本 + 缺货量 × 缺货成本。
    """
    sales_data = load_sales_data(data_file)
    inventory_data = []
    current_stock = initial_stock
    
    # 初始化待交付订单队列，格式为: [(到达日期, 订单数量), ...]
    pending_orders = []
    
    for i, item in enumerate(sales_data):
        start_stock = current_stock
        sales = item['sales']
        reorder_quantity = 0
        
        # 检查当天是否有订单到达
        delivery_today = 0
        # 使用临时列表存储需要移除的订单索引
        pending_orders_to_remove = []
        for j, (delivery_date, quantity) in enumerate(pending_orders):
            if delivery_date <= i:  # 使用索引作为天数计数
                delivery_today += quantity
                pending_orders_to_remove.append(j)
        
        # 从高到低删除索引，以避免索引变化问题
        for j in sorted(pending_orders_to_remove, reverse=True):
            pending_orders.pop(j)
        
        # 增加当天到货数量到期初库存
        start_stock += delivery_today
        
        # 计算期末库存，确保不能为负数
        end_stock = max(0, start_stock - sales)
        
        # 如果库存不足，记录缺货量
        shortage = max(0, sales - start_stock)
        
        # (s,S)策略：如果期末库存低于或等于s且没有待交付订单，则订货至S
        if end_stock <= s_param and not pending_orders:  # 只有在没有待交付订单时才触发新订单
            reorder_quantity = S_param - end_stock
            # 不立即增加库存，而是添加到待交付订单队列
            if lead_time > 0:
                delivery_date = i + lead_time  # lead_time天后到达
                pending_orders.append((delivery_date, reorder_quantity))
            else:
                # 如果没有提前期，立即增加库存
                end_stock += reorder_quantity
        
        current_stock = end_stock
        
        # 计算在途订单总量
        in_transit = sum(quantity for _, quantity in pending_orders)
        
        # 计算成本 - 修改为使用平均库存计算库存维持成本
        avg_daily_stock = (start_stock + end_stock) / 2  # 使用平均库存
        daily_holding_cost = avg_daily_stock * holding_cost_rate  # 每日库存维持成本（元/件/天）
        daily_order_cost = order_cost if reorder_quantity > 0 else 0  # 当日订货成本
        daily_shortage_cost = shortage * shortage_cost  # 当日缺货成本
        
        # 输出详细的计算过程日志（可选）
        if reorder_quantity > 0 or shortage > 0:
            print(f"日期: {item['date']}, 期初库存: {start_stock}, 期末库存: {end_stock}, 平均库存: {avg_daily_stock:.2f}, "
                  f"销售: {sales}, 订货: {reorder_quantity}, 缺货: {shortage}, "
                  f"库存成本: {daily_holding_cost:.2f}, 订货成本: {daily_order_cost}, 缺货成本: {daily_shortage_cost:.2f}")
        
        inventory_data.append({
            'date': item['date'],
            'startStock': start_stock,
            'sales': sales,
            'reorder': reorder_quantity,
            'endStock': end_stock,
            'inTransit': in_transit,
            'shortage': shortage,  # 新增缺货量字段
            'status': '等待订单到货' if pending_orders else ('需要订货' if end_stock <= s_param else '正常'),
            'delivery': delivery_today,
            'holdingCost': round(daily_holding_cost, 2),  # 每日库存维持成本
            'orderCost': daily_order_cost,  # 当日订货成本
            'shortageCost': round(daily_shortage_cost, 2)  # 当日缺货成本
        })
    
    return inventory_data

def calculate_qr_strategy(initial_stock=1000, Q_param=500, r_param=200, lead_time=3, data_file=None, holding_cost_rate=0.5, order_cost=50.0, shortage_cost=50.0):
    """计算(Q,r)策略的库存数据

    与 (s,S) 策略的区别：期末库存 <= r 且无在途订单时，固定订货 Q 件。
    """
    sales_data = load_sales_data(data_file)
    inventory_data = []
    current_stock = initial_stock
    
    # 初始化待交付订单队列，格式为: [(到达日期, 订单数量), ...]
    pending_orders = []
    
    for i, item in enumerate(sales_data):
        start_stock = current_stock
        sales = item['sales']
        reorder_quantity = 0
        
        # 检查当天是否有订单到达
        delivery_today = 0
        # 使用临时列表存储需要移除的订单索引
        pending_orders_to_remove = []
        for j, (delivery_date, quantity) in enumerate(pending_orders):
            if delivery_date <= i:  # 使用索引作为天数计数
                delivery_today += quantity
                pending_orders_to_remove.append(j)
        
        # 从高到低删除索引，以避免索引变化问题
        for j in sorted(pending_orders_to_remove, reverse=True):
            pending_orders.pop(j)
        
        # 增加当天到货数量到期初库存
        start_stock += delivery_today
        
        # 计算期末库存，确保不能为负数
        end_stock = max(0, start_stock - sales)
        
        # 如果库存不足，记录缺货量
        shortage = max(0, sales - start_stock)
        
        # (Q,r)策略：如果期末库存低于或等于r且没有待交付订单，则订货Q件
        if end_stock <= r_param and not pending_orders:  # 只有在没有待交付订单时才触发新订单
            reorder_quantity = Q_param
            # 不立即增加库存，而是添加到待交付订单队列
            if lead_time > 0:
                delivery_date = i + lead_time  # lead_time天后到达
                pending_orders.append((delivery_date, reorder_quantity))
            else:
                # 如果没有提前期，立即增加库存
                end_stock += reorder_quantity
        
        current_stock = end_stock
        
        # 计算在途订单总量
        in_transit = sum(quantity for _, quantity in pending_orders)
        
        # 计算成本 - 修改为使用平均库存计算库存维持成本
        avg_daily_stock = (start_stock + end_stock) / 2  # 使用平均库存
        daily_holding_cost = avg_daily_stock * holding_cost_rate  # 每日库存维持成本（元/件/天）
        daily_order_cost = order_cost if reorder_quantity > 0 else 0  # 当日订货成本
        daily_shortage_cost = shortage * shortage_cost  # 当日缺货成本
        
        # 输出详细的计算过程日志（可选）
        if reorder_quantity > 0 or shortage > 0:
            print(f"日期: {item['date']}, 期初库存: {start_stock}, 期末库存: {end_stock}, 平均库存: {avg_daily_stock:.2f}, "
                  f"销售: {sales}, 订货: {reorder_quantity}, 缺货: {shortage}, "
                  f"库存成本: {daily_holding_cost:.2f}, 订货成本: {daily_order_cost}, 缺货成本: {daily_shortage_cost:.2f}")
        
        inventory_data.append({
            'date': item['date'],
            'startStock': start_stock,
            'sales': sales,
            'reorder': reorder_quantity,
            'endStock': end_stock,
            'inTransit': in_transit,
            'shortage': shortage,  # 缺货量字段
            'status': '等待订单到货' if pending_orders else ('需要订货' if end_stock <= r_param else '正常'),
            'arrivals': delivery_today,  # 当日到货量
            'holdingCost': round(daily_holding_cost, 2),  # 每日库存维持成本
            'orderCost': daily_order_cost,  # 当日订货成本
            'shortageCost': round(daily_shortage_cost, 2)  # 当日缺货成本
        })
    
    return inventory_data

def calculate_dp_strategy(initial_stock=800, max_stock=1000, min_stock=200, lead_time=3, data_file=None, holding_cost_rate=0.5, order_cost=50.0, shortage_cost=50.0):
    """计算动态规划策略的库存数据

    这里为简化实现：期末库存 <= min_stock 且无在途订单时，补货到 max_stock。
    完整的季节性和声搜索等优化逻辑见 modsalesDP.py / modsalesHM.py。
    """
    sales_data = load_sales_data(data_file)
    inventory_data = []
    current_stock = initial_stock
    
    # 初始化待交付订单队列，格式为: [(到达日期, 订单数量), ...]
    pending_orders = []
    
    # 动态规划相关的状态和决策
    # 这里使用简化的动态规划逻辑，根据历史销售数据和成本参数计算最优订货量
    
    for i, item in enumerate(sales_data):
        start_stock = current_stock
        sales = item['sales']
        reorder_quantity = 0
        
        # 检查当天是否有订单到达
        delivery_today = 0
        # 使用临时列表存储需要移除的订单索引
        pending_orders_to_remove = []
        for j, (delivery_date, quantity) in enumerate(pending_orders):
            if delivery_date <= i:  # 使用索引作为天数计数
                delivery_today += quantity
                pending_orders_to_remove.append(j)
        
        # 从高到低删除索引，以避免索引变化问题
        for j in sorted(pending_orders_to_remove, reverse=True):
            pending_orders.pop(j)
        
        # 增加当天到货数量到期初库存
        start_stock += delivery_today
        
        # 计算期末库存，确保不能为负数
        end_stock = max(0, start_stock - sales)
        
        # 如果库存不足，记录缺货量
        shortage = max(0, sales - start_stock)
        
        # 动态规划策略：根据当前库存水平和未来预期需求决定最优订货量
        # 1. 如果期末库存低于最小阈值且没有待交付订单，考虑订货
        if end_stock <= min_stock and not pending_orders:
            # 计算最优订货量 - 这里使用简化逻辑
            # 理想情况下，这里应该运行完整的动态规划算法来计算最优订货量
            # 但为了演示，我们使用一个简单的规则：订货到max_stock水平
            reorder_quantity = max_stock - end_stock
            
            # 不立即增加库存，而是添加到待交付订单队列
            if lead_time > 0:
                delivery_date = i + lead_time  # lead_time天后到达
                pending_orders.append((delivery_date, reorder_quantity))
            else:
                # 如果没有提前期，立即增加库存
                end_stock += reorder_quantity
        
        current_stock = end_stock
        
        # 计算在途订单总量
        in_transit = sum(quantity for _, quantity in pending_orders)
        
        # 计算成本 - 使用平均库存计算库存维持成本
        avg_daily_stock = (start_stock + end_stock) / 2  # 使用平均库存
        daily_holding_cost = avg_daily_stock * holding_cost_rate  # 每日库存维持成本（元/件/天）
        daily_order_cost = order_cost if reorder_quantity > 0 else 0  # 当日订货成本
        daily_shortage_cost = shortage * shortage_cost  # 当日缺货成本
        
        # 输出详细的计算过程日志（可选）
        if reorder_quantity > 0 or shortage > 0:
            print(f"日期: {item['date']}, 期初库存: {start_stock}, 期末库存: {end_stock}, 平均库存: {avg_daily_stock:.2f}, "
                  f"销售: {sales}, 订货: {reorder_quantity}, 缺货: {shortage}, "
                  f"库存成本: {daily_holding_cost:.2f}, 订货成本: {daily_order_cost}, 缺货成本: {daily_shortage_cost:.2f}")
        
        inventory_data.append({
            'date': item['date'],
            'startStock': start_stock,
            'sales': sales,
            'reorder': reorder_quantity,
            'endStock': end_stock,
            'inTransit': in_transit,
            'shortage': shortage,  # 缺货量字段
            'status': '等待订单到货' if pending_orders else ('需要订货' if end_stock <= min_stock else '正常'),
            'arrivals': delivery_today,  # 当日到货量
            'holdingCost': round(daily_holding_cost, 2),  # 每日库存维持成本
            'orderCost': daily_order_cost,  # 当日订货成本
            'shortageCost': round(daily_shortage_cost, 2)  # 当日缺货成本
        })
    
    return inventory_data

# ==================== CSV 读写与参数持久化辅助函数 ====================
def save_strategy_data(inventory_data, strategy_type):
    """将库存策略数据保存到CSV文件中
    
    Args:
        inventory_data (list): 库存策略计算结果
        strategy_type (str): 策略类型，'ss'、'qr'或'dp'
    """
    if strategy_type.lower() == 'ss':
        filename = 'sales_datasS.csv'
    elif strategy_type.lower() == 'qr':
        filename = 'sales_dataQr.csv'
    else:
        filename = 'sales_datasDP.csv'
    
    # 准备写入的数据，格式为(date,sales,inventory,reorder)
    rows = [['date', 'sales', 'inventory', 'reorder']]  # 表头
    for item in inventory_data:
        # 确保数据类型正确
        try:
            row = [
                item['date'],
                int(item['sales']),
                int(item['startStock']),  # 使用期初库存作为inventory
                int(item['reorder'])
            ]
            rows.append(row)
        except (KeyError, ValueError) as e:
            print(f"数据转换错误: {e}, 跳过该记录: {item}")
            continue
    
    # 写入CSV文件
    with open(filename, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerows(rows)

def load_strategy_data(strategy_type):
    """从CSV文件中加载库存策略数据
    
    Args:
        strategy_type (str): 策略类型，'ss'、'qr'、'dp'或'hm'
        
    Returns:
        list: 库存策略数据列表
    """
    if strategy_type.lower() == 'ss':
        filename = 'sales_datasS.csv'
    elif strategy_type.lower() == 'qr':
        filename = 'sales_dataQr.csv'
    elif strategy_type.lower() == 'hm':
        filename = 'sales_datasHM.csv'
    else:
        filename = 'sales_datasDP.csv'
    
    strategy_data = []
    if os.path.exists(filename):
        try:
            with open(filename, mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # 确保数值字段为数字类型
                    for key in ['sales', 'inventory', 'reorder']:
                        if key in row:
                            try:
                                row[key] = int(row[key])
                            except ValueError:
                                print(f"警告: 无法将字段 {key} 的值 '{row[key]}' 转换为整数，设置为0")
                                row[key] = 0
                    strategy_data.append(row)
        except Exception as e:
            print(f"加载策略数据文件 {filename} 时出错: {e}")
    
    return strategy_data

def get_initial_stock_from_csv(strategy_type):
    """从CSV文件获取第一天的库存作为初始库存
    
    Args:
        strategy_type (str): 策略类型，'ss'、'qr'、'dp'或'hm'
    
    Returns:
        int: 初始库存值，如果文件不存在或读取失败则返回默认值
    """
    if strategy_type.lower() == 'ss':
        filename = 'sales_datasS.csv'
        default_value = 1500
    elif strategy_type.lower() == 'qr':
        filename = 'sales_dataQr.csv'
        default_value = 1000
    elif strategy_type.lower() == 'hm':
        filename = 'sales_datasHM.csv'
        default_value = 800
    else:
        filename = 'sales_datasDP.csv'
        default_value = 800
    
    if os.path.exists(filename):
        try:
            with open(filename, mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                first_row = next(reader, None)
                if first_row and 'inventory' in first_row:
                    try:
                        return int(first_row['inventory'])
                    except (ValueError, TypeError):
                        print(f"无法将CSV中的inventory值转换为整数，使用默认值{default_value}")
        except Exception as e:
            print(f"读取CSV文件获取初始库存时出错: {e}")
    
    return default_value

def load_parameters_from_csv():
    """从parameters.csv文件中加载参数"""
    try:
        if os.path.exists('parameters.csv'):
            with open('parameters.csv', mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                params = next(reader, None)
                if params:
                    return {
                        'qr': {
                            'Q_param': int(params.get('QR-Q', 500)),
                            'r_param': int(params.get('QR-R', 200)),
                            'lead_time': int(params.get('QRLDT', 3)),
                            'holding_cost_rate': float(params.get('QR-HOST', 0.5)),
                            'order_cost': float(params.get('QRCOST', 50)),
                            'shortage_cost': float(params.get('QRSHORTC', 50)) # 添加缺货成本
                        },
                        'ss': {
                            's_param': int(params.get('sS-s', 200)),
                            'S_param': int(params.get('sS-S', 600)),
                            'lead_time': int(params.get('sSLDT', 3)),
                            'holding_cost_rate': float(params.get('sS-HOST', 0.5)),
                            'order_cost': float(params.get('sSCOST', 50)),
                            'shortage_cost': float(params.get('SSHORTC', 50)) # 添加缺货成本
                        },
                        'dp': {
                            'max_stock': int(params.get('DP-MAX', 1000)),
                            'min_stock': int(params.get('DP-MIN', 200)),
                            'lead_time': int(params.get('DPLDT', 3)),
                            'holding_cost_rate': float(params.get('DP-HOST', 0.5)),
                            'order_cost': float(params.get('DPCOST', 50)),
                            'shortage_cost': float(params.get('DPSHORTC', 50))
                        },
                        'hm': {
                            'hms': int(params.get('HM-HMS', 20)),
                            'hmcr': float(params.get('HM-HMCR', 0.9)),
                            'par': float(params.get('HM-PAR', 0.3)),
                            'lead_time': int(params.get('HMLDT', 3)),
                            'holding_cost_rate': float(params.get('HM-HOST', 0.5)),
                            'order_cost': float(params.get('HMCOST', 50)),
                            'shortage_cost': float(params.get('HMSHORTC', 50))
                        }
                    }
    except Exception as e:
        print(f"读取参数文件时出错: {e}")
    
    # 如果无法读取文件或出错，返回默认参数
    return {
        'qr': {
            'Q_param': 500,
            'r_param': 200,
            'lead_time': 3,
            'holding_cost_rate': 0.5,
            'order_cost': 50,
            'shortage_cost': 50
        },
        'ss': {
            's_param': 200,
            'S_param': 600,
            'lead_time': 3,
            'holding_cost_rate': 0.5,
            'order_cost': 50,
            'shortage_cost': 50
        },
        'dp': {
            'max_stock': 1000,
            'min_stock': 200,
            'lead_time': 3,
            'holding_cost_rate': 0.5,
            'order_cost': 50,
            'shortage_cost': 50
        },
        'hm': {
            'hms': 20,
            'hmcr': 0.9,
            'par': 0.3,
            'lead_time': 3,
            'holding_cost_rate': 0.5,
            'order_cost': 50,
            'shortage_cost': 50
        }
    }

def save_parameter_to_csv(strategy_type, param_name, param_value):
    """将修改后的参数保存到CSV文件"""
    try:
        # 参数名映射
        param_mapping = {
            'qr': {
                'Q_param': 'QR-Q',
                'r_param': 'QR-R',
                'lead_time': 'QRLDT',
                'holding_cost_rate': 'QR-HOST',
                'order_cost': 'QRCOST',
                'shortage_cost': 'QRSHORTC' # 添加缺货成本
            },
            'ss': {
                's_param': 'sS-s',
                'S_param': 'sS-S',
                'lead_time': 'sSLDT',
                'holding_cost_rate': 'sS-HOST',
                'order_cost': 'sSCOST',
                'shortage_cost': 'SSHORTC' # 添加缺货成本
            },
            'dp': {
                'max_stock': 'DP-MAX',
                'min_stock': 'DP-MIN',
                'lead_time': 'DPLDT',
                'holding_cost_rate': 'DP-HOST',
                'order_cost': 'DPCOST',
                'shortage_cost': 'DPSHORTC'
            },
            'hm': {
                'hms': 'HM-HMS',
                'hmcr': 'HM-HMCR',
                'par': 'HM-PAR',
                'lead_time': 'HMLDT',
                'holding_cost_rate': 'HM-HOST',
                'order_cost': 'HMCOST',
                'shortage_cost': 'HMSHORTC'
            }
        }
        
        # 读取现有参数
        # 注意：此处文件名写作 parameterS.csv（大写 S），与仓库中的 parameters.csv 大小写不一致；
        # Windows 下两者等价，Linux 下会找不到原文件并新建一份，修改时需留意
        params = {}
        if os.path.exists('parameterS.csv'):
            with open('parameterS.csv', mode='r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                params = next(reader, {})
        
        # 如果没有参数，使用默认值
        if not params:
            params = {
                'QR-Q': '500', 'QR-R': '200', 'QRLDT': '3', 'QR-HOST': '0.5', 'QRCOST': '50', 'QRSHORTC': '50',
                'sS-s': '200', 'sS-S': '600', 'sSLDT': '3', 'sS-HOST': '0.5', 'sSCOST': '50', 'SSHORTC': '50',
                'DP-MAX': '1000', 'DP-MIN': '200', 'DPLDT': '3', 'DP-HOST': '0.5', 'DPCOST': '50', 'DPSHORTC': '50',
                'HM-HMS': '20', 'HM-HMCR': '0.9', 'HM-PAR': '0.3', 'HMLDT': '3', 'HM-HOST': '0.5', 'HMCOST': '50', 'HMSHORTC': '50'
            }
        
        # 更新参数
        if strategy_type in param_mapping and param_name in param_mapping[strategy_type]:
            csv_param_name = param_mapping[strategy_type][param_name]
            params[csv_param_name] = str(param_value)
        
        # 写回CSV文件
        with open('parameterS.csv', mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(params.keys()))
            writer.writeheader()
            writer.writerow(params)
        
        return True
    except Exception as e:
        print(f"保存参数到CSV文件时出错: {e}")
        return False

# ==================== API 路由 ====================
@app.route('/api/inventory-strategy')
def api_inventory_strategy():
    """返回库存策略计算结果 (支持 s,S 策略、Q,r 策略和动态规划策略)

    strategy_type 取 ss / qr / dp，计算完成后会把逐日明细覆盖写入对应 CSV。
    """
    # 获取通用参数
    strategy_type = request.args.get('strategy_type', 'ss')  # 默认为 s,S 策略
    data_file = request.args.get('data_file')  # 数据文件，可选
    
    # 尝试从CSV文件获取初始库存，如果没有提供则使用请求参数
    initial_stock_from_csv = get_initial_stock_from_csv(strategy_type)
    initial_stock = int(request.args.get('initial_stock', initial_stock_from_csv))
    
    lead_time = int(request.args.get('lead_time', 3))
    holding_cost_rate = float(request.args.get('holding_cost_rate', 0.5))
    order_cost = float(request.args.get('order_cost', 50.0))
    shortage_cost = float(request.args.get('shortage_cost', 50.0))  # 新增缺货成本参数
    
    # 策略特定参数
    if strategy_type.lower() == 'ss':
        # (s,S) 策略
        s_param = int(request.args.get('s_param', 500))
        S_param = int(request.args.get('S_param', 2000))
        
        # 参数验证
        if s_param >= S_param:
            return jsonify({'error': '订货点(s)必须小于订货至水平(S)'})
        
        inventory_data = calculate_ss_strategy(
            initial_stock, s_param, S_param, lead_time, 
            data_file, holding_cost_rate, order_cost, shortage_cost  # 传入缺货成本
        )
        
        # 保存计算结果到CSV文件
        save_strategy_data(inventory_data, 'ss')
    elif strategy_type.lower() == 'qr':
        # (Q,r) 策略
        Q_param = int(request.args.get('Q_param', 500))
        r_param = int(request.args.get('r_param', 200))
        
        # 参数验证
        if Q_param <= 0:
            return jsonify({'error': '订货批量(Q)必须大于0'})
        
        if r_param < 0:
            return jsonify({'error': '再订货点(r)不能为负数'})
        
        inventory_data = calculate_qr_strategy(
            initial_stock, Q_param, r_param, lead_time, 
            data_file, holding_cost_rate, order_cost, shortage_cost  # 传入缺货成本
        )
        
        # 保存计算结果到CSV文件
        save_strategy_data(inventory_data, 'qr')
    else:
        # 动态规划策略
        max_stock = int(request.args.get('max_stock', 1000))
        min_stock = int(request.args.get('min_stock', 200))
        
        # 参数验证
        if max_stock <= 0:
            return jsonify({'error': '库存上限必须大于0'})
        
        if min_stock < 0:
            return jsonify({'error': '最小库存阈值不能为负数'})
            
        if min_stock >= max_stock:
            return jsonify({'error': '最小库存阈值必须小于库存上限'})
        
        inventory_data = calculate_dp_strategy(
            initial_stock, max_stock, min_stock, lead_time, 
            data_file, holding_cost_rate, order_cost, shortage_cost
        )
        
        # 保存计算结果到CSV文件
        save_strategy_data(inventory_data, 'dp')
    
    # 通用参数验证
    if initial_stock <= 0:
        return jsonify({'error': '初始库存必须大于0'})
    
    if lead_time < 0:
        return jsonify({'error': '订货提前期不能为负数'})
    
    if holding_cost_rate < 0:
        return jsonify({'error': '库存维持成本不能为负数'})
    
    if order_cost < 0:
        return jsonify({'error': '订货成本不能为负数'})
    
    try:
        # 计算统计信息
        total_reorders = sum(1 for item in inventory_data if item['reorder'] > 0)
        total_reorder_quantity = sum(item['reorder'] for item in inventory_data)
        total_shortage = sum(item['shortage'] for item in inventory_data) if inventory_data else 0
        shortage_days = sum(1 for item in inventory_data if item['shortage'] > 0) if inventory_data else 0
        avg_stock = sum(item['endStock'] for item in inventory_data) / len(inventory_data) if inventory_data else 0
        total_holding_cost = sum(item['holdingCost'] for item in inventory_data) if inventory_data else 0
        total_order_cost = sum(item['orderCost'] for item in inventory_data) if inventory_data else 0
        
        # 计算总缺货成本（如果有）
        total_shortage_cost = 0
        if inventory_data and 'shortageCost' in inventory_data[0]:
            total_shortage_cost = sum(item.get('shortageCost', 0) for item in inventory_data)
        
        total_cost = total_holding_cost + total_order_cost + total_shortage_cost  # 更新总成本计算
        
        # 构建统计信息
        statistics = {
            'total_reorders': total_reorders,
            'total_reorder_quantity': total_reorder_quantity,
            'total_shortage': total_shortage,
            'shortage_days': shortage_days,
            'avg_stock': round(avg_stock, 2),
            'current_stock': inventory_data[-1]['endStock'] if inventory_data else 0,
            'last_update': inventory_data[-1]['date'] if inventory_data else '',
            'lead_time': lead_time,
            'holding_cost_rate': holding_cost_rate,
            'order_cost': order_cost,
            'shortage_cost': shortage_cost,  # 添加缺货成本
            'total_holding_cost': round(total_holding_cost, 2),
            'total_order_cost': round(total_order_cost, 2),
            'total_shortage_cost': round(total_shortage_cost, 2),  # 添加总缺货成本
            'total_cost': round(total_cost, 2)
        }
        
        # 添加策略特定的参数
        if strategy_type.lower() == 'ss':
            statistics.update({
                's_param': s_param,
                'S_param': S_param
            })
        elif strategy_type.lower() == 'qr':
            statistics.update({
                'Q_param': Q_param,
                'r_param': r_param
            })
        else:
            # 动态规划策略
            statistics.update({
                'max_stock': max_stock,
                'min_stock': min_stock,
                'optimal_order': max_stock - min_stock  # 简化的最优订货量计算
            })
        
        return jsonify({
            'inventory_data': inventory_data,
            'statistics': statistics
        })
    except Exception as e:
        return jsonify({'error': str(e)})

# ==================== 页面路由 ====================
@app.route('/')
@app.route('/index')
def index():
    """渲染主页"""
    sales_data = load_sales_data()
    return render_template('index.html', sales_data=sales_data)

@app.route('/kucunsS')
def kucunsS():
    """渲染(s,S)库存管理页面"""
    # 尝试从CSV文件加载数据
    strategy_data = []
    if os.path.exists('sales_datasS.csv'):
        with open('sales_datasS.csv', mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 确保数值字段为数字类型
                for key in ['sales', 'inventory', 'reorder']:
                    if key in row:
                        row[key] = int(row[key])
                strategy_data.append(row)
    else:
        # 如果文件不存在，生成默认数据并保存
        sales_data = load_sales_data()
        if sales_data:
            # 从CSV文件获取初始库存
            initial_stock = get_initial_stock_from_csv('ss')
            # 使用从CSV获取的初始库存计算(s,S)策略数据
            inventory_data = calculate_ss_strategy(initial_stock=initial_stock)
            save_strategy_data(inventory_data, 'ss')
            # 重新加载保存的数据
            strategy_data = load_strategy_data('ss')
    
    return render_template('kucunsS.html', strategy_data=strategy_data)

@app.route('/kucunQr')
def kucunQr():
    """渲染(Q,r)库存管理页面"""
    # 尝试从CSV文件加载数据
    strategy_data = []
    if os.path.exists('sales_dataQr.csv'):
        with open('sales_dataQr.csv', mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 确保数值字段为数字类型
                for key in ['sales', 'inventory', 'reorder']:
                    if key in row:
                        row[key] = int(row[key])
                strategy_data.append(row)
    else:
        # 如果文件不存在，生成默认数据并保存
        sales_data = load_sales_data()
        if sales_data:
            # 从CSV文件获取初始库存
            initial_stock = get_initial_stock_from_csv('qr')
            # 使用从CSV获取的初始库存计算(Q,r)策略数据
            inventory_data = calculate_qr_strategy(initial_stock=initial_stock)
            save_strategy_data(inventory_data, 'qr')
            # 重新加载保存的数据
            strategy_data = load_strategy_data('qr')
            # 备注：上面已按 CSV 初始库存算过一次并落盘，下面又用默认参数重算并覆盖；
            # 属于历史遗留逻辑，为保持页面结果与旧版本一致而保留
            # 使用默认参数计算(Q,r)策略数据
            inventory_data = calculate_qr_strategy()
            save_strategy_data(inventory_data, 'qr')
            # 重新加载保存的数据
            strategy_data = load_strategy_data('qr')
    
    return render_template('kucunQr.html', strategy_data=strategy_data)

@app.route('/kucunDP')
def kucunDP():
    """渲染动态规划库存管理页面"""
    # 尝试从CSV文件加载数据
    strategy_data = []
    if os.path.exists('sales_datasDP.csv'):
        with open('sales_datasDP.csv', mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 确保数值字段为数字类型
                for key in ['sales', 'inventory', 'reorder']:
                    if key in row:
                        row[key] = int(row[key])
                strategy_data.append(row)
    else:
        # 如果文件不存在，生成默认数据并保存
        sales_data = load_sales_data()
        if sales_data:
            # 从CSV文件获取初始库存
            initial_stock = get_initial_stock_from_csv('dp')
            # 使用从CSV获取的初始库存计算动态规划策略数据
            inventory_data = calculate_dp_strategy(initial_stock=initial_stock)
            save_strategy_data(inventory_data, 'dp')
            # 重新加载保存的数据
            strategy_data = load_strategy_data('dp')
    
    return render_template('kucunDP.html', strategy_data=strategy_data)

@app.route('/kucunHM')
def kucunHM():
    """渲染和声搜索算法库存管理页面"""
    # 尝试从CSV文件加载数据
    strategy_data = []
    if os.path.exists('sales_datasHM.csv'):
        with open('sales_datasHM.csv', mode='r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # 确保数值字段为数字类型
                for key in ['sales', 'inventory', 'reorder']:
                    if key in row:
                        row[key] = int(row[key])
                strategy_data.append(row)
    else:
        # 如果文件不存在，生成默认数据并保存
        sales_data = load_sales_data()
        if sales_data:
            # 从CSV文件获取初始库存
            initial_stock = get_initial_stock_from_csv('hm')
            # 使用从CSV获取的初始库存计算和声搜索策略数据
            inventory_data = calculate_hm_strategy(initial_stock=initial_stock)
            save_strategy_data(inventory_data, 'hm')
            # 重新加载保存的数据
            strategy_data = load_strategy_data('hm')
    
    return render_template('kucunHM.html', strategy_data=strategy_data)

@app.route('/retails')
def retails():
    """渲染销售数据页面"""
    sales_data = load_sales_data()
    
    # 如果没有销售数据，生成示例数据
    if not sales_data:
        sales_data = generate_sample_sales_data()
    
    total_sales = sum(item['sales'] for item in sales_data)
    
    start_date_str = ""
    end_date_str = ""
    if sales_data:
        start_date_obj = datetime.datetime.strptime(sales_data[0]['date'], '%Y-%m-%d').date()
        end_date_obj = datetime.datetime.strptime(sales_data[-1]['date'], '%Y-%m-%d').date()
        start_date_str = start_date_obj.strftime('%Y年%m月%d日')
        end_date_obj = end_date_obj.strftime('%Y年%m月%d日')

    return render_template('retails.html', 
                           sales_data=sales_data, 
                           total_sales=total_sales,
                           start_date=start_date_str,
                           end_date=end_date_str)

@app.route('/api/warehouse-status')
def api_warehouse_status():
    """返回仓库状态数据"""
    sales_data = load_sales_data()
    if not sales_data:
        return jsonify({'error': '没有数据'})
    
    # 基于销售数据计算仓库状态
    recent_sales = [item['sales'] for item in sales_data[-30:]]  # 最近30天
    avg_daily_sales = sum(recent_sales) / len(recent_sales) if recent_sales else 0
    
    current_stock = 1000  # 简化，使用固定值
    min_stock = int(avg_daily_sales * 7)  # 7天安全库存
    max_stock = int(avg_daily_sales * 30)  # 30天最大库存
    
    return jsonify({
        'current_stock': current_stock,
        'min_stock': min_stock,
        'max_stock': max_stock,
        'status': '正常' if current_stock > min_stock else '偏低',
        'last_update': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    })

@app.route('/api/daily-data')
def api_daily_data():
    """返回每日数据"""
    sales_data = load_sales_data()
    if not sales_data:
        return jsonify({'error': '没有数据'})
        
    daily_data = []
    current_stock = 1000
    
    for item in sales_data:
        consumption = item['sales']
        # 简化库存逻辑
        reorder = 500 if current_stock < 300 else 0
        current_stock = max(0, current_stock - consumption + reorder)
        
        daily_data.append({
            'date': item['date'],
            'sales': consumption,
            'reorder': reorder,
            'stock': current_stock
        })
    
    return jsonify(daily_data)

def generate_sample_sales_data():
    """生成示例销售数据"""
    sales_data = []
    start_date_obj = datetime.date(2023, 1, 1)
    end_date_obj = datetime.date(2023, 12, 31)
    
    current_date = start_date_obj
    while current_date <= end_date_obj:
        daily_sales = random.randint(300, 1500)  # 每日销售量在300到1500之间
        sales_data.append({
            'date': current_date.strftime('%Y-%m-%d'),
            'sales': daily_sales
        })
        current_date += datetime.timedelta(days=1)
    
    # 将生成的数据保存到CSV文件
    with open(DATA_FILE, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['date', 'sales'])  # 写入表头
        for item in sales_data:
            writer.writerow([item['date'], item['sales']])
    
    return sales_data

@app.route('/api/update-strategy-data', methods=['POST'])
def api_update_strategy_data():
    """更新库存策略数据
    
    接收客户端修改后的策略数据，更新对应的CSV文件
    """
    try:
        data = request.json
        strategy_type = data.get('strategy_type', 'ss')
        updated_data = data.get('data', [])
        
        if not updated_data:
            return jsonify({'error': '没有提供数据'})
        
        # 确定要更新的文件名
        filename = 'sales_datasS.csv' if strategy_type.lower() == 'ss' else 'sales_dataQr.csv'
        
        # 准备写入的数据
        rows = [['date', 'sales', 'inventory', 'reorder']]  # 表头
        for item in updated_data:
            row = [
                item['date'],
                item['sales'],
                item['inventory'],
                item['reorder']
            ]
            rows.append(row)
        
        # 写入CSV文件
        with open(filename, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        
        return jsonify({'success': True, 'message': '数据已成功更新'})
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/strategy-data')
def api_strategy_data():
    """获取库存策略数据
    
    返回指定策略类型的原始数据，供前端展示
    """
    strategy_type = request.args.get('strategy_type', 'ss')
    strategy_data = load_strategy_data(strategy_type)
    
    if not strategy_data:
        return jsonify({'error': '没有数据'})
    
    return jsonify(strategy_data)

@app.route('/api/strategy-params')
def api_strategy_params():
    """获取策略参数
    
    返回指定策略类型的参数，供前端初始化
    """
    strategy_type = request.args.get('strategy_type', 'ss')
    params = load_parameters_from_csv()
    
    if strategy_type.lower() == 'ss':
        return jsonify(params['ss'])
    elif strategy_type.lower() == 'dp':
        return jsonify(params['dp'])
    else:
        return jsonify(params['qr'])

@app.route('/api/sync-param', methods=['POST'])
def api_sync_param():
    """同步单个参数到存储
    
    接收客户端发送的单个参数修改，并应用到库存策略计算
    """
    try:
        data = request.json
        strategy_type = data.get('strategy_type', 'ss')
        param_name = data.get('param_name', '')
        param_value = data.get('param_value', '')
        
        if not param_name or param_value == '':
            return jsonify({'error': '参数名称或值无效'})
        
        # 加载当前CSV数据
        strategy_data = load_strategy_data(strategy_type)
        if not strategy_data:
            return jsonify({'error': '无法加载策略数据'})
        
        # 处理初始库存的特殊情况
        if param_name == 'initial_stock':
            # 验证初始库存值
            try:
                initial_stock = int(param_value)
                if initial_stock <= 0:
                    return jsonify({'error': '初始库存必须大于0'})
            except ValueError:
                return jsonify({'error': '初始库存必须是有效的数字'})
            
            # 如果CSV文件存在，更新第一行的库存值
            if strategy_type.lower() == 'ss':
                filename = 'sales_datasS.csv'
            elif strategy_type.lower() == 'qr':
                filename = 'sales_dataQr.csv'
            else:
                filename = 'sales_datasDP.csv'
            
            if os.path.exists(filename):
                rows = []
                with open(filename, mode='r', newline='', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    rows = list(reader)
                
                if len(rows) > 1:  # 确保至少有表头和一行数据
                    # 更新第一行的库存值
                    rows[1][2] = str(initial_stock)  # 第三列是inventory
                    
                    # 写回文件
                    with open(filename, mode='w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerows(rows)
                    
                    # 直接返回成功，无需重新计算整个策略
                    return jsonify({
                        'success': True,
                        'message': f'初始库存已更新为 {initial_stock}'
                    })
        
        # 将参数保存到参数文件
        save_parameter_to_csv(strategy_type.lower(), param_name, param_value)
        
        # 获取初始库存
        initial_stock = get_initial_stock_from_csv(strategy_type)
        
        # 获取现有的策略参数
        params = load_parameters_from_csv()
        
        if strategy_type.lower() == 'ss':
            # (s,S)策略参数
            s_param = params['ss']['s_param']
            S_param = params['ss']['S_param']
            lead_time = params['ss']['lead_time']
            holding_cost_rate = params['ss']['holding_cost_rate']
            order_cost = params['ss']['order_cost']
            shortage_cost = params['ss']['shortage_cost']  # 添加缺货成本
            
            # 更新参数
            if param_name == 's_param':
                s_param = int(param_value)
            elif param_name == 'S_param':
                S_param = int(param_value)
            elif param_name == 'lead_time':
                lead_time = int(param_value)
            elif param_name == 'holding_cost_rate':
                holding_cost_rate = float(param_value)
            elif param_name == 'order_cost':
                order_cost = float(param_value)
            elif param_name == 'shortage_cost':
                shortage_cost = float(param_value)  # 处理缺货成本参数
            
            # 重新计算策略
            inventory_data = calculate_ss_strategy(
                initial_stock=initial_stock,
                s_param=s_param,
                S_param=S_param,
                lead_time=lead_time,
                holding_cost_rate=holding_cost_rate,
                order_cost=order_cost,
                shortage_cost=shortage_cost  # 传入缺货成本
            )
            
            # 保存到CSV
            save_strategy_data(inventory_data, 'ss')
            
        elif strategy_type.lower() == 'dp':
            # 动态规划策略参数
            max_stock = params['dp']['max_stock']
            min_stock = params['dp']['min_stock']
            lead_time = params['dp']['lead_time']
            holding_cost_rate = params['dp']['holding_cost_rate']
            order_cost = params['dp']['order_cost']
            shortage_cost = params['dp']['shortage_cost']
            
            # 更新参数
            if param_name == 'max_stock':
                max_stock = int(param_value)
            elif param_name == 'min_stock':
                min_stock = int(param_value)
            elif param_name == 'lead_time':
                lead_time = int(param_value)
            elif param_name == 'holding_cost_rate':
                holding_cost_rate = float(param_value)
            elif param_name == 'order_cost':
                order_cost = float(param_value)
            elif param_name == 'shortage_cost':
                shortage_cost = float(param_value)
            
            # 重新计算策略
            inventory_data = calculate_dp_strategy(
                initial_stock=initial_stock,
                max_stock=max_stock,
                min_stock=min_stock,
                lead_time=lead_time,
                holding_cost_rate=holding_cost_rate,
                order_cost=order_cost,
                shortage_cost=shortage_cost
            )
            
            # 保存到CSV
            save_strategy_data(inventory_data, 'dp')
            
        else:
            # (Q,r)策略参数
            Q_param = params['qr']['Q_param']
            r_param = params['qr']['r_param']
            lead_time = params['qr']['lead_time']
            holding_cost_rate = params['qr']['holding_cost_rate']
            order_cost = params['qr']['order_cost']
            shortage_cost = params['qr']['shortage_cost']  # 添加缺货成本
            
            # 更新参数
            if param_name == 'Q_param':
                Q_param = int(param_value)
            elif param_name == 'r_param':
                r_param = int(param_value)
            elif param_name == 'lead_time':
                lead_time = int(param_value)
            elif param_name == 'holding_cost_rate':
                holding_cost_rate = float(param_value)
            elif param_name == 'order_cost':
                order_cost = float(param_value)
            elif param_name == 'shortage_cost':
                shortage_cost = float(param_value)  # 处理缺货成本参数
            
            # 重新计算策略
            inventory_data = calculate_qr_strategy(
                initial_stock=initial_stock,
                Q_param=Q_param,
                r_param=r_param,
                lead_time=lead_time,
                holding_cost_rate=holding_cost_rate,
                order_cost=order_cost,
                shortage_cost=shortage_cost  # 传入缺货成本
            )
            
            # 保存到CSV
            save_strategy_data(inventory_data, 'qr')
        
        return jsonify({
            'success': True, 
            'message': f'参数 {param_name} 已更新为 {param_value}',
            'data': inventory_data[-5:]  # 返回最后5条数据以供参考
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/optimize-dp-params', methods=['POST'])
def api_optimize_dp_params():
    """优化动态规划策略参数
    
    使用简化的动态规划方法计算最优的库存上限和最小库存阈值
    """
    try:
        data = request.json
        initial_stock = data.get('initial_stock', 800)
        holding_cost_rate = data.get('holding_cost_rate', 0.5)
        order_cost = data.get('order_cost', 50)
        shortage_cost = data.get('shortage_cost', 50)
        lead_time = data.get('lead_time', 3)
        
        # 加载销售数据
        sales_data = load_sales_data('sales_datasDP.csv')
        if not sales_data:
            # 尝试加载默认数据
            sales_data = load_sales_data()
            
        if not sales_data:
            return jsonify({'error': '没有可用的销售数据'})
        
        # 计算每日平均销售量
        avg_daily_sales = sum(item['sales'] for item in sales_data) / len(sales_data)
        
        # 计算安全库存 - 基于提前期内的需求
        safety_stock = avg_daily_sales * lead_time * 1.2  # 增加20%的安全边际
        
        # 计算经济订货批量 (EOQ)
        annual_demand = avg_daily_sales * 365
        annual_holding_cost = holding_cost_rate * 365
        eoq = round(((2 * annual_demand * order_cost) / annual_holding_cost) ** 0.5)
        
        # 根据EOQ和安全库存设置参数
        min_stock = round(safety_stock)
        max_stock = round(min_stock + eoq)
        
        # 返回优化后的参数
        return jsonify({
            'success': True,
            'params': {
                'max_stock': max_stock,
                'min_stock': min_stock
            },
            'calculations': {
                'avg_daily_sales': round(avg_daily_sales, 2),
                'safety_stock': round(safety_stock, 2),
                'eoq': eoq
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)})

@app.route('/api/strategy-data-hm')
def api_strategy_data_hm():
    """获取和声搜索策略数据"""
    strategy_data = load_strategy_data('hm')
    
    if not strategy_data:
        return jsonify({'error': '没有数据'})
    
    return jsonify(strategy_data)

@app.route('/api/harmony-search-params')
def api_harmony_search_params():
    """获取和声搜索算法参数"""
    params = load_parameters_from_csv()
    return jsonify(params['hm'])

@app.route('/api/calculate-harmony-search', methods=['POST'])
def api_calculate_harmony_search():
    """执行和声搜索算法计算"""
    try:
        data = request.json
        
        # 参数获取
        initial_stock = data.get('initial_stock', 800)
        hms = data.get('hms', 20)
        hmcr = data.get('hmcr', 0.9)
        par = data.get('par', 0.3)
        lead_time = data.get('lead_time', 3)
        holding_cost_rate = data.get('holding_cost_rate', 0.5)
        order_cost = data.get('order_cost', 50.0)
        shortage_cost = data.get('shortage_cost', 50.0)
        
        # 执行和声搜索策略计算
        inventory_data = calculate_hm_strategy(
            initial_stock=initial_stock,
            hms=hms,
            hmcr=hmcr,
            par=par,
            lead_time=lead_time,
            holding_cost_rate=holding_cost_rate,
            order_cost=order_cost,
            shortage_cost=shortage_cost
        )
        
        # 保存结果到CSV
        save_strategy_data(inventory_data, 'hm')
        
        # 计算统计信息
        total_reorders = sum(1 for item in inventory_data if item['reorder'] > 0)
        total_reorder_quantity = sum(item['reorder'] for item in inventory_data)
        total_shortage = sum(item['shortage'] for item in inventory_data) if inventory_data else 0
        shortage_days = sum(1 for item in inventory_data if item['shortage'] > 0) if inventory_data else 0
        avg_stock = sum(item['endStock'] for item in inventory_data) / len(inventory_data) if inventory_data else 0
        total_holding_cost = sum(item['holdingCost'] for item in inventory_data) if inventory_data else 0
        total_order_cost = sum(item['orderCost'] for item in inventory_data) if inventory_data else 0
        total_shortage_cost = sum(item['shortageCost'] for item in inventory_data) if inventory_data else 0
        total_cost = total_holding_cost + total_order_cost + total_shortage_cost
        
        statistics = {
            'total_reorders': total_reorders,
            'total_reorder_quantity': total_reorder_quantity,
            'total_shortage': total_shortage,
            'shortage_days': shortage_days,
            'avg_stock': round(avg_stock, 2),
            'current_stock': inventory_data[-1]['endStock'] if inventory_data else 0,
            'last_update': inventory_data[-1]['date'] if inventory_data else '',
            'hms': hms,
            'hmcr': hmcr,
            'par': par,
            'lead_time': lead_time,
            'holding_cost_rate': holding_cost_rate,
            'order_cost': order_cost,
            'shortage_cost': shortage_cost,
            'total_holding_cost': round(total_holding_cost, 2),
            'total_order_cost': round(total_order_cost, 2),
            'total_shortage_cost': round(total_shortage_cost, 2),
            'total_cost': round(total_cost, 2)
        }
        
        return jsonify({
            'success': True,
            'message': '和声搜索算法计算完成',
            'inventory_data': inventory_data,
            'statistics': statistics
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'计算出错: {str(e)}'
        })

if __name__ == '__main__':
    # 开发模式启动：默认监听 127.0.0.1:5000；debug=True 会开启自动重载与调试器
    # 若需对外提供服务，请改用生产级 WSGI 服务器并关闭 debug
    app.run(debug=True)

