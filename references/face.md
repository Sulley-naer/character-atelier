# 五官、眼片与眨眼

只查当前卡片使用的方案。眼球方向看[视线编辑](gaze.md#视线编辑与复核)，眼睑穿帮先区分遮挡式和旧卡的收拢式。禁止拿新卡覆盖手工改过的头脸。

## 1.2 的眼睑遮挡

正常头身新角色可从 [琥珀](kohaku-120.json) 和 [树](itsuki-120.json) 开始，或在 anime 卡中增加 `"blink_mode": "occlusion"`。这会补足 face_form 等缺省项。已有的头脸参数会保留。沿用手改母版时请先另存，单独重做眼部和动作，避免重建时丢失修改。没有此选项的旧卡沿用原有眨眼方案。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-120.json --out ../review/kohaku-120-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/quality.py status ../review/kohaku-120-white
```

1. 在 42 张白模视图中按 lid_open、lid_early、lid_half、lid_late、lid_shut、lid_reopen 的顺序看眼部。用 lid_angle 和 lid_seal 从另一侧检查内外眼角与睫毛。上色后再对照这八张近景。下眼皮出现硬圈、眼角有黑点或眼线旁漏光都需要退回检查。
2. 眼白随开口收窄，虹膜、瞳孔和五块高光由上下眼睑的真实表面遮住。眼片仅在深度方向轻微退让。原有 Blink、SlideEarly、SlideLate 三条曲线需要配套使用。直接拖动单条 Blink 不能重现完整的滑动。美术调整后检查两侧 32 个眼部网格和闭眼接缝。
3. `clay.json` 的 `blink_geometry` 应为 `atelier-occlusion-1`。27 个时点包含第 16 至 22 帧的四分之一帧采样和首尾帧。每眼十层分别核对顶点、投影面积和深度。以眼白开口判断露出范围，沿正面射线检查眼睑是否覆盖隐藏点。闭眼时再从两侧约 32° 检查九层眼片的顶点和三角形中心。可见点数不等于可见面积。
4. 使用 --diagnostics 后，在 `surfaces.json` 的 `eyelids.frame_error_m` 查看 18 个非整数帧。两份模型都以第一帧头部为基准，消去头部运动的插值差异，测量误差上限为 0.01 毫米。仍须复核整身 49 帧与手指权重。核验交付时要同时保留帧间偏差、白模和上色特写以及重开后测得的实际遮挡。
5. 使用 perform 时，脸颊的表情幅度沿下眼睑轮廓渐弱。交付重开时，`records/reopened.json` 的 `whites` 会逐帧核对双眼各 451 个点与脸部的距离，防止眼白在微笑时被脸颊遮住。第 24 帧是笑容峰值。
6. 以上检查仅适用于本工具的眼片布线和问候动作。遮挡射线不包括头发和描线。极端角度、远侧睫毛的轮廓、角色神态和个人审美仍需看图。当前没有独立转动的眼球、视线控制、口腔和语音同步。离线转台使用 GLB 材质近似预览，灯光和阴影以 Blender 工程为准。

复验这套遮挡方案时，查看 42 张白模中的眼角、瞳孔和高光，检查早期、半闭、将闭、闭合、回位与反向斜侧。上色后再看同组特写。保留三路联动，核对 27 个时点和 GLB 的 18 个帧间误差。旧卡不自动换眼。

## 1.1 的头脸白模与动态眼睑

需要能从侧面看出鼻唇结构的新角色，复制 [琥珀](kohaku-110.json) 或 [树](itsuki-110.json) 到任务目录。普通 anime 卡也可增加 `"face_form": {}`。保留已有的 portrait、silhouette、relief、construction、sculpt、physique 和 identity，缺省项按设计卡补齐。Q 版沿用原眼片方案。

```text
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-110.json --out work/kohaku-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/atelier.py create --task ../task.json references/itsuki-110.json --out work/itsuki-white --diagnostics --size 640 --samples 12
python -X utf8 scripts/gallery.py work/kohaku-white work/itsuki-white --out work/heads.html --label 琥珀 --label 树
python -X utf8 scripts/quality.py status work/kohaku-white
```

初始值均为 1。先调 identity 的轮廓和 sculpt 的五官位置，再定局部厚度。用原画的斜侧或侧面判断嘴、下巴和鼻底之间的关系。单张正面图推测的深度要单独注明。

| face_form 字段 | 范围 | 查看部位 |
| --- | --- | --- |
| brow_ridge | 0.55–1.48 | 眉弓与上眼窝转折 |
| lid_rim | 0.72–1.26 | 睑缘宽度和卷入眼眶的弧度 |
| nose_wing | 0.76–1.22 | 鼻翼横向体积和鼻底切面 |
| lip_arch | 0.53–1.55 | 上唇弓与中央凹点 |
| upper_lip | 0.69–1.24 | 上唇体积 |
| lower_lip | 0.68–1.23 | 下唇体积 |
| chin_pad | 0.52–1.47 | 下唇下方至颏部的过渡 |

保留 31 张 portrait 视角，另加 6 张。skin_form、skin_profile、skin_lips 只渲染 SM_Face，检查素面体积。眼眶在独立脸部视图中没有眼片和描线。lid_open、lid_half、lid_shut 追踪同一只眼睛，分别在第 1、17.5、19 帧近看眼睑和睫毛。再用 face、halfblink、blink 检查双眼。纯诊断的 --no-render 不能启色。

clay.json 中的 face_form 以头高为单位。检查真实皮肤上的鼻底、左右鼻翼、唇沟与上下唇、颏部起伏和唇线贴合。在头骨坐标中重测 10 个时点的眼片与眼睑边界、睫毛截面以及实际形态键。每只眼的 16 个分件保留 Blink、SlideEarly 和 SlideLate，后两项只修正深度。交换文件只在整数帧采样，半帧由播放器插值。不要独立删去滑动修正或把 96 路基础通道当作 96 种表情。perform 的 Smile、Curious、Focus 仍是另外的表情。

在 face_form 动作版，鼻线跟随面部运动，眉线沿眉弓调整抬升幅度和深度。contacts.json 的 strokes 记录 49 帧中左右眉、鼻线、嘴缝和下唇各段中心与面部的前后距离。交付时会在重开的文件上复测。这项检查只覆盖描线中心。还要看斜侧、转头和抬眉的实际画面，确认眉毛末端、脸部饰物和头发没有相互遮挡。

脸部是连续闭口曲面，眼睑和眼片是可独立调整的分层网格。保留分件与局部顶点顺序便于复测，改变布线后需另做对应检查。这里没有可张开的嘴、牙齿、眼球转动或语音驱动。请单独复核发束压眼、眼神方向、耳饰、口角和不同角度的遮挡。新版本可以校验 1.0 的交付，旧母版无需重新生成。检查和交付依然按六阶段顺序执行。

沿用 1.1 的收拢方案时，37 张图中先看 skin_form、skin_profile 和 skin_lips，确认去掉发束和描线后仍有鼻唇与下巴的体积，再看 lid_open、lid_half、lid_shut。检查 clay.json 的 face_form，眼片穿帮、边缘悬空、线条有碎点就返修。保留 Blink 与两路贴合修正，未做独立眼球、口腔和口型同步。旧角色沿用旧卡，手工改过的头脸另存再复核。

## 0.14 的半闭眼与动作检查

新建 Q 版以及带 sculpt 的正常头身白模会在重开后检查双眼。查看 `clay.json` 中的 `blink_geometry`，在头部局部空间抽查第 1、17、17.5、18、19、20、20.5、21、22、49 帧的眼白、眼球轮廓、虹膜与瞳孔。每层应在脸部曲面前，投影面积随闭眼权重收拢。核对 `face`、`halfblink`、`blink` 和 `profile`，特别留意高光、睫毛和头发的遮挡。这里只检查模板的分层眼片，无法判断写实眼球或其他眨眼系统。

旧版 Q 版工程可保留原造型继续编辑。升级后直接新建会使用新眼片。要更新旧人物，先备份并核对手改记录，不要用新建工程覆盖。新 Q 版经前三项选择后，develop 会生成 9 张彩图，其中包含双眼近景。基础材料仍为纯色。Q 版的头身、发型和手指能力与正常比例不同。

对 perform、jacket 和带 --proof 的局改目录运行 `quality.py status`，还会直接读取 GLB 形态通道和取样时间，复核权重、露出分件、袖窿和高雕回位。仅 perform 进行新动作的两分辨率接触测试。仅在角色文件和审阅证据完全匹配时使用这些记录。

## 0.13 的面部、短发和发夹

复制 [琥珀的设计卡](kohaku-13.json) 后可直接运行。她是原创的成年海岸天文台值守员。身高和比例来自独立的 13 点坐标设计。这里没有从角色原画自动重建面部或衣物。

```sh
python -X utf8 scripts/atelier.py create --task ../task.json references/kohaku-13.json --diagnostics --size 900 --samples 12 --out ../kohaku
python -X utf8 scripts/quality.py status ../kohaku
```

给正常头身的卡加 `"portrait": {}` 会连同 silhouette、relief、construction 一起启用，已有值优先。各参数默认 1。旧卡不加这个字段时保留原有形体。白模新增 temple 和 features 两个角度，共 31 张。前者朝发饰一侧看，后者从对侧看眉眼、鼻尖和唇形。旧卡保持原有视图数量。发夹的左右按角色本人。

| 参数 | 范围 | 白模里要看的变化 |
| --- | --- | --- |
| nose_tip | 0.72 至 1.32 | 鼻尖宽度和鼻翼过渡，鼻梁继续由 sculpt.bridge 控制 |
| eye_depth | 0.72 至 1.22 | 眼白、虹膜、瞳孔、高光和眼线离面部的深度。侧面看错层，闭眼看残留 |
| lip_volume | 0.66 至 1.30 | 唇峰和下唇下方的转折。比较安静与微笑时的嘴角 |
| cheek_plane | 0.65 至 1.30 | 颧颊和下颌之间的体块过渡。用面部斜侧观察 |
| bob_turn | 0.57 至 1.28 | 只调整 bob 主发束的内扣和末端弧度。再看耳后与衣领 |

打开 clay.json 的 portrait，逐眼检查眼白、眼轮廓、虹膜和瞳孔。从正面向中性几何投射，要求每个受测点都在面部前方且间距小于 0.014 个头长。允许刘海挡住至多 12% 的眼白采样点、4% 的其他受测眼片采样点。月牙发夹按发束表面拟合，要求方向一致，固定针与发束、月牙均有接触，月牙正面受遮挡的顶点不超过 4.5%，距头发最近点不超过 0.022 个头长、中位数小于 0.046 个头长。这些是本套模板的检查条件。故意遮眼或特殊饰件需要单独设计和验证。

带 portrait 的新卡在 satin 和 plum 模式下按面部环线的实际高度与周长分配 UV，烘焙时再反算到原来的脸部高度。查看 paint.json 中 SM_Face 的 stretch_p95。它是按三角面面积加权的方向拉伸比第 95 百分位，越接近 1 越均匀。portrait 展开超过 2.6 时会要求复查。不要用脸部的结果替代发壳、衣物或小件的检查。

自动检查只覆盖中性网格的上述部位。链条、耳坠、发束互相叠放、半闭眼、表情中的远眼与动态遮挡仍需看图。五官包含独立的可编辑眼片和描线。大幅侧转、对话口型、眼球转动和写实表情需要专项制作。

近看五官和短发时，在 31 张白模中多看 temple 与 features，检查前发是否压眼、发夹是否埋进刘海、侧面虹膜是否离脸过远。查看 clay.json 的 portrait 和正面、闭眼、斜侧与背面，链坠和动作中的遮挡需人工复核。
