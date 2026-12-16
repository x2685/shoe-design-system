"""生成链路自检脚本。

用法（在项目根目录执行）：
    python scripts/check_image_provider.py          # 使用 .env 中的真实配置
    python scripts/check_image_provider.py --mock   # 不联网，只验证占位链路

检查内容：
    1. .env 是否被正确读取、Key 是否存在；
    2. DeepSeek 是否能返回结构化设计单（失败会自动回退，不算致命错误）；
    3. 硅基流动是否能出图，并把结果保存到 static/generated/。
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

parser = argparse.ArgumentParser(description="鞋绘智搭生成链路自检")
parser.add_argument("--mock", action="store_true", help="强制使用本地占位模型")
parser.add_argument(
    "--prompt",
    default="轻量网布跑鞋鞋面，白底纯黑工程线稿，正交俯视展开裁片，侧面冲孔",
    help="测试用提示词",
)
args = parser.parse_args()

if args.mock:
    os.environ["IMAGE_PROVIDER"] = "mock"

from app.config import (  # noqa: E402  （需在设置环境变量后导入）
    ARK_API_KEY,
    ARK_IMAGE_MODEL,
    ARK_IMAGE_SIZE,
    DEEPSEEK_API_KEY,
    GENERATED_DIR,
    IMAGE_PROVIDER,
    SILICONFLOW_API_KEY,
    SILICONFLOW_EDIT_MODEL,
    SILICONFLOW_TEXT2IMAGE_MODEL,
)
from app.services import image_provider, llm_prompt, storage  # noqa: E402

print("=" * 56)
print(f"IMAGE_PROVIDER          : {IMAGE_PROVIDER}")
print(f"SILICONFLOW_API_KEY     : {'已配置' if SILICONFLOW_API_KEY else '未配置'}")
print(f"ARK_API_KEY             : {'已配置' if ARK_API_KEY else '未配置'}")
print(f"DEEPSEEK_API_KEY        : {'已配置' if DEEPSEEK_API_KEY else '未配置'}")
if IMAGE_PROVIDER in ("volcengine", "ark", "doubao"):
    print(f"火山方舟模型            : {ARK_IMAGE_MODEL} / {ARK_IMAGE_SIZE}")
else:
    print(f"硅基流动文生图模型      : {SILICONFLOW_TEXT2IMAGE_MODEL}")
    print(f"硅基流动图生图模型      : {SILICONFLOW_EDIT_MODEL}")
print("=" * 56)

print("\n[1/2] 解析提示词…")
brief = llm_prompt.parse_brief(args.prompt, output_mode="lineart")
print(json.dumps(brief, ensure_ascii=False, indent=2))
positive, negative, size = llm_prompt.build_prompts(brief, 1024, 1024)
print(f"\n正向提示词（前 120 字）：{positive[:120]}…")
print(f"负向提示词（前 120 字）：{negative[:120]}…")
print(f"尺寸：{size}")

print("\n[2/2] 调用图像模型…")
try:
    provider = image_provider.get_provider()
    started = time.time()
    result = provider.text_to_image(positive, negative, size, seed=12345, count=1)
    elapsed = time.time() - started
except image_provider.ImageProviderError as exc:
    print(f"\n生成失败：{exc}")
    print("\n排查顺序：")
    print("  1. 项目根目录 .env 是否存在，且填写了当前 provider 对应的 Key")
    print("     - volcengine：ARK_API_KEY")
    print("     - siliconflow：SILICONFLOW_API_KEY")
    print("  2. 模型 ID 是否已开通（火山方舟：开通管理 → Doubao-Seedream）")
    print("  3. 账户余额 / 免费额度是否用完，是否触发限流")
    sys.exit(1)
except Exception as exc:  # 网络或依赖异常
    print(f"\n生成失败（{type(exc).__name__}）：{exc}")
    sys.exit(1)

print(f"耗时：{elapsed:.1f}s，provider={result.provider}，model={result.model}")
print(f"返回图片数：{len(result.images)}")

url = storage.save_pil_image(result.images[0], GENERATED_DIR, prefix="check")
path = storage.resolve_static_url(url)
print(f"已保存：{path}")
print(f"访问地址：{url}")
print("\n自检完成。打开后端后访问 /docs，或在前端工作台重新生成即可看到效果。")
