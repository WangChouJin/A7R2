# 修订计划 v3（2026-12-16）

## 总策略

用户决定放弃 LCD 屏幕色彩插件（C1），全力推进机内超采样 1080P（F1），并优先通过 RAM hook 官方原生菜单提供入口。当前工作包只做离线静态分析与文档更新，不连接相机、不安装应用、不写入任何 RAM/flash。

| 优先级 | 工作流 | 目标 | 当前判断 |
|---|---|---|---|
| P0 | F1 机内全画幅 1080P 超采样 | 高分辨率读出 → VPH/ISP 缩放 → 1920×1080 机内录制 | 四段样本证实原生 1080P 未超采样，S35 4K 细节明显高；底层读出模式/VPH 路由尚待解析，静态关卡未通过 |
| P1 | 原生菜单 RAM hook 入口 | 在官方“记录设置”等原生菜单中动态加入 1080P 超采样开关 | 仅离线定位 hook 点与设计；真机测试需单独批准 |
| 冻结 | F2 全画幅 4K 超采样 | 静态判定/暂不投入 | 不阻塞 F1 |
| 冻结 | H2 真 10bit 内录 | 静态关卡未通过，暂停 | F1 稳定后用户可重新启用 |
| 废弃 | C1 LCD 色彩插件 | 不再开发 | 静态笔记/校准工具保留作历史/测量参考 |

G0-G2 基线与 `tools/color_calibrate.py` 保留；本地工具仅作为测量验证和后期回退，不是当前交付目标。

## 已有证据（截至 2026-12-16）

### 固件与样本基线
- 官方固件 `Update_ILCE7RM2V401.exe`（SHA-256 `257690fc...`）、DAT（`4be43a...`）离线解包与未修改重打包字节一致；证据在 `firmware/analysis/*.json`、`docs/evidence-log.md`。
- 用户提供的四段视频（`samples/private/C0006.MP4..C0009.MP4`，报告 `samples/reports/b1-b4-probe.json`）均为 H.264 High 8bit 4:2:0 @ 29.97p；4K ~90Mbps，1080P ~49Mbps。
- 离线帧分析（2026-12-16）：
  - 按视场配对：C0006=S35 4K、C0007=S35 1080P、C0008=全画幅 4K、C0009=全画幅 1080P；S35 裁切倍率约 1.55×。
  - 原生 1080P 明显软于同视场 4K 下采样至 1080P（Laplacian 方差约 237~243 对比 502~638），未表现出超采样细节；大致相当于 4K 参考再做 1.3~2.5px 等效模糊。
  - S35 4K 按视场匹配缩放后高频/边缘细节约为全画幅 4K 的 2 倍（Laplacian 方差 0.0037 对 0.0019），与 S35 高像素读出降采样一致；全画幅 4K 细节较低但远好于原生 1080P。
  - 局限：拍摄目标为普通纸面文字而非受控分辨率卡/斜边，上述结论为初步证据，严格验收需补拍受控目标。

### A7 R II 固件静态线索
- 传感器为 IMX251；`C_ImagerCtrl_IMX251` / `ImagerDrvParam_IMX251` / `ImagerCtrlBase` RTTI 已确认（`firmware/analysis/a7r2-imx251-notes.md`）。
- 候选模式/尺寸表：`av-cam.bin` 文件偏移 `0x714e80-0x718c00`、`0x788f10` 附近宽高表、指针区 `0xc8f6c0-0xc92xxx`；尚未解析读出方式、裁切、合并/跳采字段。
- VDF/VPH 缩放链字符串：`VdfInputCmdUpdateYuvPin::UpdateYuvQfhdResize`、`UpdateYuvQfhdThroughResize`、`N3VDF30VdfPath4KThroughResizeTransferE`、`VphUpdateYuvQfhdProcessor`、`set_vph_input_info_qfhd`、`vph_update_yuv_prm_gen`、`VphUpdateYuvCall`；尚未建立完整可切换路由。
- 显示/VDF 命令与 `SubsystemAccessor` 字段映射记录在 `firmware/analysis/a7r2-display-vdf-notes.md`（C1 已废弃，仅保留作 VDF 架构参考）。
- 用户态 `libObj.so` / `libBizFw.so` 含 `OBJDISPLAY`、`VdfCh`、MWF/OSAL 消息机制，可作为原生菜单 hook 与显示/OSD 路径分析线索。

## F1 工作流

### F0 离线静态（当前可做，无需连接相机）

