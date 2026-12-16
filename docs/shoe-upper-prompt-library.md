# 鞋面草图提示词库

用于「文生鞋面」的 2D 鞋面展开裁片工程线稿提示词库。

- 目标输出：2D 扁平展开裁片、正交俯视、白底、干净纯黑线稿、工程草图
- 适用品类：板鞋、老爹鞋、马丁靴、网面运动鞋
- 使用方式：统一正向基底 + 品类补充 + 单品描述；统一反向基底 + 品类反向补充
- 结构化版本：[`shoe-upper-prompts.json`](./shoe-upper-prompts.json)

> 说明：默认要求纯净线稿，因此反向提示词包含「文字 / 字母 / 数字」。
> 如果确实需要裁片编号、尺寸标注，建议生成后在 CAD / 前端中后期添加，避免模型生成乱码文字。

---

## 0. 输出契约

| 项目 | 要求 |
| --- | --- |
| 视图 | 正交俯视 / 平铺展开，无透视 |
| 布局 | 鞋面裁片分离平铺，裁片之间有清晰间隔 |
| 背景 | 纯白背景，无场景、无地面 |
| 线条 | 纯黑、干净、线宽均匀、轮廓闭合 |
| 内容 | 鞋头、鞋舌、鞋眼片、侧帮、后跟、领口、鞋带孔、冲孔、车线、缝份、对位缺口、折线 |
| 禁止 | 3D、阴影、渐变、填色、材质纹理、人物、脚、水印、文字 |
| 画幅 | 建议 1:1 或 4:3；当前前端默认可传 `1024×1024`，横向平铺可用 `1280×960` |
| 质量 | 高清、锐利、印刷级、矢量感 |

---

## 1. 统一正向提示词

### 中文正向基底

```text
2D鞋面展开裁片工程线稿，正交俯视视图，鞋面裁片平铺并彼此分离，裁片之间留有清晰间隔；纯白背景，干净纯黑单线，线宽均匀，轮廓闭合；CAD纸样/工程制图风格；清晰表现鞋头、鞋舌、鞋眼片、侧帮、后跟、领口、鞋带孔、冲孔、车线、缝份、对位缺口、折线；无填充、无颜色、无阴影、无渐变、无材质纹理、无透视、无3D、无背景场景；居中构图，四周留白，高清锐利，印刷级线稿。
```

### English positive base

```text
2D flattened shoe upper pattern pieces, disassembled flat-lay layout, orthographic top-down technical drawing, separated pattern pieces with clear gaps, pure white background, clean solid black monoline outlines, uniform line weight, closed contours, CAD pattern draft / engineering blueprint style; clearly show toe cap, tongue, eyestay, quarter panels, heel counter, collar, lace holes, perforations, stitching lines, seam allowances, notches, fold lines; no fill, no color, no shading, no gradient, no fabric or leather texture, no perspective, no 3D, no background scene; centered composition, generous white margin, high resolution, crisp vector-like line art, print-ready.
```

### 版式补充（可选）

- 默认：`裁片分离平铺，清晰展示各部件边界` / `separated pattern pieces laid flat with clear part boundaries`
- 整片展开网：`整片鞋面展开网，无分离裁片，连续外轮廓` / `one-piece unfolded upper net, continuous outer contour, no separated pieces`

---

## 2. 统一反向提示词

### 中文反向基底

```text
3D渲染，立体鞋模，透视，等轴测，摄影，产品照片，真实质感，人物，脚，人台，阴影，高光，反光，渐变，填充色，彩色，皮革纹理，布料纹理，背景，地面，场景，噪点，模糊，低分辨率，断线，开口轮廓，重复线条，杂乱线条，结构错误，多余鞋带，水印，logo，品牌名，签名，边框，文字，字母，数字，裁切，低对比度。
```

### English negative base

```text
3D render, 3D shoe model, perspective, isometric view, photograph, product photo, realistic, human, foot, mannequin, shadows, highlights, reflections, gradient, color fill, colors, leather texture, fabric texture, background, floor, scene, noise, blurry, low resolution, broken lines, open contours, double lines, messy lines, distorted structure, extra laces, watermark, logo, brand name, signature, frame, border, text, letters, numbers, cropped, low contrast.
```

