# 证据日志

## 2026-12-14：G1 官方固件识别与双重解包

- 官方下载来源：Sony 中国固件页 `00002732` 的下载 API；实际文件 URL 为 `https://support.d-imaging.sony.co.jp/download/IMT/Update_ILCE7RM2V401.exe?fm=cn`。
- 文件：`Update_ILCE7RM2V401.exe`。
- 大小：`274,158,784` 字节，与 Sony 页面一致。
- SHA-256：`257690fc2a8e3cc81cc0bfb257de89de3c4cd30c846526fba20c8ebfe2210cb8`。
- 安装器版本信息：`Sony Packaging Tool` / `PackmanExtractor.exe`，ProductVersion 3.0.0。
- 外层 PE overlay 起点：`452608`；DAT magic 位于 `454002`。
- 提取出的 DAT：`FirmwareData_ILCE7RM2V401.dat`，`265,366,704` 字节，SHA-256 `4be43aa29547648bf247b18271b7fffb027b745d20a885170ed83e70c88ac2a3`，通过 fwtool CRC 校验。
- DAT 解密器：`CXD90014`；型号：`0x51030034`；区域：`0`；版本：`4.01`。
- `fwtool.py` 固定 commit：`cdba742b73eed5981480c326aeb30033aabf0223`。
- 两次独立解包：各 `1660` 个文件、`1,472,818,618` 字节；文件树完全一致，缺失/新增/变更均为 0。
- 证据：`firmware/analysis/installer-structure.json`、`embedded-dat.json`、`unpack-comparison.json`、`firmware-inventory.json`。

### 本机分区表摘要

来源：解包后的 `firmware.tar_unpacked/0300_partconf/partinf.conf`。

| 设备 | 起始 | 大小 | 说明 |
|---|---|---:|---|
| nflasha1 | 0x00040000 | 6MB | Updater |
| nflasha2 | 0x00640000 | 13MB | Setting |
| nflasha3 | 0x01340000 | 20MB | Main |
| nflasha5 | 0x03140000 | 60MB | Warm Boot Image |
| nflasha7 | 0x07240000 | 4MB | Rootfs |
| nflasha15 | 0x08640000 | 100MB | User cramfs |
| nflasha16 | 0x0ea40000 | 82.75MB | Android system |
| nflasha17 | 0x13d00000 | 99.75MB | Android data |
| nflasha23 | 0x1b4c0000 | 2MB | PMBP |

更新配置 `config.xml` 明确包含 `loader_sum` 和 `darwin_sum` 写入步骤，因此整包更新不是低风险分区补丁载体。

### 关键文件

| 文件 | 大小 | SHA-256 | 格式/证据 |
|---|---:|---|---|
| `nflasha3/.../av-cam.bin` | 13,386,980 | `a7ba80fca928a77c47d6b99c8f64660992d9f59f4a0852ead1d715aaa1e8b417` | 非 ELF；入口 `0x0` 为 ARM `b #0x30`，`0x30` 为 `ldr/mov/strb/ldr/bx`，确认 ARM32 裸镜像 |
| `nflasha3/.../vmlinux.bin` | 3,955,840 | `7bd6240cc295c81f042e66f1d471916d4039cfed3e0435c706afbd88a0780c81` | 非 ELF；入口 ARM `msr cpsr_c, #0xd3`，Linux ARM 镜像 |
| `nflasha15/.../bin/scenario.elf` | 5,368 | 由 manifest 记录 | ELF32 ARM，ET_EXEC |
| `nflasha15/.../sabin/sa_avce_quality_zma.bin` | 231,044 | `e723dbce0b223f3689f9c50e445ae2cc88b8c0b08a8935e30da75df8b9ec5653` | Sony SA DSP 二进制，非 ELF |
| `nflasha15/.../beaune/firmware.bin` | 2,953,492 | `a57aa8b4b717f9040dc9d761aa0ae92da4121a2a52b866669c5f73d58d49c504` | Beaune codec MIPS32 大端固件；代码从文件偏移 `0x10c` 开始 |
| `nflasha15/.../beaune/ipl.bin` | 18,892 | `acdd031e508b90aa6054ca2dbb42d5ea08d61eda017aa42716149e4855a8bbb6` | eSOL eBinder 加载器，含 `ESOL-eBinder-B` 标识 |
| `nflasha15/.../kmod/beaune_drv.ko` | 11,592 | `fd7578c2c1d180c150099bc7eff624a4f3915982d337af438e1aa17e60d3f9ed` | ELF32 ARM 内核模块 |
| `updater.img/.../libupdaterbody.so` | 106,056 | `4c9a61bcb9582928d60d7b49655db54d732ed3a798a872af2b4842525814e86e` | ELF32 ARM |
| `nflasha3/.../sabin/sa_dfdet.bin` | 155,780 | `0eff036e94811608d51bcab3ab54bb79eab1223f6935683f4294fb878403a00e` | DFE 相关 DSP 数据 |

G1 结论：**通过**。官方包身份、版本、两次解包一致性、A7 R II 自有分区表和关键 ARM/DSP 组件均可复现。

## 2026-12-14：G2 未修改原包重打包

- 输入：官方 DAT 中的 `firmware.tar` 与 `updater.img`，使用同一 `config.yaml`。
- 输出：`firmware_packed.dat`，`265,366,704` 字节。
- SHA-256：与原 DAT 相同，`4be43aa29547648bf247b18271b7fffb027b745d20a885170ed83e70c88ac2a3`。
- 字节比较：完全一致，第一个差异为 `null`。
- 重打包 DAT 再次解包后与首次解包文件树完全一致。
- 证据：`repack-verification.json`、`repacked-tree-comparison.json`。

G2 结论：**通过**。未修改包的格式层可确定性重建；这仅证明离线打包，不代表相机会接受修改包，也不构成刷写授权。

## 2026-12-14：G3 初步字符串证据

- `nflasha3/av-cam.bin` 存在 `ExCodecEnc`、`McAvcEncSeqCtrl`、`Yuv422`、`VphUpdateYuvQfhdProcessor`、4K/1080P 码率和帧率表；未发现 `High 10`、`yuv420p10` 等真实编码格式。
- `nflasha15` 的 15 个 `ten_bit` 命中均为误报或无关符号：`High10Sec` 是拍摄菜单的“10 秒”命名，`10BitChecker` 是传输模式符号，`P010` 仅出现在 UI 图像资源 `.uxc`。
- 目前没有看到从录制配置到 10bit 编码格式的完整可达路径；仍需符号/交叉引用级确认，不能提前判定 H2 失败。
- 证据：`scan-nflasha3.json`、`scan-nflasha15.json`、`scan-avcam-codec.json`、`scan-scenario-codec.json`、`scan-avc-dsp.json`、`binary-probes.json`。

## 2026-12-14：Beaune 编解码器与全固件扫描

