# 开发与部署

## 本地运行

在仓库根目录使用Node.js 22.19或更高版本和npm。

```sh
npm ci
npm run dev
```

`npm run dev` 会先打包全部模型，再启动开发服务。打开终端显示的地址。改动场景清单、模型、机位或图片后，重新启动开发服务。站名和右上角 GitHub 链接在 [src/site.js](../src/site.js) 中设置。`githubUrl` 留空时仅显示图标。

### 场景进入速度

统一打包时，`tools/bakeBounds.mjs` 每次遍历清单中的全部场景，计算三角形分块的局部包围盒。没有满足分块条件的几何体时输出 0 bytes，不生成空文件。浏览器只为启用分块剔除的场景请求这些数据。结果单独保存到 `public/parts/`，由清单的 `boundsPart` 记录长度与 SHA-256。原模型和三角形顺序保持不变。

进入场景时，浏览器并行请求模型、分块数据、场景脚本和间接光数据。模型仍需完整下载、解压和解析。分块数据在解析结束前未到、校验失败或旧清单没有该字段时，直接在本机计算。首帧只为当前视野所需的材质编译着色器，首次转向新材质时可能产生额外编译开销。

## 预览与性能测试

已有 `public/parts/` 和 `src/catalog.generated.json` 时，以下命令会读取当前源码和现有分片，无需重新打包。浏览器测试、预览和基准测试需要本机安装 Chrome、Edge 或 Playwright Chromium。

```sh
npm test
npm run preview:gpu -- 2
npm run preview:gpu -- --check 2
npm run benchmark -- 2 15 19 20
npm run benchmark -- --turn 2 15 19 20
npm run benchmark -- --close --latency 15
npm run benchmark -- --close --latency --discrete 15
```

`npm test` 检查模型分片、可见性剔除和帧提交队列。无需启动浏览器。

网页创建 WebGL 2 上下文时会请求高性能 GPU。系统和浏览器决定最终使用的设备。`preview:gpu` 和基准测试的 `--discrete` 还会给独立浏览器进程传入高性能显卡启动参数。它只影响本次启动。请核对终端输出的实际渲染设备。

`preview:gpu` 默认打开场景 2。关闭预览页会停止本地服务。加 `--check` 可在无头模式下检查指定场景，等画面就绪后自动退出。

### 复现移动卡顿

基准测试使用 2560×1440 窗口。每个场景预热一次，再重复两轮三秒漫游。默认在正面小幅转向和移动。`--turn` 改为完整转一圈。`--close` 用于操场近景，放大后沿镜头朝向前移约 25 个场景单位并左右扫视，在其他场景可能穿墙。两条可选路线互斥。

| 输出字段 | 含义 |
| --- | --- |
| `gpu`、`width`、`height` | 浏览器报告的渲染设备和绘制缓冲区尺寸。设备信息可能受浏览器限制。 |
| `fps` | 每秒实际提交的绘制帧数。计时包含末尾等待 GPU 完成的时间。 |
| `p95FrameMs` | 相邻两次提交对应的动画帧时间戳间隔的第 95 百分位，包含跳过的动画帧。 |
| `medianSubmitMs`、`medianGpuMs` | 预热期间脚本提交与 GPU 绘制耗时的中位数。两者有重叠，不能直接相加。GPU 计时不可用时显示 `null`。 |
| `fenceMs` | 使用 `--latency` 时，每轮从提交到检测到 GPU 同步标记完成的中位数和第 95 百分位。 |

耗时单位为毫秒。`--latency` 会额外插入同步标记，比较前后版本时应保持选项一致。`fenceMs` 包含排队、绘制和轮询等待时间，不包含完整的输入、浏览器合成与屏幕呈现过程。帧率相近时，可结合这项指标和 `p95FrameMs` 区分操作滞后与偶发长帧。

### 渲染维护

- [查看器](../src/viewer.js) 在支持浮点深度和反向深度的 HDR 场景中检查颜色与深度采样数。条件不满足或使用反射、阴影辅助相机时，保留对数深度路径。
- [几何剔除](../src/culling.js) 按原索引顺序提交可见区间。场景 3 还会细分只剩一个可见副本的大型实例批次。场景 2 和 15 在反向深度可用时使用[保守遮挡测试](../src/occlusion.js)。新增动态物体或辅助相机时，应验证包围盒与所有视角，避免用主相机的可见列表裁掉反射中的物体。
- [帧队列](../src/frameQueue.js) 最多保留两帧在途。GPU 繁忙时继续更新输入，等接近上一帧完成时再提交最新机位。画质参数不随帧率变化。
- [光晕合成](../src/lighting.js) 复用 Three.js r187 的 `UnrealBloomPass` 内部对象和输出着色器。升级 Three.js 后要复查光晕是否遗漏或叠加两次，并对比移动、静止和 R 复位画面。

