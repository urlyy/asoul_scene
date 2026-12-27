<p align="center">
  <img src="public/favicon.png" width="80" height="80" alt="枝江直播场景的猫咪图标">
</p>

<h1 align="center">asoul_scene</h1>

<p align="center">在三维场景里自由取景，或直接下载背景图。</p>

<p align="center">
  <a href="https://asoul-scene.pages.dev/"><strong>打开枝江直播场景</strong></a>
  &nbsp;·&nbsp;
  <a href="https://github.com/urlyy/asoul_scene/releases/tag/1.0.0">下载 1.0.0 版 Blender 工程（场景 1–30）</a>
</p>

> 这些场景是为 A-SOUL 和 闪耀舞台 的二创制作的，请勿用于其他企划的二创作品。具体授权见[许可证](#许可证)。

<p align="center">
  <a href="https://asoul-scene.pages.dev/?scene=17">
    <img src="public/stills/17.jpg" width="100%" alt="点击进入场景 17">
  </a>
</p>

## 下载背景图

打开[枝江直播场景](https://asoul-scene.pages.dev/)，在「截图图库」里点开缩略图，点击右上角的「下载原图」即可保存 2560 × 1440 的 JPEG。按 <kbd>←</kbd> <kbd>→</kbd> 切换图片，点击图片周围的空白或按 <kbd>Esc</kbd> 关闭。

本仓库收录场景 1–33。网页版和 Blender 附件按各自的发布进度更新。场景由 AI 根据录播片段重建，细节可能与原模型有差异。

## 漫游与截图

想自己取景，点击「三维场景」中的卡片。网页只在进入场景时下载对应的模型。复制地址栏里的链接就能分享这个场景，例如 [场景 13](https://asoul-scene.pages.dev/?scene=13)。对方打开链接时会看到默认机位。

按 <kbd>F</kbd> 全屏，再按 <kbd>H</kbd> 隐藏界面和指针。调好角度后，等画面边缘变清晰，再用系统截图工具保存。

| 操作 | 键鼠 |
| --- | --- |
| 前进、后退 | <kbd>W</kbd> <kbd>S</kbd> |
| 左移、右移 | <kbd>A</kbd> <kbd>D</kbd> |
| 上升 | <kbd>Q</kbd> |
| 下降 | <kbd>E</kbd> |
| 环视 | 左键拖动或按方向键 |
| 变焦 | 鼠标滚轮 |
| 加速 | 按住 <kbd>Shift</kbd> |
| 微调 | 按住 <kbd>Z</kbd> |
| 复位 | <kbd>R</kbd> |
| 播放或暂停场景 33 的连续运镜 | <kbd>P</kbd> |
| 切换全屏 | <kbd>F</kbd> |
| 显示或隐藏界面 | <kbd>H</kbd> |

镜头能穿墙。迷路时按 <kbd>R</kbd> 恢复初始位置、朝向和焦距。想换场景，点击左上角的「返回」。如果界面已隐藏，先按 <kbd>H</kbd> 显示界面。

建议使用支持 WebGL 2 和流式解压的桌面版 Chrome 或 Edge。手机和平板可以浏览首页和截图图库。进入三维场景时会显示电脑访问提示，点击「返回」即可回到首页。

## 项目资源

| 目录 | 内容 |
| --- | --- |
| [models](models) | [场景清单](models/scenes.json)、按编号配对的 GLB 模型与默认机位 JSON。按编号查找源码和图片可用[场景索引](tools/scenes.md) |
| [public/covers](public/covers) | 三维场景卡片的网页实拍封面 |
| [public/stills](public/stills) | 截图图库的原图和缩略图 |
| [src](src) | 相册、漫游控制、光照与各场景的网页效果 |
| [tools](tools/README.md) | 模型生成、导出、截图、测试和部署指南 |

## 本地开发

在仓库根目录使用 Node.js 22.19.0 或更高版本和 npm。网页直接使用仓库中的模型和图片，无需安装 Blender。

```sh
npm ci
npm test
npm run check:source
```

日常预览直接读取当前 GLB，首次检出也能使用。浏览器检查需要本机安装 Chrome、Edge 或 Playwright Chromium。

| 用途 | 命令 |
| --- | --- |
| 打开场景 25 漫游，点「返回」查看相册 | `npm run preview:gpu -- --source 25` |
| 保存场景 25 的多角度截图和慢移序列 | `npm run inspect:scene -- 25` |
| 逐个检查全部场景的图库、漫游和复位 | `npm run test:browser -- --source` |
| 测全部场景的正面漫游和完整转向 | `npm run benchmark -- --source --all` 和 `npm run benchmark -- --source --all --turn` |
| 访问正式站，逐个测网页加载、横移和复位 | `npm run test:delivery -- https://asoul-scene.pages.dev/ --walk` |

统一构建时再运行 `npm run dev` 启动完整开发站点，或用 `npm run build` 生成 `dist/`。两条命令都会重新打包全部场景。

[预览与性能测试](tools/README.md#预览与性能测试) · [添加场景](tools/README.md#添加场景) · [更新模型](tools/README.md#更新模型) · [构建和部署](tools/README.md#构建和部署) · [第三方依赖许可](public/third-party.txt)

## 许可证

本项目是非官方粉丝二次创作，与 A-SOUL 官方无隶属或合作关系。

- **代码与技术文档**采用 [MIT 许可证](LICENSE)，包括网页源码、构建脚本和开发工具。
- **原创美术资源**采用 [CC BY-NC-SA 4.0](LICENSE-ASSETS)，仅限作者原创且有权授权的部分，包括 GLB 模型、贴图及随项目发布的 Blender 工程中的原创内容。这些资源不适用 MIT 许可证。使用时须遵守[署名、非商业性使用和相同方式共享等条款](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。
- **第三方内容**的权利归各自权利人所有，包括 A-SOUL 相关名称、标识、原始场景设计、原片截图及其他第三方素材。即使嵌入模型或工程，这些内容也不在上述授权范围内。第三方依赖遵循[各自的许可证](public/third-party.txt)。

分享原创美术资源时，可参考以下署名。如有修改，请注明改动并保留已有的修改说明。

> [A-SOUL 三维相册](https://github.com/urlyy/asoul_scene) · © 2026 urlyy · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