- 找到并固定 `beaune/firmware.bin`：2,953,492 字节，大端 MIPS32；文件偏移 `0x10c` 出现典型 `addiu sp,sp,-imm` 函数序言。`ipl.bin` 为 eSOL eBinder 加载器。
- Beaune 固件包含 `VideoEnc::InitVideoEnc1`、`VEncCodecAVC`、`VEncCodecMPEG2`、`venc_syntax_avc.cxx`、`venc_genpict.cxx`、`venc_bitassign.cxx`、`gop_ctrl.cxx`、`venc_rc` 等源码路径，确认是实际编码器而非 Android 播放库。
- Ghidra 12.2 + JDK 25 在私有项目中完成原厂固件分析，自动分析约 60 秒，识别约 4 万个函数。Ghidra 项目保存在 git-ignore 的私有目录，未修改固件。
- 对全部 `firmware.tar_unpacked` 的定向扫描结果：
  - `High10Sec`、`HIGH10SEC` 是拍摄菜单“10 秒”命名；
  - `10BitChecker`、`10Bit` 是传输/图像库符号；
  - `AVCProfileHigh10`、`H264ProfileHigh10` 只存在于 Android framework/stagefright 的通用 H.264 枚举，不代表 Beaune 编码器支持；
  - `P010/P210` 是 UI 资源、ICU 数据和裸分区中的偶然字节模式；
  - `av-cam`、`Beaune firmware` 没有可核实的 `High 10`、`yuv420p10` 或 10bit encoder profile 字符串。
- Beaune 中已定位到编码语法函数引用，例如 `venc_syntax.h` 被 `FUN_8012910c`、`FUN_801280b8`、`FUN_80127cf0`、`FUN_8013583c`、`FUN_80135a1c` 引用，`venc_genpict.cxx` 被 `FUN_8013c5c4` 引用；仍需继续确认 SPS/profile 字段的实际数值和可达性。
- 进一步定位 AVC 模块：`header_creator_avc.cxx` 的字符串被 `FUN_8013fcf4` 引用，`FUN_8013faf0` 调用该头生成路径；函数内可见 bitstream 拷贝、未使用位检查和多路 header 生成调用，但自动分析的部分函数边界/调用关系不确定，不能凭当前反编译直接断定 SPS 的 `profile_idc` 或位深。
- Ghidra 版本：12.2；当前要求 JDK 25，使用项目内 JDK 25 与自定义日志配置。原厂 Beaune 自动分析约 60 秒，项目仅保存在 `firmware/private/ghidra-projects`（git-ignore）。
- H1 证据：`av-cam` 包含 `VDF::VphUpdateYuvQfhdProcessor`、`UpdateYuvQfhdResize`、`UpdateYuvQfhdThroughResize`、4K/1080P 视频尺寸表和传感读模式相关字符串；但尚未建立从 S35 4K 读出到 1080P 输出的完整可控链。
- 证据：`scan-all-tenbit.json`、`scan-beaune.json`、`beaune-probes.json`、`binary-probes.json`、`ghidra-beaune3.tsv`、`firmware-inventory.json`。

G3 状态：**进行中**。H2 当前为“未找到正向证据，静态关卡未通过”，不能声明支持或绝对不支持；H1 已确认存在 QFHD/YUV 缩放处理器，但还缺传感器模式到输出模式的可达调用链。

G3 下一关：对 `FUN_8012910c`、`FUN_801280b8`、`FUN_80127cf0`、`FUN_8013583c`、`FUN_80135a1c`、`FUN_8013c5c4` 及其调用者做局部反编译，定位 SPS/profile 写入和 1080P/QFHD 输出配置。

## 2026-12-15：LCD 色彩校准工具与 A7 R II 显示 VPH 路径字符串

- 新增本地色彩校准工具 `tools/color_calibrate.py`：生成 24 色块 sRGB 图卡，支持对手持 LCD 照片或导出帧进行线性 RGB 3×3/仿射拟合，输出 CIEDE2000 指标、JSON 报告、`.cube` 3D LUT 和预览图；全程离线，不连接相机、不修改固件。
- 预生成图卡：`samples/target/color_target_1600x1200.png` 及布局元数据 `samples/target/color_target_1600x1200.json`（24 个已知 sRGB 色块 + 白色边框）。
- 测试：`tests/test_color_calibrate.py` 覆盖 CIEDE2000 参考对、sRGB 往返、图卡采样回读、白框自动检测、合成色偏矩阵恢复、3×3 模型、LUT 写出与端到端 CLI；当前完整测试 `15 passed`。合成色偏测试中拟合后平均 ΔE 明显下降，但这是合成数据验证，不是对真实 A7 R II LCD 的校准结论。
- 方向约定：工具拟合 `输入 → 目标`。`--input LCD照片 --target 导出帧` 得到 LCD→导出方向的候选校正；反向用于后期导出→LCD 的观感匹配 LUT。省略 `--target` 时以图卡名义 sRGB 值为目标。
- 目前尚未收到用户提供的真实 LCD 照片/导出帧对照及相机 LCD 设置，因此没有真实设备的校准结果；报告明确标注照片法为近似匹配，不能当作色度计级校准。
- A7 R II 自有 `av-cam.bin` 中扫描到显示 VPH 驱动相关字符串：`VdfDisplayVphDrvCall.cpp`、`VdfInputVphDrvCall.cpp`、`VphSetColorTemperatureCall`、`VphSetPanelBrightnessCall`、`VphSetPanelDepthCall`、`VphSetPanelOsdLuminanceCall`、`VphSetLineOutVbidCall`、`VphSetZebraCall`、`VphSetPeakingCall`、`VphSetTimeCodeCall`、`PanelSysvPrmGen`、`SCID_PANEL_SET_BRIGHTNESS`、`[PNL]` 回调日志、`[VPH]r0:%02X ... w0:%02X` 调试格式串。相关字面量引用扫描未找到直接指针/代码引用，证据保存为 `firmware/analysis/avcam-display-vph-refs.json`。
- A6400 示例的 `v5-tab7/mods/display_cal.c` VPH 地址仍是 CXD90045 / FW 2.00 专用；A7 R II（CXD90014 / FW 4.01）尚未定位 LCD 3×3 CCM 的 MMIO 偏移、定点格式或安全 RAM 补丁点，禁止套用跨型号地址。
- H1/H2 状态不变：H2 无正向证据、静态关卡未通过；H1 仅确认 QFHD/YUV 缩放相关代码，未建立完整可达链；未进行任何刷写或真机写入。

## 2026-12-15：计划修订（机内 LCD 插件、全画幅超采样、10bit 内录）

