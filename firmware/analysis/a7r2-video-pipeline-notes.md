# A7 R II 视频管线静态分析记录（F1，2026-12-17）

本轮仅做离线静态分析：未连接相机、未安装应用、未写入 RAM/flash/NVRAM。以下地址均为 `av-cam.bin` 运行地址（base `0x43541000`，文件偏移 = 地址 - base）。Ghidra 工程 `firmware/private/ghidra-projects/Avcam.rep`（raw binary，base `0x43541000`，ARM:LE:32:v7）已完成自动分析并用于反编译抽查；反编译原始文本保存在 `firmware/private/decomp-*.c`。

## 1. 已验证：IMX251 驱动模式编号到 41 个参数记录的映射

`C_ImagerCtrl_IMX251::SetMode`（`0x43716afc`，vtable `0x44197b90` slot `+0x20`）接收 `ModeRsvParam*`：

- `param2[0]` 为请求的 `IMAGER_DRIVEMODE` 数值。
- 校验助手 `0x43b8b914` 返回 `(mode-0x67) < 9`，即对 `0x67..0x6f` 返回真；`SetMode` 要求其为假且 `0<mode<0x70`，净效果是只接受 `1..0x66`、`0x67..0x6f` 被拒绝（详见第 10.2 节）。
- 通过后写入 `this+0x1cc`，并调用 `0x43b8b8f2(this+0x1c, mode, 0x441baafc, 0x29)` 在 41 项 `uint32` 表中查找线性索引。
- `0x441baafc` 处的 41 项驱动模式编号表（索引 0..40）为：

```
0x01,0x12,0x08,0x03,0x0b,0x37,0x4e,0x0a,0x05,0x18,
0x10,0x1a,0x07,0x19,0x46,0x13,0x1f,0x0f,0x66,0x30,
0x3f,0x58,0x31,0x35,0x38,0x4f,0x36,0x32,0x34,0x33,
0x59,0x4c,0x4d,0x2f,0x09,0x68,0x69,0x6c,0x6d,0x6a,
0x6e
```

关键索引对应：`0x0b→4`、`0x37→5`、`0x4e→6`、`0x0a→7`、`0x35→23`、`0x38→24`、`0x4f→25`、`0x36→26`、`0x68→35`、`0x69→36`、`0x6c→37`、`0x6d→38`、`0x6a→39`、`0x6e→40`。

`ImagerDrvParam_IMX251`（嵌入 `C_ImagerCtrl_IMX251+0x3dc`，vtable `0x44197c68`）：

- `0x43717728`（`calcDrvParamWithArg`）按索引把 ROM 描述表转换为运行时参数数组；`0x43718754` 选择 `0x43c8d886`/`0x43c8da72` 两组 12 字节参数表（A/B 两套）并遍历 41 个模式。
- 描述表布局：核心记录 `0x43c8cf02` 步长 `0x20`；A/B 参数表 `0x43c8d886`/`0x43c8da72` 步长 `0x0c`；另见 `0x43c8dda6` 步长 `0x24`、`0x43c8eef2` 步长 `0x1c`、`0x43c8e36c` 步长 `0x48`。

## 2. 已验证：模式描述中的全画幅/S35 几何特征

`0x43c8e36c + index*0x48` 的 u32 字段（直接按字节读取）：

| 驱动模式 | 索引 | 字段 +0x1c | 字段 +0x3c |
|---|---:|---:|---:|
| `0x0b`、`0x37`、`0x4e` | 4、5、6 | `1988 (0x7c4)` | `5304 (0x14b8)` |
| `0x35`、`0x38`、`0x4f` | 23、24、25 | `1292 (0x50c)` | `3448 (0xd78)` |
| `0x68`、`0x6c` | 35、37 | `3976 (0xf88)` | `5304 (0x14b8)` |
| `0x69`、`0x6d` | 36、38 | `3976 (0xf88)` | `5304 (0x14b8)` |
| `0x6a`、`0x6e` | 39、40 | `5168 (0x1430)` | `3448 (0xd78)` |

- `5304` 与 IMX251 全画幅有效高度 5304 一致；`3448 ≈ 5304/1.54`，与 S35/APS-C 裁切高度一致。`0x6a/0x6e` 的 `5168×3448` 与 S35 约 18MP 有效像素尺寸一致，进一步支持这些字段用于描述读出几何/裁切。
- 但这只是模式描述几何的强证据，**尚未证明**每个模式的实际像素合并/行跳采方式、输出帧率，以及 `+0x1c` 字段的确切物理含义（例如为何全画幅 `0x0b/0x35` 的横向值分别为 `1988/1292`，恰好是像素尺寸的约 1/4）。
- 全画幅候选组（`0x0b/0x37/0x4e` 以及 `0x68/0x69/0x6c/0x6d`）与 S35 候选组（`0x35/0x38/0x4f` 以及 `0x6a/0x6e`）在描述表中有明确区分，可作为后续追踪的锚点。

## 3. 高层驱动模式选择链（部分解析）

- `C_Imager` 包装层（`0x43714738` 为 `SetMode`，`0x437147b0` 为 `SetRead`，`0x4371463c`/`0x4371466c` 为 `GetParam`，`0x43714760` 为 `SetExposure`）转发到 `C_ImagerCtrl_IMX251` vtable 的对应槽位：
  - `SetMode → +0x20 (0x43716afc)`；`SetRead → +0x30 (0x43716384)`；`SetExposure → +0x28 (0x43715ca8)`。
- 静态/捕获路径 `0x4388c8f8` 读取 `+0x724`（日志明确称 `capture_crop_type`）并返回驱动模式：`0→0x0a`、`1→0x36`、`2→0x1e`。其中 `0x1e` 不在 41 项表内，说明不是所有返回值都可直接落到 IMX251 参数表。
- 路径 `0x4388c7dc`（经 `0x4388c844` 调用）：
  - `+0x1f0 == 5 → 0x0c`，`+0x1f0 == 0x1b → 0x1b`；
  - 当 `+0x7f0 == 2` 时按 crop：`0→0x4e`、`1→0x4f`；
  - 否则按 crop：`0→0x0b`、`1→0x35`、`2→0x17`。
  - `+0x7f0` 在 `0x43871afc` 中由 `0x43870d14(*(... + 0x2a8))` 计算；`0x43870d14` 的两项表（`0x43c99888`）把输入 `0/1` 映射为 `0/2`，并受全局标志覆盖；其日志字符串为 `SET Silent Shutter Type: %d`，因此推断 `+0x7f0` 与静音快门类型相关（待进一步确认）。
- `0x4388c628` 在满足一组条件时把 `0x0b→0x37`、`0x35→0x38`、`0x4e→0x50`、`0x4f→0x51`。条件包括全局标志位 `+0x78 & 0x40`、字段 `+0x1f0` 的位掩码、`+0x79a`、`+0x4ee8`、`+0x7f0 != 2` 等。`0x37`/`0x38` 与 `0x0b`/`0x35` 的参数表几乎相同，可能是“升级/录像”变体，但触发条件语义尚未确认；`0x50/0x51` 不在 41 项表内。
- 电影路径 `0x43bb6dce` 的 `case 0` 分支调用 `0x4388c6f0` 设置 `+0x720=4/5/6`，再由 `0x4388c738` 将 `+0x4e0` 改为：
  - `+0x720=4 → 0x67/0x6a/0x6b/0x6e/0x6f`（按内部条件）；
  - `+0x720=5 → 0x68/0x6c`；`+0x720=6 → 0x69/0x6d`；
  - `+0x720=1 → 0x52`；`+0x720=3 → 0x53`。
  - 这些 `0x67..0x6f` 与 `0x52/0x53` **恰好落在 `C_ImagerCtrl_IMX251::SetMode` 拒绝的数值范围**。同时 `C_Imager::SetMode` 只在 `0x43881694` 中 `FUN_43718e28()==3` 条件下直接调用，而电影分支会恢复原 `+0x4e0`。因此目前不能把这些电影路径代码直接等同于实际下发给 IMX251 的传感器驱动模式；这是 F0-A 的关键未决缺口。

