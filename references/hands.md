# 手型与握姿

做手部造型时看本页。掌弓补形查[手掌参数](gaze.md#可选参数)，握持滑动、关节挤瘪或按压不回弹查[动作变形诊断](rig-deformation.md)。

## 1.4 的双手与握姿

从 [琥珀](kohaku-140.json) 或 [树](itsuki-140.json) 开始。已有角色先保留母版。新建正常头身人物时，添加 `"hand_form": {}` 启用带掌垫、对掌拇指和连续甲床的双手。会自动补齐 relief、construction、physique 和 sculpt。发型和眨眼模式独立。旧卡不更改，Q 版不用这组参数。

| 字段 | 范围 | 观察位置 |
| --- | --- | --- |
| length | 0.94 至 1.08 | 四指长度，拇指末节随之微调 |
| fan | 0.78 至 1.17 | 放松时食指与小指张开程度 |
| cup | 0.75 至 1.22 | 两侧掌垫和掌心弧度 |
| opposition | 0.79 至 1.17 | 拇指朝掌心的方向和距离 |
| nail_bed | 0.84 至 1.11 | 甲床沿指尖的长度 |

以上默认值均为 1。整手大小由 physique.hands 控制。掌纹与甲床起伏另用 relief.hands 和 relief.nails 微调。手部皮肤从腕部连续接入前臂，指甲通过三级多分辨率雕刻生成，一级 GLB 只保留近似形状。拇指和四指使用不同的骨节位置和截面。左右手共 30 根指骨，手指首端和中间关节使用渐变权重。

```powershell
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-140.json --out ../review/kohaku140 --diagnostics --size 640 --samples 9
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-140.json --out ../review/itsuki140 --diagnostics --size 640 --samples 9
python -X utf8 scripts/gallery.py ../review/kohaku140 ../review/itsuki140 --out ../review/hands.html
```

白模增加 thenar、knuckles、left_palm、grip_side 和 grip_left。配合 palm、nails、grip 看左右手与关节。琥珀带分层短发，共 51 张。树为发髻，共 47 张。上色后复核 hand_back 和 hand_palm。掌心处于背光时，分段卡通着色会削弱浅掌纹，判断掌垫与甲缘的实际起伏时对照白模和多分辨率雕刻层。

`clay.json` 的 hand_form 中，sides 按 L、R 列出掌垫、拇指方向和五指数据。nail_mm 是三级甲床中央相对同一控制网格的光滑极限面的局部高差。其他长度以当前头长乘 physique.hands 作单位。poses 中的 cap 为指尖超出末节骨端的距离，pulp 为末节截面厚度，travel 为指尖相对张开的位移。contacts 检查张开、过渡和半握的一级与三级自相交。检查复制骨架与身体，不改母版动作。交付时重开白模、最终模型和存在的上色恢复点，复比上述测量。

手动改拓扑、替换骨架或改变原点后需要重新标定截面。张开和半握是诊断姿势，未写入 49 帧挥手动作。握武器、攥拳和交叉手指须按道具和动作单独检查。指甲未提供独立换色或贴片。

做手部特写时，按所选手型调整指长、张角、掌心、拇指对掌和甲床。先看 thenar 和 knuckles，再看两侧的半握与侧面。查 clay.json 的 hand_form，检查十指的甲床、指骨、指腹和三种握姿。上色后也要看手背与掌心。半握只用于验收，特定道具握持还需单独摆姿复验。旧卡保留原手型。