> 如果模型需要裁片编号或尺寸线，可从反向中移除 `文字/字母/数字`，并在正向加入
> `工程标注、裁片编号、尺寸线、技术标注`；但更推荐生成干净线稿后再后期标注。

---

## 3. 品类补充提示词

### 板鞋（board shoe / skate shoe）

- 正向补充（中）：低帮板鞋鞋面，帆布或光面皮革，鞋头包边，鞋眼片，侧帮，鞋舌，后跟贴片，平整大底轮廓，简洁分割，少量车线。
- Positive add（EN）：low-top skate shoe upper, canvas or smooth leather, toe cap, eyestay, quarter panel, tongue, heel counter, flat sole outline, minimal panel splits, clean stitching.
- 反向补充（中）：高帮靴筒，厚老爹底，重型齿底，复杂装甲式叠加。
- Negative add（EN）：high boot shaft, thick chunky dad sole, heavy lug outsole, complex armored overlays.

### 老爹鞋（dad shoe / chunky sneaker）

- 正向补充（中）：复古老爹鞋鞋面，多层网布与皮革叠加，复杂裁片分割，厚层鞋底轮廓，反光条，鞋带环，侧面支撑结构。
- Positive add（EN）：retro chunky dad shoe upper, layered mesh and leather overlays, complex panel splits, thick layered midsole outline, reflective strips, lace loops, side support structure.
- 反向补充（中）：薄平底，极简单片鞋面，低矮竞速鞋型。
- Negative add（EN）：thin flat sole, minimalist one-piece upper, low-profile racing silhouette.

### 马丁靴（Martin boot / combat boot）

- 正向补充（中）：高帮靴筒，8 孔鞋眼排，鞋舌，脚踝领口，后跟拉环，外露车线，厚齿底轮廓，多段靴筒裁片，加固鞋头。
- Positive add（EN）：high boot shaft, 8-eyelet lacing, tongue, ankle collar, heel pull tab, exposed welt stitching, thick lug sole outline, multi-panel shaft, reinforced toe cap.
- 反向补充（中）：低帮运动鞋，网面跑鞋鞋面，薄平底，帆布滑板鞋。
- Negative add（EN）：low-top sneaker, mesh running upper, thin flat sole, canvas skate shoe.

### 网面运动鞋（mesh running shoe）

- 正向补充（中）：工程网布鞋面，大网眼透气区，热熔支撑，鞋头防撞，侧向支撑笼，动态鞋带，轻量流线裁片，冲孔细节。
- Positive add（EN）：engineered mesh running shoe upper, large ventilation zones, hot-melt reinforcement, toe bumper, side support cage, dynamic lacing, lightweight streamlined panels, perforations.
- 反向补充（中）：皮革靴子，厚老爹底，正式皮鞋，帆布高帮。
- Negative add（EN）：leather boot, heavy chunky sole, formal leather shoe, canvas high-top.

---

## 4. 15 条用户示例描述

> 使用时将「用户示例描述」填入前端文生鞋面输入框；完整正向提示词由
> `统一正向基底 + 品类补充 + 用户示例描述 + 版式补充` 组成。

### 板鞋（4 条）

**board-01 经典低帮帆布板鞋**
- 用户描述：经典低帮帆布板鞋鞋面，鞋头包边、鞋眼片、鞋舌、侧帮和后跟贴片，少量分割，平整大底轮廓。
- 正向补充（中）：低帮帆布板鞋，鞋头包边，鞋眼片，鞋舌，侧帮，后跟贴片，平整大底，简洁分割。
- Positive add（EN）：classic low-top canvas skate shoe upper, toe cap, eyestay, tongue, quarter panel, heel counter, flat sole outline, minimal panel splits.

**board-02 极简光面皮革板鞋**
- 用户描述：极简光面皮革板鞋，鞋头打孔，单侧车线，窄鞋眼片，干净大面。
- 正向补充（中）：光面皮革板鞋，鞋头冲孔，单侧车线，窄鞋眼片，大面积简洁裁片。
- Positive add（EN）：minimal smooth leather sneaker upper, perforated toe cap, single side stitching, slim eyestay, clean large panels.

