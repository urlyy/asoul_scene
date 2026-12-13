# 校准场景光照

更换模型或调整灯光后，可以用同一组机位对照 Blender 和网页，修正物体表面的间接光。先确认本地工程、网页模型、默认机位和图库原图都已更新。导出步骤见[从 Blender 更新模型](../README.md#从-blender-更新模型)。

## 采样和复测

在仓库根目录运行。采样需要 Blender 5.3、OptiX 显卡和支持 WebGL 2 浮点渲染的浏览器。拟合与复测使用独立的 Python 环境。以场景 13 为例，依次执行以下命令。

```sh
python -m pip install numpy scipy pillow
node tools/calibration/capture.mjs 13
python tools/fit_irradiance.py 13
node tools/calibration/capture.mjs --verify 13
python tools/fit_irradiance.py --verify 13
```

拟合结果写入 `src/indirect/13.json`。复测时，平均绝对 RGB 误差越小，网页画面越接近 Blender。重点看没有参与拟合的前移机位，确认换角度后效果也有改善。

确认画面后，运行 `npm run covers -- 13` 和 `npm run build`。

同一条命令可传多个编号。省略编号会处理清单中使用 `piano` 或 `surface` 的全部场景。新增场景时，先在 [poses.mjs](poses.mjs) 里设置补充机位。

## 本地文件

脚本默认把结果写入 `.work/`。要保留已有样本，可在整个采样和复测过程中将环境变量 `CALIBRATION_ROOT` 设为另一个目录。若 Blender 不在 PATH 中，把 `BLENDER` 设为可执行文件的完整路径。用 `CALIBRATION_BROWSER=msedge` 可指定 Edge。