## 4. 已验证：VDF 分辨率查找表与 QFHD resize 代码存在

### 4.1 9 项分辨率查找表（代码 `0x4363581e` 附近循环使用）

表基址 `0x43c55e98`，步长 `0x14`，字段：`+0 u32 key`、`+4 u8 flag`、`+6 u16 a`、`+8 u16 b`、`+0xc u32`、`+0x10 u32`：

| 项 | key | flag | +6 × +8 | +0xc | +0x10 |
|---:|---:|---:|---|---:|---:|
| 0 | 9 | 0 | 3840×2160 | 0 | 1 |
| 1 | 0x0a | 1 | 3840×2160 | 1 | 1 |
| 2 | 0x0a | 0 | 3840×2160 | 2 | 1 |
| 3 | 0x0b | 1 | 3840×2160 | 3 | 1 |
| 4 | 0x0b | 0 | 3840×2160 | 4 | 1 |
| 5 | 0x0f | 1 | 1920×1080 | 5 | 1 |
| 6 | 0x0f | 0 | 1920×1080 | 6 | 1 |
| 7 | 0x11 | 1 | 1280×720 | 7 | 1 |
| 8 | 0x11 | 0 | 1280×720 | 8 | 1 |

- 紧随其后 `0x43c55f50` 还有 9 项步长 `0x10` 的表，每项为 `u16 width, u16 height, u32 index, 1, u32`，覆盖同样的 3840×2160、1920×1080、1280×720 三种尺寸。两表均由 VDF 相关函数区域引用；具体对应枚举名称/输出目的地仍待追踪。
- 结论：固件明确拥有 QFHD/FHD/HD 的尺寸枚举映射，而且包含 1920×1080 输出项；但还不能仅凭表项断言任意 4K 输入都可缩放到 1080p 并送入编码器。

### 4.2 QFHD resize 方法类

- `VdfInputCmdUpdateYuvPin` vtable `0x44194fe0`，确认存在并定位方法：
  - `UpdateYuvQfhdResize` `0x436d3e04`
  - `UpdateYuvQfhdThroughResize` `0x436d51d8`
  - `UpdateYuvResize` `0x436d4384`
  - `UpdateYuvThrough` `0x436d5a6c`
  - `CallRcQfhdDivisionResizeLine` `0x436d4a90`
  - `CallRcQfhdDivisionResizePanel` `0x436d4bf8`
  - `CallVfxQfhdDivisionTransfer` `0x436d4870`
  - `ReleaseQfhdYcMem` `0x436d4d7c`
- `VphUpdateYuvQfhdProcessor` typeinfo `0x441b5958`，vtable `0x44195878`；方法 `0x436dcea0`/`0x436dcfc0` 分别在对象字段 `+0x2a8..+0x2b2` 写入 `(0x0280,0x01e0)` 与 `(0x0b40,0x0870)`。这些字段的物理语义（输入/输出/裁剪尺寸或格式）尚未确认，不能直接写成 640×480/2880×2160 分辨率结论。
- `VdfPath4KResizeTransfer` typeinfo `0x441b5628`、vtable `0x44195098`，`VdfPath4KThroughResizeTransfer` typeinfo `0x441b5634`、vtable `0x441950b0`；已反编译 `0x436d7818`、`0x436d7974`、`0x436d7af4` 等路径方法。相关日志包含 `HDMI_FORMAT_QFHD`，因此这条 4K/QFHD resize/through 路径**可能主要服务 HDMI/显示输出**，尚不能当作“摄像头 4K 读出→1080p 编码器”的直接通路证据。
- 下一步须从 VDF 输入命令的 YUV pin 配置、VPH 输出选择及 encoder 输入源建立完整链路，确认是否存在可切换到编码器的 QFHD→FHD resize 输出。

## 5. 已验证：编码器侧入口与未决问题

- `0x4362e5bc` 由 `(u16 field+0x45e, byte +0x455, byte +0x43a)` 查表得到 0x38 字节参数项并复制 14 个 dword；日志格式为 `[EXCODECENC]ActEncPrmIdx:0x%X,CapHSize:%d,PicQ:0x%X,FPS:0x%X`，调用方 `0x4362f8f4`。这说明编码器激活参数由表项提供，但尚未把表项字段映射到 H.264 SPS/实际编码分辨率，也未找到从 VDF 输出分辨率到该表索引的传递链。
- `AvcEncVideoStateIdle::GetXavcsFrameRateConfigIndex` `0x4399ddc8` 用 7 项步长 8 的表匹配帧率；`GetXavcsPictureQualityConfigIndex` `0x4399dd60` 仅映射 9..13。暂未看到其与传感器读出模式或 VDF 缩放器的直接耦合。
- `0x4388a1d8` 按 `+0x4ee8`（观测值 1/2/3）与 `+0x4eec` 返回流模式编号 2/3、9/10、7/8；`+0x4ee8/+0x4eec` 的准确语义及哪些组合对应 4K/1080p 尚未追踪，因此不能作为候选 RAM 写入点。

## 6. 阶段结论（G-static）

- **已通过的部分**：IMX251 存在 41 模式参数映射；模式描述包含全画幅 5304 与 S35 3448 两组明确的几何锚点；VDF 中确实存在 QFHD resize/through 代码与 FHD/HD 尺寸枚举；VDF/VPH、VPH QFHD processor、encoder 参数激活均有可定位入口。
- **未通过的部分**：不能确认录像时（全画幅/ S35、4K/1080P）实际下发给 IMX251 的驱动模式；不能确认全画幅 4K 读出到 VDF 缩放器的输入格式/尺寸；不能确认 QFHD→1080p resize 存在通往编码器的有效路由；不能给出“仅切换一个或少数 RAM 配置即可实现全画幅 1080p 超采样”的已验证候选与恢复点；原生菜单 hook 点尚未定位。
- 因此当前 **G-static = NO-GO**：不进入任何真机写入、不安装应用、不修改任何 RAM/flash。下一步仍为离线静态：先闭合“录像设置 → 实际 IMX251 驱动模式”与“VDF YUV pin 输入 → 缩放 → 编码器输入分辨率”两条链路，再记录候选改动结构、原值/目标值/恢复值与 fail-closed 指纹。
- 本轮未修改 `tools/` 或 `tests/` 的 Python 实现；未执行真机操作。

## 7. 2026-12-17 补充：`C_Imager::SetMode` 调用点与录像路径闭合情况

本轮继续离线静态分析（Ghidra 工程 `Avcam.rep`、Capstone 交叉验证；未连接相机、未安装、未写入 RAM/flash）。

### 7.1 `C_Imager::SetMode` 的实际直接调用点（全二进制 BL 扫描）

`C_Imager::SetMode` 包装 `0x43714738` 在 `av-cam.bin` 中仅 4 个直接调用者（Ghidra 调用者列表与 BL 目标扫描一致）：