- 用户明确重新规划目标：优先开发 A7 R II 机内直接调节屏幕色彩状态的插件工具；同时研究真 10bit 内录，以及不开启 S35 的全画幅超采样 4K 或 1080P。新目标写入 `docs/requirements.md` 和 `docs/plan.md`；旧 S35 1080P 目标不再作为当前验收目标，相关 G3 静态证据保留。
- A7 R II 自身固件结构核查（离线，仅解包文件）：
  - `nflasha15_unpacked_unpacked/lib` 共 108 个 `.so`，包含 `libObj.so`（17,091,184 字节）、`libmpr.so`、`libInfraFsys.so`、`libScalarDaemon.so`、`libScalarDaemon` 相关库、`libInfraHdmi.so` 等。
  - `libObj.so` 含 `update_osd`、`VdfIf` 字符串及 `VdfCh::getPanelOut` 等显示相关符号；未在 `libObj.so` 中直接命中 `VphSetColorTemperature`、`ColorMatrix` 等字符串。
  - `nflasha16_unpacked_unpacked/framework/com.sony.scalar.hardware.avio.DisplayManager.jar` 存在（313 字节，框架存根）；配套 `libscalar_displaymanager_jni.so`（26,036 字节）与 `libscalar_displaymanager.so`（33,988 字节）暴露 `setScreenGainControlType`、`getSupportedScreenGainControlTypes`、`setSavingBatteryMode`、`setOSDOutput`、`switchDisplayOutputTo` 等接口，尚未看到色彩矩阵接口；需继续核实其 daemon 协议与权限。
  - `nflasha16` 为 Android 系统（`framework`、`etc/permissions` 等）；`nflasha15/bin` 存在 `android_console.sh`、`s_start_android.sh`。这为机内插件入口提供候选，但需要 4.01 实机只读核实。
- 公开资料线索（非本机实测证据）：OpenMemories 设备列表列出 ILCE-7RM2（CXD90014）支持 App 安装、updater shell 与 service shell；Sony-PMCA-RE 支持通过 PMCA 安装 Android 2.3.7 兼容自定义 APK（接受 debug/release 证书）；OpenMemories Tweak 可启用 telnet/adb 开发者 shell。上述信息只用于规划入口，未在任何相机上执行安装或连接。
- 公开资料对 A7 R II 视频模式的说法（待本机验证）：S35 4K 约 1500 万像素全像素读出降采样到 4K；全画幅 4K 使用全画幅区域但存在像素合并/非全像素读出；全画幅 4K 与 S35 4K 滚动快门测量值不同，论坛有 16-19ms 与 24-29ms 量级报告，不能直接作为本机结论。粗算全画幅 42.4MP 全像素 @30P 约 1.26 Gpix/s，约为 S35 15MP @30P 的 2.8 倍；全画幅 2×2 像素合并约 10.5MP，可能满足 24-30P 降采样到 1080P（F1 首选候选），需静态传感器模式表与实测确认。
- PCIEARIA A6400-Extra-Menu 架构参考（公开仓库）：属于 SD 部署 + 原生 RAM hook（如 `libObj.so::VdfIf::update_osd`）+ 原厂 MENU 第 7 分页，`display_cal.c` 直接写 CXD90045 VPH 后屏 3×3 CCM；这是 CXD90045/FW2.00 专用。可借鉴概念（RAM-only、只改显示、预设/还原、fail-closed），禁止复用地址/偏移/补丁。A7 R II 的入口、hook 点、寄存器布局仍必须从自身 CXD90014 固件与只读观测获得。
- 新增/修订 `docs/plan.md`、`docs/requirements.md`、`docs/risk-register.md`；当前状态仍为离线规划与静态分析，无新增相机写入、无应用安装、无刷写。

## 2026-12-15：W1-W4 离线工作包结果

### W1：C1 插件入口与显示控制面静态核查

- 确认 A7 R II 自身 `nflasha15` 存在 `libObj.so`、`libmpr.so`、`libInfraFsys.so`、`libScalarDaemon.so` 等原生库；`av-cam.bin` 中含显示 VPH 相关日志字符串 `VphSetColorTemperatureCall`、`VphSetPanelBrightnessCall`、`VphSetPanelDepthCall`、`VphSetPanelOsdLuminanceCall`、`VphSetLineOutVbidCall`、`VdfDisplayVphDrvCall.cpp` 等（之前已记录）。
- 分析 A7 R II Android 侧 `libscalar_displaymanager.so` / `libscalar_displaymanager_jni.so` 与 `com.sony.scalar.hardware.avio.DisplayManager`：官方接口仅包含 `switchDisplayOutputTo`、`controlGraphicsOutput`、`getDisplayedVideoRect`、OSD 事件、`setSavingBatteryMode`、`setScreenGainControlType` / `getSupportedScreenGainControlTypes`、`setOSDOutput`、`enableQfhdFormatOutput`、TC/UB 显示、方向监听等；字符串中未出现色温、gamma、色彩矩阵或 CCM 接口。设备 ID 常量仅 `DEVICE_ID_PANEL`、`DEVICE_ID_FINDER`、`DEVICE_ID_HDMI`、`DEVICE_ID_ALL` 等。结论：纯官方 PMCA API 不足以直接调 LCD 3×3 CCM；C1 需走自身原生显示/VPH 路径（PMCA 应用仅作 UI/入口/辅助），具体 VPH 命令或寄存器仍待定位。
- 用户已确认：接受可卸载 PMCA 自定义应用作为入口；只调后屏 LCD；优先 F1 并对 F2 做静态判定；H2 若确认硬限制 8bit 可冻结。

### W2：F1/F2 静态线索

- A7 R II `av-cam.bin` 中确认 VDF/VPH 缩放链相关字符串：`VDF::VdfInputCmdUpdateYuvPin::UpdateYuvQfhdResize`、`UpdateYuvQfhdThroughResize`、`N3VDF30VdfPath4KThroughResizeTransferE`、`VphUpdateYuvQfhdProcessor`、`set_vph_input_info_qfhd`、`vph_update_yuv_prm_gen`、`VphUpdateYuvCall` 等，位于文件偏移约 `0x84d6a4-0x84fd70` 区间。
- 传感器/读出相关字符串包括 `ImagerCommon::GetCISIFSyncCodeRequest`、`ImagerCommon::SetCISIFRequest`、`GetPrelightImagerDriveMode`、`capture_crop_type Invalid/Unknown`、`getDriveModeSizeRatio`、`GetImagerDriveMode`、`LiroSeq ParamCheckErr [e_apsc_mode]`、`[PBX] read_mode_coding`、`[CAP] readmode` 等；说明固件存在传感器驱动模式/裁切/读出参数处理，但尚未提取出完整的全画幅/S35 传感器模式表、像素合并/行跳采标志和 VPH 缩放输入输出限制。
- 现有 `scan-avcam-sampling.json` 中的 `deep_color` 命中均为镜头/色彩外观参数 `ColorDepthRed/Green/...` 或 UI 参数名，不是位深管线；`oversampling` 命中数为 0（因为字符串未使用该词）。
- F1 首选候选（全画幅 4K 读出→1080P 缩放）与 F2 候选仍需从传感器模式表与 VPH/ISP 路由配置确认；尚未做任何模式修改或真机采集。