## 构建和测试

```sh
npm run build
npm run preview
```

`npm run build` 会统一打包模型，构建结果在 `dist/`。运行 `npm run check` 可以复查分片和图片。

运行 `npm run test:browser` 可自动预览 `dist/`，检查图库下载、模型按需加载和每个场景的漫游操作。也可用 `npm run test:browser -- http://127.0.0.1:5173/` 检查已启动的本地服务。截图和结果保存在 `.work/checks/`。

## 从GitHub部署到Cloudflare Pages

在 [Cloudflare Pages](https://developers.cloudflare.com/pages/get-started/git-integration/) 连接GitHub仓库，生产分支选 `main`。框架预设选「无」，构建命令填 `npm run build`，输出目录填 `dist`。根目录和环境变量留空。

云端构建无需安装Blender、浏览器或Git LFS。发布前请确认模型可以公开下载。

## 更新封面

修改模型、机位或渲染效果后，在本机重拍对应的封面，和其他改动一起提交。

```sh
npm run covers -- 2 13
npm run build
```

省略编号会重拍全部场景。脚本用Chrome、Edge或Playwright Chromium直接打开GLB，按默认机位生成 1600 × 900 的JPEG。封面显示网页实景，图库原图来自Blender。

## 添加场景

1. 在 [models/scenes.json](../models/scenes.json) 中追加一项，例如 `{"code":"22","id":"garden","speed":1.5}`。`code` 是正整数字符串，决定文件名和链接。`id` 使用小写字母、数字或短横线。编号和ID都不能重复。`speed` 是每秒移动的场景单位。清单顺序决定相册顺序。
2. 把模型保存为 `models/22.glb`，将贴图嵌入GLB 2.0。加载器支持Meshopt和GPU实例。导出时关闭Draco和KTX2。
3. 参照 [models/1.json](../models/1.json) 写入 `models/22.json`。相机以Y轴向上，局部 −Z轴朝前。四元数按x、y、z、w排列。`fov` 是 16∶9 画幅的垂直视场角，单位为度。`shift` 可省略，沿用Blender水平适配时的镜头偏移。
4. 放入 `public/stills/22.jpg` 和 `public/stills/22-thumb.jpg`，尺寸分别为 2560 × 1440 和 480 × 270。运行 `npm run covers -- 22`，再运行 `npm run build`。
5. 打开 `/?scene=22`，检查移动、变焦和R复位。核对图库、卡片和初始取景。

手工提供GLB时，省略 `lighting` 可使用默认补光。可选的 `near`、`far` 和 `background` 分别控制近裁剪面、远裁剪面和背景色。`lighting` 为 `surface` 的场景使用烘焙光照，会参与批量导出。`piano` 供场景 1 使用。

移除场景时，同步清理清单、GLB、机位、图库、封面和对应的光照数据。构建会重建 `src/catalog.generated.json` 和 `public/parts/`，这两处无需手动维护。

## 从Blender更新模型

重新导出需要另备Blender工程。按场景编号命名文件，例如 `blender/2.blend`，并将要使用的机位设为活动相机。

以下PowerShell命令以场景 2 为例。请使用Blender 5.3和支持OptiX的显卡。若 `blender` 不在PATH中，将 `$blender` 改为可执行文件的完整路径。

```powershell
$blender = 'blender'
$flags = '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P'
& $blender @flags tools/render_stills.py -- 2
& $blender @flags tools/export_lighting.py -- 2
& $blender @flags tools/export_scenes.py -- 2
node tools/assemble.mjs 2
npm run covers -- 2
npm run build
```

每步成功后再继续。截图脚本会替换图库原图和缩略图。光照脚本更新 `src/light-settings.json`。模型导出脚本把几何和材质写入 `.work/surfaces/<id>/`，组装脚本再写入GLB、机位和裁剪距离。修改间接光时，在重拍封面前完成[多机位校准](calibration/README.md)。

可以指定多个编号，例如 `-- 2 13` 和 `node tools/assemble.mjs 2 13`。省略编号时，截图和光照脚本处理 `piano`、`surface` 两类场景，模型导出和组装只处理 `surface`。并行组装时，每个进程处理不同的场景，设置 `SCENE_JOB=1` 可跳过共享清单写入。全部完成后，取消这个变量并对相同编号再组装一次。

| 场景 | 需要单独处理的内容 |
| --- | --- |
| 1 | 用 `& $blender @flags tools/export_piano.py` 直接生成GLB和机位，跳过通用模型导出和组装。 |
| 16 | 更换落日、石纹、窗影或前台阴影时，同步更新 [src/lobby](../src/lobby) 中的四张贴图。 |
| 21 | 日常导出读取已有工程。重建工程会覆盖 `blender/21.blend`，请先备份，再运行 `node tools/ktv_screen.mjs` 和 `& $blender @flags tools/ktv.py`。 |
