import pytest
from unittest.mock import patch
from healpy import heal

# 1. 测试正常函数，验证装饰器不破坏原有正常返回
def test_normal_function():
    @heal()
    def add(a, b):
        return a + b
    
    assert add(2, 3) == 5
    assert add(10, -5) == 5

# 2. 测试零除错误 (ZeroDivisionError) 下的错误捕获与异常外抛
def test_zero_division_diagnose():
    @heal(diagnose_only=True)
    def divide(a, b):
        return a / b

    with pytest.raises(ZeroDivisionError):
        divide(10, 0)

# 3. 测试键错误 (KeyError) 下的错误捕获与异常外抛
def test_key_error_diagnose():
    @heal(diagnose_only=True)
    def get_value(d, key):
        return d[key]

    with pytest.raises(KeyError):
        get_value({"name": "HealPy"}, "age")

# 4. 测试交互式参数自愈机制 (auto_patch = True)
# 我们将模拟用户在控制台确认修改，并输入正确参数使除法函数重试成功
@patch("rich.prompt.Confirm.ask")
@patch("rich.prompt.Prompt.ask")
def test_parameter_patch_success(mock_prompt_ask, mock_confirm_ask):
    @heal(auto_patch=True)
    def safe_divide(a, b):
        return a / b

    # 模拟用户行为：
    # 1. 询问“是否修改传入参数”，用户回答 True (即 Confirm.ask 得到 True)
    # 2. 询问“args[0] 新值”，用户按回车（返回空字符串，即保持 10 不变）
    # 3. 询问“args[1] 新值”，用户输入 "2" (模拟用户把分母从 0 改为 2)
    mock_confirm_ask.side_effect = [True]  # 仅一次询问确认参数修改
    mock_prompt_ask.side_effect = ["", "2"] # 对应 args[0] 和 args[1]

    # safe_divide(10, 0) 本应抛出 ZeroDivisionError，但被自愈为 safe_divide(10, 2)
    result = safe_divide(10, 0)
    assert result == 5.0