1. `0x438817bc` / `0x438817ea`：位于 `FUN_43881694`（分支状态下发/同步函数）内。
2. `0x43882d88`：位于 `FUN_43bd2e48`（操作分发函数）的 `0x43bb6db0` 返回 1 的 case 分支（`case 1`）内，先用当前 `+0x4e0/+0x4e4/+0x4e5` 构造 `ModeRsvParam`，再无条件下发 `SetMode`，随后 `GetParam`、`SetRead` 等。该分支与 `case` 的语义（进入哪类操作时触发）尚未命名。
3. `0x43952d1e`：位于 `FUN_43bd49a0` 经 `tbb` 跳转表合并的 `case 1/3/5` 分支内；此处不读取 `+0x4e0`，而是先调用 `FUN_4388c8f8(+0x724)` 得到 `0x0a/0x36/0x1e`，用该返回值直接构造参数并 `SetMode`。
4. `0x437fd69c`：优先级函数，仅在 `param_1 == 1` 且大于全局优先级最大值时调用 `SetMode`，传入固定 `ModeRsvParam`（`0x441c749c`，首字段 `u32 = 0x11`，位于 `0x441c749c`；其由 `0x437fd6b4` 的 PC 相对计算得到，见 `refs-out.txt` 证据）。`0x437fd69c` 的调用者包括 `0x43ba06f0/0x43ba0716/0x43ba0756` 等包装函数，它们在调用后继续调用 `SetExposure`/`SetRead`。

`0x43716afc`（`C_ImagerCtrl_IMX251::SetMode`）对 `0x11` 有特殊分支：若 `*(char*)(global+0x7c) != -1` 且请求模式为 `0x11`，则先用 `0x43b8b8f2(..., 5, ..., 0x29)` 查找常量 5 的索引并调用 vtable `+0xbc`；随后正常查表 `0x11` 不在 41 项表中，返回 `0xff` 进入失败路径（返回错误码 2）。因此 fixed `0x11` 路径看起来是带特殊副作用的初始化/优先级路径，不能当作常规录像驱动模式。

### 7.2 `FUN_43881694` 的 `SetMode` 门控

反编译确认 `FUN_43881694(param_1, param_2)` 中：

- 仅当 `(*param_2 & 1) != 0` 时，才构造 `ModeRsvParam`（来自 `+0x4e0`）并进入 `SetMode` 相关逻辑；
- 即使 bit0 置位，`SetMode` 也仅在 `FUN_43718e28() == 3` 或 `*(param_1 + 0x720) == 3` 时调用（后者先走 `FUN_43b8b3c8` 等路径；详见第 10.2 节）；
- `(*param_2 & 4) != 0` 路径只调用 `GetParam` 与 `FUN_43b8b2f0`，不调用 `SetMode`。

`FUN_43718e28()` 读取全局 `0x4400c898`（`0x43718e28` 的 PC 相对字面量 `0x8f3a6a` 加 PC 计算得到），映射为：`1 → 3`；`0x31..0x37`、`0xbc`、`0xee`、`0xef`、`0xfd..0xff → 1`；`0xbb → 2`；其余 `→ 0`。Ghidra 引用管理器显示 `av-cam.bin` 内对 `0x4400c898` 仅有 2 处读取引用（`0x43718e2c`、`0x43718e70`，后者在 `FUN_43718e6c`），没有直接写入引用；其写入可能通过外部/间接路径完成，尚未定位，因此 `FUN_43718e28()==3` 的实际触发条件仍未闭合。

### 7.3 录像分发器 `FUN_43bb6dce` 的旗标与 `0x67..0x6f` 的来源

`FUN_43bb6dce` 按 `*(param_1+0x23)`（`FUN_43bb6db0()`）分派；case 0 主体位于 `0x4388205c` 区域：

- 进入主体后先保存 `uVar13 = +0x4e0`、`uVar10 = +0x718`；
- 循环中构造栈上旗标 `local_44`：初值由 `FUN_43bb7850(&local_44)` 清零，随后赋值为 `0x104`、`0x106` 或 `0x114`（取决于 `FUN_43bb9990(+0x4e0)` 与 `FUN_4388a2b8`），当 `+0x538d > 1` 时再 `| 0x40`；这些值**均不含 bit0**；
- 调用 `FUN_4388c6f0(param_1, 4/5/6)` 设置 `+0x720`（1..6 内部分类；4=第一轮，5/6=后续轮次）；
- 调用 `FUN_4388c738(param_1)` 按 `+0x720` 将当前 `+0x4e0` 改写成 `0x67/0x68/0x69/0x6a/0x6b/0x6c/0x6d/0x6e/0x6f`（`+0x720=4/5/6`）或 `0x52/0x53`（`+0x720=1/3`），并更新 `+0x718`；
- 调用 `FUN_4388a1d8` 更新 `+0x7a8`，然后以 `local_44` 调用 `FUN_43881694`；
- 无论成功失败，随后均把 `+0x4e0`、`+0x718` 恢复为 `uVar13/uVar10`。

结论：录像分发器内部出现的 `0x67..0x6f` 是 `FUN_4388c738` 根据旧 `+0x4e0` 与 `+0x720` 生成的临时内部码；该路径传入 `FUN_43881694` 的旗标不含 bit0，因此**不会在该调用内走到 `SetMode`**，且临时值随后被恢复。这解释了 `0x67..0x6f` 与 `IMX251::SetMode` 拒绝区间“冲突”的原因；但它们具体用于哪类查表（GetParam/stream/编码参数）仍待追踪。

### 7.4 模式分类助手与描述表对比

- `0x43bb9990(x)`：返回 true 当且仅当 `x ∈ {0x37, 0x38, 0x50, 0x51, 0x6b, 0x6c, 0x6d, 0x6e}`（由两个区间判断组成：`0x37..0x38`、`0x50..0x51`、`0x6b..0x6e`）。
- `0x43bb99ac(x)`：返回 true 当且仅当 `x ∈ {0x35, 0x36, 0x38, 0x4f, 0x51, 0x6a, 0x6e}`。
- `0x4388c628` 只在满足全局/模式条件时把 `+0x4e0` 从 `0x0b/0x35/0x4e/0x4f` 映射为 `0x37/0x38/0x50/0x51`；其中 `0x50/0x51` 不在 41 项表内，因此是否实际到达 `SetMode` 仍取决于操作分支与 `+0x720/+0x4ee8` 状态。
- 对比 6 张描述表中全画幅/S35 值：`0x0b` 与 `0x37` 在核心/AB_B/T24/T1c/T48 记录一致，仅 AB_A 表首 u16（`0x43c8d886 + idx*0x0c`）在 idx4 为 `0x0004`、idx5 为 `0x0000`；`0x35` 与 `0x38` 在 6 张表中完全一致；`0x4e/0x4f` 与 `0x0b/0x35` 在核心、AB、T24、T1c 表中存在多处字段差异（不以几何字段为唯一差异）。这些字段的确切寄存器/时序/读出语义仍未确认。

### 7.5 录像实际传感器模式仍未闭合

目前可以确认：

- `SetMode` 的直接调用只发生在上述 4 类入口；录像分发器内部临时改写的 `0x67..0x6f` 不直接下发；
- `FUN_43bd2e48` case 1 直接以 `+0x4e0` 调用 `SetMode`，因此进入某类操作时 `+0x4e0` 的当前值（由 `0x4388c844`/`0x4388c628` 等决定）才可能是录像实际传感器模式来源；
- `FUN_4388c844` 选择 `+0x4e0` 的输入是 `+0x4ed8`、`FUN_43718e28()`、`+0x1f0`、`+0x724`（capture crop type）、`+0x7f0`（silent shutter 类型）以及全局覆盖表，并未直接读取输出分辨率（4K 或 1080P）。这是“传感器模式可能由裁切/静音快门决定而非输出分辨率决定”的线索，但**尚未证明**录像 4K 与 1080P 共用同一 `+0x4e0`，也未证明该模式对应高分辨率读出；
- `0x43871afc` 初始化时把 `+0x4ee8` 等字段置零，后续写入者尚未定位；`+0x1f0/+0x4ee8/+0x4ed8` 的准确菜单枚举语义未闭合；
- `0x4400c898` 的写入者、`FUN_43718e28()==3` 的实际系统状态仍未闭合。

