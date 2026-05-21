import re
import sys
from typing import Callable, Any, Tuple, Dict, Optional
from rich.console import Console
from rich.prompt import Confirm, Prompt

from healpy.diagnoser import ErrorDiagnosis

class ErrorPatcher:
    def __init__(
        self,
        func: Callable[..., Any],
        args: Tuple[Any, ...],
        kwargs: Dict[str, Any],
        exc_type: type,
        exc_value: Exception,
        local_vars: Dict[str, Any],
        diagnosis: ErrorDiagnosis
    ):
        self.func = func
        self.args = args
        self.kwargs = kwargs
        self.exc_type = exc_type
        self.exc_value = exc_value
        self.local_vars = local_vars
        self.diagnosis = diagnosis
        self.console = Console()

    def try_patch_and_retry(self) -> Tuple[bool, Any]:
        """尝试进行自愈和重试，返回 (是否自愈成功, 运行结果)"""
        self.console.print("[bold yellow]🛠️  HealPy 检测到您启用了 auto_patch 自愈机制。[/bold yellow]")
        
        # 1. 尝试从 AI 诊断中提取热修复代码
        fixed_code = self._extract_fixed_code()
        
        if fixed_code:
            self.console.print("[bold green]🤖 AI 已经为您生成了修复后的替代代码！[/bold green]")
            self.console.print("--- 💡 修复代码预览 ---")
            self.console.print(fixed_code, style="dim cyan")
            self.console.print("----------------------")
            
            # 交互式确认是否应用 AI 热修复
            confirm = Confirm.ask("❓ 是否应用此 AI 热修复并重新运行？", default=True)
            if confirm:
                success, res = self._apply_hot_patch(fixed_code)
                if success:
                    return True, res
        
        # 2. 如果没有热修复代码，或者热修复失败，尝试交互式参数修正
        self.console.print("\n[bold orange3]🔧 无法进行代码热修复，尝试交互式参数修正：[/bold orange3]")
        self.console.print(f"原函数参数: args={self.args}, kwargs={self.kwargs}")
        
        confirm = Confirm.ask("❓ 您是否想手动修改传入参数并重新尝试运行？", default=False)
        if confirm:
            success, res = self._apply_parameter_patch()
            if success:
                return True, res

        self.console.print("[bold red]❌ 自愈失败，将原样抛出原始异常。[/bold red]")
        return False, None

    def _extract_fixed_code(self) -> Optional[str]:
        """从 AI 诊断的建议文本中提取 ```python # healpy-fix ... ``` 格式的代码块"""
        text = self.diagnosis.suggestion
        # 匹配包含 # healpy-fix 标识的 python 代码块
        pattern = r"```python\s*(#\s*healpy-fix.*?)```"
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        # 兼容匹配任意非空代码块，如果它包含原函数名
        pattern_fallback = r"```python\s*(def\s+" + self.func.__name__ + r".*?)```"
        match_fallback = re.search(pattern_fallback, text, re.DOTALL)
        if match_fallback:
            return match_fallback.group(1).strip()
            
        return None

    def _apply_hot_patch(self, fixed_code: str) -> Tuple[bool, Any]:
        """动态编译 AI 热修复代码，并重新运行"""
        try:
            # 创建沙箱命名空间
            namespace = {}
            # 动态执行代码，注入当前模块的全局变量，保证 import 不丢失
            globals_snapshot = self.func.__globals__.copy()
            namespace.update(globals_snapshot)
            
            exec(fixed_code, namespace)
            
            # 寻找同名的修复版函数
            fixed_func = namespace.get(self.func.__name__)
            if not fixed_func or not callable(fixed_func):
                self.console.print("[bold red]❌ 热修复失败：未在生成的代码中找到同名函数。[/bold red]")
                return False, None
            
            # 重新调用
            self.console.print("[bold green]🚀 正在使用 AI 热修复代码重新执行该函数...[/bold green]")
            result = fixed_func(*self.args, **self.kwargs)
            
            self.console.print(f"[bold reverse green]🎉 [HealPy 自愈成功] 动态热修复成功！返回值: {result}[/bold reverse green]\n")
            return True, result
            
        except Exception as e:
            self.console.print(f"[bold red]❌ 运行热修复代码时发生新错误: {e}[/bold red]")
            return False, None

    def _apply_parameter_patch(self) -> Tuple[bool, Any]:
        """允许用户交互式修改输入参数并重新运行"""
        try:
            new_args = list(self.args)
            new_kwargs = self.kwargs.copy()
            
            # 修改位置参数 (args)
            if new_args:
                self.console.print("\n--- 修改位置参数 (args) ---")
                for i, arg in enumerate(new_args):
                    val_str = Prompt.ask(f"参数 args[{i}] 当前值: {repr(arg)}，请输入新值 (直接回车保持不变)")
                    if val_str:
                        # 安全求值转换输入
                        try:
                            new_args[i] = eval(val_str)
                        except Exception:
                            new_args[i] = val_str # 如果求值失败，当作普通字符串
            
            # 修改关键字参数 (kwargs)
            if new_kwargs:
                self.console.print("\n--- 修改关键字参数 (kwargs) ---")
                for k, v in new_kwargs.items():
                    val_str = Prompt.ask(f"参数 {k} 当前值: {repr(v)}，请输入新值 (直接回车保持不变)")
                    if val_str:
                        try:
                            new_kwargs[k] = eval(val_str)
                        except Exception:
                            new_kwargs[k] = val_str
            
            # 重新运行原函数
            self.console.print("[bold green]🚀 正在使用新参数重新执行函数...[/bold green]")
            result = self.func(*new_args, **new_kwargs)
            
            self.console.print(f"[bold reverse green]🎉 [HealPy 自愈成功] 参数修正后运行成功！返回值: {result}[/bold reverse green]\n")
            return True, result
            
        except Exception as e:
            self.console.print(f"[bold red]❌ 使用新参数重试时仍然发生错误: {e}[/bold red]")
            return False, None
