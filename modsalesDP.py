import csv
import random
from typing import List, Dict, Tuple
import os
import sys
import locale
# 系统编码配置
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
if sys.platform.startswith('win'):
    locale.setlocale(locale.LC_ALL, 'chs')
def read_sales_data(filename: str) -> List[dict]:
    """读取销售数据CSV文件，保持所有列的数据"""
    data = []
    with open(filename, 'r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            # 将销售数据转换为整数，其他列保持原样
            row['sales'] = int(row['sales'])
            data.append(row)
    return data

def modify_to_uniform_value(data: List[dict], uniform_value: int) -> List[dict]:
    """将所有销售数据修改为统一值，保持其他列不变"""
    modified_data = []
    for row in data:
        new_row = row.copy()
        new_row['sales'] = uniform_value
        modified_data.append(new_row)
    return modified_data

def modify_to_random_values(data: List[dict], min_value: int = 300, max_value: int = 1500, random_values: List[int] = None) -> List[dict]:
    """将所有销售数据修改为随机值，保持其他列不变"""
    modified_data = []
    
    # 如果没有提供随机值列表，则生成新的随机值
    if random_values is None:
        random_values = [random.randint(min_value, max_value) for _ in range(len(data))]
    
    for i, row in enumerate(data):
        new_row = row.copy()
        new_row['sales'] = random_values[i] if i < len(random_values) else random.randint(min_value, max_value)
        modified_data.append(new_row)
    
    return modified_data, random_values

def modify_to_seasonal_values(data: List[dict], 
                              normal_min: int = 300, normal_max: int = 1000,
                              summer_min: int = 800, summer_max: int = 2000,
                              random_values: List[int] = None) -> List[dict]:
    """
    将销售数据修改为季节性波动的随机值，6、7、8月为夏季高峰
    
    参数:
    data: 原始销售数据列表
    normal_min: 非夏季月份的最小值
    normal_max: 非夏季月份的最大值
    summer_min: 夏季月份(6,7,8月)的最小值
    summer_max: 夏季月份(6,7,8月)的最大值
    random_values: 预生成的随机值列表，如果为None则生成新的随机值
    
    返回:
    modified_data: 修改后的数据
    random_values: 使用的随机值列表，可用于保持一致性
    """
    modified_data = []
    
    # 如果没有提供随机值列表，则生成新的随机值
    if random_values is None:
        random_values = []
        for row in data:
            # 从日期字符串中提取月份
            month = 0
            date_str = row.get('date', '')
            if date_str and len(date_str) >= 7:  # 格式为 "yyyy-mm-dd"
                try:
                    month = int(date_str.split('-')[1])  # 提取月份部分并转为整数
                except (ValueError, IndexError):
                    month = 0
            
            if month in [6, 7, 8]:  # 夏季月份
                random_values.append(random.randint(summer_min, summer_max))
            else:  # 非夏季月份
                random_values.append(random.randint(normal_min, normal_max))
    
    for i, row in enumerate(data):
        new_row = row.copy()
        new_row['sales'] = random_values[i] if i < len(random_values) else random.randint(normal_min, normal_max)
        modified_data.append(new_row)
    
    return modified_data, random_values

def save_sales_data(data: List[dict], filename: str):
    """保存修改后的销售数据到CSV文件，保持原有的列结构"""
    if not data:
        return
    
    # 获取所有列名，保持原始顺序
    fieldnames = list(data[0].keys())
    
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

def modify_sales_data(input_file: str, output_file: str, mode: str, **kwargs):
    """
    修改销售数据的主函数
    
    参数:
    input_file: 输入CSV文件路径
    output_file: 输出CSV文件路径
    mode: 修改模式 ('uniform', 'random' 或 'seasonal')
    **kwargs: 额外参数
        - uniform_value: 统一值模式下的目标值
        - min_value: 随机值模式下的最小值
        - max_value: 随机值模式下的最大值
        - random_values: 随机值模式下的预生成随机值列表
        - normal_min: 季节性模式下非夏季月份的最小值
        - normal_max: 季节性模式下非夏季月份的最大值
        - summer_min: 季节性模式下夏季月份的最小值
        - summer_max: 季节性模式下夏季月份的最大值
    """
    # 读取原始数据
    data = read_sales_data(input_file)
    print(f"读取了 {len(data)} 条销售记录")
    
    # 根据模式修改数据
    if mode == 'uniform':
        uniform_value = kwargs.get('uniform_value', 1000)
        modified_data = modify_to_uniform_value(data, uniform_value)
        print(f"所有销售数据已修改为统一值: {uniform_value}")
        return modified_data, None
    elif mode == 'random':
        min_value = kwargs.get('min_value', 300)
        max_value = kwargs.get('max_value', 1500)
        random_values = kwargs.get('random_values', None)
        modified_data, new_random_values = modify_to_random_values(data, min_value, max_value, random_values)
        print(f"所有销售数据已修改为随机值 (范围: {min_value}-{max_value})")
        return modified_data, new_random_values
    elif mode == 'seasonal':
        normal_min = kwargs.get('normal_min', 300)
        normal_max = kwargs.get('normal_max', 1000)
        summer_min = kwargs.get('summer_min', 800)
        summer_max = kwargs.get('summer_max', 2000)
        random_values = kwargs.get('random_values', None)
        modified_data, new_random_values = modify_to_seasonal_values(
            data, normal_min, normal_max, summer_min, summer_max, random_values)
        print(f"销售数据已修改为季节性波动值 (非夏季: {normal_min}-{normal_max}, 夏季: {summer_min}-{summer_max})")
        return modified_data, new_random_values
    else:
        raise ValueError("模式必须是 'uniform', 'random' 或 'seasonal'")
    
    # 保存修改后的数据
    save_sales_data(modified_data, output_file)
    print(f"修改后的数据已保存到: {output_file}")

def apply_dp_strategy(data: List[dict], lead_time: int = 3) -> List[dict]:
    """
    使用动态规划策略优化库存管理，重点优化订货决策
    
    核心策略:
    1. 预测季节性需求变化（夏季6-8月销量大幅增加）
    2. 动态调整订货提前期（夏季缩短提前期）
    3. 智能订货量决策（根据预测需求和库存状态）
    4. 避免缺货的同时控制库存成本 - 调高安全库存以减少缺货成本
    
    参数:
    data: 原始销售和库存数据
    lead_time: 基础订货提前期
    
    返回:
    optimized_data: 优化后的数据，重点是reorder列
    """
    print("应用季节性感知的动态规划库存优化策略...")
    
    # 核心参数设置 - 调高安全库存以应对高缺货成本
    max_inventory = 1400     # 增加最大库存容量
    safety_stock_normal = 350    # 大幅提高正常期安全库存
    safety_stock_summer = 600    # 大幅提高夏季安全库存
    safety_stock_pre_summer = 450  # 大幅提高夏季前安全库存
    
    # 季节性参数
    summer_months = [6, 7, 8]
    pre_summer_months = [4, 5]  # 4-5月开始为夏季做准备
    post_summer_months = [9] # 9月夏季结束后
    
    # 动态提前期设置
    lead_time_normal = lead_time      # 正常提前期
    lead_time_summer = max(1, lead_time - 1)  # 夏季缩短提前期
    lead_time_pre_summer = lead_time  # 夏季前保持正常提前期
    
    # 备忘录用于动态规划决策
    memo = {}
    
    # 分析历史销售数据，建立季节性预测模型
    monthly_sales = {}
    for i, row in enumerate(data):
        date_str = row.get('date', '')
        if date_str and len(date_str) >= 7:
            try:
                month = int(date_str.split('-')[1])
                if month not in monthly_sales:
                    monthly_sales[month] = []
                monthly_sales[month].append(int(row['sales']))
            except (ValueError, IndexError):
                pass
    
    # 计算各月份平均销售量
    monthly_avg_sales = {}
    for month, sales_list in monthly_sales.items():
        monthly_avg_sales[month] = sum(sales_list) / len(sales_list)
    
    # 预计算整年的季节性需求预测 - 增加预测缓冲
    seasonal_demand_forecast = []
    for i, row in enumerate(data):
        date_str = row.get('date', '')
        base_demand = int(row['sales'])
        
        if date_str and len(date_str) >= 7:
            try:
                month = int(date_str.split('-')[1])
                # 根据月份调整需求预测 - 增加缓冲系数
                if month in summer_months:
                    # 夏季需求预测：实际销量 + 50%缓冲
                    forecast_demand = int(base_demand * 1.5)
                elif month in pre_summer_months:
                    # 夏季前需求预测：实际销量 + 40%缓冲
                    forecast_demand = int(base_demand * 1.4)
                else:
                    # 正常期需求预测：实际销量 + 25%缓冲
                    forecast_demand = int(base_demand * 1.25)
                
                seasonal_demand_forecast.append(forecast_demand)
            except (ValueError, IndexError):
                seasonal_demand_forecast.append(base_demand)
        else:
            seasonal_demand_forecast.append(base_demand)
    
    # 主要库存优化循环
    modified_data = []
    current_inventory = 800  # 初始库存
    pending_orders = []  # 在途订单: [(到达日期, 数量), ...]
    
    for i, row in enumerate(data):
        new_row = row.copy()
        
        # 获取当前日期和月份
        date_str = row.get('date', '')
        current_month = 0
        if date_str and len(date_str) >= 7:
            try:
                current_month = int(date_str.split('-')[1])
            except (ValueError, IndexError):
                pass
        
        # 确定当前季节类型
        if current_month in summer_months:
            season_type = 'summer'
            current_safety_stock = safety_stock_summer
            current_lead_time = lead_time_summer
        elif current_month in pre_summer_months:
            season_type = 'pre_summer'
            current_safety_stock = safety_stock_pre_summer
            current_lead_time = lead_time_pre_summer
        elif current_month in post_summer_months:
            season_type = 'post_summer'
            current_safety_stock = safety_stock_normal * 1.2  # 夏季后稍微提高
            current_lead_time = lead_time_normal
        else:
            season_type = 'normal'
            current_safety_stock = safety_stock_normal
            current_lead_time = lead_time_normal
        
        # 处理在途订单到货
        delivery_today = 0
        orders_to_remove = []
        for j, (delivery_date, quantity) in enumerate(pending_orders):
            if delivery_date <= i:
                delivery_today += quantity
                orders_to_remove.append(j)
        
        # 移除已到货的订单
        for j in sorted(orders_to_remove, reverse=True):
            pending_orders.pop(j)
        
        # 更新库存：加上到货量
        current_inventory += delivery_today
        
        # 记录期初库存
        start_inventory = current_inventory
        
        # 当天销售
        today_sales = int(row['sales'])
        
        # 更新库存：减去销售量
        current_inventory = max(0, current_inventory - today_sales)
        
        # 计算在途订单总量
        in_transit = sum(qty for _, qty in pending_orders)
        
        # 计算有效库存水平 = 当前库存 + 在途订单
        effective_inventory = current_inventory + in_transit
        
        # 动态规划决策：确定最优订货量
        reorder_amount = 0
        
        # 预测未来需求（考虑提前期和额外缓冲期）
        forecast_window = current_lead_time + 10  # 增加预测窗口
        future_demand = 0
        
        for j in range(i + 1, min(i + 1 + forecast_window, len(seasonal_demand_forecast))):
            future_demand += seasonal_demand_forecast[j]
        
        # 如果预测期不足，使用当月平均值补充
        if forecast_window > len(seasonal_demand_forecast) - i - 1:
            remaining_days = forecast_window - (len(seasonal_demand_forecast) - i - 1)
            if current_month in monthly_avg_sales:
                future_demand += monthly_avg_sales[current_month] * remaining_days * 1.3  # 增加缓冲
        
        # 检查是否需要提前为夏季做准备 - 增加储备量
        approaching_summer_boost = 0
        if season_type in ['normal', 'pre_summer'] and current_month in [3, 4, 5]:
            # 3-5月份提前为夏季储备
            summer_avg = monthly_avg_sales.get(6, 400) + monthly_avg_sales.get(7, 400) + monthly_avg_sales.get(8, 400)
            summer_avg = summer_avg / 3 if summer_avg > 0 else 400
            approaching_summer_boost = int(summer_avg * 0.8)  # 增加额外储备到80%
        
        # 目标库存水平计算 - 大幅提高目标库存
        target_inventory = max(
            current_safety_stock,  # 基础安全库存
            int(future_demand * 1.0),  # 未来需求的100%（从80%提高）
            current_safety_stock + approaching_summer_boost  # 季节性额外储备
        )
        
        # 确保目标库存不超过最大容量
        target_inventory = min(target_inventory, max_inventory)
        
        # 动态规划状态键
        state_key = (
            min(current_inventory // 50, 30),  # 离散化当前库存
            min(in_transit // 50, 30),        # 离散化在途订单
            current_month,                      # 当前月份
            min(int(future_demand) // 100, 50) # 离散化未来需求
        )
        
        # 检查备忘录中是否有最优决策
        if state_key in memo:
            reorder_amount = memo[state_key]
        else:
            # 计算最优订货量
            if effective_inventory < target_inventory:
                # 需要订货
                shortage = target_inventory - effective_inventory
                
                # 根据季节调整订货量 - 增加订货量
                if season_type == 'summer':
                    # 夏季：订货至接近最大容量
                    reorder_amount = min(shortage + 200, max_inventory - effective_inventory)
                elif season_type == 'pre_summer':
                    # 夏季前：大幅增加订货量
                    reorder_amount = min(shortage + 150, max_inventory - effective_inventory)
                else:
                    # 正常期：增加订货量
                    reorder_amount = min(shortage + 100, max_inventory - effective_inventory)
                
                # 确保订货量为正数且实际可行
                reorder_amount = max(0, reorder_amount)
                
                # 防止过度订货
                if effective_inventory + reorder_amount > max_inventory:
                    reorder_amount = max(0, max_inventory - effective_inventory)
            
            # 存储到备忘录
            memo[state_key] = reorder_amount
        
        # 如果决定订货且没有在途订单冲突
        if reorder_amount > 0:
            # 放宽订单冲突检查，允许更频繁的订货
            has_pending_order = any(delivery_date <= i + current_lead_time for delivery_date, _ in pending_orders)
            
            if not has_pending_order:
                delivery_date = i + current_lead_time
                pending_orders.append((delivery_date, reorder_amount))
            else:
                # 如果有即将到达的订单，但库存很低，仍然允许紧急订货
                if effective_inventory < current_safety_stock * 0.5:
                    delivery_date = i + current_lead_time + 1  # 稍微延后
                    pending_orders.append((delivery_date, reorder_amount))
                else:
                    reorder_amount = 0
        
        # 记录数据
        new_row['inventory'] = start_inventory
        new_row['reorder'] = reorder_amount
        modified_data.append(new_row)
        
        # 调试信息（可选）
        if reorder_amount > 0 or current_inventory < current_safety_stock * 0.5:
            print(f"日期: {date_str}, 月份: {current_month}, 季节: {season_type}, "
                  f"期初库存: {start_inventory}, 销售: {today_sales}, 期末库存: {current_inventory}, "
                  f"有效库存: {effective_inventory}, 目标库存: {target_inventory}, 订货: {reorder_amount}")
    
    print(f"动态规划优化完成。使用了 {len(memo)} 个状态决策。")
    return modified_data

def read_and_optimize_with_dp(input_file: str, output_file: str, lead_time: int = 3):
    """
    读取销售数据，应用动态规划策略，并保存结果
    
    参数:
    input_file: 输入CSV文件路径
    output_file: 输出CSV文件路径
    lead_time: 订货提前期，默认为3天
    """
    try:
        # 读取原始数据
        data = read_sales_data(input_file)
        print(f"读取了 {len(data)} 条销售记录")
        
        # 应用动态规划策略
        optimized_data = apply_dp_strategy(data, lead_time)
        print(f"已应用动态规划策略优化库存管理 (订货提前期: {lead_time}天)")
        
        # 保存修改后的数据
        save_sales_data(optimized_data, output_file)
        print(f"优化后的数据已保存到: {output_file}")
        
        return optimized_data
    except FileNotFoundError:
        print(f"错误: 文件 {input_file} 不存在")
        return None
    except Exception as e:
        print(f"错误: 处理文件时出现问题: {e}")
        return None

def main():
    """主函数 - 交互式修改销售数据或应用动态规划策略"""
    # 所有需要修改的CSV文件列表
    csv_files = [
        "sales_data.csv",
        "sales_dataQr.csv", 
        "sales_dataRs.csv",
        "sales_datasS.csv",
        "sales_datasDP.csv"  # 添加 DP 策略数据文件
    ]
    
    print("=== 销售数据修改与优化工具 ===")
    print("请选择操作:")
    print("1. 修改销售数据 (统一值/随机值/季节波动)")
    print("2. 应用动态规划策略优化库存管理")
    
    while True:
        try:
            op_choice = input("\n请输入选择 (1, 2): ").strip()
            if op_choice in ['1', '2']:
                break
            else:
                print("请输入有效选择 (1, 2)")
        except KeyboardInterrupt:
            print("\n操作已取消")
            return
    
    if op_choice == '1':
        # 原有的销售数据修改功能
        print("\n请选择修改模式:")
        print("1. 统一值 (所有销售数据设为相同值)")
        print("2. 随机值 (销售数据设为指定范围内的随机值)")
        print("3. 季节波动 (销售数据根据季节性变化，6、7、8月份可单独设置)")
        
        while True:
            try:
                mode_choice = input("\n请输入选择 (1, 2, 3): ").strip()
                if mode_choice in ['1', '2', '3']:
                    break
                else:
                    print("请输入有效选择 (1, 2, 3)")
            except KeyboardInterrupt:
                print("\n操作已取消")
                return
        
        # 根据选择获取参数
        if mode_choice == '1':
            # 统一值模式
            while True:
                try:
                    uniform_value = int(input("请输入统一的销售值: "))
                    if uniform_value >= 0:
                        break
                    else:
                        print("请输入非负整数")
                except ValueError:
                    print("请输入有效的整数")
                except KeyboardInterrupt:
                    print("\n操作已取消")
                    return
            
            print(f"\n将修改所有文件的销售数据为统一值: {uniform_value}")
            
            # 修改所有文件
            for file in csv_files:
                try:
                    print(f"\n正在修改 {file}...")
                    modified_data, _ = modify_sales_data(
                        input_file=file,
                        output_file=file,  # 直接覆盖原文件
                        mode="uniform",
                        uniform_value=uniform_value
                    )
                    # 保存修改后的数据
                    save_sales_data(modified_data, file)
                    print(f"修改后的数据已保存到: {file}")
                except FileNotFoundError:
                    print(f"警告: 文件 {file} 不存在，跳过")
                except Exception as e:
                    print(f"错误: 修改文件 {file} 时出现问题: {e}")
        
        elif mode_choice == '2':
            # 随机值模式
            while True:
                try:
                    min_value = int(input("请输入最小值: "))
                    max_value = int(input("请输入最大值: "))
                    if min_value >= 0 and max_value >= min_value:
                        break
                    else:
                        print("请确保最小值非负且不大于最大值")
                except ValueError:
                    print("请输入有效的整数")
                except KeyboardInterrupt:
                    print("\n操作已取消")
                    return
            
            print(f"\n将修改所有文件的销售数据为随机值 (范围: {min_value}-{max_value})")
            
            # 修改所有文件，第一个文件生成随机值，后续文件重用
            shared_random_values = None
            for file in csv_files:
                try:
                    print(f"\n正在修改 {file}...")
                    modified_data, new_random_values = modify_sales_data(
                        input_file=file,
                        output_file=file,  # 直接覆盖原文件
                        mode="random",
                        min_value=min_value,
                        max_value=max_value,
                        random_values=shared_random_values
                    )
                    
                    # 第一次生成随机值后，保存以供后续文件使用
                    if shared_random_values is None:
                        shared_random_values = new_random_values
                    
                    # 保存修改后的数据
                    save_sales_data(modified_data, file)
                    print(f"修改后的数据已保存到: {file}")
                    
                except FileNotFoundError:
                    print(f"警告: 文件 {file} 不存在，跳过")
                except Exception as e:
                    print(f"错误: 修改文件 {file} 时出现问题: {e}")
        
        elif mode_choice == '3':
            # 季节波动模式
            while True:
                try:
                    normal_min = int(input("请输入非夏季月份(1-5月和9-12月)的最小值: "))
                    normal_max = int(input("请输入非夏季月份的最大值: "))
                    summer_min = int(input("请输入夏季月份(6-8月)的最小值: "))
                    summer_max = int(input("请输入夏季月份的最大值: "))
                    
                    if (normal_min >= 0 and normal_max >= normal_min and 
                        summer_min >= 0 and summer_max >= summer_min):
                        break
                    else:
                        print("请确保所有值非负且最小值不大于对应的最大值")
                except ValueError:
                    print("请输入有效的整数")
                except KeyboardInterrupt:
                    print("\n操作已取消")
                    return
            
            print(f"\n将修改所有文件的销售数据为季节性波动值:")
            print(f"非夏季月份(1-5月和9-12月): {normal_min}-{normal_max}")
            print(f"夏季月份(6-8月): {summer_min}-{summer_max}")
            
            # 修改所有文件，第一个文件生成随机值，后续文件重用
            shared_random_values = None
            for file in csv_files:
                try:
                    print(f"\n正在修改 {file}...")
                    modified_data, new_random_values = modify_sales_data(
                        input_file=file,
                        output_file=file,  # 直接覆盖原文件
                        mode="seasonal",
                        normal_min=normal_min,
                        normal_max=normal_max,
                        summer_min=summer_min,
                        summer_max=summer_max,
                        random_values=shared_random_values
                    )
                    
                    # 第一次生成随机值后，保存以供后续文件使用
                    if shared_random_values is None:
                        shared_random_values = new_random_values
                    
                    # 保存修改后的数据
                    save_sales_data(modified_data, file)
                    print(f"修改后的数据已保存到: {file}")
                    
                except FileNotFoundError:
                    print(f"警告: 文件 {file} 不存在，跳过")
                except Exception as e:
                    print(f"错误: 修改文件 {file} 时出现问题: {e}")
    
    elif op_choice == '2':
        # 应用动态规划策略
        print("\n选择要应用动态规划策略的文件:")
        for i, file in enumerate(csv_files, 1):
            print(f"{i}. {file}")
        
        file_choice = input("\n请输入文件编号 (默认为 sales_datasDP.csv): ").strip()
        
        if not file_choice:
            input_file = "sales_datasDP.csv"
            output_file = "sales_datasDP.csv"
        else:
            try:
                file_index = int(file_choice) - 1
                if 0 <= file_index < len(csv_files):
                    input_file = csv_files[file_index]
                    output_file = input_file
                else:
                    print("无效的文件编号，使用默认文件 sales_datasDP.csv")
                    input_file = "sales_datasDP.csv"
                    output_file = "sales_datasDP.csv"
            except ValueError:
                print("无效的输入，使用默认文件 sales_datasDP.csv")
                input_file = "sales_datasDP.csv"
                output_file = "sales_datasDP.csv"
        
        # 设置订货提前期
        try:
            lead_time = int(input("\n请输入订货提前期(天数，默认为3): ").strip() or "3")
            if lead_time < 0:
                print("提前期不能为负数，使用默认值3")
                lead_time = 3
        except ValueError:
            print("无效的输入，使用默认值3")
            lead_time = 3
        
        print(f"\n将应用动态规划策略优化文件: {input_file} (提前期: {lead_time}天)")
        read_and_optimize_with_dp(input_file, output_file, lead_time)
        print("\n=== 动态规划策略应用完成 ===")

if __name__ == "__main__":
    main()