因此录像状态实际下发给 IMX251 的驱动模式（全画幅 4K / 全画幅 1080P / S35 4K / S35 1080P 各自对应哪一项）仍未完成静态闭合；G-static 维持 **NO-GO**。

## 8. 2026-12-17 补充：VDF YUV pin 更新命令分发与 VPH QFHD processor

- `VdfInputCmdUpdateYuvPin` vtable（`0x44194fe0`）关键槽位解析（指针低位为 Thumb 标志）：
  - slot `+0x18` → `0x436d33bc`（更新/配置路径；Ghidra 已反编译，开头查询 `FUN_436db82c`、`FUN_436bce00/FUN_436c61ec`，读取 `vtable+0x54` 等格式/状态字段，但整体物理语义尚未闭合）。
  - slot `+0x1c` → `0x436d639c`（YUV pin 格式分发函数；Ghidra 因 TMode 上下文限制未完整反编译，可由 Capstone 直接核对）。
- `0x436d639c` 的关键分支：先读取对象 `(vtable +0x54)` 返回值，取 `& 0xf0` 作为格式类别：
  - `0x10` 或 `0x50` → `0x436d3c14`（已反编译；若对象 `vtable+0x118` 返回非 0，则写 `0x436d3c50` 附近全局并调用 `vtable+0x74(…, 3)`；否则返回 0；具体寄存器/上下文语义未确认）；
  - `0x20` → `VdfInputCmdUpdateYuvPin::UpdateYuvThrough`（`0x436d5a6c`）；
  - `0x30` → `VdfInputCmdUpdateYuvPin::UpdateYuvResize`（`0x436d4384`）；
  - `0x60` → `VdfInputCmdUpdateYuvPin::UpdateYuvQfhdResize`（`0x436d3e04`）；
  - `0x70` → `VdfInputCmdUpdateYuvPin::UpdateYuvQfhdThroughResize`（`0x436d51d8`）；
  - 其他值进入错误/日志分支（`0x43ad76b8` + `0x43b5e438(0xeeeeeeee,0,…,0x260)`）。
  - 全二进制 BL 扫描确认这四个 `UpdateYuv*` 方法各只有一个直接调用者，即 `0x436d639c` 内对应分支（`0x436d6482/648e/649a/6476`）。因此 QFHD resize/through 只在该 YUV pin 更新命令的 `0x60/0x70` 格式分支被触发；尚未证明该命令服务于 LCD/EVF/HDMI 还是编码器输入。
- `VphUpdateYuvQfhdProcessor` vtable `0x44195878`：
  - slot `+0x1c` `0x436dcea0`（Ghidra `ContextChangeException` 未反编译），slot `+0x20` `0x436dcfc0` 已反编译；
  - `0x436dcfc0` 先清零 `this+0x2a4..+0x32c` 区域并写参数：`+0x2a8/0x2aa = 0x0b40/0x0870` (2880×2160)、`+0x2ac/0x2ae=0`、`+0x2b0/0x2b2=0x0b40/0x0870`；若 `vtable+0x918` 返回 1，则改为 `+0x2a8/0x2aa=0x0280/0x01e0`、`+0x2b0/0x2b2=0x0280/0x01e0` 且 `+0x2c4=0`。这些字段可能是裁剪/工作窗口/尺寸，非直接编码分辨率，**不能**直接写成 640×480/2880×2160 输入输出结论；
  - 同一函数还把 `+0x2c4/+0x2c8` 置 1、`+0x2dc=2`、`+0x2e0` 来自 `FUN_436bc660`、`+0x2e4=0x80/0x81`、`+0x2f0=0`、`+0x320/+0x31c=1`，并调用 `FUN_436c2158`、`vtable+0x4e4/0x82c/0x834` 或 `0x4a4/0x4bc` 等接口（部分返回为 6/0 时设置 `+0x2b4..+0x2c0` 拷贝）。
- 普通 `VphUpdateYuvProcessor` vtable `0x44195850` 的 slot `+0x20` `0x436dcd40` 具有相同结构但默认窗口为 `0x0280/0x01e0` (640×480)，说明 QFHD processor 版本只在窗口字段上覆盖为 `0x0b40/0x0870`；仍待追踪其输出去向（显示 vs 编码器）。
- 目前确认的只是“VDF 输入命令分发 → QFHD resize/through 方法”和“VPH 参数结构初始化”；尚不能确认该 resize 输出是否送入编码器，也不能确认录像 4K 源经过该路径缩到 1080P；G-static 维持 **NO-GO**。

## 9. 2026-12-17 继续推进：VDF/VEF→ADF YC 数据发送器线索

- 通过 av-cam RTTI/mangled name 与指针反查，确认 VDF 与 VEF 均存在 YC 数据发送类（各自基类 + Impl，可能为接口/实现关系）：
  - `N3VDF20VdfToAdfYcDataSenderE`（typeinfo 引用在 `0x441b5000`，字符串 `0x43d8bda3`；对应 vtable 区 `0x441944d8` 及后续多继承子表 `0x441944f0`/`0x44194508` 等）；
  - `N3VDF24VdfToAdfYcDataSenderImplE`（typeinfo `0x441b5008`，vtable 子表 `0x441944f0` 起）；
  - `N3VEF20VefToAdfYcDataSenderE`/`Impl`（`0x441b74ec`/`0x441b74f4`，vtable 区 `0x44196aa0` 起）；
  - `N4tcub3pin19YcDataSendProcessorE`（typeinfo `0x441b3b9c`，vtable 区 `0x44191178`）；
  - `N4tcub3pin19YcDataCopyProcessorE`（typeinfo `0x441b3b7c`，vtable 区 `0x44191128`）；
  - 另有 `YcDataProcessorE`、`VefToAdfYcDataSender` 等名称。
- 已从 vtable 抽出并抽查实现入口：如 `VdfToAdfYcDataSender` 区方法 `0x436c84bc`/`0x436c8628`、`0x436c019c`/`0x436c005c`/`0x436c00bc`；`VefToAdfYcDataSender` 区 `0x436eb988`/`0x436ec988`/`0x436ecad4`；`YcDataSendProcessor` 区 `0x436a64f4`/`0x436a75f4`（部分 Ghidra 因 ContextChangeException 未反编译）等。
  - `0x436c8628` 为多参数方法（6 参数），调用 `vtable+0x8c8(4)`、`0x43ad7010`、`0x43b67994`、`0x436c8594`、`0x43b5d984` 等，返回成功/失败布尔；从签名与调用形态看像发送/提交配置路径，但具体载荷与去向尚未闭合。
  - `0x436ecad4` 调用 `0x43b77484`、`0x43ad6c82`、`0x435af574`、`0x435af530`、`0x43ad6cb8`、`0x435b0140/0x435b0320` 等并返回 bool；疑似 YC 数据缓冲/发送路径，尚未关联到 QFHD resize 输出或编码器。
