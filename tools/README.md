# 开发与部署

## 本地运行

在仓库根目录使用 Node.js 22.19 或更高版本和 npm。

```sh
npm ci
npm run dev
```

打开终端显示的地址。改动场景清单、模型、机位或图片后，重新启动开发服务。站名和右上角 GitHub 链接在 [src/site.js](../src/site.js) 中设置。`githubUrl` 留空时仅显示图标。

## 构建和测试

```sh
npm test
npm run build
npm run preview
```

构建结果在 `dist/`。运行 `npm run check` 可以复查分片和图片。

运行 `npm run test:browser` 可自动启动本地预览，检查图库下载、模型按需加载和每个场景的漫游操作。它需要本机装有 Chrome、Edge 或 Playwright Chromium。截图和结果保存在 `.work/checks/`。

## 从 GitHub 部署到 Cloudflare Pages

在 [Cloudflare Pages](https://developers.cloudflare.com/pages/get-started/git-integration/) 连接 GitHub 仓库，生产分支选 `main`。框架预设选「无」，构建命令填 `npm run build`，输出目录填 `dist`。根目录和环境变量留空。

云端构建无需安装 Blender、浏览器或 Git LFS。发布前请确认模型可以公开下载。

## 更新封面

修改模型、机位或渲染效果后，在本机重拍对应的封面，和其他改动一起提交。

```sh
npm run covers -- 2 13
npm run build
```

省略编号会重拍全部场景。脚本用 Chrome、Edge 或 Playwright Chromium 直接打开 GLB，按默认机位生成 1600 × 900 的 JPEG。封面显示网页实景，图库原图来自 Blender。

## 添加场景

1. 在 [models/scenes.json](../models/scenes.json) 中追加一项，例如 `{"code":"22","id":"garden","speed":1.5}`。`code` 是正整数字符串，决定文件名和链接。`id` 使用小写字母、数字或短横线。编号和 ID 都不能重复。`speed` 是每秒移动的场景单位。清单顺序决定相册顺序。
2. 把模型保存为 `models/22.glb`，将贴图嵌入 GLB 2.0。加载器支持 Meshopt 和 GPU 实例。导出时关闭 Draco 和 KTX2。
3. 参照 [models/1.json](../models/1.json) 写入 `models/22.json`。相机以 Y 轴向上，局部 −Z 轴朝前。四元数按 x、y、z、w 排列。`fov` 是 16∶9 画幅的垂直视场角，单位为度。`shift` 可省略，沿用 Blender 水平适配时的镜头偏移。
4. 放入 `public/stills/22.jpg` 和 `public/stills/22-thumb.jpg`，尺寸分别为 2560 × 1440 和 480 × 270。运行 `npm run covers -- 22`，再运行 `npm run build`。
5. 打开 `/?scene=22`，检查移动、变焦和 R 复位。核对图库、卡片和初始取景。

手工提供 GLB 时，省略 `lighting` 可使用默认补光。可选的 `near`、`far` 和 `background` 分别控制近裁剪面、远裁剪面和背景色。`lighting` 为 `surface` 的场景使用烘焙光照，会参与批量导出。`piano` 供场景 1 使用。

移除场景时，同步清理清单、GLB、机位、图库、封面和对应的光照数据。构建会重建 `src/catalog.generated.json` 和 `public/parts/`，这两处无需手动维护。

## 从 Blender 更新模型

重新导出需要另备 Blender 工程。按场景编号命名文件，例如 `blender/2.blend`，并将要使用的机位设为活动相机。

以下 PowerShell 命令以场景 2 为例。请使用 Blender 5.3 和支持 OptiX 的显卡。若 `blender` 不在 PATH 中，将 `$blender` 改为可执行文件的完整路径。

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

每步成功后再继续。截图脚本会替换图库原图和缩略图。光照脚本更新 `src/light-settings.json`。模型导出脚本把几何和材质写入 `.work/surfaces/<id>/`，组装脚本再写入 GLB、机位和裁剪距离。修改间接光时，在重拍封面前完成[多机位校准](calibration/README.md)。

可以指定多个编号，例如 `-- 2 13` 和 `node tools/assemble.mjs 2 13`。省略编号时，截图和光照脚本处理 `piano`、`surface` 两类场景，模型导出和组装只处理 `surface`。并行组装时，每个进程处理不同的场景，设置 `SCENE_JOB=1` 可跳过共享清单写入。全部完成后，取消这个变量并对相同编号再组装一次。

| 场景 | 需要单独处理的内容 |
| --- | --- |
| 1 | 用 `& $blender @flags tools/export_piano.py` 直接生成 GLB 和机位，跳过通用模型导出和组装。 |
| 16 | 更换落日、石纹、窗影或前台阴影时，同步更新 [src/lobby](../src/lobby) 中的四张贴图。 |
| 21 | 日常导出读取已有工程。重建工程会覆盖 `blender/21.blend`，请先备份，再运行 `node tools/ktv_screen.mjs` 和 `& $blender @flags tools/ktv.py`。 |