1. **IMX251 读出模式枚举**：解析 `C_ImagerCtrl_IMX251`/`ImagerDrvParam_IMX251` 关联模式表与字段，明确全画幅 4K、S35 4K、全画幅 1080P、S35 1080P 的读出方式、裁切、像素合并/行跳采、帧率/像素率、位宽；查找是否存在未开放的全画幅高分辨率/合并读出候选。
2. **VDF/VPH 路由与缩放**：追踪录制模式 → 传感器驱动模式 → VDF 输入配置 → VPH 缩放器（输入/输出尺寸、帧率、格式限制）→ 编码器输入/输出配置；确认高分辨率读出送入 1080P 编码器的可行性，以及主机到 Beaune 编码器的分辨率/SPS/码率配置来源。
3. **候选管线与最小改动点**：
   - 候选 A（主目标，全画幅 1080P）：全画幅 4K 读出配置 → VPH 缩小到 1920×1080 → 原 1080P 编码配置。
   - 候选 B（验证/备选，S35 1080P）：S35 4K 读出 → VPH 缩小到 1080P。
   - 对每个候选记录：涉及的传感器/VDF/VPH/编码器配置结构、表项、原值与待写值、恢复方式、fail-closed 指纹；无静态正向证据则记录 GO/NO-GO 结论。
4. **原生菜单 RAM hook 静态设计**：
   - 在 A7 R II 自身 `libObj.so` / `av-cam.bin` 定位“记录设置”等原生菜单的绘制、列表/项表、输入事件、状态机入口；
   - 设计 RAM-only 动态注入开关项“1080P 超采样（关/开）”，默认关闭即原厂；启用时只切换候选管线 RAM 配置；指纹白名单 fail-closed；退出/关机自动恢复原厂；绝不写 flash/NVRAM/设置区；
   - 参考公开 A6400-Extra-Menu 只需借鉴“RAM-only + 原生菜单 hook + 开关恢复”架构，严禁复用 CXD90045 地址/补丁；若原生菜单 hook 不可行，回退为 PMCA 自定义应用 UI + RAM helper。
5. **输出**：`firmware/analysis/a7r2-video-pipeline-notes.md`、更新 `a7r2-imx251-notes.md`、`docs/evidence-log.md`；候选模式表、调用链、hook 点、最小 RAM 改动方案与反证记录。

### F1 只读真机基线与入口验证（需用户单独批准）
1. 仅备用 ILCE-7RM2 FW 4.01；验证 RAM 入口/菜单 hook 可加载、可退出、重启恢复，零管线写入。
2. 受控基线：固定机位/镜头/曝光/白平衡/光源，录斜边/细节/分辨率卡与滚动快门参考，覆盖原生全画幅 1080P、原生 S35 1080P、全画幅 4K、S35 4K；记录文件哈希、ffprobe、抽帧、温度。
3. 出口：入口可逆、无计划外写入、基线可复现；否则停止。

### F1 RAM-only 原型（需用户单独批准，单变量推进）
1. 先以 30P 为目标，一次只切换一个管线变量，保留原厂模式即时回退。
2. 验证：容器/SPS/解码帧为 1920×1080、24/25/30P；全画幅视场一致；相对原生 1080P 的细节/混叠/滚动快门特征符合高分辨率读出降采样；文件完整、无丢帧/写卡错误/持续高温/异常重启/原生功能回归。
3. 退出、关机、冷启动三次恢复原厂，无持久设置写入。

## 安全关卡与停止条件

| 关卡 | 通过条件 | 未通过处理 |
|---|---|---|
| G-static | 候选模式表、缩放/编码路由、RAM 改动点、菜单 hook 点均可证伪且有 A7 R II 4.01 自身证据 | 记录 F1 静态 NO-GO，不进入真机写入 |
| G-readonly | 入口可逆、只读基线可复现、无计划外写入 | 停止，隔离设备 |
| G-ram | 单变量有效、文件/原生功能无回归、温度正常、重启恢复 | 立即恢复原厂并停止该候选 |
| G-persist | 本计划不包含；持久刷写默认 NO-GO | 需独立恢复演练和用户明确批准 |

通用红线：主力机零写入；禁止 flash/NVRAM/`Backup.bin`/校准区写入；禁止跨型号套用地址/补丁；所有私有固件/日志留在本地私有目录；出现黑屏/花屏/异常重启/计划外写入/高温或功能回归立即停止并隔离。