- 重要判断更新：在 VDF 内部，`VdfInputCmdUpdateYuvPin` 的方法名包含 `ReleasePanelYcMem`/`ReleaseLineYcMem`/`CallRcQfhdDivisionResizePanel`/`CallRcQfhdDivisionResizeLine`/`CallVfxQfhdDivisionTransfer`，显示/线输出语义很强；同时 VDF/VEF 存在 `*ToAdfYcDataSender`，说明 YC 数据可能汇入 ADF 数据流（ADF 也可能是通用数据流基础设施，而非必然直连编码器）。**目前不能把 QFHD resize 认定为编码器输入路径**，也不能认定其与录像无关；需继续追踪 `VdfToAdfYcDataSender` 的调用者、ADF 接收端以及编码器 `ENC_START_PARAM`/VDF 输出 pin 的对接点。
- 当前 G-static 仍 **NO-GO**：录像状态实际 IMX251 模式、VDF/VPH 到编码器的有效路由、RAM 改动点与菜单选择事件仍未闭合。

## 10. 2026-12-17 继续推进：编码器 YC 输入接口、虚拟录像模式与 `+0x4e0` 写入点

> 本节均由离线静态分析得到；未连接相机、未执行任何 RAM/flash 写入。说明：本镜像大量日志/函数名采用 PC 相对 literal + `add rX, pc` 寻址，Ghidra 对这些字符串未建立引用/函数，需用 Capstone 按 `ldr rX,[pc,#imm]` + `add rX,pc` 模式扫描；本节地址已用该方式复核。

### 10.1 编码器 YC pin 输入侧的实现函数

- `McAvcEncVfm::SetYcPinData(UInt32, UInt32, UInt32)`：实现入口 `0x435fd350`（日志 `[MCENCVFM ]SET YC PIN DATA` 引用在 `0x435fd37a`，字符串本身在 `0x43d49e18`）。
  - 无直接 BL/tail-call/函数指针取址引用（Ghidra refs=0、原始 u32 无、B.W/ARM B 扫描无），可能只经 `McAvcEncVfm::CallbackIf` 之类的回调接口/运行期注册调用；`McAvcEncVfm` 的 typeinfo 位于 `0x441a7a7c`（名称 `0x441a7a80`），`CallbackIf` typeinfo `0x441a8b24`。
  - 函数体：`0x435fcf74(this)` → 将 0x14 字节记录（按栈偏移 `sp+0x64/0x68/0x70`：`+0`=`param_2` u32、`+4`=`param_3` u16、`+0xc`=`param_4` u32）做 `0x43af4604` 构造后插入 `this+8` 容器（`0x43af30a6`）；随后 `0x43af2e50(this, rec)`、`0x43af2ed8(this, rec)` 检查；两者均为 0 时调用 `0x435fd328(this)`；错误分支日志带 `0x49/0x52/0x5b` 等行号。
- `McAvcEncVfm::ReleaseYcData(McAvcYcData*, UInt32, UInt32)`：实现入口 `0x435fd22c`（日志串引用 `0x435fd27e`→`0x43d4a05c`）。Ghidra“直接调用者”49 处，集中分布于 `0x43aefxxx`（编码器状态基类/序列控制）、`0x435fxxxx`（`McAvcEncVideo*SeqCtrlEncState` 等）与 `0x4364xxxx`。
  - 在 `this+8` 容器中遍历节点（`0x43af3030/0x43af303a/0x43af318e/0x43af3196`），以 `param_2 == node+5 dwords` 匹配 `McAvcYcData*`；节点 `[1]==2` 时调用 `0x435fd0a8(this, node, param_3, param_4)`；`node[0]==2` 且 `param_3/param_4` 非零时写 `node[0]=3`、`node[3]=0x43af2f78(this,param_4)`；否则 `0x435fce34(this,node)`，最后 `0x43af30d0` 移除节点。
  - 相关日志字符串 `[MCENCVFM ]ReleaseAllYcData Free Node ` 位于 `0x43d49fd7`。
- `McVioCtrlEnc::SetYcPinInfo(McAvcYcData*)`：实现 `0x436396e0`，唯一调用者 `0x4363a1ba`（位于 `McVioCtrlEnc` 虚方法 `0x4363a140`；vtable `0x44186638`、typeinfo `0x441abb4c`、槽位 `0x44186640` 起，含 `0x435d291d/0x43ae2ed7/0x43b1582b/0x436395c1/…/0x4363a141/0x4363964d/0x43639b75`），`McYcPinCtrl` typeinfo `0x441abb64`（vtable `0x441866b4`）。
  - `0x436396e0` 调用 `0x43af46de(McAvcYcData*, out20)` → 存 `[this+0x280]`；调用 `0x43af4666(McAvcYcData*, out0x38)` → 取字节 `+0x10/+0x11` → `[this+0x288]/[this+0x28c]`；调用 `0x43c06620(out16)` → `[this+0x284]`，并写 `[this+0x290] = (out16[0] - [this+0x280]) & 0xffffff`。日志 `[MCVIOCTRLE][ERR]GetImageSizeInfo ERROR…` 在 `0x4363974e`。
  - `0x4363a140`：`[this+0x27c]` 为 0 时从 `this+0x268` 容器取数据（`0x4363aeb4`；经 `0x43af2dcc/0x43ae4454`），`0x43af48fa` 取对象；若 `[this+0x294]` 非 0 则调用 `SetYcPinInfo(this,obj)` 并清 `[this+0x294]`；其余分支涉及 `this+0x264`、`this+0x26c`（`0x4363a080`）。
  - 另一虚方法 `0x4363964c`：`0x43ad552a` 取 5 个值；若首个值 <0xb，用掩码 `0x6f3`（返回原 `param_2`）或 `0x10c`（返回 `param_2<<1`），否则报 `Invalid CATEID` 日志；属 VIO 收发参数换算，不是编码尺寸。
  - 编码器 VIO 日志族（字符串表定位）：`mcVioCtrlEnc.cpp` 的 `[MCVIOCTRLE][ERR]inputWidth_…`/`inputHeight…`、`[MCVIOCTRLD][ERR]inputWidth/Height`（解码侧）、`[MCVIOCTRLL][ERR]inputWidth/Height`（loopback）、`[MCYCPNCTRL]…send pin. No.%d`、`[MCYCINFACC][ERR]There is no available YC…`、`Unsupported colorimetry/clock type`、`[MC->VIO]VIO_VIN_ACTIVATE/VIN_INITIALIZE/VIN_INACTIVATE/VIN_EXECUTE/VOUT_FINALIZE/VOUT_INACTIVATE`、`McDataTransMsgSender::SendDataFlowMsg` 的 `_MSG_VIO4K_VIN/VOUT/LOOP/ENA*` 模板。
- `McAvcCtrlIf::SendYcPin(const McAvcCtrlIf::PIN_INFO&)`：日志引用在 `0x435d92fe/0x435d9382/0x435d9506`（实现区域约 `0x435d9xxx`）；代码组装 `0x14` 与 `0x58` 字节结构并调用 `0x435c2390`/`0x435c2338`/`0x43ade336`/`0x435bfe84` 发送/提交接口，属 MC→VIO/DataTrans 方向候选；与 `VdfToAdfYcDataSender` 是否同一链路仍未确认。
- 说明：上述 `FUN_43af46de/0x43af4666/0x43c06620` 为 `McAvcYcData`/`McAvcYcDataInfoAccessor` 一类 getter，返回结构与 `McAvcEncYcData` 的具体字段命名（尺寸/时间/状态）仍需进一步映射。

