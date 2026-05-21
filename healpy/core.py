import sys
import traceback
import linecache
import functools
from typing import Callable, Any, Optional

from healpy.diagnoser import ErrorDiagnoser
from healpy.formatter import ErrorFormatter
from healpy.patcher import ErrorPatcher

def heal(
    api_key: Optional[str] = None,
    provider: str = "gemini",
    auto_patch: bool = False,
    diagnose_only: bool = False
):
    """
    AI 驱动的 Python 运行时错误自诊断与自动修复装饰器。
    
    参数:
        api_key: AI 服务密钥，未提供时默认尝试从环境变量中读取。
        provider: AI 提供商，目前支持 'gemini', 'openai', 'local'。
        auto_patch: 是否在报错时尝试启用自愈修补重试机制。
        diagnose_only: 若为 True，仅打印精美的诊断报告后继续抛出原始异常；若为 False，同样抛出但会配合自愈选项。
    """
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                # 捕获当前异常的 traceback
                exc_type, exc_value, exc_traceback = sys.exc_info()
                
                # 获取最内层（实际出错）的错误帧
                tb = exc_traceback
                while tb.tb_next:
                    tb = tb.tb_next
                
                frame = tb.tb_frame
                local_vars = frame.f_locals
                global_vars = frame.f_globals
                
                # 提取出错的文件、行号和函数名
                filename = frame.f_code.co_filename
                func_name = frame.f_code.co_name
                line_no = tb.tb_lineno
                
                # 获取出错行及其前后 3 行的代码上下文
                code_context = []
                start_line = max(1, line_no - 3)
                end_line = line_no + 3
                for i in range(start_line, end_line + 1):
                    line = linecache.getline(filename, i)
                    if line:
                        code_context.append((i, line.rstrip('\n'), i == line_no))
                
                # 初始化诊断器
                diagnoser = ErrorDiagnoser(
                    exc_type=exc_type,
                    exc_value=exc_value,
                    filename=filename,
                    func_name=func_name,
                    line_no=line_no,
                    local_vars=local_vars,
                    code_context=code_context,
                    api_key=api_key,
                    provider=provider
                )
                
                # 获取智能诊断结论
                diagnosis = diagnoser.get_diagnosis()
                
                # 渲染控制台精美排版
                formatter = ErrorFormatter(
                    exc_type=exc_type,
                    exc_value=exc_value,
                    filename=filename,
                    func_name=func_name,
                    line_no=line_no,
                    code_context=code_context,
                    local_vars=local_vars,
                    diagnosis=diagnosis
                )
                formatter.print_report()
                
                # 如果开启了自动修补重试机制，且不是 diagnose_only
                if auto_patch and not diagnose_only:
                    patcher = ErrorPatcher(
                        func=func,
                        args=args,
                        kwargs=kwargs,
                        exc_type=exc_type,
                        exc_value=exc_value,
                        local_vars=local_vars,
                        diagnosis=diagnosis
                    )
                    success, result = patcher.try_patch_and_retry()
                    if success:
                        return result
                
                # 抛出原始异常以保持原有逻辑不受破坏
                raise e
                
        return wrapper
    return decorator
