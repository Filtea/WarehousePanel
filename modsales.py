import csv
import random
from typing import List, Dict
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

def main():
    """主函数 - 交互式修改销售数据"""
    # 所有需要修改的CSV文件列表
    csv_files = [
        "sales_data.csv",
        "sales_dataQr.csv", 
        "sales_dataRs.csv",
        "sales_datasS.csv",
        "sales_datasDP.csv"  # 添加 DP 策略数据文件
    ]
    
    print("=== 销售数据修改工具 ===")
    print("可用的CSV文件:")
    for i, file in enumerate(csv_files, 1):
        print(f"{i}. {file}")
    
    # 选择修改模式
    print("\n请选择修改模式:")
    print("1. 统一值 (所有销售数据设为相同值)")
    print("2. 随机值 (销售数据设为指定范围内的随机值)")
    print("3. 季节波动 (销售数据根据季节性变化，6、7、8月份可单独设置)")
    
    while True:
        try:
            mode_choice = input("\n请输入选择 (1, 2 , 3): ").strip()
            if mode_choice in ['1', '2', '3']:
                break
            else:
                print("请输入有效选择 (1, 2 , 3)")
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
    
    print("\n=== 所有文件修改完成 ===")

if __name__ == "__main__":
    main()