## 当前执行进展（2026-12-17）
- 文档范围已切换：C1 活跃计划废弃，F1 为唯一优先；F2/H2 冻结；原生菜单 RAM hook 为首选入口。
- F0 静态解析进行中：
  - 已确认 IMX251 41 模式映射表与驱动参数描述表（`0x441baafc`、`0x43c8e36c` 等），模式描述中可区分全画幅 5304 高度与 S35 3448 高度；高层 crop/静音快门模式选择路径已反编译。
  - 已定位 VDF `UpdateYuvQfhdResize`/`UpdateYuvQfhdThroughResize`、`VphUpdateYuvQfhdProcessor`、`VdfPath4KResizeTransfer` 及 3840×2160/1920×1080/1280×720 尺寸表；编码器侧定位到参数表查表入口。
  - 补充确认 `C_Imager::SetMode` 仅 4 类直接调用点；录像分发器 `FUN_43bb6dce` 传给 `FUN_43881694` 的旗标不含 bit0、其 `0x67..0x6f` 为临时内部码并在调用后恢复（不再直接与 `SetMode` 拒绝区间冲突，但录像实际传感器模式执行路径仍未闭合）；`FUN_43718e28()` 全局 `0x4400c898` 写入者未定位。
  - 原生菜单 RAM hook 预研：定位 `libObj.so` `CmnViewMenuData` 菜单框架、`viewUnified2.so` 录像设置节点名，以及 `CautionConfig.so` 的 `CmnViewSettingNodeMovieRecordingSetting`/`MovieFileFormat`/`MovieExpoMode` 构造与 `_getSubNode` 子节点数组选择逻辑（153 个 `cmnViewSettingPropertyListMovie*` 表）。已解析 40 字节 `CmnViewSettingNode`、8 字节 `CmnViewSettingProperties`、12 字节 `_settingProperty`（id/标志/值）、文本资源 ID 与设置值编码、启动 `_INIT_3` 初始化及节点指针数组（RecordingSettingDefault 38 项/FileFormatDefault 29 项）。候选 hook 为替换 `_getSubNode` 的 `this+4/this+8` 为 RAM 克隆数组+自定义节点；选择事件消费与自定义文本注入待定位，未实施 hook。
  - 新样本 C0010–C0013（2026-12-17）已探测与配对：`C0010`=S35 4K、`C0011`=S35 1080P、`C0012`=FF 4K、`C0013`=FF 1080P；整段逐帧 1080 归一化统计显示原生 1080P 的高频细节明显低于 4K 下采样参考（LapVar 中位比 S35 0.64、FF 0.69；HF 占比 S35 0.03 vs 0.05、FF 0.04 vs 0.06），片段为手持/移动拍摄（有限制），详见 `samples/reports/c0010-c0013-analysis.json`。
  - VDF 分发进一步确认：`VdfInputCmdUpdateYuvPin` vtable `+0x1c=0x436d639c` 按格式码 `0x10/20/30/50/60/70` 分发到 `0x436d3c14/UpdateYuvThrough/UpdateYuvResize/0x436d3c14/UpdateYuvQfhdResize/UpdateYuvQfhdThroughResize`；`VphUpdateYuvQfhdProcessor::0x436dcfc0` 初始化 `+0x2a8..0x2b2` 为 `0x0b40/0x0870` 或 `0x0280/0x01e0`，输出目的地（显示/编码器）仍未确认。
  - 进一步定位 `VdfToAdfYcDataSender(Impl)`/`VefToAdfYcDataSender(Impl)`/`YcDataSendProcessor`/`YcDataCopyProcessor` RTTI 与 vtable，并抽查部分实现入口；VDF/VEF 可能经 ADF 发送 YC 数据，但 QFHD resize 输出是否进入编码器仍未确认（`VdfInputCmdUpdateYuvPin` 的 Panel/Line 方法名提示部分路径服务于显示/线输出）。
  - 剩余缺口：录像状态下 IMX251 实际驱动模式下发链路、VDF QFHD 输出到编码器输入的最终路由、RAM 候选改动点/恢复点、原生菜单属性表编码与 hook 实施细节；**G-static 尚未通过**。
- 详细记录见 `firmware/analysis/a7r2-video-pipeline-notes.md`、`firmware/analysis/a7r2-imx251-notes.md`、`firmware/analysis/a7r2-native-menu-hook-notes.md` 与 `docs/evidence-log.md`。
- 未连接相机、未安装应用、未写入任何 RAM/flash；真机步骤均需另行批准。
- **2026-12-18**：用户已在备用机启用 OpenMemories-Tweak ADB（`10.202.57.105:5555`，shell uid 2000 非 root）。只读侦察确认 `im.elf`(PID153,root) 的 `/proc/153/maps` 等不可读、`/usr`/`/setting`/`/tmp`/`/log` 不在 shell 命名空间、块设备 root 0600、无 telnet/其它监听；当前 ADB 无法访问原生进程内存或 `/usr`，未做任何写入。静态方面：解出虚拟模式 `0x437179d0` 的 class2/3 寄存器落点（`0xf3123300`/`0xf3123200` 块及 `0xf3123000`、`0xf292b008/b004`），修正 `4388c628` 升级门控极性；确认 FF `0x0b→0x37` 升级会切换虚拟 class2→class3；新增编码器输出尺寸 1080P 覆写线索（`0x435f4e5c`/`0x435f6768`）。**G-static 维持 NO-GO**，下一步仍需闭合文件格式→`+0x4ee8/+0x4ed8`→虚拟 class 与编码器输入尺寸链路，并取得可用的只读/特权真机入口。
