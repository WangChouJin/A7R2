# LCD 色彩校准工具与流程

## 目标与边界

本项目的色彩校准目标是让相机 LCD 的显示色彩与导出视频一致，或在不改动相机的前提下让导出视频贴近 LCD 观感。两者方向相反，工具都必须由用户指定输入（观察值）和目标（期望值）：

- **输入 → 目标**：拟合的矩阵把输入线性 RGB 映射到目标线性 RGB。
- 方向选择：
  - `--input LCD照片 --target 导出帧`：拟合 **LCD → 导出** 校正。这是未来做机内 LCD CCM 校准所需的方向。
  - `--input 导出帧 --target LCD照片`：拟合 **导出 → LCD** 校正。用于后期 LUT，让导出视频观感接近 LCD。
  - 省略 `--target`：以目标图卡的名义 sRGB 值作为目标，适用于只拍 LCD 显示图卡的场景。

当前工具是 **基于照片的近似匹配**，不是色度计/分光仪级校准。拍照设备的白平衡、色彩响应、LCD 视角、背光、环境反光和摩尔纹都会进入拟合结果。所有报告都带有这条警告，不得把它表述为仪器校准。

## 工具

- `tools/color_calibrate.py`：生成 24 色块 sRGB 图卡，拟合线性 RGB 3×3/仿射校正，输出 JSON 报告、3D LUT（`.cube`）和校正预览图。
- 预生成图卡：`samples/target/color_target_1600x1200.png`，布局元数据：`samples/target/color_target_1600x1200.json`。
- 自动生成的图卡包含黑色背景、白色矩形边框和 6×4 色块；边框四角用于自动检测或手动指定，顺序为左上、右上、右下、左下。

## 采集步骤（推荐）

1. 把 `color_target_1600x1200.png` 复制到相机存储卡，在 A7R II 上以全屏方式回放该图卡。记录当前 LCD 亮度、是否开启晴朗天气模式、白平衡与图片配置文件。
2. 使用手机或另一台相机拍摄 LCD：
   - 固定机位并尽量垂直于屏幕，让白色边框完整入镜并占据画面大部分；
   - 锁定拍照设备的白平衡、ISO、曝光，关闭 HDR、夜景增强、美颜和闪光灯；
   - 避免屏幕反光、直射光和明显摩尔纹；可轻微改变拍摄角度或距离后重拍。
3. 运行拟合：

```powershell
.tools\python\python.exe tools\color_calibrate.py fit `
  --input samples\private\lcd_photo.jpg `
  --model 3x3 `
  --out-dir samples\private\color_fit
```

默认自动检测白色边框四角。若照片中有明亮背景导致检测失败，手动指定边框四角（左上、右上、右下、左下）：

```powershell
.tools\python\python.exe tools\color_calibrate.py fit `
  --input samples\private\lcd_photo.jpg `
  --input-corners "120,90 1820,80 1840,1030 100,1040" `
  --model 3x3 `
  --out-dir samples\private\color_fit
```

4. 查看输出：
   - `samples\private\color_fit\color-calibration-report.json`：`metrics.delta_e_before` / `delta_e_after`（CIEDE2000）、矩阵、逐色块采样与警告。
   - `samples\private\color_fit\color-calibration.cube`：33³ 3D LUT。
   - `samples\private\color_fit\preview-corrected.png`：校正后的预览图。

也可以重新生成不同尺寸的图卡：

```powershell
.tools\python\python.exe tools\color_calibrate.py make-target `
  --output samples\target\color_target_1600x1200.png `
  --metadata samples\target\color_target_1600x1200.json
```

## 两种报告方向的命令

比较 LCD 照片与已有导出帧（图卡需同时出现在两张图中）：

```powershell
# LCD → 导出：未来机内 LCD CCM 的候选方向
.tools\python\python.exe tools\color_calibrate.py fit `
  --input samples\private\lcd_photo.jpg `
  --target samples\private\export_frame.png `
  --model 3x3 `
  --out-dir samples\private\color_fit_lcd_to_export

# 导出 → LCD：后期让导出看起来接近 LCD 的方向
.tools\python\python.exe tools\color_calibrate.py fit `
  --input samples\private\export_frame.png `
  --target samples\private\lcd_photo.jpg `
  --model affine `
  --out-dir samples\private\color_fit_export_to_lcd