**board-03 复古滑板鞋**
- 用户描述：复古滑板鞋，厚鞋舌、宽鞋眼片、侧帮折线、后跟标贴与耐磨包边。
- 正向补充（中）：复古滑板鞋，厚鞋舌，宽鞋眼片，侧帮折线，后跟贴片，耐磨鞋头包边。
- Positive add（EN）：retro skate shoe upper, thick tongue, wide eyestay, side quarter fold lines, heel patch, abrasion-resistant toe bumper.

**board-04 麂皮帆布拼接板鞋**
- 用户描述：麂皮与帆布拼接板鞋，鞋头、侧帮、后跟多裁片分割，双车线。
- 正向补充（中）：麂皮与帆布拼接，鞋头/侧帮/后跟多裁片，双车线，拼接板鞋。
- Positive add（EN）：suede and canvas paneled skate shoe upper, separate toe/quarter/heel panels, double stitching.

### 老爹鞋（4 条）

**dad-01 复古多层老爹鞋**
- 用户描述：复古多层老爹鞋，网布与皮革叠加，复杂裁片，厚底轮廓。
- 正向补充（中）：复古老爹鞋，网布与皮革叠加，复杂裁片分割，厚层鞋底轮廓。
- Positive add（EN）：retro chunky dad shoe upper, layered mesh and leather overlays, complex panel splits, thick layered midsole outline.

**dad-02 机能老爹鞋**
- 用户描述：机能老爹鞋，TPU 支撑片、反光条、鞋带环与模块化裁片。
- 正向补充（中）：机能老爹鞋，TPU 支撑片，反光条，鞋带环，模块化裁片。
- Positive add（EN）：technical chunky dad shoe upper, TPU support overlays, reflective strips, lace loops, modular panel construction.

**dad-03 轻量大网眼老爹鞋**
- 用户描述：轻量大网眼老爹鞋，大网眼鞋面、热熔支撑、轻量厚底。
- 正向补充（中）：轻量大网眼老爹鞋，大网眼鞋面，热熔支撑，轻量厚底。
- Positive add（EN）：lightweight chunky dad shoe upper, large mesh panels, hot-melt reinforcement, lightweight thick sole outline.

**dad-04 拼色老爹鞋**
- 用户描述：拼色老爹鞋，鞋头、侧帮、后跟分色裁片，层次叠加。
- 正向补充（中）：拼色老爹鞋，鞋头/侧帮/后跟分色裁片，层次叠加，复杂分割。
- Positive add（EN）：color-blocked chunky dad shoe upper, separate toe/quarter/heel panels, layered overlays.

### 马丁靴（4 条）

**boot-01 经典 8 孔马丁靴**
- 用户描述：经典 8 孔马丁靴，高帮靴筒、8 孔鞋眼、后跟拉环、厚齿底。
- 正向补充（中）：经典马丁靴鞋面，高帮靴筒，8 孔鞋眼，后跟拉环，厚齿底轮廓。
- Positive add（EN）：classic 8-eyelet Martin boot upper, high shaft, 8-eyelet lacing, heel pull tab, thick lug sole outline.

**boot-02 低帮马丁靴**
- 用户描述：低帮马丁靴，鞋头包边、侧面松紧布、厚底轮廓。
- 正向补充（中）：低帮马丁靴，鞋头包边，侧面松紧布，厚底轮廓。
- Positive add（EN）：low-cut Martin boot upper, reinforced toe cap, side elastic gusset, thick sole outline.

**boot-03 工装马丁靴**
- 用户描述：工装马丁靴，多段靴筒、外露车线、金属鞋眼、加固鞋头。
- 正向补充（中）：工装马丁靴，多段靴筒，外露车线，金属鞋眼，加固鞋头。
- Positive add（EN）：workwear Martin boot upper, multi-panel shaft, exposed stitching, metal eyelets, reinforced toe.

**boot-04 轻量马丁靴**
- 用户描述：轻量马丁靴，织物靴筒拼接皮革鞋头，轻量鞋底。
- 正向补充（中）：轻量马丁靴，织物靴筒，皮革鞋头拼接，轻量鞋底轮廓。
- Positive add（EN）：lightweight Martin boot upper, fabric shaft panels, leather toe cap, lightweight sole outline.

### 网面运动鞋（3 条）