### W3：H2 10bit 静态分析（重要修正）

- 发现之前 Beaune Ghidra 原始加载存在 `+0x100` 地址偏移：`firmware.bin` 头部从 `0x10` 起有加载段表，段 0 文件范围 `0x100..0x208960` 映射到运行地址 `0x80000000..0x80208860`（`VA = 0x80000000 + file_offset - 0x100`）。已用 Capstone 按正确映射验证 `jal 0x801c0158` 对应文件 `0x1c0258` 的真实函数序言。后续 Ghidra 应用 base `0x7fffff00` 或按段表还原。证据与细节见 `firmware/analysis/beaune-sps-profile-notes.md`；旧的 `BeauneA` 项目地址和部分反编译结论需以此修正。
- 在修正映射下定位到 SPS 写入函数（运行地址 `0x8013d5e4`）和 PPS 写入函数（`0x8013dae4`）：
  - SPS 函数写 NAL type 7，读取配置 `config+8` 的 `profile_idc`，并检查 `0x64/0x6e/0x7a/0xf4`（High/High10/High422/High444）；命中高 profile 时从 `config+0xc` 位域写入 `chroma_format_idc`、可选 `separate_colour_plane_flag`、`bit_depth_luma_minus8`（3 位，来自 bit25-27）、`bit_depth_chroma_minus8`（3 位，来自 bit22-24）、1bit bypass/qpprime 位和 scaling matrix 存在位及 8 组 scaling list。
  - PPS 函数写 NAL type 8，并在高 profile 下写扩展位与 scaling list 存在位。
- 结论修正：Beaune 的 AVC 语法层并非硬编码 8bit，存在可写出 High10/High422/High444 SPS 语法字段的代码路径；因此 **不能按“静态确认编码器硬限制 8bit”冻结 H2**。但目前仍无正向可达证据：未找到 A7 R II 主机侧把 `profile_idc=110` 与 `bit_depth_luma_minus8>0` 传入该配置结构的路径，也未确认编码核心/输入像素格式接受 10bit；现有导出样本均为 8bit 4:2:0 High。H2 仍处于静态关卡未通过状态，不进入 RAM 试验；下一步需追踪 `config+8/config+0xc` 的来源和编码输入格式。
- 更新 `firmware/analysis/beaune-sps-profile-notes.md`、`docs/spare-readonly-checklist.md`；本轮仍为离线分析，无相机连接、无安装、无写入。

## 2026-12-15（续）：W1/W2 深入静态分析

### W1：av-cam 显示 VDF 命令与 Thumb-2 镜像分析

- 确认 `av-cam.bin` 线性加载基准为 `0x43541000`（头部函数指针表 `0x43541044` 对应文件偏移 `0x44`，文件 `0x8e0` 字面量 `0x43541058` 与头部一致）；代码主体为 Thumb-2（函数指针带最低位 1），需按 Thumb 反汇编并采用正确 base。详细记录见 `firmware/analysis/a7r2-display-vdf-notes.md`。
- 通过 RTTI/typeinfo/vtable 定位 A7 R II 自身显示命令类和命令 ID：
  - `VdfDisplayCmdSetPanelColor`：vtable 方法表文件 `0xc53760`；命令 ID 方法 `0x43b68608` 输出 `0x2001`/`0x0104`；校验 `0x43b68618` 要求 param[0]∈1..3、param[1]∈0..15；执行 `0x436c951c` 调显示对象虚函数 `+0x654`，按 param[0] 分派到 `+0x550`/`+0x558`，参数为查表后的 param[1]。
  - `VdfDisplayCmdSetPanelColorTemperature`：vtable 文件 `0xc53780`；命令 ID 方法 `0x43b68648` 输出 `0x2001`/`0x0117`；校验 `0x43b68670` 要求 param[0] bit1 置位、param[1]≤0x0f；执行 `0x436c9584` 最终调用显示对象虚函数 `+0x538`，入参为 param[1]（0..15 索引）。
  - `VdfDisplayCmdSetMonitorLut`：vtable 文件 `0xc536e0`；命令 ID `0x2001`/`0x011d`；校验 param[0]≤2；执行路径经 `0x436c9380` 返回表项（文件 `0x717698` 附近 1→1、2→2、其余 0）。
  - 另确认 RTTI 中存在 `VdfDisplayCmdSetPanelOut`、`SetPanelBrightness`、`SetPanelBrightnessSlope`、`SetOutputColorimetryPolicy`、`GetPanelColor`、`SetOsdAlpha` 等显示命令类。
- 结论：C1 有新的可行候选——优先通过 A7 R II 自身已有 VDF 显示命令/对象接口调色，而非盲写 VPH MMIO。当前缺口：显示对象虚函数偏移 `+0x538`/`+0x550`/`+0x558` 尚未绑定到具体实现类，还未落到 VPH 寄存器/命令；`av-cam.bin` 与 `libObj.so`/PMCA 应用的进程边界和可达 IPC 路径仍需确认。仍无真机写入。

### W2：IMX251 传感器与模式表定位

- 在 `av-cam.bin` RTTI 中确认传感器为 **IMX251**：`Camera::Imager::IMX251::C_ImagerCtrl_IMX251`、`Camera::Imager::ImagerDrvParam_IMX251`、`Camera::Imager::ImagerCtrlBase`。typeinfo/vtable：`C_ImagerCtrl_IMX251` typeinfo 文件 `0xc796d4`、vtable 引用 `0xc56b8c`；`ImagerDrvParam_IMX251` typeinfo `0xc7b53c`、vtable 引用 `0xc56c64`；`ImagerCtrlBase` typeinfo `0xc7b570`、vtable `0xc56c9c`。
- 定位到宽高数据表：文件 `0x788f10` 起为 uint16 宽高对，首项 `7952×5304`（全画幅 42.4MP 尺寸），随后包含 3840×2160、1920×1080、1440×1080、1616×1080、1088×1080、960×540 等多种尺寸；`0x714e80-0x718c00` 区间有多组含 `3840×2160`/`1920×1080` 的 32bit 模式结构。引用 IMX251 相关数据的指针集中在文件 `0xc8f6c0-0xc92xxx` 等位置。
- 结论：已定位传感器身份与候选尺寸/模式表，但尚未解析每项的读出方式（全像素/2×2 合并/行跳采）、裁切（全画幅/S35）、帧率及 VPH 缩放输入输出限制；F1/F2 仍无可行性结论。详细记录见 `firmware/analysis/a7r2-imx251-notes.md`。
- 本轮仍全部为离线分析：无相机连接、无应用安装、无任何真机写入或刷写。

### W1 进一步：SubsystemAccessor 显示参数写入链

