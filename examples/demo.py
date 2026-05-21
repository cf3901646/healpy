import os
import sys

# 将上一级目录加入 Python 搜索路径以防未安装时无法导入
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from healpy import heal

# 1. 经典演示：零除异常自诊断报告
@heal(diagnose_only=True)
def calculate_ratio(total_sales, count):
    """一个有潜在除 0 风险的业务函数"""
    ratio = total_sales / count
    return ratio

# 2. 经典演示：AI 自愈与参数热修正演示
@heal(auto_patch=True)
def query_user_profile(user_db, user_id):
    """一个有潜在 KeyError 风险的查询函数，支持 auto_patch 运行时自愈"""
    profile = user_db[user_id]
    return profile

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 HealPy 演示项目：经典报错诊断展示")
    print("=" * 60)
    
    # 模拟零除崩溃，捕获后优雅展示
    try:
        calculate_ratio(150000, 0)
    except ZeroDivisionError:
        print("\n[演示控制台] ☝️ 上图即为 HealPy 打印的精美本地诊断报告！")
        print("[演示控制台] 可以清晰看到出错位置、高亮源代码、局部变量快照以及建议。")
    
    print("\n" + "=" * 60)
    print("🚀 HealPy 演示项目：参数交互式自愈演示")
    print("=" * 60)
    
    # 模拟 KeyError。我们故意查询一个不存在的 'user_99'。
    # 启用 auto_patch=True 后，HealPy 会在诊断后询问您是否要修正参数。
    # 如果您输入新值（例如把 'user_99' 改成真实的 'user_01'），它将奇迹般地自愈并成功返回！
    database = {
        "user_01": {"name": "张三", "role": "管理员"},
        "user_02": {"name": "李四", "role": "开发者"}
    }
    
    print("\n提示：系统将报错因为不存在 'user_99'。")
    print("请在稍后弹出的交互中回答 'y'（同意参数修正），然后在 key 询问时输入 'user_01'（回车）。")
    print("观察它如何自愈！\n")
    
    try:
        profile = query_user_profile(database, "user_99")
        print(f"\n[演示控制台] 🎉 执行成功！返回结果: {profile}")
    except KeyError:
        print("\n[演示控制台] ❌ 您拒绝了自愈或输入错误，程序最终抛出了原始 KeyError。")