### 10.2 虚拟录像模式（0x68/0x69/0x6a/0x6c/0x6d/0x6e）与 imager vtable `+0xa8`

- 41 项模式表 `0x441baafc` 中，`0x68,0x69,0x6c,0x6d,0x6a,0x6e` 共 6 项只能经虚拟命名空间到达：6 项表位于 `0x441bac44`，顺序 `[0x68,0x69,0x6c,0x6d,0x6a,0x6e]`。
- `C_ImagerCtrl_IMX251::SetMode` (`0x43716afc`) 通过条件 `mode != 0 && mode < 0x70 && FUN_43b8b914(mode)==0`；`0x43b8b914` 返回 `(mode-0x67) < 9`，即 **0x67..0x6f 被 SetMode 路径拒绝**；因此 0x68..0x6e 只能经 imager vtable `+0xa8` (`0x437149fc`) 应用。
- `FUN_43881694(param_1, param_2)` 行为：
  - `*param_2 & 1`：`FUN_437fd66c(+0x4e0,+0x4e4,+0x4e5,&param)`，若 `FUN_43718e28()==3` 或 `+0x720==3` 时调用 `FUN_43714738`（`C_Imager::SetMode` 包装）；随后若干 `FUN_43714760/0x437147b0/0x43714788/0x437147d8`（GetParam/SetRead 族）。
  - `*param_2 & 4`：`FUN_437fd66c(...,&param)`、`FUN_4371463c(imager,&param,param_1+0x56c)`、然后 **`FUN_43b8b2f0(imager, +0x4e0)`**。
- `FUN_43b8b2f0` 实际调用 imager vtable `+0xa8`（`0x437149fd`，即入口 `0x437149fc` 的 Thumb 地址）：
  - 若 mode 不在 0x67..0x6f，直接返回 1；否则在 6 项表 `0x441bac44` 中查找，得到 idx 0..5，调用 `0x437179d0(this+0x1c, idx, [this+0x2fc])`。
  - `0x437179d0` 使用 6×0x1c 字节记录表 `0x43c8f430`：
    - idx0/1/4（0x68/0x69/0x6a）：`class=2, flags=0x01000101, … +0x18=0x3f`；
    - idx2/3/5（0x6c/0x6d/0x6e）：`class=3, flags=0x01000102, … +0x18=0x3f`；
    - 随后按 class 调用 `0x4371a880(this,1/2,0/1)`、`0x43b8b9a2(this,&rec,this+0x3e)` 等；具体落到哪些 IMX 驱动参数尚未命名。
- `FUN_43881694` 的直接 BL 调用点为 `0x43882294/0x4388241c/0x438825b6/0x438827dc/0x43882956/0x438839b4/0x43883a9a/0x43bb7ac2`。

### 10.3 录像分发器的 pass 数与虚拟模式转换

- `FUN_43bb6dce` 计算 `+0x538d = FUN_43ba0572(*(+0x718), *(int*)(+0x56f4)==3)`，`+0x538d` 为 pass 数：
  - `+0x718 = FUN_43ba066a(+0x4e0)`（`FUN_43ba066a` 对 `≤0x6f` 原样返回，否则返回 1）；
  - `FUN_43ba0572` = `FUN_438c1808()` → `FUN_438c1514(_, mode)`（模式→id 的 switch：0x0b→0x16、0x35→0x29、0x37→0x2b、0x38→0x2c、0x4e/0x50→0x47、0x4f/0x51→0x48、0x52→0x49、0x53→0x4a、0x68→0x58、0x69→0x59、0x6a→0x5a、0x6b→0x5b、0x6c→0x5c、0x6d→0x5d、0x6e→0x5e、0x6f→0x5f）→ `FUN_43b88004(id)`（实为 `FUN_4370d3e4(id)` + `ldr r0,[r0,#0xc]`）→ 读 `*(u16*)(rec+0x2c)`。
  - `FUN_4370d3e4` 为基于 r0（0..0x5e）的大 `tbh` 跳转表；各模式对应的 pass 数记录尚未逐项解码，需后续静态解析（Ghidra 反编译该函数不可靠）。
- `FUN_4388c6f0(param, op)`：写 `+0x720=op`，并写 `+0x71c = (op∈{1,3})`（掩码 0x75 vs 0x0a 的分支）。
- 分发器按 pass 设置 `+0x720`：`+0x538d==1` → op=4；否则首轮 `+0x538c==0` → 5、后续 → 6；若 `*(u8*)(obj+0x6f)` 为 1/2 可将 5/6 覆盖并调整 `+0x538c`。
- `FUN_4388c738` 按 `+0x720` 将当前 `+0x4e0` 转为虚拟码：
  - op=4：`0x56f4==3` → 0x6f；否则按 9990/99ac 组合：`0x0b/0x4e→0x67`，`0x35/0x4f→0x6a`，`0x37/0x50→0x6b`，`0x38/0x51→0x6e`；
  - op=5：`9990(x)==0 → 0x68`，否则 → 0x6c；
  - op=6：`9990(x)==0 → 0x69`，否则 → 0x6d。
  - `9990` 真集 `{0x37,0x38,0x50,0x51,0x6b..0x6e}`，`99ac` 真集 `{0x35,0x36,0x38,0x4f,0x51,0x6a,0x6e}`。
- **pass 数表已解码（2026-12-18）**：`FUN_4370d3e4(mode)` 为 Thumb `tbh` 跳转表（表基址 `0x4370d3f2`，`cmp r0,#0x5e`）；普通 case 以 `ldr r0,[pc,#imm]; add r0,pc; bx lr` 返回记录指针 P，`FUN_43b88004` 取 `Q=*(u32*)(P+0xc)`，pass 数 `= *(u16*)(Q+0x2c)`：
  - 全画幅 `0x0b/0x37` → P=`0x441b944c`、Q=`0x43c7f54c`、pass=**2**；`0x4e` → P=`0x441b94dc`、Q=`0x43c7f5ac`、pass=**2**；
  - S35 `0x35/0x38` → P=`0x441b9434`、Q=`0x43c7f51c`、pass=**1**；`0x4f` → P=`0x441b9554`、Q=`0x43c7f770`、pass=**1**；
  - 虚拟模式 `0x68/0x6c` → Q=`0x43c7f8d8`、`0x69/0x6d` → Q=`0x43c7f908`、`0x6a/0x6e` → Q=`0x43c7f67c`，pass 均为 **1**；
  - `0x52/0x53/0x6b` 共享 case `0x4370d54c`（依赖 r1/全局，未解）；`0x6f` 跳到 `0x43716446`（未解）。
  - Q 记录为 0x30 字节步长的时序类记录：FF `0x43c7f54c` 含 `0x1f3c/0x1f48/0x1f60`(7996/8008/8032)、`0x14c8/0x14d4`(5320/5332)、`0x0f98`(3992≈半宽)；S35 `0x43c7f51c` 含 `0x1440/0x1448/0x1460`(5184/5192/5216)、`0x0d88`(3464≈3448+16)、`0x0a28`(2600≈半宽)；虚拟 `0x68/0x69/0x6a` 为同类时序记录的不同取值。语义（像素/时钟/行数）待解。
  - **结论修正**：FF 模式（`0x0b/0x37/0x4e`）均为 **2 pass**，会依次 `op=5→0x68`（或变体 0x6c）、`op=6→0x69`（或 0x6d），都经 `+0xa8` 应用虚拟模式；S35 为 **1 pass**，`op=4→0x6a/0x6e`。此前“1080P 单 pass 不启用虚拟模式”的假设不成立。若 FF 4K 与 FF 1080P 都走同一 `+0x4e0`（已证实其选择不含输出分辨率），则两者传感器虚拟模式相同，画质差异更可能来自输出格式相关的 VDF/VPH/ISP 缩放分支（待定位）。
