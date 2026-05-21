import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Tuple, Optional

class ErrorDiagnosis:
    def __init__(self, summary: str, reason: str, suggestion: str, is_ai: bool = False):
        self.summary = summary        # 简短错误总结
        self.reason = reason          # 详细成因分析
        self.suggestion = suggestion  # 具体修复建议
        self.is_ai = is_ai            # 是否由 AI 生成

class ErrorDiagnoser:
    def __init__(
        self,
        exc_type: type,
        exc_value: Exception,
        filename: str,
        func_name: str,
        line_no: int,
        local_vars: Dict[str, Any],
        code_context: List[Tuple[int, str, bool]],
        api_key: Optional[str] = None,
        provider: str = "gemini"
    ):
        self.exc_type = exc_type
        self.exc_value = exc_value
        self.filename = filename
        self.func_name = func_name
        self.line_no = line_no
        self.local_vars = local_vars
        self.code_context = code_context
        
        # 依次从参数、环境变量读取 API Key
        self.api_key = api_key or os.environ.get("HEALPY_API_KEY") or os.environ.get("GEMINI_API_KEY")
        self.provider = provider

    def get_diagnosis(self) -> ErrorDiagnosis:
        """获取智能诊断结果（优先调用 AI，失败或无密钥时降级为本地规则库）"""
        if self.api_key:
            try:
                return self._call_ai_diagnosis()
            except Exception as e:
                # 打印一条静默提示，说明降级到了本地诊断
                pass
        
        return self._local_heuristic_diagnosis()

    def _local_heuristic_diagnosis(self) -> ErrorDiagnosis:
        """本地启发式经典报错诊断库（无需 API 密钥）"""
        exc_name = self.exc_type.__name__
        exc_msg = str(self.exc_value)
        
        summary = f"捕获到运行时异常：{exc_name}"
        reason = "通过本地分析规则诊断："
        suggestion = "建议排查思路："

        if issubclass(self.exc_type, ZeroDivisionError):
            reason += "程序尝试进行除法运算，但除数（分母）的值在运行时变为了 0。"
            suggestion += "请检查分母变量的计算过程。在进行除法前，添加边界保护语句，例如：`if denominator != 0: ...`。"
            
        elif issubclass(self.exc_type, KeyError):
            missing_key = exc_msg
            keys_str = ", ".join([repr(k) for k in self.local_vars.keys()])
            reason += f"程序尝试从字典中提取键 {missing_key}，但该键并不存在。"
            suggestion += f"当前上下文中的可用变量有 [{keys_str}]。建议改用 `.get({missing_key})` 安全获取，或添加 `if {missing_key} in dict:` 保护判断。"
            
        elif issubclass(self.exc_type, NameError):
            reason += f"尝试访问未定义的局部或全局变量名 '{exc_msg}'。"
            suggestion += "请仔细核对该变量名的拼写。如果它是第三方库或外部模块的方法，请确认是否在文件顶部进行了 `import`。"
            
        elif issubclass(self.exc_type, TypeError):
            reason += f"类型操作不匹配。具体错误信息：'{exc_msg}'。"
            suggestion += "请检查参与运算或传递的参数类型。可以使用内置函数 `print(type(变量))` 打印报错变量的真实类型，确保其满足运算要求。"
            
        elif issubclass(self.exc_type, AttributeError):
            reason += f"对象属性/方法访问失败。具体错误：'{exc_msg}'。"
            suggestion += "请检查该对象是否可能在某些情况下变为了 `None` (NoneType)。如果是，请加入非空校验 `if obj is not None:` 后再访问其属性。"
            
        elif issubclass(self.exc_type, IndexError):
            reason += "列表或元组索引超出范围。"
            suggestion += "请在访问特定索引前，检查容器的长度。例如：`if index < len(my_list):`，以防越界报错。"
            
        else:
            reason += f"捕获到了未匹配到本地规则的经典报错：'{exc_msg}'。"
            suggestion += "您可以设置 `HEALPY_API_KEY` 或 `GEMINI_API_KEY` 环境变量来接入大模型，以获取完全定制的 AI 智能报错诊断与修复方案。"

        return ErrorDiagnosis(summary, reason, suggestion, is_ai=False)

    def _call_ai_diagnosis(self) -> ErrorDiagnosis:
        """调用 Gemini 大模型接口获取深度错误诊断与自动修复建议"""
        # 组装上下文代码文本
        code_lines = []
        for line_idx, content, is_error_line in self.code_context:
            marker = "--> " if is_error_line else "    "
            code_lines.append(f"{marker}{line_idx}: {content}")
        code_text = "\n".join(code_lines)

        # 序列化局部变量（过滤掉可能过大或不可序列化的非基本类型）
        simplified_locals = {}
        for k, v in self.local_vars.items():
            try:
                # 简单限制字符长度以防 payload 过大
                repr_v = repr(v)
                if len(repr_v) > 200:
                    repr_v = repr_v[:200] + "... (已截断)"
                simplified_locals[k] = repr_v
            except Exception:
                simplified_locals[k] = "<无法序列化>"
        locals_text = json.dumps(simplified_locals, ensure_ascii=False, indent=2)

        prompt = f"""
你是一个极其优秀的 Python 代码调试和自愈专家。现在一个 Python 程序在运行时发生崩溃。请为程序员提供一份极其专业、易懂的中文诊断报告。

【报错基本信息】
- 异常类型: {self.exc_type.__name__}
- 异常信息: {self.exc_value}
- 出错位置: 文件 {self.filename}，函数 {self.func_name}，第 {self.line_no} 行

【出错行及其前后源码上下文】
```python
{code_text}
```

【报错时的局部变量快照】
```json
{locals_text}
```

请根据以上信息，严格按照以下 JSON 格式返回诊断结果，不要带有任何 JSON 格式块之外的杂质或前导 markdown 标记。
JSON 格式如下：
{{
  "summary": "一句非常精炼的中文总结（20字以内）",
  "reason": "深入透彻地分析为什么会报这个错误，结合源码上下文和当时的局部变量具体数值来说明。",
  "suggestion": "给出清晰的解决方案。如果有修复代码，请用 markdown 代码块包裹在 suggestion 中提供。"
}}
"""
        
        # 构造 HTTP 请求（使用 urllib 避免三方库依赖）
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.api_key}"
        data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }
        
        req_data = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=req_data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        
        # 发送请求并超时限制在 8 秒内，防止阻塞用户主线程
        with urllib.request.urlopen(req, timeout=8.0) as response:
            res_body = response.read().decode("utf-8")
            res_json = json.loads(res_body)
            
            # 解析 Gemini 响应
            text_response = res_json["candidates"][0]["content"]["parts"][0]["text"]
            parsed_diagnosis = json.loads(text_response.strip())
            
            return ErrorDiagnosis(
                summary=parsed_diagnosis.get("summary", "捕获到运行时异常"),
                reason=parsed_diagnosis.get("reason", "未获取到成因分析"),
                suggestion=parsed_diagnosis.get("suggestion", "未获取到具体修复建议"),
                is_ai=True
            )