- 扫描 av-cam 长 vtable 找到两个 714 项大接口 vtable（文件 `0xc50f78` 与 `0xc51aa8`，地址点 `0x44191f78`/`0x44192aa8`），对应 `VDF::SubsystemAccessor`（typeinfo 文件 `0xc734a4`）与 `VDF::SubsystemAccessorIf`（`0xc73498`）。显示命令执行方法中的对象虚函数偏移均解析到同一实现组：
  - `+0x8b4` → `0x43b615dc`：返回内嵌访问器指针 `this+4`；
  - `+0x538` → `0x43b5fd24`：写 `accessor+0x1000+0x27`（对象 `+0x102b`）← `param[1]`（SetPanelColorTemperature 色温索引）；
  - `+0x550` → `0x43b5fda2`：写 `accessor+0x1000+0x25`（对象 `+0x1029`）← `param[1]`；
  - `+0x558` → `0x43b5fdcc`：写 `accessor+0x1000+0x26`（对象 `+0x102a`）← `param[1]`；
  - `+0x654` → `0x43b60916`：按参数 first-byte 的 bit0/bit1 写对象 `+0x1338..0x133b`（存在标志/值）；
  - `+0x65c` → `0x43b60966`：按参数 first-byte 的 bit0/bit1/bit3 写对象 `+0x133c..0x1341`（存在标志/值）；SetPanelColorTemperature 校验要求 bit1 置位，故对应写 `+0x133e=1`、`+0x133f=param[1]`。
- 结论：已把 VDF 显示颜色/色温命令追踪到对象内嵌显示参数块的具体字段偏移，但尚未追踪到 VPH 寄存器/MMIO；下一步需要在 av-cam 的显示更新/PanelOut 路径中查找读取这些字段并生成 VPH 命令的代码，并确认参数值 0..15 与 LCD/EVF 语义。仍无任何真机写入。
- 进一步完成 SubsystemAccessor 字段 getter/setter 映射：字段 `+0x102b` 对应 getter vtable `0x534`（`0x43b5fd10`）/ setter `0x538`（`0x43b5fd24`）；`+0x1029`/`+0x102a` 对应 getter `0x54c`/`0x554` 与 setter `0x550`/`0x558`；`+0x102c` 对应 getter `0x55c`/setter `0x560`；另有 `+0x1025..0x1028` 一组 getter/setter。
- 初步消费路径：函数 `0x436cb5e0` 按 selector 读取 getter `+0x54c`/`+0x554`（字段 `+0x1029`/`+0x102a`），用 identity 表（文件 `0x717734`）转换后组装栈上结构并调用 `0x436b6648`；`0x436bce..` 区域存在读取 getter `+0x55c`（字段 `+0x102c`）的分派代码。尚未定位最终 VPH 写入；证据细节见 `firmware/analysis/a7r2-display-vdf-notes.md`。
## 2026-12-16：范围调整（废弃 C1，F1 超采样 1080P 为唯一优先）
- 用户明确决定：放弃 LCD 屏幕色彩插件（C1）相关计划；全力推进机内超采样 1080P（F1）；入口优先使用 RAM hook 官方原生菜单，并尝试重写/替换底层视频管线；若原生菜单 hook 不可行，保留可卸载 PMCA 应用 + RAM-only helper 备选。
- 同步更新 `docs/requirements.md`、`docs/plan.md`、`docs/risk-register.md`（新增 R17-R19）、`docs/spare-readonly-checklist.md`；F2/H2 冻结；C1 静态笔记和 `tools/color_calibrate.py` 保留为历史/测量参考，不再作为当前目标。
- 四段私有样本离线复析（仅读取，临时帧已清理）：
  - `C0006.MP4`/`C0007.MP4` 为同一较窄视场（S35 4K 3840×2160、S35 1080P 1920×1080），`C0008.MP4`/`C0009.MP4` 为同一较宽视场（全画幅 4K/1080P）；均 H.264 High 8bit 4:2:0 @29.97p，4K 约 90-93Mbps，1080P 约 49Mbps。元数据报告见 `samples/reports/b1-b4-probe.json`。
  - 同视场对比：原生 1080P（S35 LapVar≈237、全画幅≈243）明显软于对应 4K 下采样到 1080P 参考（≈638/≈502），高频能量低数倍；大致相当于参考加 1.3–2.5px 等效模糊。初步结论：原生 1080P 未表现出高分辨率超采样；无法仅凭该非受控场景区分行跳采/像素合并/强低通。
  - S35 4K 缩至与全画幅 4K 中心区域同尺度（裁切倍率实测约 1.55×）后，梯度/LapVar 明显高于全画幅 4K（LapVar≈0.0037 对≈0.0019，约 2×），与 S35 高像素读出降采样一致；全画幅 4K 细节低于 S35 4K 但远好于原生 1080P。
  - 局限：拍摄目标为普通纸面文字，非分辨率卡/斜边/滚动快门受控测试；严格验收需补拍受控基线。
- 本轮未继续 C1/F2/H2 静态工作，未连接相机、未安装应用、未执行任何 RAM/flash 写入；下一步仅推进 F1 离线静态与 RAM hook 设计。

## 2026-12-17：F1 离线静态进展（Ghidra 反编译 + IMX251/VDF 链路）

- 离线建立并完成 `av-cam.bin` 的 Ghidra 自动分析工程（原始二进制线性加载 base `0x43541000`，ARM:LE:32:v7；私有目录 `firmware/private/ghidra-projects/Avcam.rep`），抽查反编译结果与 Capstone 反汇编一致；过程未连接相机、未安装应用、未执行 RAM/flash 写入。
- IMX251 模式映射：
  - 确认 `C_ImagerCtrl_IMX251::SetMode`（`0x43716afc`）将 `IMAGER_DRIVEMODE` 值通过 `0x43b8b8f2` 在 `0x441baafc` 的 41 项表中查找为驱动参数索引；该路径接受 `1..0x66`，拒绝 `0x67..0x6f`。
  - 41 项表完整值：`01 12 08 03 0b 37 4e 0a 05 18 10 1a 07 19 46 13 1f 0f 66 30 3f 58 31 35 38 4f 36 32 34 33 59 4c 4d 2f 09 68 69 6c 6d 6a 6e`；`0x43c8e36c + index*0x48` 的字段 `+0x3c` 在 `0x0b/0x37/0x4e` 为 5304（全画幅高度），在 `0x35/0x38/0x4f` 为 3448（与 S35 约 1.54× 裁切一致），`0x6a/0x6e` 的 `+0x1c/+0x3c` 为 5168/3448（S35 尺寸）。
  - 高层 crop/silent 选择路径及 `0x0b→0x37/0x35→0x38/0x4e→0x50/0x4f→0x51` 升级逻辑已反编译记录；但电影路径使用 `0x67..0x6f` 类代码，与 `IMX251::SetMode` 拒绝区间冲突，录像时实际下发的传感器驱动模式仍未闭合。