- 分发器在 `FUN_43881694` 返回后恢复原 `+0x4e0/+0x718`；传给 `FUN_43881694` 的 flag 为 `0x104/0x106/0x114`（可 `|0x40`），均无 bit0，因此该调用不触发 SetMode，只走 bit4 虚拟模式路径与其它位路径。

### 10.4 `+0x4e0` 写入点与选择常量

- 全二进制 STR imm12=`0x4e0` 共 17 处；关键写入：
  - `0x4388c6b6`（`FUN_4388c628`）、`0x4388c7c4`（`FUN_4388c738`）、`0x4388c888/0x4388c894`（`FUN_4388c844`）、`0x4388229a/0x438822b4`（`FUN_43bb6dce` 临时值与恢复）。
  - 其余地址多为同偏移非相关结构字段（如 `0x43706320` 的 buffer 指针、`0x4368376c`/`0x43683b88` 的计数），不能当作相机控制字段。
- `FUN_4388c844`：`+0x4e0` =
  - `+0x4ed8==6` → `0x2f`；
  - 否则 `FUN_43718e28()==3` → `1`；
  - 否则若 `FUN_43bb9972()!=0` → `0x0b`；若为 0 → `FUN_4388c7dc(+0x1f0,+0x724,+0x7f0)`；
  - 随后 `*(u8*)(*(0x441ff784)+0x86)!=0` 时用该字节覆盖；`+0x718=FUN_43ba066a(+0x4e0)`；`+0x72c` 经 `FUN_43b8b238` 写入。
  - `FUN_4388c7dc`：`+0x1f0==5→0xc`；`+0x1f0==0x1b→0x1b`；`+0x7f0==2` 时 crop 0→0x4e、1→0x4f；否则 crop 0→0x0b、1→0x35、2→0x17。该函数依赖静音快门/裁切字段，**是否用于录像仍未证明**（Ghidra 唯一 caller `FUN_43bd3e30` 但 BL 扫描未命中，可能经尾跳/指针调用）。
- `FUN_4388c628` 的转换门控（0b→37、35→38、4e→50、4f→51；以下为反编译取反修正后的**升级条件**）：需同时满足 `*(u32*)(*(0x441fc930)+0x38)==1` 或 `(*(u8*)(*(0x441ff784)+0x78)&0x40)!=0`、`+0x4ed8!=0` 或 `+0x3c!=0`、`+0x1f0≤0x1c` 且 `(1<<+0x1f0)&0x10800009!=0`（即 `+0x1f0∈{0,3,0x1b,0x1c}`）、`+0x79a==0`、`+0x4ee8==0`、`*(u8*)(*(0x441ff784)+0x86)==0`、`+0x7f0!=2`；满足则 `+0x7d8=1`、`+0x718=FUN_43ba066a(+0x4e0)`。
- 运行时全局对象指针：`0x441fc930→0x44031f08`、`0x441ff784→0x44033290`；字段初值均为 0（`.bss` 类），运行期写入者未定位。

### 10.5 SetMode 成功路径中的 6 模式覆写表

- `0x441baa7c` 起 15 项×8 字节 `{u8* field; u8 valA; u8 valB; u16 pad}`（`0x441baaf4` 为空指针结束）；仅在请求模式属于 `{0x0b,0x37,0x4e,0x35,0x38,0x4f}` 时由 `C_ImagerCtrl_IMX251::SetMode` 应用。
- `valA`/`valB` 选择取决于对象 `0x43f05500` 的字节 `+0x74`（`*(0x442039e0)=0x43f05500`；`cVar3==1` 取偏移 4 的 valA，否则取偏移 5 的 valB）。
- 15 项字段地址位于 `0x441f88a0..0x441f8c82`（如 `0x441f8b6e` 原字节 0x03、`0x441f89ca` 0x30/0x60、`0x441f8a9e` 0x0c/0x4c 等）；字段语义尚未命名，不能直接等同分辨率/帧率。

### 10.6 本轮结论

- 编码器 YC 输入侧已从“只有类名/日志”推进到可定位的实现入口（`McAvcEncVfm::SetYcPinData/ReleaseYcData`、`McVioCtrlEnc::SetYcPinInfo` 及其虚方法调用框架、`McAvcCtrlIf::SendYcPin` 发送侧），并确认 VIO/McVioCtrl/McYcPinCtrl 消息族与 `inputWidth/inputHeight` 校验日志；尚未与 VDF/VPH 的 QFHD resize 输出及 ADF sender 直接对接。
- 录像相关 `+0x4e0` 虚拟模式路径（`+0xa8` → `0x437149fc` → `0x437179d0`，6 项表 `0x441bac44`，6×0x1c 记录表 `0x43c8f430`）已定位；pass 数表已解码：FF 模式 2 pass（依次应用虚拟 0x68→0x69 或变体 0x6c→0x6d），S35 1 pass（0x6a/0x6e）。因此若 FF 4K/1080P 共用同一 `+0x4e0`，传感器侧虚拟模式相同；1080P 偏软更可能源于输出格式相关的 VDF/VPH/ISP 缩放配置，或尚未追踪到的输出分辨率分支。下一步：解 `0x437179d0` class 2/3 参数落点与 `0x43c7f5xx` 记录字段语义，并追 VDF/VPH 对 4K/1080P 输出格式的配置差异。
- `FUN_4388c844/FUN_4388c7dc/FUN_4388c628/FUN_4388c6f0/FUN_4388c738` 的选择逻辑与常量已补全；`FUN_43ba0572` 的 pass 数表、`0x43f05500+0x74` 与 `0x44033290+0x86/+0x78` 等运行期状态语义未闭合。
- G-static 仍 **NO-GO**；不进入任何真机写入或 RAM 试验。

## 11. 2026-12-18 继续：虚拟模式参数落点（IMX251 寄存器级）与 ADB 只读边界

本轮先以用户已装 OpenMemories-Tweak 的 ADB 做**只读**真机侦察，再离线继续静态；未做任何写入。详细命令输出保存在私有目录 `firmware/private/adb/`。

### 11.1 ADB 只读侦察边界（非 root，无法访问录像进程内存）

- 设备 `10.202.57.105:5555`，`adb devices` 为 `device`；`adb shell id` 为 `uid=2000(shell) gid=2000(shell)`。
- 进程：PID 1 `/usr/bin/launch_shell.elf`(root)、PID 142 `/usr/bin/bootin.elf`(root)、**PID 153 `im.elf`(root，VSIZE 531424 KB，RSS 50992 KB)**、PID 155 `/bin/ash --login`(root，PPID 1)、PID 2129 `/data/lib/com.github.ma1co.openmemories.tweak/lib/libadbd.so`(shell)。Tweak 应用为 `u0_a28`。
- 只读探测结果：
  - `/proc/153/maps`、`/proc/155/fd`、`/proc/1/root/usr/bin` 均 `Permission denied`；`/proc/153/status` 可读（Name `im.elf`），`environ` 为 root-only。无法从 shell 读 `im.elf` 的映射基址/内存。
  - shell（Android init）命名空间中 `/usr`、`/setting`、`/tmp`、`/log` 均不存在（`/proc/mounts` 仍显示 init 命名空间的 `/dev/dnflasha15 /usr`、`/dev/nflasha2 /setting` 等挂载）；`/dev/block/*` 全部 `brw------- root root`；`/proc/net/tcp` 仅 0:5555 一个监听（uid 2000），无 telnet；`/dev/tty` 666 但 `/dev/console`、`/dev/ttyAM0` 为 root 600。
  - 结论：**当前 Tweak ADB（uid 2000）不能读取或写入 `im.elf` 的 RAM，也不能读 `/usr` 内的原生模块或原生 `/log`/`/setting`**；本轮不做任何提权尝试，不写 `/data`、`/setting` 或任何持久区。后续真机 RAM 试验须另有明确的受支持特权入口/用户批准，否则停留在离线静态。

