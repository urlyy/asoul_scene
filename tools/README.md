# 开发与部署

[场景索引](scenes.md) · [预览与性能测试](#预览与性能测试) · [更新封面和图库](#更新封面和图库) · [添加场景](#添加场景) · [更新模型](#更新模型) · [构建和部署](#构建和部署)

## 本地运行

下文命令均在仓库根目录执行。使用 Node.js 22.19.0 或更高版本和 npm。`npm test` 检查场景清单与资源、模型分片、采样、光照贴图接缝、可见性剔除和帧提交队列，无需启动浏览器。

```sh
npm ci
npm test
```

按要检查的内容选择命令。截图、交互预览和浏览器测试需要本机安装 Chrome、Edge 或 Playwright Chromium。

| 用途 | 命令 | 读取的资源 |
| --- | --- | --- |
| 核对模型、机位、图库和上次打包清单 | `npm run check:source` | 当前源文件，输出 `.work/source-assets.json`。没有旧清单也能运行 |
| 检查单个模型 | `npm run inspect:scene -- 25` | 当前 GLB、机位和源码，输出多角度截图 |
| 在网页中查看最新模型 | `npm run preview:gpu -- --source 25` | 当前 GLB、机位和源码 |
| 全部场景交互验收 | `npm run test:browser -- --source` | 当前源文件，报告保存在 `.work/source-checks/` |
| 重拍指定封面 | `npm run covers -- 25` | 当前 GLB、机位和源码，替换对应 JPEG |
| 在网页中漫游 | `npm run preview:gpu -- 25` | 当前源码和上次打包的清单、模型分片 |
| 启动完整开发站点 | `npm run dev` | 先打包全部模型，再启动 Vite |
| 验证发布版本 | `npm run preview` | 上次构建的 `dist/` |

逐场景修改时，检查脚本和封面脚本通过 [sample.mjs](sample.mjs) 直接读取 GLB。更新模型、机位或图片后，已有分片和生成的清单仍对应旧版，等到[统一构建](#构建和部署)时再刷新。站名和右上角 GitHub 链接在 [src/site.js](../src/site.js) 中设置。`githubUrl` 留空时仅显示图标。

## 预览与性能测试

### 网页分片和正式站

验收网页性能时，从网站入口访问场景，使用站点实际下发的脚本和分片。以下命令按当前清单逐个检查所有场景。全量测试会传输数百 MB 数据。

```sh
npm run test:browser -- https://asoul-scene.pages.dev/
npm run test:delivery -- https://asoul-scene.pages.dev/ --walk
npm run test:delivery -- dist 40 60
```

[delivery.mjs](delivery.mjs) 接受站点 URL 或生产构建目录、带宽上限（Mbps）、延迟（毫秒）和可选编号列表。省略限速参数时保留实际网络条件。使用 `dist 40 60` 可复现相同的浏览器限速条件，便于比较两个版本。该结果与正式站的 CDN、地域和客户端网络实测分别记录。

每个场景使用新的浏览器上下文。输出中 `bytes` 是分片响应体字节数，含可选包围盒，`pageBytes` 还包括 HTML、脚本、样式等已完成请求的响应体。`lastPartMs`、`firstMs`、`resolvedMs` 从导航开始计时，依次记录最后一个分片返回、首帧提交后界面就绪、画布完成首次清晰绘制。加 `--walk` 会按 D 横移 1.5 秒，统计实际提交透视绘制的帧率和 P95 帧间隔，再按 R 核对位置。完整旋转和投影复位另由 `test:browser` 验证。

### 源文件预览

日常修改用 `--source` 直读 GLB。[本地服务](source-server.mjs)在内存中向主站提供当前场景清单和[直读加载器](source-load.js)。进入场景时才读取对应的 GLB，包围盒由浏览器计算。修改清单或机位后重启预览。普通预览和基准测试省略 `--source` 时复用 `public/parts/` 和 `src/catalog.generated.json`，可能与当前模型不同。

先用 `npm run check:source` 检查 GLB 场景字段、外部引用、机位、JPEG 尺寸和导出元数据。源文件错误会中止检查。上次打包后新增或修改的项目会单独列出，允许在打包前继续验收。文件增删与编号配对另由 `npm test` 检查。

全场景测试按清单顺序逐个运行。一次只运行一条性能路线，避免多个浏览器争用显卡。

```sh
npm run test:browser -- --source
npm run benchmark -- --source --all --discrete
npm run benchmark -- --source --all --discrete --turn
npm run benchmark -- --source --discrete --close --latency 15
npm run benchmark:roam
npm run benchmark:roam -- 2 12 33
npm run benchmark:roam -- --route 33
```

需要与分片版对比时，先确认清单与当前源文件一致，再选同一机位、设备和选项复测。

```sh
npm run preview:gpu -- 2
npm run preview:gpu -- --check 2
npm run benchmark -- 2 15 19 20
npm run benchmark -- --turn 2 15 19 20
npm run benchmark -- --close --latency 15
npm run benchmark -- --close --latency --discrete 15
```

网页创建 WebGL 2 上下文时会请求高性能 GPU。系统和浏览器决定最终使用的设备。`preview:gpu` 和基准测试的 `--discrete` 还会给独立浏览器进程传入高性能显卡启动参数。它只影响本次启动。请核对终端输出的实际渲染设备。

`preview:gpu` 默认打开场景 2。关闭预览页会停止本地服务。加 `--check` 可在无头模式下检查指定场景，等画面就绪后自动退出。

### 三角形接缝与移动闪烁

每次新增或修改场景、材质和渲染代码，都要主动检查受影响的场景。先复现、确认原因，发现问题在当轮修复，再用同一路线复测。修改通用着色器时逐个复查其他受影响的场景。保留修复前后的核查图和未解决项。

```sh
npm run inspect:scene -- 17
```

每次检查直接加载单个 GLB，保存到独立的 `.work/inspect/<编号>/<时间戳>/` 目录。使用同一台设备、相同窗口及缩放比例比较结果。

1. 对照 `front`、`near`、`left`、`right` 和 `reset`。检查斜视、贴近和原先被挡住的表面。补看灯芯、灯罩、墙面渐变、柜门、地面、布纹和接触阴影。动态水面允许有波动。
2. 逐帧查看 `move-0` 到 `move-7`。`motion.png` 的亮点表示横移时亮度反复变化。真实灯珠、乐谱、树叶和遮挡变化也会亮起。放大原图核实。确认分片与模型一致后，用 `npm run preview:gpu -- 编号` 慢移、转向、变焦并按 R 复位，核对图库取景。
3. 若斜线固定在平面上，先检查几何是否共面，再看 UV 岛和烘焙贴图。场景 17 的固定复测点为吊灯后墙、浅色柜门和右侧高柜侧板，脚本另存 `wall`、`doors` 和 `panel`。这三处的对角线都来自同一平面的两块独立烘焙区域。仅增加抗锯齿无法消除静态色差。
4. [atlas.js](../src/atlas.js) 按 [surface.py](surface.py) 的展开方式，将共边、共面、沿边采样密度相同的独立三角形配对。着色器在接缝两侧向内各取两行处的光照，在最多 2.5 个贴图像素内过渡。原始 UV、灯芯、相片和印花材质保持独立。若仍有斜线，核实是否属于顶点色、不同密度的 UV 岛、几何重叠或烘焙内容本身，再处理对应源头。
5. 若只在移动时闪，逐帧排查深度冲突、遮挡、细边采样或实际反光。场景 14 的部分白点对应 Blender 中的云母反光几何，需要保留。查看器在多重采样覆盖范围内插值颜色、UV 和对数深度。HDR 优先使用颜色与深度缓冲都支持的四重采样，其次为二重，均不支持时关闭多重采样。细节密集场景在小窗口中额外提高绘制分辨率。改动后复查帧率，避免用全屏模糊掩盖问题。
6. 场景 27 另存 `grazing`、`floor`、`reverse` 和 `below`。检查低角度和俯视时的反射变化，转到背面和下方确认遮挡正确。

### 复现移动卡顿

用 `benchmark:roam` 直读源文件，逐场景检查默认构图以外的视角。等待起始画面清晰后开始计时，连续推进并变焦 1 秒、转向一整圈并俯仰 2.4 秒，再到各个[检查点](roam.json)分别横移和扫视 0.7 秒。全程连续计时，包括首次转向和切换绘制尺寸的开销。检查点每行依次为相机和观察目标的三维坐标，仅供测试使用。加 `--route 33` 则从头播放场景 33 的 P 键运镜，按 5 秒分段统计到结尾。

每个场景的结果写入 `.work/roam/<编号>.json`，整段运镜另存为 `33-route.json`。`intervals` 中的 `label` 为推进变焦（`near`）、转向（`turn`）或从 1 开始的检查点序号，运镜文件中为该段的开始秒数。`max` 是最长提交间隔（毫秒），`at` 为这段间隔结束时距整条路线起点的秒数。`sizes` 记录各绘制尺寸下的帧数。总帧率包括末尾等待 GPU 完成的时间，分段帧率按相邻提交间隔计算。`resetMs` 单独统计复位后恢复完整尺寸并完成清晰绘制所用的毫秒数。

两种测试都使用 2560 × 1440 窗口。用 `benchmark` 测持续性能时，每个场景预热一次，再重复两轮三秒漫游。默认在正面小幅转向和移动。`--turn` 改为完整转一圈。`--close` 用于场景 15 的近景，放大后沿镜头朝向前移约 25 个场景单位并左右扫视，在其他场景可能穿墙。两条可选路线互斥。

| 输出字段 | 含义 |
| --- | --- |
| `input`、`loadMs`、`setupMs` | `glb` 表示本地直读，`parts` 表示分片下载和解压。前者的读取时间不代表线上网速。准备时间从取得字节算到查看器提交首帧，含解析，不含等待 GPU 完成。 |
| `gpu`、`width`、`height` | 浏览器报告的渲染设备和初始绘制缓冲区尺寸。设备信息可能受浏览器限制。 |
| `sizes` | 依次记录预热和两轮测试中各绘制尺寸的提交帧数。若发生降档，计时结束后还会验证静止画面恢复到初始尺寸。比较帧率和预热耗时时应同时核对这些尺寸。 |
| `fps` | 每秒实际提交的绘制帧数。计时包含末尾等待 GPU 完成的时间。 |
| `p95FrameMs` | 相邻两次提交对应的动画帧时间戳间隔的第 95 百分位，包含跳过的动画帧。 |
| `medianSubmitMs`、`medianGpuMs` | 预热期间脚本提交与 GPU 绘制耗时的中位数。两者有重叠，不能直接相加。GPU 计时不可用时显示 `null`。 |
| `fenceMs` | 使用 `--latency` 时，每轮从提交到检测到 GPU 同步标记完成的中位数和第 95 百分位。 |

耗时单位为毫秒。`--latency` 会额外插入同步标记，比较前后版本时应保持选项一致。`fenceMs` 包含排队、绘制和轮询等待时间，不包含完整的输入、浏览器合成与屏幕呈现过程。帧率相近时，可结合这项指标和 `p95FrameMs` 区分操作滞后与偶发长帧。用 `npm run --silent benchmark -- --source --all --json` 可按场景逐行输出 JSON。

### 渲染维护

- [查看器](../src/viewer.js) 在支持浮点深度和反向深度的 HDR 场景中检查颜色与深度采样数。条件不满足或使用反射、阴影辅助相机时，保留对数深度路径。
- [几何剔除](../src/culling.js) 按原索引顺序提交可见区间。场景 3 还会细分只剩一个可见副本的大型实例批次。场景 2 和 15 在反向深度可用时使用[保守遮挡测试](../src/occlusion.js)。新增动态物体或辅助相机时，应验证包围盒与所有视角，避免用主相机的可见列表裁掉反射中的物体。
- [场景 11](../src/pond.js) 分别在主相机和倒影相机建立绘制列表前计算可见范围。反射面最后绘制，避免改写仍待使用的实例矩阵。新增透明物体或自定义绘制顺序后会回退到整批渲染。场景 5 的动态水面和场景 31 的旋转部件不参与静态分块。
- 场景 33 的静态网格超过 2 万个三角形即可参与分块。旋转部件根据当前变换实时判断可见性。生成分块缓存时与浏览器使用相同的筛选规则。按 P 播放时，第一帧起将绘制长边限制在 2560 像素内，降低切换到运镜起点时的负载。播放中仍可按压力降档，暂停并静止后恢复原尺寸。
- 场景 30 和 31 按[动画范围](../src/visibleAnimation.js)判断是否需要重画。转身后等静止采样结束，确认屏外动画停止触发绘制，再转回去核对动画相位。
- [帧队列](../src/frameQueue.js) 最多保留两帧在途。GPU 繁忙时继续更新输入，等接近上一帧完成时再提交最新机位。
- [漫游分辨率](../src/motionResolution.js) 每 8 个移动帧间隔评估一次。平均间隔达到 25 毫秒，且至少 3 次慢帧有 GPU 排队时，临时缩小绘制缓冲区，长边最低为 1440 像素，原尺寸更小时保持原样。停止移动 160 毫秒后恢复原尺寸并重新绘制。取景、贴图和多重采样设置保持不变。截图时等待 `canvas[data-resolved]`，避免截到降档中的画面。
- [光晕合成](../src/lighting.js) 复用 Three.js r187 的 `UnrealBloomPass` 内部对象和输出着色器。升级 Three.js 后要复查光晕是否遗漏或叠加两次，并对比移动、静止和 R 复位画面。

## 更新封面和图库

每个场景只保留一个默认机位。模型或机位有变化时，一起核对以下三张图。网页有实时动画和反射，静态图库与网页封面的动态细节可能不同。

| 文件 | 尺寸 | 生成方式 |
| --- | --- | --- |
| `public/covers/<编号>.jpg` | 1600 × 900 | [covers.mjs](covers.mjs) 直接打开 GLB，按默认机位截图 |
| `public/stills/<编号>.jpg` | 2560 × 1440 | [render_stills.py](render_stills.py) 使用本地 Blender 工程的活动相机渲染 |
| `public/stills/<编号>-thumb.jpg` | 480 × 270 | 同一脚本从图库原图等比缩小 |

运行 `npm run covers -- 2 13` 只替换场景 2 和 13 的封面。省略编号会重拍全部封面。重拍图库需要 Blender 5.3 和支持 OptiX 的显卡，按[更新模型](#更新模型)准备好工程后运行 `& $blender @flags tools/render_stills.py -- 2 13`。这两项操作都不会触发网站打包。

## 添加场景

1. 在 [models/scenes.json](../models/scenes.json) 中追加一项，例如 `{"code":"34","id":"34","speed":1.5}`。`code` 为不带前导零的正整数字符串，决定文件名和链接。内部 `id` 可用小写字母、数字和短横线。编号和 ID 各自唯一，界面只显示编号。`speed` 为每秒移动的场景单位，必须大于零。清单顺序决定相册顺序。
2. 保存模型为 `models/34.glb`，将贴图嵌入 GLB 2.0。加载器支持 Meshopt 和 GPU 实例，导出时关闭 Draco 和 KTX2。
3. 参照 [models/1.json](../models/1.json) 写入 `models/34.json`。相机以 Y 轴向上，局部 −Z 轴朝前。单位四元数按 x、y、z、w 排列。`fov` 是 16∶9 画幅的垂直视场角，单位为度。`shift` 可省略，沿用 Blender 水平适配时的镜头偏移。
4. 运行 `npm run inspect:scene -- 34`，按[三角形接缝与移动闪烁](#三角形接缝与移动闪烁)逐项核对。准备好[图库原图和缩略图](#更新封面和图库)，运行 `npm run covers -- 34`。
5. 更新[场景索引](scenes.md)和[漫游检查点](roam.json)，运行 `npm test` 和 `npm run check:source`。用 `npm run preview:gpu -- --source 34` 检查移动、变焦、R 复位和图库取景。统一构建后再验收分片版。

手工提供 GLB 时，省略 `lighting` 可使用默认补光。可选的 `near`、`far` 和 `background` 分别控制近裁剪面、远裁剪面和背景色。`lighting` 为 `surface` 的场景使用烘焙光照，会参与批量导出。已有专用效果的场景应保留原有配置。

移除场景时，同步清理清单、GLB、机位、图库、封面、光照数据及专用模块入口。构建会重建 `src/catalog.generated.json` 和 `public/parts/`，这两处无需手动维护。

## 更新模型

场景 1–21 从已有 Blender 工程导出。场景 22–33 使用[独立生成脚本](#独立生成脚本)。工程保存在本地 `blender/<编号>.blend`，中间文件保存在 `.work/`。重建会覆盖同编号的输出，先备份手工修改过的文件。原片、核对截图和工程文件留在本地，网页只发布构建产物。

以下命令使用 PowerShell 和 Blender 5.3。若 `blender` 不在 PATH 中，将 `$blender` 改为可执行文件的完整路径。每步成功后再继续。

```powershell
$blender = 'blender'
$flags = '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P'
New-Item -ItemType Directory -Force -Path blender | Out-Null
```

### 从Blender更新模型

以场景 2 为例。将要使用的机位设为 `blender/2.blend` 的活动相机。准备好支持 OptiX 的显卡后运行下列命令。

```powershell
& $blender @flags tools/render_stills.py -- 2
& $blender @flags tools/export_lighting.py -- 2
& $blender @flags tools/export_scenes.py -- 2
node tools/assemble.mjs 2
npm run inspect:scene -- 2
npm run covers -- 2
```

光照脚本更新 `src/light-settings.json`。模型导出脚本把几何和材质写入 `.work/surfaces/<id>/`，[组装脚本](assemble.mjs)再写入 GLB、机位和裁剪距离。修改间接光时，在重拍封面前完成[多机位校准](calibration/README.md)。

可以指定多个编号，例如 `-- 2 13` 和 `node tools/assemble.mjs 2 13`。省略编号时，截图和光照脚本处理场景 1–21，模型导出和组装只处理场景 2–21。选择规则见 [scene_catalog.py](scene_catalog.py) 和 [catalog.mjs](catalog.mjs)。显式传入编号会绕过默认的光照类型筛选。不要把场景 22–33 传给通用导出和组装流程，组装会将 `lighting` 改为 `surface`。

并行组装时，每个进程处理不同的场景，设置 `SCENE_JOB=1` 可跳过共享清单写入。全部完成后，取消这个变量并对相同编号再组装一次。

| 场景 | 单独处理的内容 |
| --- | --- |
| 1 | 用 `& $blender @flags tools/export_piano.py` 直接生成 GLB 和机位，跳过通用模型导出和组装。 |
| 2 | 从当前工程正常导出即可。[street.py](street.py) 的 `append` 会合入扩建部分。仅重做扩建时按脚本开头的前置步骤生成 `.work/extend2/2.blend`，复核后再替换本地工程。 |
| 12 | 日常从当前工程导出。重建扩建部分时，[lounge.py](lounge.py) 依赖扩建前备份 `.work/12-review/before/blender_12.blend`，会重写本地工程。 |
| 16 | 更换落日、石纹、窗影或前台阴影时，同步更新 [src/lobby](../src/lobby) 中的四张贴图。 |
| 20 | 使用当前工程导出，间接光调整后复做[多机位校准](calibration/README.md)，同时检查 [bar.js](../src/bar.js) 和图库。 |
| 21 | 日常导出读取已有工程。需要重建时，先运行 `node tools/ktv_screen.mjs`，再运行 `& $blender @flags tools/ktv.py`。 |

### 独立生成脚本

重建场景 22–33 时，先用系统 Python 依次运行表中的前置脚本，再用 Blender 运行对应入口。其余模块由入口自动导入。下文 `python` 指本机 Python 3 解释器，依赖按需安装，表中 OpenCV 对应 `opencv-python`。预览现有 GLB 和构建网站均可跳过这些步骤。

| 场景 | 系统 Python 脚本，按顺序运行 | Blender 入口 | 系统 Python 依赖和额外输入 |
| --- | --- | --- | --- |
| 22 | [terrace.py](terrace.py) | [terrace_blend.py](terrace_blend.py) | NumPy、OpenCV、[光照参数](terrace_light.json) |
| 23 | 无 | [undersea.py](undersea.py) | 无 |
| 24 | [zhijiang_sign.py](zhijiang_sign.py) | [zhijiang.py](zhijiang.py) | NumPy、OpenCV、Pillow、字体 `simhei.ttf` |
| 25 | [moongate.py](moongate.py) | [moongate_blend.py](moongate_blend.py) | NumPy、SciPy、PyMuPDF、Shapely 2.1 或更高版本 |
| 26 | [record_art.py](record_art.py)、[record_sign.py](record_sign.py) | [recordshop.py](recordshop.py) | NumPy、OpenCV。本地原片提供唱片封面及店招，顶部灯箱采用场景 33 的 `.work/33/textures/Trio.jpg`。已有缓存时可复用 `.work/record/music.jpg` |
| 27 | 无 | [gunshot.py](gunshot.py) | 无 |
| 28 | [swing.py](swing.py) | [swing.py](swing.py) | NumPy、OpenCV。同一脚本分两次运行，先生成贴图，再建模 |
| 29 | [mirror_sky.py](mirror_sky.py)、[mirror_bed.py](mirror_bed.py) | [mirror.py](mirror.py) | NumPy、OpenCV、SciPy，第一步需 1920 × 1080 本地原片 |
| 30 | [summer_surfaces.py](summer_surfaces.py)、[summer_screen.py](summer_screen.py) | [summer.py](summer.py) | NumPy、OpenCV、Pillow、[内嵌图案](summer_portrait.png)。第二步按每秒 30 帧取样，可用 `--video` 指定本地原片 |
| 31 | [scene31.py](scene31.py) | [scene31_blend.py](scene31_blend.py) | NumPy、OpenCV、Numba。程序绘制贴图，[scene31_light.py](scene31_light.py) 按几何烘焙日照和遮挡，网页通过 [scene31.js](../src/scene31.js) 驱动风车叶片 |
| 32 | [scene32.py](scene32.py) | [scene32_blend.py](scene32_blend.py) | NumPy、OpenCV。用 `--video "本地原片路径"` 指定 1920 × 1080、30 fps 的原片以提取板面擦痕与柜门木纹。[scene32.js](../src/scene32.js) 处理窗外景深、逆光、门玻璃透光与把手反光 |
| 33 | [scene33.py](scene33.py) | [scene33_blend.py](scene33_blend.py) | NumPy、OpenCV、Pillow、SciPy、Numba。橱窗唱片由 [scene33_records.py](scene33_records.py) 读取仓库中已有的 `models/26.glb`。先用 Blender 运行 [scene33_sources.py](scene33_sources.py) 从本机 `blender/2.blend` 读取海报。需 `../scenes_todo/16/` 两段原片、场景 2 的 `.work/extend2/maps/`、`.work/record/indicator.png` 和 Windows 字体。运行 `python tools/scene33_track.py` 生成网页与 Blender 共用的 [相机轨迹](../src/scene33Path.json)。[scene33.js](../src/scene33.js) 处理运镜、灯箱轮播和纹理采样。Blender 第 1 帧为相册机位，第 2 至 6804 帧为 30 fps 连续运镜。车身和横幅固定 |

场景 22、25、31、32、33 的系统 Python 脚本直接生成 GLB 和机位，Blender 脚本读取这两个文件生成本地工程。其他场景由表中的 Blender 入口一起写出 GLB、机位和工程。场景 26、29、30、32、33 的部分贴图制作需要对应的原片和帧序，仓库不附带原片。

以场景 25 为例，在同一个 PowerShell 会话中运行以下命令。网页端的传送门动画和水面反射由 [src/moongate.js](../src/moongate.js) 控制，查看动态效果时使用网页查看器。各场景网页效果入口见 [src/viewer.js](../src/viewer.js)。

```powershell
python -m pip install numpy scipy pymupdf "shapely>=2.1"
python tools/moongate.py
& $blender @flags tools/moongate_blend.py
& $blender @flags tools/render_stills.py -- 25
npm run inspect:scene -- 25
npm run covers -- 25
```

## 构建和部署

### 模型与本地记录

提交前执行 `npm run check:source`。检查脚本会拒绝 GLB 字段中可识别的本地路径、工程和原片引用，也会检查 Blender 写入 JPEG 的文件名与主机名标记。渲染日期、耗时、相机等普通元数据可能保留。检查结果只覆盖当前工作目录。复核已提交版本时，应从对应 Git 提交读取文件，核对 SHA-256。

Blender 原工程和备份保留在本地。发布附件要先在独立目录清理副本，检查解压后的文件选择器历史、图像路径、内嵌贴图路径与残留字符串，再用 Blender 复开并核对编号、相机和贴图。只上传通过检查且 SHA-256 未变的副本，上传后核对附件的文件名和校验值。

### 统一构建

统一构建时，`npm run pack` 逐个处理 GLB，把最大 8 MiB 的网页分片存入 `public/parts/`，生成 `src/catalog.generated.json`。清单包含机位、图片版本、压缩方式、模型分片及校验值。`npm run dev` 和 `npm run build` 都会自动运行这一步。

```sh
npm run build
npm run test:browser
npm run preview
```

`npm run build` 打包后用 Vite 构建 `dist/`，自动检查清单顺序、默认机位、分片还原、GLB 外部引用、图片尺寸和版本。运行 `npm run check` 可复查现有构建结果。

`npm run test:browser` 会自动预览 `dist/`，逐个检查封面、缩略图、图库原图和漫游操作，同时检查图库下载与模型按需加载。首页仅在封面进入滚动区域上下 400 像素时开始请求，浏览器缺少观察器时使用原生延迟加载。也可用 `npm run test:browser -- http://127.0.0.1:5173/` 检查已启动的本地服务。截图和报告保存在 `.work/checks/`。手动验收时，用 `npm run preview` 启动本地服务，打开终端显示的地址。

复位检查记录实际渲染所用的相机。拖动、前进和滚轮变焦后按 `R`，位置、朝向和投影矩阵都必须回到初始值。静态场景还要对比像素。场景 5、23、24、25、28、29、30、31、33 在默认机位有动画，测试会确认相机静止时画面持续变化，且复位画面比移动时更接近初始画面。新增此类场景时，同步更新 [verify-browser.mjs](verify-browser.mjs) 的动画编号。

### 场景进入速度

[webModel.mjs](webModel.mjs) 只在统一打包时生成供网页加载的模型副本，保留 `models/` 下的源文件。对独占数据块的几何属性和索引，先估算 Meshopt 编码后的压缩体积。索引使用 `INDICES` 保留每个三角形的顶点顺序。已有 Meshopt 的位置与 UV 仅在每个浮点数都能精确还原时使用 `ASOUL_meshopt_grid` 扩展，按组装时已有的间距编码，保留负零。带有此扩展的网页副本需要使用 [modelLoader](../src/model.js) 读取。

完整 gzip 数据比原方案更小时，打包脚本重新读取候选文件，解码并逐字节比对所有数据块，包括贴图。比对失败会中止打包。清单的 `sourceSha256` 校验原 GLB，`size` 和 `sha256` 对应网页分片解压后的 GLB。旧清单仅有 `sha256` 时，源文件和网页文件共用同一校验值。

确定网页 GLB 后，[pack.mjs](pack.mjs) 再比较独立 Zstandard 帧和连续 gzip 数据流。独立帧总共节省超过 40 KiB 且单片不超过上限时使用 Zstandard，给首次解码器下载留出余量。否则沿用 gzip 并尝试较高的压缩等级。构建在 Node.js 中复查分片和整份 GLB 的 SHA-256。

[load.js](../src/load.js) 最多并发请求三个模型分片。网页进入场景时才加载 Three.js 附带的 Zstandard 解码器。各帧校验后直接写入各自的目标区间，前面的分片重试时其余请求可以继续。旧清单和 gzip 仍按顺序流式解压。场景 16 的四张外部贴图在 GLB 下载时并行预载。

只有 [splitScene](../src/culling.js) 启用分块剔除时，打包脚本才调用 [bakeBounds.mjs](bakeBounds.mjs) 读取原 GLB，计算三角形分块的局部包围盒。没有满足分块条件的几何体时输出 0 bytes，不生成空文件。结果单独保存到 `public/parts/`，由清单的 `boundsPart` 记录长度与 SHA-256。未启用的场景原本也不会下载这些文件，节省的是构建工作量和发布目录空间。

进入场景时，浏览器并行请求模型、分块数据、场景脚本和间接光数据。模型仍需完整下载、解压和解析。分块数据在解析结束前未到、校验失败或旧清单没有该字段时，直接在本机计算。首帧只为当前视野所需的材质编译着色器，首次转向新材质时可能产生额外编译开销。

浏览器报告超过两个逻辑处理器时，模型下载期间会启动两个 [Worker](../src/meshWorker.js)，按待解码字节数分配任务。解码后不足 64 KiB 的数据块直接在主线程处理。Worker 创建失败、通信出错或首个未完成任务排队 3 秒后仍有任务未返回时，未完成的解码回到主线程。解析结束或点击返回时释放线程。运行 `node --test tools/webModel.test.mjs` 可单独复查编码、精度、超时和取消行为。

### 从 GitHub 部署到 Cloudflare Pages

在 [Cloudflare Pages](https://developers.cloudflare.com/pages/get-started/git-integration/) 连接 GitHub 仓库，生产分支选 `main`。框架预设选「无」，构建命令填 `npm run build`，输出目录填 `dist`。根目录和环境变量留空。

云端构建无需安装 Blender、浏览器或 Git LFS。发布前请确认模型可以公开下载。
