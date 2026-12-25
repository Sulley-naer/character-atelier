# Q 版造型与设计卡共用字段

正常头身卡只共用下方表内的 `name`、`request`、`inferred`、`palette`、`references`。比例、发型和服装按[正常头身卡](anime.md)填写。

## 用设计卡制作 Q 版角色

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/claude.json --out "../review/lady01" --size 800 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json "../review/lady01/rebuild.json" --out "../review/lady02" --no-render
```

另有 [飞行员 Ren](ren.json) 和 [水手装 Sora](sora.json) 两张可直接生成的示例卡。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/ren.json --out ../review/ren --size 780 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/sora.json --out ../review/sora --size 780 --samples 12
```

- Q 版沿用 style 为 chibi 或未指定风格的卡。按服装复制 [礼裙](claude.json)、[飞行员](ren.json) 或 [水手装](sora.json) 设计卡到任务目录，分别写清需求、可见事实和推断。用 create 生成白模工程和 11 张基础检查视图，三渲二另加四张试渲图。通过 head_scale、width_scale、leg_scale 调整头部、身宽和腿长。检查参考图与实际图的差异，重点看侧脸、发束与肩膀、袖口与手腕、靴底和挥手。需要改变结构时继续调整造型，不能仅替换卡片里的文字或名字。
- 新建 Q 版采用随脸部起伏的分层眼片。与含 sculpt 的正常头身角色一样，检查 clay.json 里的 blink_geometry。对照正脸、半闭眼、闭眼和侧面。留意眼白消失、睫毛断开、虹膜露在眼线外或刘海盖住眼睛。变形数值和实际遮挡需要分开检查。

## 通用字段与参考图

将 [示例卡](claude.json) 复制到独立任务目录，按角色调整字段。只需标准 JSON。文字记录用于沟通和回查。造型由结构字段和脚本决定，改文字不会自动生成新的服装结构。

| 字段 | 取值与用途 |
| --- | --- |
| `name`、`request`、`inferred` | 必填。短名最多 36 个 UTF-8 字节，另两项分别说明需求、补全和简化的部分 |
| `hair`、`pin` | 长卷发 `cascade`、短发 `bob`、碎短发 `crop`、双丸子头 `buns`。花饰在人物本人左侧 `left` 或右侧 `right`，也可选护目镜 `goggles` 或无附加饰物 `none` |
| `back`、`expression` | 后腰蝴蝶结 `bow` 或 `plain`。微笑 `smile` 或安静 `quiet` |
| `outfit` | 礼裙 `gown`、飞行夹克与长裤 `pilot`、水手领与百褶裙 `sailor`。仅礼裙支持后腰蝴蝶结与 wardrobe 罩裙，另两种省略 back 时默认为 plain |
| `head_scale` | 0.76 至 1.06，等比调整头、脸、发型和头部饰物，含眨眼形态 |
| `width_scale` | 0.90 至 1.20，调整颈部以下横向尺寸，包含站距与双臂 |
| `leg_scale` | 0.85 至 1.55，调整踝上至髋部的高度，保持脚底位置 |
| `eye_scale` | 0.88 到 1.10，默认 1 |
| `palette` | 可选的六位 sRGB 十六进制值，不加井号。支持 hair、shadow、highlight、eyes、iris_light（虹膜亮部及同色宝石）、dress、ribbon、accent、gold、boots、skin |
| `references` | 可选。支持 front、side、back、sheet。每张图写 file、observed 和可选的 samples |

比例默认均为 1，应用到建模和骨骼静置坐标。旧卡沿用礼裙。比例、发型、衣物可交叉组合。生成后复查挥手时发梢和手、腰线与裙摆、护目镜和刘海。自动检查覆盖静置蒙皮和逐帧骨骼表情，无法保证任意组合和动画没有穿插。切换服装类型要从设计卡新建版本，无法自动迁移现有手工修改。

以下片段可合并到卡片。采样点按图像左上角为原点，横向向右，纵向向下，范围均为 0 至 1。选择不透明的色块内部，避开描边。每种颜色只指定一个来源，手填颜色与采色不能重复。

```json
{
  "references": {
    "sheet": {
      "file": "art/turnaround.png",
      "observed": "正侧背三视图，人物左耳上方有一朵花。",
      "samples": {"accent": [0.25, 0.123]}
    }
  }
}
```

路径相对于设计卡，也可以用本机绝对路径。每张 PNG 或 JPEG 最大 32 MiB。参考图打包进 .blend。sheet 要求宽高比 2:1，按正面、侧面、背面横排。它会创建三个默认禁用的 91 GUIDE 集合，分别启用对应集合并切换到 Compare.front、Compare.side 或 Compare.back 相机叠看。相机位置按示例版式预设，构图不同需手调。单张 front、side、back 仅打包和采色。原画不会随 GLB 导出。

- develop 的 `character.blend` 保留网格、材质、骨架、形态键和关键帧。`character.glb` 含一段 24 fps 的站立挥手，首尾同姿态。第 19 帧眨眼，第 23 帧抬手，第 49 帧回位。播放器应读取首个关键帧时间，避免从 0 秒起算造成一帧偏移。
- develop 的 `hero`、`front`、`side`、`back`、`wave`、`blink` 六张 PNG 用于人工检查。宽度 256 至 2048，采样 1 至 128。重点看正脸、剪影、发饰左右、裙摆与手臂穿插。
- `design.json` 记录已解析颜色和参考图摘要。`rebuild.json` 可以直接作为输入，保留最终颜色，省去原画和采样指令。它可重建模板造型，无法保留随后在 Blender 中的手工编辑。需要原画辅助线时使用原始卡和图片。
- `report.json` 记录动作和回位检查，审美选择单列。Q 版模板未制作手指分控、发丝与布料物理、各引擎控制器或移动端性能优化。