- VDF/VPH：
  - `0x43c55e98` 起 9 项步长 `0x14` 表把 key 9/0xa/0xb 映射到 3840×2160、0xf 映射到 1920×1080、0x11 映射到 1280×720；随后 `0x43c55f50` 另有 9 项同尺寸表。
  - 定位到 `VdfInputCmdUpdateYuvPin::UpdateYuvQfhdResize`（`0x436d3e04`）/`UpdateYuvQfhdThroughResize`（`0x436d51d8`）/`UpdateYuvResize`（`0x436d4384`）、`VphUpdateYuvQfhdProcessor`（vtable `0x44195878`）、`VdfPath4KResizeTransfer`/`VdfPath4KThroughResizeTransfer`（vtable `0x44195098`/`0x441950b0`）等类与方法。相关路径日志含 `HDMI_FORMAT_QFHD`，其是否服务编码器输入仍需继续追踪。
  - 编码器侧定位到按 `(0x45e,0x455,0x43a)` 查 0x38 字节参数项的 `0x4362e5bc`，但尚未与 VDF 输出/传感器模式打通。
- 阶段结论：F0-A/相关静态工作有上述正向证据，但“录像设置→实际 IMX251 驱动模式”和“VDF QFHD→1080P 编码器输入”两条链路尚未闭合，**G-static 仍未通过**；不进入真机写入。详细地址、表与限制见 `firmware/analysis/a7r2-video-pipeline-notes.md`，更新 `firmware/analysis/a7r2-imx251-notes.md`。
- 补充（同日继续离线静态）：
  - 通过全二进制 BL 扫描 + Ghidra 反编译确认 `C_Imager::SetMode`（`0x43714738`）直接调用点仅 4 类：`FUN_43881694` 内、`FUN_43bd2e48` 操作 case 1（直接用当前 `+0x4e0`）、`FUN_43bd49a0` case 1/3/5（用 `FUN_4388c8f8(+0x724)` 返回的 `0x0a/0x36/0x1e`）、优先级函数 `0x437fd69c`（固定 `0x441c749c` 参数首字段 `0x11`，在 `C_ImagerCtrl_IMX251::SetMode` 中走特殊分支后查表失败）。
  - 录像分发器 `FUN_43bb6dce` case 0 传给 `FUN_43881694` 的旗标为 `0x104/0x106/0x114`（可 `|0x40`），均无 bit0；其临时改写出的 `0x67..0x6f` 由 `FUN_4388c738` 生成并在调用后从 `+0x4e0/+0x718` 恢复，故该路径不直接下发 `SetMode`。`FUN_43881694` 内部 `SetMode` 仍受 `(*param_2 & 1)` 与 `FUN_43718e28()==3`/`+0x720==3` 门控。
  - `FUN_43718e28()` 读取全局 `0x4400c898`（1→3；0x31..0x37/0xbc/0xee/0xef/0xfd..0xff→1；0xbb→2；其余 0）；Ghidra 引用仅见两处读取（`0x43718e2c`/`0x43718e70`），无直接写入引用，写入者与触发状态未闭合。
  - 模式分类助手与描述表对比补齐：`0x43bb9990` 真集 `{0x37,0x38,0x50,0x51,0x6b..0x6e}`；`0x43bb99ac` 真集 `{0x35,0x36,0x38,0x4f,0x51,0x6a,0x6e}`；`0x0b` 与 `0x37` 仅 AB_A 表首 u16（4 vs 0）不同，`0x35` 与 `0x38` 六表完全一致。细节见 `firmware/analysis/a7r2-video-pipeline-notes.md` 第 7 节与 `a7r2-imx251-notes.md`。
  - 原生菜单 RAM hook 预研：定位 `libObj.so` 的 `CmnViewMenuData` 菜单框架方法（导出地址 0x1369d5..0x138f..，无基址），`viewUnified2.so` 导入 `cmnViewSettingNodeRootMovieRecordingSetting`/`MovieFileFormat` 等节点名，以及 `CautionConfig.so` 中 `CmnViewSettingNodeMovieRecordingSetting`/`MovieFileFormat`/`MovieExpoMode` 的构造函数与 `_getSubNode`（后者按 `BackupManager::Bkup_Read` 字节选择 `cmnViewSettingPropertyListMovie*` 属性表；共 153 个属性表符号）。候选 hook 点为 `_getSubNode`/属性表指针替换；属性表编码、节点消费方和运行时基址未闭合，未实施任何 hook。详见 `firmware/analysis/a7r2-native-menu-hook-notes.md`。
  - 其他新增私有反编译文件：`firmware/private/decomp-followup.c`、`decomp-next.c`、`decomp-cfgmenu.c`；Ghidra 工程 `firmware/private/ghidra-projects/CautionCfg2.rep`（镜像基址 0x10000）。本轮仍无相机连接、无安装、无 RAM/flash 写入，**G-static 维持 NO-GO**。
- 同日进一步离线静态（原生菜单结构）：
  - 确认 `CautionConfig.so` 中 `CmnViewSettingNode` 基类（`0x21e425` 构造）为 40 字节对象：`+0` vptr、`+4` 子节点指针数组、`+8` 子节点数、`+0xc` `CmnViewSettingProperties*`；基类 vtable 方法（`getSubNode` `0x21e113`、`init` `0x21e172`、`getSubNode`/属性 getter 等）已解析。
  - `CmnViewSettingProperties` 为 8 字节（`_settingProperty*` + 数量）；`_settingProperty` 每项 12 字节（`+0 id`、`+4` 标志/类型、`+8 value`，按 id 升序，二分查找）。解码 `MovieFileFormatXAVCS_4K`/`XAVCS_HD`/`MovieRecordingSettingTwoFour_p_100M`/`TwoFour_p_60M` 等属性表：`id0` 为文本资源 ID（`0x0204f93c` → uxc `0x1e04f93c` = “XAVC S 4K”），`id6` 为帮助文本，`id0xf/0x10` 为逐项递增的设置值编码（XAVCS 4K=5、HD=4、24p100M=0x11、24p60M=0x10 等）。
  - 每个菜单项是 `.bss` 40 字节全局对象（如 `cmnViewSettingNodeMovieRecordingSettingTwoFour_p_100M`），由启动函数 `_INIT_3`（ELF `0x22adb0`）通过 `CmnViewSettingNode` 构造并绑定静态 `CmnViewSettingProperties`，同时用 `__aeabi_atexit` 注册析构。
  - `CmnViewSettingNodeMovieRecordingSetting::_getSubNode` 按 `BackupManager::Bkup_Read` 字节选择 `.data` 中的子节点指针数组：`cmnViewSettingNodesMovieRecordingSettingDefault`（`0x354d04`，38 项）、`Type01`（12）、`Type02`（8）等；`MovieFileFormatDefault`（`0x341ad4`，29 项），元素由 `R_ARM_ABS32` 重定位指向具体节点对象。候选 RAM hook 设计：替换 `_getSubNode` 返回的 `this+4/this+8` 为 RAM 克隆数组+自定义节点，再由 view/model 层拦截选择值；事件消费与文本注入尚未定位，未实施 hook。
  - 新增私有反编译 `firmware/private/decomp-cfgbase.c`、引用文件 `cfg-refs.txt`；仍无相机连接、无安装、无 RAM/flash 写入，**G-static 维持 NO-GO**。
