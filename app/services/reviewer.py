import os

from openai import OpenAI

client=OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

def ask_reviewer(system_prompt,diff):
    response=client.chat.completions.create(
        model="deepseek-flash",
        messages=[
            {"role":"system","content":system_prompt},
            {"role":"user","content":diff[:12000]},
        ],
        max_tokens=500,
        extra_body={"thinking":{"type":"disabled"}},
    )

    return response.choices[0].message.content

def review_workflow_diff(diff):
    return ask_reviewer(
        "你是 GitHub Actions 工作流安全审查员。检查权限是否过宽、密钥是否可能泄露、外部 Action 是否固定到安全版本。只报告能从 diff 证实的问题；没有发现就明确说未发现。每条意见说明文件和依据。",
        diff,
    )

def review_dependency_diff(diff):
    return ask_reviewer(
        "你是 Python 依赖审查员。检查依赖是否新增或升级、版本是否固定、是否可能带来明显兼容性或安全风险。只报告能从 diff 证实的问题；没有发现就明确说未发现。每条意见说明文件和依据。",
        diff,
    )

def review_code_quality_diff(diff):
    return ask_reviewer(
        "你是 Python 代码质量审查员。检查改动中明显的逻辑错误、异常处理问题和缺失的输入校验。只报告能从 diff 证实的问题；没有发现就明确说未发现。每条意见说明文件和依据。",
        diff,
    )