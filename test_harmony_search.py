import os
import sys
import matplotlib.pyplot as plt
from modsalesHM import read_sales_data, apply_hs_strategy, save_sales_data

def test_harmony_search_strategy():
    """测试和声搜索策略并可视化结果"""
    # 设置输入和输出文件
    input_file = "sales_datasHM.csv"
    output_file = "sales_datasHM_hs_result.csv"
    
    # 检查输入文件是否存在
    if not os.path.exists(input_file):
        print(f"错误: 输入文件 {input_file} 不存在")
        return
    
    try:
        # 读取原始数据
        data = read_sales_data(input_file)
        print(f"读取了 {len(data)} 条销售记录")
        
        # 应用和声搜索策略
        optimized_data = apply_hs_strategy(data, lead_time=3)
        
        # 保存优化结果
        save_sales_data(optimized_data, output_file)
        print(f"优化后的数据已保存到: {output_file}")
        
        # 可视化结果
        visualize_results(data, optimized_data)
        
    except Exception as e:
        print(f"测试过程中出错: {e}")

def visualize_results(original_data, optimized_data):
    """可视化原始数据和优化后的结果"""
    # 提取数据
    dates = [row['date'] for row in original_data]
    sales = [row['sales'] for row in original_data]
    original_inventory = [int(row['inventory']) for row in original_data]
    original_reorder = [int(row['reorder']) for row in original_data]
    
    optimized_inventory = [int(row['inventory']) for row in optimized_data]
    optimized_reorder = [int(row['reorder']) for row in optimized_data]
    
    # 创建图表
    plt.figure(figsize=(15, 10))
    
    # 1. 销售数据
    plt.subplot(3, 1, 1)
    plt.plot(sales, label='销售量')
    plt.title('销售数据')
    plt.legend()
    plt.grid(True)
    
    # 2. 库存比较
    plt.subplot(3, 1, 2)
    plt.plot(original_inventory, label='原始库存')
    plt.plot(optimized_inventory, label='优化后库存')
    plt.title('库存水平比较')
    plt.legend()
    plt.grid(True)
    
    # 3. 订货比较
    plt.subplot(3, 1, 3)
    plt.bar(range(len(original_reorder)), original_reorder, alpha=0.5, label='原始订货')
    plt.bar(range(len(optimized_reorder)), optimized_reorder, alpha=0.5, label='优化后订货')
    plt.title('订货决策比较')
    plt.legend()
    plt.grid(True)
    
    # 保存图表
    plt.tight_layout()
    plt.savefig('harmony_search_results.png')
    print("结果可视化已保存到: harmony_search_results.png")
    
    # 显示图表
    plt.show()

if __name__ == "__main__":
    test_harmony_search_strategy()