- 用户新提供 4 段视频（`samples/private/C0010.MP4`…`C0013.MP4`，2026-12-17），已离线探测与配对分析（报告 `samples/reports/c0010-c0013-probe.json`、`samples/reports/c0010-c0013-analysis.json`）：
  - 均为 H.264 High、yuv420p、30000/1001 fps；`C0010` 3840×2160（300f/10.01s，~95.2Mbps）、`C0011` 1920×1080（315f/10.51s，~48.3Mbps）、`C0012` 3840×2160（240f/8.0s，~103.2Mbps）、`C0013` 1920×1080（375f/12.51s，~48.2Mbps）。
  - 通过中心梯度相位相关搜索尺度：`C0010↔C0011` 相对倍率 1.000；`C0012↔C0013` 相对倍率 1.005；两组之间约 1.54–1.56×。结合 S35/FF 约 1.55× 裁剪关系，判定配对为：`C0010`=S35 4K、`C0011`=S35 1080P、`C0012`=FF 4K、`C0013`=FF 1080P（假定同组使用同一镜头/机位，画面确认为同一桌面 CHAGEE 纸袋目标）。
  - 整段 2 fps 归一化到 1920×1080 灰度逐帧统计（4K 用 Lanczos 缩放作参考，中心 ROI 1600×864）：LapVar 中位数 S35 4Kdown=593.2 vs native1080=378.8（0.64×），FF 4Kdown=305.6 vs native1080=211.3（0.69×）；高频能量占比（FFT r>0.25）中位数 S35 0.05 vs 0.03、FF 0.06 vs 0.04。原生 1080P 在两组中均明显软于 4K 下采样参考；与旧样本 C0006-C0009 同算法复算方向一致（旧 S35 4Kdown/nat LapVar≈337.6/126.7，FF≈246.3/120.4）。
  - 局限：新片段为手持/移动拍摄，存在构图漂移、对焦/运动模糊波动（例如 C0012 前段偏软）；未使用分辨率卡/斜边/滚动快门受控目标，因此为方向性基线证据，不替代严格验收；但四段新样本与旧样本一致，进一步支持“原厂原生 1080P 未启用高分辨率超采样读出/缩放”的初步判断。相关抽帧/临时对比图位于私有目录 `samples/private/frames/`。
- 同日继续 F1 离线静态（视频基线 + VDF 分发）：
  - 新样本 C0010–C0013 分析与配对见上条（S35/FF 四模式，4K 下采样显著高于原生 1080P 的高频细节；受控拍摄限制已记录）。
  - 解析 `VdfInputCmdUpdateYuvPin` vtable `0x44194fe0`：slot `+0x18=0x436d33bc`、slot `+0x1c=0x436d639c` 为格式分发入口；按 `(vtable+0x54)&0xf0` 选择 `0x10/0x50→0x436d3c14`、`0x20→UpdateYuvThrough`、`0x30→UpdateYuvResize`、`0x60→UpdateYuvQfhdResize(0x436d3e04)`、`0x70→UpdateYuvQfhdThroughResize(0x436d51d8)`。四个 UpdateYuv* 方法的唯一直接调用者均是该分发函数。
  - 反编译 `VphUpdateYuvQfhdProcessor::0x436dcfc0`：初始化 `+0x2a8..+0x2b2` 为 `0x0b40/0x0870`（特定条件下改为 `0x0280/0x01e0`），并初始化一批状态字段；`0x436dcea0` 因 Ghidra `ContextChangeException` 未反编译。输出是显示还是编码器输入仍未确认。
  - 新增私有反编译文件 `firmware/private/decomp-vdfdispatch.c`、`decomp-vdfcmd.c`；未连接相机、未执行任何写入；**G-static 维持 NO-GO**。
- 同日继续静态分析 YC→ADF 路由：
  - 通过 RTTI/mangled 名反查到 `VdfToAdfYcDataSender(Impl)`、`VefToAdfYcDataSender(Impl)`、`tcub::pin::YcDataSendProcessor`/`YcDataCopyProcessor` 的 typeinfo 与多继承 vtable（`0x441944d8`/`0x441944f0`/`0x44196aa0`/`0x44191178`/`0x44191128` 等），并反编译/抽查了部分实现入口（`0x436c8628`、`0x436ecad4` 等）。这些类表明 YC 数据可能经 VDF/VEF→ADF 发送，但尚未证明 QFHD resize 输出去往编码器；`VdfInputCmdUpdateYuvPin` 方法名中的 Panel/Line 语义反而提示部分路径服务于显示/线输出。
  - 新增私有反编译 `firmware/private/decomp-adf.c`、`decomp-vdfcmd.c`、`decomp-vdfdispatch.c`、`decomp-vphpick.c`；未连接相机、未写入；**G-static 保持 NO-GO**。
