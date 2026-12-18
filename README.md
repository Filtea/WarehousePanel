# WarehousePanel

基于 Flask 的仓库库存管理面板，内置多种补货策略的模拟与可视化对比，用于快消品分销场景下的库存优化演示。

## 功能

- **(s, S) 策略**：库存低于 s 时补货至 S
- **(Q, r) 策略**：库存低于 r 时补货 Q
- **动态规划（DP）策略**：季节性感知的多周期库存优化
- **和声搜索（HS）策略**：启发式参数/策略优化
- 各策略的库存、订货、缺货、持有成本等指标统计与图表展示
- 在线调整策略参数并同步保存到 `parameters.csv`

## 运行

```bash
pip install -r requirements.txt
python app.py
```

启动后访问 http://127.0.0.1:5000 （默认端口 5000，`app.run(debug=True)`）。

## 项目结构

```
app.py                  Flask 入口、页面与 API 路由、策略模拟计算
modsales.py             基础策略计算模块
modsalesDP.py           动态规划策略模块
modsalesHM.py           和声搜索策略模块
test_harmony_search.py  和声搜索策略的测试与可视化脚本
parameters.csv          各策略的参数配置
sales_data*.csv         示例数据：2023 年全年每日销量及各策略模拟输出（模拟数据，非真实经营数据）
templates/              Jinja2 页面模板
static/js/chart.js      Chart.js 图表库（本地引入）
解释.txt                 动态规划库存优化模型的技术说明
```

## 数据说明

`sales_data*.csv` 中的销量数据为 2023 年模拟生成的示例数据（366 行，日期 + 销量/库存/订货等字段），仅用于演示与算法验证，不包含任何真实业务数据。

## 许可证

本项目基于 [MIT License](LICENSE) 开源。