**mesh-01 轻量网面跑鞋**
- 用户描述：轻量网面跑鞋，工程网布、热熔支撑、鞋头防撞、流线裁片。
- 正向补充（中）：轻量网面跑鞋，工程网布，热熔支撑，鞋头防撞，流线型裁片。
- Positive add（EN）：lightweight mesh running shoe upper, engineered mesh, hot-melt support, toe bumper, streamlined panels.

**mesh-02 透气训练鞋**
- 用户描述：透气训练鞋，大网眼、侧向支撑笼、动态鞋带、透气冲孔。
- 正向补充（中）：透气训练鞋，大网眼，侧向支撑笼，动态鞋带，冲孔透气区。
- Positive add（EN）：breathable training shoe upper, large mesh ventilation, side support cage, dynamic lacing, perforations.

**mesh-03 竞速跑鞋**
- 用户描述：竞速跑鞋，单层网布、流线型裁片、冲孔鞋面、极简鞋眼片。
- 正向补充（中）：竞速跑鞋，单层网布，流线型裁片，冲孔鞋面，极简鞋眼片。
- Positive add（EN）：racing running shoe upper, single-layer mesh, streamlined panel splits, perforated upper, minimal eyestay.

---

## 5. 组装示例

以 `board-01` 为例：

**正向（中文）**

```text
2D鞋面展开裁片工程线稿，正交俯视视图，鞋面裁片平铺并彼此分离，裁片之间留有清晰间隔；纯白背景，干净纯黑单线，线宽均匀，轮廓闭合；CAD纸样/工程制图风格；清晰表现鞋头、鞋舌、鞋眼片、侧帮、后跟、领口、鞋带孔、冲孔、车线、缝份、对位缺口、折线；低帮帆布板鞋，鞋头包边，鞋眼片，鞋舌，侧帮，后跟贴片，平整大底，简洁分割；无填充、无颜色、无阴影、无渐变、无材质纹理、无透视、无3D、无背景场景；居中构图，四周留白，高清锐利，印刷级线稿。
```

**反向（中文）**

```text
3D渲染，立体鞋模，透视，等轴测，摄影，产品照片，真实质感，人物，脚，人台，阴影，高光，反光，渐变，填充色，彩色，皮革纹理，布料纹理，背景，地面，场景，噪点，模糊，低分辨率，断线，开口轮廓，重复线条，杂乱线条，结构错误，多余鞋带，水印，logo，品牌名，签名，边框，文字，字母，数字，裁切，低对比度，高帮靴筒，厚老爹底，重型齿底，复杂装甲式叠加。
```

**组装规则**

```text
正向 = 统一正向基底 + 品类正向补充 + 用户示例描述
反向 = 统一反向基底 + 品类反向补充
```

---

## 6. 当前系统接入说明

当前后端 `POST /api/v1/generate/text` 请求字段为：

```json
{
  "prompt": "用户描述或完整正向提示词",
  "style": "工程线稿",
  "width": 1024,
  "height": 1024,
  "project_id": null
}
```

- `style` 建议固定为 `工程线稿` / `engineering line art`。
- 当前请求模型尚未提供 `negative_prompt` 字段；接入真实图像模型时建议增加：

```python
class TextGenerateRequest(BaseModel):
    prompt: str
    style: str = ""
    width: int = 1024
    height: int = 1024
    negative_prompt: str = ""   # 新增反向提示词
    project_id: Optional[int] = None
```

并在 `app/services/image_model.py` 的 `generate_upper_from_text` 中把
`negative_prompt` 传给模型。若接入的模型不支持独立反向提示词，可把反向词以
`avoid: ...` 形式拼接到正向提示词，但效果通常弱于原生 negative prompt。

- 当前 `image_model.py` 为占位实现，提示词暂不参与真实生成；替换真实模型后可直接使用本库。
- 若后续把本库接入前端模板库，可直接读取 `shoe-upper-prompts.json` 的
  `positive_base`、`negative_base`、`category_guidance` 与 `examples` 字段。

---

## 7. 结构化数据

机器可读版本：[`shoe-upper-prompts.json`](./shoe-upper-prompts.json)

包含：

- `positive_base` / `negative_base`
- `category_guidance`（板鞋 / 老爹鞋 / 马丁靴 / 网面运动鞋）
- `examples`（15 条，含中英文正向补充）
- `output_spec` 与 `assembly` 规则