- 同日继续离线静态（编码器 YC 输入接口 + 虚拟录像模式）：
  - 修正寻址认识：`av-cam.bin` 的相关日志/函数名采用 PC 相对 literal + `add rX,pc`，Ghidra 未为这些区域建函数/引用，改用 Capstone 模式扫描后定位到编码器 YC 输入实现入口：`McAvcEncVfm::SetYcPinData`（`0x435fd350`，无直接 BL/指针引用，疑经回调接口调用）、`McAvcEncVfm::ReleaseYcData`（`0x435fd22c`，Ghidra 49 处调用者，遍布编码器状态函数）、`McVioCtrlEnc::SetYcPinInfo`（`0x436396e0`，唯一调用者 `0x4363a1ba`，位于 vtable `0x44186638` 的虚方法 `0x4363a140` 内）。`SetYcPinInfo` 从 `McAvcYcData` 经 `0x43af46de`(20B)/`0x43af4666`(56B)/`0x43c06620`(16B) 取时间/状态/尺寸信息写入 `this+0x280..0x290`。另定位 `McAvcCtrlIf::SendYcPin` 日志引用（`0x435d92fe/9382/9506`）。
  - 编码器 VIO 日志族确认 `[MCVIOCTRLE][ERR]inputWidth/inputHeight`、`[MCYCINFACC]…no available YC`、`[MCYCPNCTRL]…send pin`、`[MC->VIO]VIO_VIN_*`/`VIO_VOUT_*` 及 `McDataTransMsgSender::SendDataFlowMsg` 模板类型；仍未与 VDF/VPH QFHD resize/ADF sender 直接对接。
  - 解析 `FUN_43881694`：`*param_2&1` 时经 `FUN_437fd66c` 构造参数并可能 SetMode；`*param_2&4` 时调用 `FUN_43b8b2f0(imager,+0x4e0)`，即 imager vtable `+0xa8`=`0x437149fc`。该函数仅处理 `0x67..0x6f`，在 6 项表 `0x441bac44`（内容 `[0x68,0x69,0x6c,0x6d,0x6a,0x6e]`）中查得 idx 后调用 `0x437179d0`；后者使用 6×0x1c 记录表 `0x43c8f430`（0x68/0x69/0x6a：class=2,flags=0x01000101；0x6c/0x6d/0x6e：class=3,flags=0x01000102；末字 0x3f）。`SetMode` 条件明确排除 `0x67..0x6f`（`FUN_43b8b914(mode)=(mode-0x67)<9`），故这 6 个 41 表内模式只能经 `+0xa8` 虚拟路径应用。
  - 录像分发器 `FUN_43bb6dce` 的 pass 数 `+0x538d` 来自 `FUN_43ba0572(+0x718=FUN_43ba066a(+0x4e0), +0x56f4==3)`（`FUN_438c1514` 模式→id 映射 + `FUN_43b88004/FUN_4370d3e4` 查表取 `+0x2c` u16；pass 数值表未逐一解码）。按 pass 数设置 `+0x720=4/5/6` 后由 `FUN_4388c738` 转虚拟码：单 pass(op=4) 全画幅→0x67/0x6b/0x6f（不在 6 项表→`+0xa8` 无操作），S35→0x6a/0x6e（在表）；多 pass(op=5/6) 全画幅/S35 依 `9990` 分组得 0x68/0x69 或 0x6c/0x6d。该“单 pass 不应用虚拟模式参数、多 pass 才应用”的差异与“1080P 单 pass 低阶读出 / 4K 多 pass 高阶读出”假设一致，但与实际录像格式/分辨率的对应尚未证明。
  - 补全 `FUN_4388c844`/`FUN_4388c7dc`/`FUN_4388c628`/`FUN_4388c6f0`/`FUN_4388c738` 细节：`+0x4e0` 源选择常量、`+0x1f0∈{0,3,0x1b,0x1c}` 等门控；SetMode 成功路径对 `{0x0b,0x37,0x4e,0x35,0x38,0x4f}` 应用 15 项 `{u8* field; u8 valA; u8 valB}` 覆写表（`0x441baa7c`，选择逻辑依赖 `0x43f05500+0x74` 字节）；全二进制 STR `0x4e0` 的 17 处写入点已分类。
  - G-static 仍 **NO-GO**；未连接相机、未安装、未做任何 RAM/flash 写入。详见 `firmware/analysis/a7r2-video-pipeline-notes.md` 第 10 节与新增私有反编译 `firmware/private/decomp-yc-enc.c`、`decomp-moviesel.c`、`decomp-81694.c`、`decomp-imager-api.c`。

## 2026-12-18：ADB 只读边界 + 虚拟模式寄存器落点

- 用户已在备用机通过 PMCA/OpenMemories-Tweak 启用 ADB（`10.202.57.105:5555`，adb devices 为 device；`id` 为 uid=2000(shell)）。本轮仅只读侦察并离线静态，未做任何写入。
  - `ps`：PID 153 `im.elf`（root，VSIZE 531424 KB，RSS 50992 KB）为原生录像/成像进程；PID 1 `launch_shell.elf`、PID 142 `bootin.elf`、PID 155 `/bin/ash --login` 为 root；`libadbd.so` 以 shell uid 运行。
  - `cat /proc/153/maps`、`ls /proc/155/fd`、`ls /proc/1/root/usr/bin` 均 Permission denied；`/proc/153/status` 可读。shell 命名空间下 `/usr`、`/setting`、`/tmp`、`/log` 不存在（`/proc/mounts` 显示这些分区挂在 init 命名空间）；`/dev/block/*` 均 root 0600；`/proc/net/tcp` 仅 5555 监听（uid 2000），无 telnet；`/dev/tty` 为 666、`/dev/console` 与 `/dev/ttyAM0` 为 root 0600。
  - 结论：当前 Tweak ADB 不能读/写 `im.elf` 内存或原生模块/日志；未做提权尝试，不写 `/data`、`/setting` 等任何位置。只读采集保存在 `firmware/private/adb/`（ps.txt、maps-153.txt、fs-list.txt）。
- 静态继续（Ghidra headless 经 subst ASCII 盘符成功运行）：
  - 解析 `0x437149fc`（imager vtable `+0xa8`）→ 6 项表 `0x441bac44=[0x68,0x69,0x6c,0x6d,0x6a,0x6e]` → `0x437179d0(this+0x1c, idx, this[0x2fc])`；记录表 `0x43c8f430` 的 6×0x1c 项为 class2（0x68/0x69/0x6a）或 class3（0x6c/0x6d/0x6e），`+0x18=0x3f`、`+0x14=0`。
  - 解出寄存器级落点：class2 写 `0xf3123300` 块（setter `0x4371b7cc` 等）与 `*(u32*)0xf3123000=2`；class3 写 `0xf3123200` 块（setter `0x4371b9b8` 等）与 `0xf3123000=1`；`0x43b8ba5c` 通过 `0x4371c0d8` 写 `0xf292b008` 并在 `0xf292b008`/`0xf292b004` 写 `0x10000`。class 0/1/4/5 对应 `0xf3122300/0xf3122200/0xfc0a3100/0xfc0a4100`。
  - `0x4388c738` 组合：9990/99ac 组合给出 op4/op5/op6 → 0x67/6a/6b/6e、0x68、0x69、0x6c、0x6d；FF 基码 0x0b/0x4e（2-pass）→0x68→0x69（class2），升级码 0x37/0x50→0x6c→0x6d（class3）；S35 0x35/0x4f→0x6a（class2），升级 0x38/0x51→0x6e（class3）。修正 `0x4388c628` 升级门控反编译极性（需 `*(0x441fc930)+0x38)==1 || (+0x78&0x40)!=0`、`+0x4ed8!=0 || +0x3c!=0` 等）。若升级与 4K/1080P 相关，虚拟寄存器块会从 class2(0xf3123300) 变 class3(0xf3123200)，尚待证实。
  - 编码器输出尺寸线索：`0x435f4e5c`/`0x435f6768` 中在特定 stream 条件下将尺寸覆写为 0x780×0x438（1920×1080）；条件常量/字段语义未闭合。新增私有反编译 `decomp-vmode*.c`、`decomp-encfmt.c`、`decomp-outsize.c`、`decomp-recsize.c`、`decomp-mcmsg.c`（部分）及只读辅助 `dumpcode.py`、`findrefs.py`。
  - G-static 维持 **NO-GO**；全部为离线/只读，无 RAM/flash 写入。详见 `firmware/analysis/a7r2-video-pipeline-notes.md` 第 11 节、`a7r2-imx251-notes.md` 与 `docs/plan.md`。

