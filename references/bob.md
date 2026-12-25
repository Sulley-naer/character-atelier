# 模板短发的分层造型

仅适用于对应模板。普通手雕、薄面与可编辑导线按[发型制作与返修](hairmesh.md)处理。

## 1.3 的分层短发

从 [琥珀](kohaku-130.json) 或 [茜](akane-130.json) 复制设计卡到新任务。只在正常比例 `"style": "anime"` 和 `"hair": "bob"` 下使用。添加 `"bob_layers": {}` 会补足 portrait、silhouette、relief 和 construction。眼睑遮挡按 blink_mode 单独选择。旧卡、手改模型和其他发型保持原样。

| 字段 | 范围 | 可见变化 |
| --- | --- | --- |
| graduation | 0.68 至 1.34 | 后颈内外层发尾高低差，数值大时层次更明显 |
| sweep | −1 至 1 | 后发的左右偏梳方向，默认 0 |
| separation | 0.72 至 1.24 | 外层离开主发束的幅度 |
| temple | 0.80 至 1.18 | 耳前主束与鬓角过渡的宽度 |

除 sweep 外默认值为 1。保留 construction 中的发量、分缝和流向，配合 portrait.bob_turn 调整内扣。围巾装会一同抬高下段转折。头顶、刘海和翘发独立保留。两侧合计 14 束主发、8 束覆盖层、6 束细发、4 束过渡和 2 束贴脸主发。独立分件允许自然交叠。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-130.json --out ../review/kohaku-130-white --diagnostics --size 640 --samples 8
python -X utf8 scripts/quality.py status ../review/kohaku-130-white
```

1. 两张样例卡各有 46 张白模。先看 bob_core 的头顶和 14 束主发，再看 bob_fall、bob_left、bob_right。对照 nape 和 tips，检查上层是否突然截断、尖端是否排成锯齿、鬓角是否遮住耳坠。上色后再看除独立内层以外的三张近景。
2. 复核 `clay.json` 的 `bob_layers.locks`。发根中心应在头顶网格内，前半段要穿出表面。逐束核对独立网格、原始环数、头骨权重、截面收束和相邻切向变化。距离按头长归一化。主束落点左右各自应有高低差。拓扑重建、改名或拆分会使原始模板检查失效，保留旧版并在新母版中重新建立检查。
3. 用 --diagnostics 核对挥手全程发束与服装。上色后用 perform 测试发梢跟随。交付时重开白模、可选的上色恢复点和最终版本，比对未变形的短发。动作版额外核对 60 条 GLB 发束曲线和 49 帧头部局部空间中的位移。`bob_mm` 对每束依次记录发根前三圈和末圈相对首帧的最大偏移，单位为毫米。发根和末帧回位的容差是 0.005 毫米。发束之间、链坠和耳饰的遮挡仍需看图。发梢使用烘焙动作，没有实时碰撞解算。
4. 源码仓库中的 tools/check-bob.py 可测试 34 组发束。tools/check-bob-faults.py 用可丢弃的副本验证发根悬空、漏绑和网格折返等故障。两项都用 `scripts/blender_slot.py` 排队运行，在 -- 后传新的输出 JSON 路径，故障测试再附白模所在目录。

检查齐颈短发时先看独立内层，再看后颈、两侧鬓角、耳饰和挥手时的衣领。两张样例卡各有 46 张白模图。检查 clay.json 的 bob_layers，34 束发根、弯曲和绑定通过后仍须看重叠和剪影。旧卡不会自动改变发型。