### 11.2 虚拟模式 `+0xa8` 的实际参数应用（寄存器级）

- `FUN_43b8b2f0(param_1)` 调 imager vtable `+0xa8` 即 `0x437149fc(this, mode)`（`r0=this, r1=mode`）：
  - `r4=this+0x1c`；先以 `0x43b8b914(r4, mode)` 判断 `mode-0x67<9`，不在 `0x67..0x6f` 直接返回 1。
  - 在 6 项表 `0x441bac44 = [0x68,0x69,0x6c,0x6d,0x6a,0x6e]` 中查得 idx（`0x43b8b8f2`，表指针经 GOT cell `0x44201d14` 取得）。
  - 调用 `0x437179d0(r4, idx, this[0x2fc])`；`this[0x2fc]` 只用于传参/告警（为 1 时打印告警），不是模式值。
- `0x437179d0` 读取 6×0x1c 记录表 `0x43c8f430`：
  - idx 0/1/4（`0x68/0x69/0x6a`）：`class=2, flags=0x01000101, +0x14=0, +0x18=0x3f`；其余字段 0；
  - idx 2/3/5（`0x6c/0x6d/0x6e`）：`class=3, flags=0x01000102, +0x14=0, +0x18=0x3f`；其余字段 0。
  - 以 `0x3f`（12 个使能位）调 `0x43717954` 在 `this+0x5a` 构造 12 对 `{phase_bit,label}`；`0x43b8ba5c` 汇总有效位掩码写到 `this+0x9c`（并复制 `this+0x98→this+0xa0`），调用 `0x4371c0d8(mask&0xfff)` 写 `*(u32*)0xf292b008`，再按 `this+0xa0` 写 `0x10000` 到 `0xf292b008`（flag==0）或 `0xf292b004`（flag!=0）。
  - 按 `class` 调 `0x4371a880(this+0x1c, val, sel)`：`sel==0` 写 `*(u32*)0xf3122000=val`，`sel==1` 写 `*(u32*)0xf3123000=val`。class2→(`val=2,sel=1`)，class3→(`val=1,sel=1`)，即 class2/3 均写 `0xf3123000`（值 2/1）；class0/1 才会写 `0xf3122000`（本表未用）。
  - 随后 `0x43b8b9a2` 把 12 对中有效项压缩并以 `(0,0x0b)` 补齐，调 `0x43b8c5de(this+0x1e, ...)`；后者按 class 2/3 依次调用 `0x4371a8b8`、`0x4371aa94`、`0x43545ee0`、`0x4371ad34`，最后按 class 写 class 专用寄存器 bit0：
    - class2 → `0xf3123300+0x28`（各 helper 亦操作 `0xf3123300` 块，一类 setter 如 `0x4371b7cc→0xf3123300`）；
    - class3 → `0xf3123200+0x20`（helper 操作 `0xf3123200` 块，setter `0x4371b9b8→0xf3123200`）；
    - 其余 class 映射：0→`0xf3122300`，1→`0xf3122200`，4→`0xfc0a3100`，5→`0xfc0a4100`。
  - 这些地址（`0xf312xxxx`、`0xfc0axxxx`、`0xf292bxxx`）为寄存器类目标，写入即直接改底层状态；不是可随意试验的普通 RAM 变量，真机试验须另行评估风险与恢复方式。
- 与录像 2-pass 组合（结合 `0x4388c738` 与 `9990/99ac`）：
  - `9990` 假且 `99ac` 假：op4→`0x67`，op5→`0x68`，op6→`0x69`；
  - `9990` 假且 `99ac` 真：op4→`0x6a`，op5→`0x68`，op6→`0x69`；
  - `9990` 真且 `99ac` 假：op4→`0x6b`，op5→`0x6c`，op6→`0x6d`；
  - `9990` 真且 `99ac` 真：op4→`0x6e`，op5→`0x6c`，op6→`0x6d`。
  - 因此：FF `0x0b/0x4e`（2-pass）→ `0x68→0x69` = **class2**（`0xf3123300`）；FF 升级码 `0x37/0x50` → `0x6c→0x6d` = **class3**（`0xf3123200`）。S35 `0x35/0x4f`（1-pass）→ `0x6a`（class2）；升级码 `0x38/0x51` → `0x6e`（class3）。`0x67/0x6b/0x6f` 不在 6 项表，`+0xa8` 无操作。
  - **新线索**：`0x4388c628` 的升级（`0x0b→0x37` 等）会把 FF 虚拟模式从 class2 切到 class3（寄存器块 0xf3123300→0xf3123200）。若该升级在运行期与 4K/1080P 文件格式相关，则传感器侧虚拟寄存器配置并不相同；其门控中 `+0x4ee8/+0x4ed8/+0x3c/+0x79a/+0x7f0` 与运行期写者尚未闭合，不能下结论。

### 11.3 编码器输出尺寸线索（待与文件格式/传感器模式闭合）

- `0x435f4e5c`（`McAvcEncVfm` 区）与 `0x435f6768`（日志前缀 `SeqCtrlBaseNormal`）在计算输出尺寸时存在显式 1080P 覆写：当 `FUN_43aeeb6c(...)==4` 或 `0xc`（以及尺寸等于某常量）时写 `sizeX=0x780, sizeY=0x438`（1920×1080）；否则从 stream 信息取通用尺寸。常量 `DAT_435f50b0` 及 `FUN_43aeeb6c` 的字段语义尚未解析，不能直接当作 4K/1080P 开关。
- 已定位 `McAvcEncVfm::SetYcPinData`/`ReleaseYcData`、`McVioCtrlEnc::SetYcPinInfo` 与 `McAvcCtrlIf::SendYcPin`，但“文件格式/记录设置 → 传感器模式（是否升级 0x0b→0x37）→ VDF/VPH/ADF → 编码器输入尺寸”的端到端链路仍未闭合。
- `+0x4ee8` 写入者定位：`FUN_4388dea8(param_1, param_2)` 按 `+0x4ed8`、`+0x7f0==2`、`+0x1f0` 位掩码（`0x4388dfa8`）、`+0x79a`、`thunk_FUN_43858f4c` 与全局字节计算 0..3；`+0x4ed8` 由 `FUN_43873d90` 从 `iVar5+8` 等状态写入（另见 `0x43872556`/`0x43873df2`/`0x4387f9ea`/`0x43bb31ce` 等 STR 点，部分所在函数未完整反编译）。目前未见到它们直接读取 4K/1080P 文件格式；`+0x4ee8` 与 4K/1080P 的对应关系仍待证实。
- 本轮新增私有反编译 `decomp-vmode.c`、`decomp-vmode2.c`、`decomp-vmode3.c`、`decomp-encfmt.c`、`decomp-outsize.c`、`decomp-recsize.c`、`decomp-mcmsg.c`（部分函数 Ghidra ContextChangeException 未成功，需 Capstone 复核）；新增只读辅助 `firmware/private/dumpcode.py`、`findrefs.py`。所有记录均为离线/只读，**G-static 维持 NO-GO**。