```

参考图像同样默认自动检测边框；若失败可加 `--target-corners "..."`。如果两张图方向不一致或上下颠倒，报告会给出 ΔE 未改善警告，应检查四角顺序。

把报告应用到单张图片：

```powershell
.tools\python\python.exe tools\color_calibrate.py apply `
  --input samples\private\frame.png `
  --report samples\private\color_fit_export_to_lcd\color-calibration-report.json `
  --output samples\private\frame_corrected.png
```

把 `.cube` 应用到视频（FFmpeg 需自行安装或在 PATH 中）：

```powershell
ffmpeg -i input.mp4 -vf "lut3d=samples/private/color_fit/color-calibration.cube:interp=tetrahedral" -c:v libx264 -crf 16 -pix_fmt yuv420p output.mp4
```

注意：LUT 作用于已编码的 sRGB/Rec.709 显示参考画面，会重新编码视频；它不是无损处理，也不改变相机原始文件的位深。

## 模型与输出字段

- 拟合在**线性光 sRGB** 空间进行，默认 `affine`：`out = A @ in + offset`，带轻度正则化和 Huber 式稳健权重，降低少量反光/高光色块影响。
- `--model 3x3` 强制 `offset = 0`，是未来机内 CCM 的候选形式；机内寄存器通常需要定点系数和标量，当前 A7 R II 尚未定位对应寄存器与格式，因此不能直接写入相机。
- 报告中的 `matrix_linear_rgb` 是 3×3 浮点矩阵，`offset_linear_rgb` 是 3 维偏移；LUT 以 33 点采样该映射并写为 `.cube`（R 变化最快）。
- 所有计算均本地离线完成，不需要相机连接，也不修改固件。

## 固件侧现状（与 A6400 示例的区别）

- PCIEARIA 的 `A6400-Extra-Menu` 中 `v5-tab7/mods/display_cal.c` 是 **ILCE-6400 / CXD90045 / FW 2.00** 的 RAM-only VPH 后屏 3×3 CCM 校准，硬编码 VPH MMIO 地址。其地址与钩子不能复用到 A7 R II（ILCE-7RM2 / CXD90014 / FW 4.01）。
- 在 A7 R II 自己的 `av-cam.bin` 中已扫描到显示 VPH 驱动相关字符串：`VdfDisplayVphDrvCall.cpp`、`VphSetColorTemperatureCall`、`VphSetPanelBrightnessCall`、`VphSetPanelDepthCall`、`VphSetPanelOsdLuminanceCall`、`VphSetLineOutVbidCall`、`PanelSysvPrmGen` 等。这说明 A7 R II 固件确实包含独立的 VPH 显示控制代码路径，但目前没有定位到 LCD 3×3 CCM 的 MMIO 偏移或安全 RAM 补丁点；这些字符串的普通字面量引用扫描也没有直接命中指针/代码引用（见 `firmware/analysis/avcam-display-vph-refs.json`）。
- 因此，当前可立即使用的是上面的本地校准工具与后期 LUT；机内 LCD 校准仍属于需要继续分析的固件研究项，不得用 A6400 地址试验，也不涉及任何刷写。

## 需要的真实输入

要得到针对这台 A7 R II 的校准结果，需要用户提供：

1. 一张拍摄相机 LCD 回放图卡的清晰照片（或照片与导出帧对）；
2. 拍摄该照片时的设备与白平衡/曝光设置；
3. 相机当时的 LCD 亮度、晴朗天气模式、白平衡和图片配置文件设置；
4. 若要针对特定导出视频校准，提供对应导出帧（或原始视频文件）。

拿到这些文件后，运行上面的 `fit` 命令即可得到本机的候选矩阵、ΔE 改善数据和后期 LUT。

## 验证证据

- `tests/test_color_calibrate.py` 覆盖 CIEDE2000 参考数据、sRGB 往返、图卡采样回读、边框自动检测、合成色偏矩阵恢复、3×3 模型、LUT 生成/写出、以及端到端 CLI（拟合 + 图片应用）。
- 全部测试：`15 passed`。
