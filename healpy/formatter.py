from typing import Dict, Any, List, Tuple
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.text import Text
from rich.columns import Columns

from healpy.diagnoser import ErrorDiagnosis

class ErrorFormatter:
    def __init__(
        self,
        exc_type: type,
        exc_value: Exception,
        filename: str,
        func_name: str,
        line_no: int,
        code_context: List[Tuple[int, str, bool]],
        local_vars: Dict[str, Any],
        diagnosis: ErrorDiagnosis
    ):
        self.exc_type = exc_type
        self.exc_value = exc_value
        self.filename = filename
        self.func_name = func_name
        self.line_no = line_no
        self.code_context = code_context
        self.local_vars = local_vars
        self.diagnosis = diagnosis
        self.console = Console()

    def print_report(self):
        """在控制台打印美轮美奂的排版诊断报告"""
        # 1. 顶部大标题栏
        tag_style = "bold white on red" if not self.diagnosis.is_ai else "bold white on green"
        tag_text = " HEALPY 经典诊断 " if not self.diagnosis.is_ai else " HEALPY AI 诊断 🤖 "
        
        header_text = Text()
        header_text.append(tag_text, style=tag_style)
        header_text.append(f" 捕获运行时异常: {self.exc_type.__name__}\n", style="bold red")
        header_text.append(f"错误信息: {self.exc_value}", style="italic dim white")
        
        self.console.print()
        self.console.print(Panel(
            header_text, 
            border_style="red" if not self.diagnosis.is_ai else "green", 
            title="[bold yellow]🩺 HealPy 运行时异常防御系统[/bold yellow]",
            title_align="left"
        ))

        # 2. 崩溃发生位置信息
        loc_table = Table.grid(padding=(0, 2))
        loc_table.add_column(style="bold cyan")
        loc_table.add_column()
        loc_table.add_row("📍 出错文件:", self.filename)
        loc_table.add_row("🎯 崩溃函数:", f"[bold yellow]{self.func_name}()[/bold yellow]")
        loc_table.add_row("🔢 出错行号:", f"第 [bold red]{self.line_no}[/bold red] 行")
        
        self.console.print(Panel(loc_table, title="[bold white]📍 异常定位[/bold white]", border_style="cyan", expand=True))

        # 3. 现场代码上下文高亮排版
        code_str_list = []
        highlight_line = None
        for i, (line_idx, content, is_error_line) in enumerate(self.code_context):
            code_str_list.append(content)
            if is_error_line:
                highlight_line = i + 1
        
        full_code = "\n".join(code_str_list)
        # 用 Syntax 渲染 Python 代码
        syntax = Syntax(
            full_code, 
            "python", 
            theme="monokai", 
            line_numbers=True, 
            start_line=self.code_context[0][0] if self.code_context else 1,
            highlight_lines={self.line_no}
        )
        
        self.console.print(Panel(syntax, title="[bold white]📝 现场源码上下文 (报错行已高亮)[/bold white]", border_style="yellow"))

        # 4. 局部变量快照表格
        if self.local_vars:
            var_table = Table(show_header=True, header_style="bold magenta", expand=True)
            var_table.add_column("变量名 (Variable)", style="bold green", ratio=3)
            var_table.add_column("类型 (Type)", style="italic blue", ratio=2)
            var_table.add_column("当前数值 (Value)", style="yellow", ratio=5)
            
            for k, v in self.local_vars.items():
                # 过滤掉私有特殊变量和函数/模块定义以保持版面整洁
                if k.startswith("__") or callable(v) or str(type(v)).find("module") != -1:
                    continue
                try:
                    val_str = repr(v)
                    if len(val_str) > 100:
                        val_str = val_str[:100] + "... (已截断)"
                except Exception:
                    val_str = "<获取失败>"
                
                var_table.add_row(k, type(v).__name__, val_str)
                
            self.console.print(Panel(var_table, title="[bold white]🔍 报错瞬间局部变量快照 (Locals Snapshot)[/bold white]", border_style="magenta"))

        # 5. 核心诊断与自愈方案报告
        dia_table = Table.grid(padding=(1, 1))
        dia_table.add_column(style="bold green", width=12)
        dia_table.add_column()
        
        dia_table.add_row("💡 核心总结:", f"[bold white]{self.diagnosis.summary}[/bold white]")
        dia_table.add_row("🧐 深度分析:", self.diagnosis.reason)
        dia_table.add_row("🛠️ 修复建议:", self.diagnosis.suggestion)
        
        self.console.print(Panel(
            dia_table, 
            title="[bold gold1]💡 HealPy 智能诊断结论[/bold gold1]", 
            border_style="gold1",
            expand=True
        ))
        self.console.print()
