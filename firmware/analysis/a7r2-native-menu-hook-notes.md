# A7 R II 原生记录设置菜单静态分析（RAM hook 入口预研，2026-12-17）

本轮仅离线静态分析：未连接相机、未安装应用、未写入 RAM/flash/NVRAM。分析对象来自 A7 R II 4.01 固件解包树 `firmware/private/unpacked-dat-a/.../dev/nflasha15_unpacked_unpacked/lib/` 与 `share/app/`。所有地址如无特别说明均为 ELF 节内虚拟地址（链接时地址），真机运行时还需结合 ASLR/进程基址换算；本轮未做任何真机验证。

## 1. 菜单框架分层（静态定位）

- 通用菜单/视图框架在 `libObj.so`（已导出动态符号）：
  - `CmnViewMenuData` 方法（部分）：
    - `CmnViewMenuData` ctor `0x137239`
    - `getText` `0x136d67`、`getTextLine2` `0x136d0b`
    - `getOptionNum` `0x136ac7`/`0x136bbd`、`getOptionString` `0x136ad7`/`0x136b9d`
    - `getCountAll` `0x136e1f`、`getSubItem` `0x136e37`
    - `getExecType` `0x136ab7`、`getId` `0x1369d5`
    - `isItemGreyout` `0x137a2b`/`0x137a45`、`setGreyOut` `0x137d1f`/`0x137d57`
    - `cursorMoveTo` `0x137f5f`、`cursorMoveToById` `0x13837f`、`getIndexCursor` `0x137f83`
    - `getSuperItemById` `0x138323`
    - `initMenuData` `0x138e2b`/`0x138e7b`
  - 相关通用视图/事件类：`ViewBase`（`onLoad/onUnload/requestModel/...`）、`ScalarView`、`DefRootView`、`GEN_GridList` 等。
- 具体相机功能菜单/模型在 `viewUnified*.so`：
  - `viewUnified2.so` 的动态符号表导入（未定义，st_shndx=0）`cmnViewSettingNodeRootMovieFileFormat`、`cmnViewSettingNodeRootMovieRecordingSetting`、`cmnViewSettingNodeRootMovieExpoMode`、`cmnViewSettingNodeRootMovieAudioRecord` 等设置节点名；
  - `viewUnified2.so` 含 `MovieFileFormat`/`MovieRecordingSetting` 相关字符串与 `ViewMovieRecPatchToInstance` 等视图入口；
  - `CmnViewProcessDataElementCustomMovieFileFormat` 相关日志字符串包含 `[In MovieFileFormat]GetValue... XAVC / XAVC HD / XAVC 4K`、`is4kOutputSet`，说明录像文件格式菜单值处理逻辑存在。
- 菜单文本资源在 `share/app/string_english.uxc`（多语言 uxc 为打包资源格式；可见 `File Format`、`AVCHD`、`MP4`、`XAVC S` 等文本记录，具体资源 ID/格式仍需继续解析）。

## 2. `CautionConfig.so` 中记录设置节点类（关键发现）

`CautionConfig.so` 中这些菜单节点符号被定义为非未定义导出（ELF symbol value 可直接读取）：

| 类 | 构造函数 | `_getSubNode` |
|---|---:|---:|
| `CmnViewSettingNodeMovieFileFormat` | `0x2247c1` | `0x2246e9` |
| `CmnViewSettingNodeMovieRecordingSetting` | `0x225399` | `0x22525d` |
| `CmnViewSettingNodeMovieExpoMode` | `0x224a05` | `0x224965` |

注意：ELF 符号值为 Thumb 入口地址（最低位为 1）。使用 Ghidra 导入 `CautionConfig.so` 时镜像基址为 `0x10000`，因此 Ghidra 中的地址为上述值加 `0x10000` 并清除最低位（例如 `MovieFileFormat::_getSubNode` Ghidra `0x2346e8`）。“Ghidra 反编译命令需传偶数地址”这一过程事实只影响离线脚本调用。

### 2.1 `_getSubNode` 行为（已反编译）

`CmnViewSettingNodeMovieFileFormat::_getSubNode`（`0x2246e9`）：

- 调用 `BackupManager::Bkup_Read(attr_id, &local_11)` 读取一个字节；
- 按该字节值分支（`0x2c/0x2d/0x2e/0x31/0x33..`、`0x19/0x1e/0x1a/0x1f` 等），从不同数据表项中选择属性表指针，写入 `this+4`，并将 `**(iVar3+iVar1)` 写入 `this+8`。

`CmnViewSettingNodeMovieRecordingSetting::_getSubNode`（`0x22525d`）：

- 同样调用 `BackupManager::Bkup_Read(attr_id, &local_11)`；
- 依据 `local_11` 的大范围 switch（`1`、`0x10/0x11/0x15/0x1a..0x1d`、`0x12/0x13/0x18`、`0x14/0x1f`、`0x17/0x2a/0x2b/0x2d`、`0x19/0x1e`、`0x2c/0x34`、`0x2e/0x2f/0x33/0x35`、`0x30`、`0x31`、default 等）选择不同的 `cmnViewSettingPropertyListMovieRecordingSetting...` 表并写入 `this+4`/`this+8`。

`CmnViewSettingNodeMovieExpoMode::_getSubNode`（`0x224965`）结构相同，按字节值选择曝光模式子节点属性表。

结论：这些节点类在构造/刷新时按当前 `BackupManager` 备份属性（对应相机当前录制格式/模式设置）动态选择菜单属性表；`this+4` 指向当前属性表，`this+8` 来自表项解引用。该机制是后续 RAM hook 的首选候选：可在运行时替换/扩展 `this+4` 指向的属性表（RAM 副本 + 追加自定义项），或 hook `_getSubNode` 返回路径；但必须先解析属性表数据编码、节点消费方和原生菜单事件处理，尚未实施。

### 2.2 电影属性表符号（`CautionConfig.so`）

`CautionConfig.so` 中共有 153 个 `cmnViewSettingPropertyListMovie*` 导出符号，含：

- 根/子菜单：`MovieFileFormatRoot`、`MovieRecordingSettingRoot`、`MovieExpoModeRoot`、`MovieSteadyShotRoot`、`MovieAudioRecordRoot`、`MovieAudioOutputTimingRoot`、`MovieAudioRecordingLevelRoot`、`MovieFramerateHfrRoot`、`MovieRecTimingHfrRoot`、`MovieWindNoiseReductionRoot` 等。
- 文件格式项：`MovieFileFormatXAVCS_4K`、`MovieFileFormatXAVCS_HD`、`MovieFileFormatXAVCS`、`MovieFileFormatMP4`、`MovieFileFormatMP4_1080_MR`、`MovieFileFormatAVCHD_...`、`MovieFileFormatFRAMERATE_24p_MR/25p/30p/50p/60p/60i/50i/100p/120p` 等。
- 记录设置项（按格式）：`MovieRecordingSettingTwoFour_p_100M`、`MovieRecordingSettingTwoFive_p_100M`、`MovieRecordingSettingThirty_p_100M`、`MovieRecordingSettingTwoFour_p_60M`、`MovieRecordingSettingTwoFour_p_50M`、`MovieRecordingSettingTwoFour_p_24M_FX`、`MovieRecordingSettingTwoFour_p_17M_FH`、`MovieRecordingSetting1920x1080_...`、`MovieRecordingSettingSixty_p_...`、`MovieRecordingSettingFifty_...`、`MovieRecordingSettingOne440x1080_12M`、`MovieRecordingSettingVGA_3M` 等（大小多为 84 字节；根表 72/60 字节）。

**重要限制**：该库是跨机型共享/配置型库，包含 A7 R II 不支持的 100p/120p、HFR 等条目；这些属性表是否对 A7 R II 生效必须结合机型过滤和运行时入口，不能仅凭符号存在断言功能可用。原始属性表字节并非简单重定位指针数组（例如 `MovieFileFormatRoot` 位置含 `0x0204f2c5`、`0x0204e260` 等编码值），需进一步解析结构后才能安全构造 RAM 副本；本轮不做写入设计定论。

## 3. 候选 hook 点（仅静态候选，未实施）

1. `CmnViewSettingNodeMovieRecordingSetting::_getSubNode`（`0x22525d`）或其构造函数 `0x225399`：拦截当前录制设置节点的属性表指向，使“记录设置”菜单中动态出现“1080P 超采样”控制项；需要 RAM 中克隆并追加属性表、确保退出/关机恢复原厂代码路径。  
2. `CmnViewSettingNodeMovieFileFormat::_getSubNode`（`0x2246e9`，ctor `0x2247c1`）：若超采样入口放在文件格式/录制格式选择层，可在此注入新格式项或覆盖属性表。  
3. `libObj.so` 的 `CmnViewMenuData` 方法与 `viewUnified2.so` 的菜单消费逻辑：用于确认新项文本/选项/事件回调如何被渲染和派发，以及原生菜单确认键事件如何映射到 RAM 标志切换。  

尚未定位：`CmnViewSettingNode` 基类对 `this+4/this+8` 的消费代码、属性表编码与运行时解析函数、`BackupManager::Bkup_Read` 的属性 ID 与当前模式枚举、`viewUnified2.so` 与 `CautionConfig.so` 在目标进程中的加载方式与基址、帧/退出恢复机制。因此原生菜单 RAM hook 仍处于预研阶段，无任何可执行 hook 代码。

## 4. 安全边界

- 本轮未连接相机、未安装任何应用、未写入 RAM/flash/NVRAM。
- 任何后续真机只读/基线/安装/RAM 试验均需用户单独批准；禁止持久刷写与跨型号复用地址（本笔记地址仅来自 A7 R II 4.01 解包库）。

## 5. 2026-12-17 深入：菜单项对象、属性表编码与子项数组

### 5.1 基类结构与 vtable（`CautionConfig.so`）

`CmnViewSettingNode`（typeinfo `0x322a74`，vtable 符号 `_ZTV18CmnViewSettingNode` = `0x31ffe8`，对象首字指向 `symbol+8`；Ghidra 地址 +0x10000）：

- 构造函数（ELF `0x21e425`）布局：
  - `this+0x00`：vptr（`_ZTV...+8`）
  - `this+0x04`：`CmnViewSettingNode**` 子节点指针数组（基类 ctor 初始化为参数 1）
  - `this+0x08`：子节点数量（基类 ctor 初始化为参数 2）
  - `this+0x0c`：`CmnViewSettingProperties const*`（基类 ctor 保存参数 3）
- 基类 vtable 主要方法（相对对象 vptr 偏移，已从重定位解析，函数地址为 ELF VA）：
  - `+0x00` D1 `0x21e361`、`+0x04` D0 `0x21e38d`
  - `+0x08` `initSettingNode` `0x21d941`
  - `+0x0c` `getCountSelectable` `0x21d991`、`+0x10` `getCountAll` `0x21d977`
  - `+0x14` `getRootItem` `0x21d9d5`、`+0x18` `getSuperItem` `0x21d9fd`
  - `+0x1c` `getSubItemByIndex` `0x21da11`、`+0x20` `getSubItemBySRNum` `0x21da1d`
  - `+0x2c` `getIdByIndex` `0x21da9b`、`+0x30` `getIdBySRNum` `0x21dae5`
  - `+0x48` `getState` `0x21db9f`、`+0x4c` `getStateByIndex` `0x21dbab`
  - `+0x58` `getIntProperty` `0x21e34d`（包装 `+0x5c` `getIntPropertyByIndex` `0x21dbff`，后者按属性 ID 查表）
  - `+0x68` `getBoolProperty`、`+0x70` `getCharProperty`、`+0x7c` `getResidProperty`（包装 `+0x80` `getResidPropertyByIndex`）
  - `+0x88` `isItemSelectable`、`+0x90` `isItemSelected`、`+0x9c` `isItemGrayout`
  - `+0xb0` `hasSubItem`、`+0xb4` `setItemSelected`、`+0xc4` `setItemGrayout`、`+0xd0` `setItemDisable`
  - `+0xdc` `updateSettingNode`、`+0xe0` `clone`
  - `+0xe4` `userBeforeInit`、`+0xe8` `userAfterInit`
  - `+0xec` `getSubNode` `0x21e113`（返回 `this+4` 数组指针、`this+8` 数量；`init` 内部通过该方法获取子节点）
  - `+0xf0` `setItemUnselected`、`+0xf4` `init`、`+0xf8` `setHeadItemSelected`、`+0xfc` `updateSRNum`
- `CmnViewSettingNode::getSubNode`（`0x21e113`）在 `*(this+4)==0` 或 `*(this+8)<1` 时返回失败，否则返回数组指针和数量。

### 5.2 `CmnViewSettingProperties` 与 `_settingProperty` 记录

- `CmnViewSettingProperties`（ELF `0x21e640` 构造）：8 字节对象：
  - `+0x00`：指向 `_settingProperty` 数组的指针
  - `+0x04`：数组项数量
- `_settingProperty` 每项 12 字节：
  - `+0x00`：`int id`（属性 ID，按升序排列；`_getPropertyIndex` 二分查找比较该字段）
  - `+0x04`：`u32`（目前观测为 0 或 1；1 的项都出现在整数属性上，推测为值类型/标志，待确认）
  - `+0x08`：`u32 value`（整数/布尔/字符属性读此处；`getResidProperty` 返回此处）
- 已验证的录像菜单属性解码（`CautionConfig.so` `.rodata` 原始字节）：

| 节点属性表 | 属性项 |
|---|---|
| `MovieFileFormatXAVCS_4K` | `id0=0x0204f93c`（文本「XAVC S 4K」）、`id2=0x020ce39c`、`id6=0x0204f92e`（帮助文本）、`id0xb/0xc=3/2`、`id0xf/0x10=5/5` |
| `MovieFileFormatXAVCS_HD` | `id0=0x0204f8fd`（文本「XAVC S HD」）、`id2=0x020ce39d`、`id6=0x0204f66b`（帮助文本）、`id0xb/0xc=3/2`、`id0xf/0x10=4/4` |
| `MovieRecordingSettingTwoFour_p_100M` | `id0=0x0204f903`（文本「24p 100M」）、`id2=0x020ce379`、`id6=0x0204f91d`（帮助文本）、`id0xb/0xc=3/2`、`id0xf/0x10=0x11/0x11` |
| `MovieRecordingSettingTwoFour_p_60M` | `id0=0x0204f926`（文本「24p 60M」）、`id2=0x020ce37a`、`id6=0x0204f906`（帮助文本）、`id0xb/0xc=3/2`、`id0xf/0x10=0x10/0x10` |
| `MovieFileFormatRoot` | `id0=0x0204f2c5`、`id2=0xffffffff`、`id6=0x0204e260`（帮助）、`id0xb/0xc=2/0`、`id0xe=8` |
| `MovieRecordingSettingRoot` | `id0=0x0204f2c8`、`id2=0xffffffff`、`id6=0x0204e8fd`（帮助）、`id0xb/0xc=2/0`、`id0xe=9` |

- 文本资源 ID 对应关系已验证：属性值低 24 位（例如 `0x0204f93c` → `string_english.uxc` 记录 ID `0x1e04f93c`）对应 `XAVC S 4K`；`0x0204f903` → `24p 100M`；`0x0204f92e` → 说明句 `Shoots movies in XAVC S format...`；`0x0204f91d` → `Records 24 frame progressive movies in 100Mbps.`。属性 ID 0/6（根级节点）对应 “文本/帮助”；子级 MR 表（`*_MR`）则出现属性 ID 1/4 携带文本/帮助，说明不同层级使用不同属性 ID。
- **设置值编码**：所有根级选项均有 `id0xf == id0x10`，其值随选项递增/枚举：文件格式 `AVCHD_60i=0, AVCHD_50i=1, MP4=2, XAVC S=3, XAVC S HD=4, XAVC S 4K=5`；记录设置 `60i 24M FX=0, ... 24p 100M=0x11(17), 24p 60M=0x10(16), ...`。因此 `id0xf/0x10` 很可能是菜单项携带的设置值/选项值字段（具体被哪个模型/MPR 处理器消费仍待追踪）；`id0xb=3,id0xc=2` 在可选叶节点上一致，根/分类节点为 `2/0`。

### 5.3 菜单项对象与启动初始化

- 每个具体菜单项（如 `cmnViewSettingNodeMovieRecordingSettingTwoFour_p_100M`）是 `.bss` 中的 40 字节（0x28）全局对象（符号示例 `0x369de0`，符号名小写 `cmnViewSettingNode...`，`st_size=40`），启动代码 `_INIT_3`（Ghidra `0x23adb0`，ELF `0x22adb0`）逐个初始化：
  1. 先通过 `memcpy` 将 8 字节 `CmnViewSettingProperties`（属性表指针+数量）拷贝到静态对象；
  2. 调用 `CmnViewSettingNode::CmnViewSettingNode(this, 0, 0, &properties)` 构造节点（r1=0,r2=0,r3=&properties）；
  3. 调用 `__aeabi_atexit` 注册析构（PLT 解析确认）。
- `CmnViewSettingNodeMovieRecordingSetting::_getSubNode`（`0x22525d`）本质是用 `BackupManager::Bkup_Read` 读取当前模式字节，从多个候选数组中选择并写入 `this+4/this+8`：
  - `cmnViewSettingNodesMovieRecordingSettingDefault`（`0x354d04`）数量 `0x26=38`；`Type01` 12、`Type02` 8、其他 Type03/05/06/07/08/09/10/13 等数量见符号。
  - 这些数组是 `.data` 指针数组，元素由 `R_ARM_ABS32` 重定位指向对应 40 字节节点对象；例如 Default 顺序为 `Sixty_i_24M_FX`、`Fifty_i_24M_FX`、…、`TwoFour_p_100M`、`...`、`1280x720_25_p_6M`（共 38 项，含 A7 R II 不支持的 120p/100p/HFR 项，需由上层机型能力过滤）。
  - `cmnViewSettingNodesMovieFileFormatDefault`（`0x341ad4`）数量 29：`AVCHD_60i_60p`、`AVCHD_50i_50p`、`MP4`、`XAVCS`、`XAVCS_HD`、`XAVCS_4K`、`MP4_VGA_MR`、`MP4_1080_MR`、…、`PROXY_XAVCS_100_MR`。
- 节点对象结构（40 字节）与基类字段一致：`+0` vptr、`+4` 子节点数组、`+8` 数量、`+0xc` 属性对象指针，其余字段在 `init` 中由父节点写入（parent、layer/SR、状态等）。

### 5.4 更具体的候选 hook 设计（仍未实施）

1. **优先候选：在 `CmnViewSettingNodeMovieRecordingSetting::_getSubNode` 返回后替换 `this+4/this+8`**：RAM 中分配新数组 = 原数组克隆 + 追加自定义节点指针；同时把 `this+8` 数量 +1。可拦截函数入口/返回，或在调用点（`Ctor` 之后）修改字段；需同步处理 `CmnViewSettingNodeMovieFileFormat::_getSubNode` 视入口菜单决定放在“文件格式”还是“记录设置”子菜单。  
2. **自定义节点对象**：可在 RAM 分配 40 字节并复制一个现有 `CmnViewSettingNode` 对象（保持基类 vtable），其 `this+0xc` 指向 RAM 中构造的 8 字节 `CmnViewSettingProperties` + 12 字节对齐的 `_settingProperty` 数组（按 id 升序：0,2,6,0xb,0xc,0xf,0x10）。文本属性（id0）可指向现有 `string_english.uxc` 某条资源 ID（原型阶段可先用已有文本），若需显示“1080P 超采样”则需另一处文本/资源注入或复用现有合适文本；设置值字段（id0xf/0x10）可设为自定义值供上层拦截识别。  
3. **选择事件/动作钩子**：需要继续定位 view/model 层读取节点属性（id0xf/0x10 或节点索引）并向 MPR/Backup 写入设置值的代码；在选中自定义项值时改为设置 RAM 中的超采样标志，且不调用原厂设置写入路径。该部分尚未定位，当前无任何可运行 hook。  
4. 风险/限制：`CmnViewSettingProperties::_getPropertyIndex` 依赖属性 ID 严格升序；基类 `init` 会写入子节点 `+0x10` 父指针、SR/layer 等字段，注入节点需符合 40 字节布局；`BackupManager::Bkup_Read` 返回的模式字节与菜单阵列选择映射仍需结合运行时模式验证；资源文本 ID 低 24 位与 uxc 记录 ID 的映射规则仍需进一步确认高层/低层属性差异。

### 5.5 A7 R II 用户态平台与 RAM-only 注入面线索（2026-12-17 追加，未真机验证）

参考社区公开项目（A6400/A6100/A6600 系 "Extra-Menu" 类 RAM-only 原生菜单模组、ZV-E10 插件）的思路，对 A7 R II 自身固件树做了平台盘点（仅离线查看解包文件，未连接相机）：

- 分区结构（`firmware/analysis/firmware-inventory.json`）：`nflasha15` = User(cramfs)（只读，Sony 原生用户态）、`nflasha16` = Android(system)、`nflasha17` = Android(data)、`nflasha7` = Rootfs、`nflasha3` = SYSTEM(Main)（含 `av-cam.bin` 等）。
- `nflasha15`（User/cramfs）中包含原生 UI/框架库与工具：`libObj.so`、`CautionConfig.so`、`viewUnified2.so`、`libBizFw*.so`、`libInfra*.so`、`dataflowInfraFramework.so`，以及 `bin/ramdisk.img`、`bin/mpr_monio.elf`、`bin/mwf_monio.elf`、`bin/launch_shell.elf`、`bin/android_console.sh`、`bin/s_start_android.sh`、`bin/WebApiLauncher.sh`、`sbin/*`。与 A6400 Extra-Menu 所 Hook 的 `libObj.so`/`libmpr.so`/MWF/OSAL 属于同一厂商软件栈家族，但 SoC/版本不同（A7 R II 为 `arm-cxd90014` 平台、Android 4.1.2），地址/偏移不可移植。
- Android 系统（`nflasha16`）：`build.prop` 显示 `ro.product.model=ScalarA`、`ro.product.device=dslr-diadem`、`ro.build.version.release=4.1.2`、`ro.build.version.sdk=16`、`ro.build.version.incremental=169`、`ro.build.tags=test-keys`、`ro.build.date=2019-02-18`。ramdisk `default.prop` 为 `ro.secure=1`、`ro.debuggable=0`；但 `build.prop` 同时设置 `service.adb.root=1`、`sys.usb.config=adb`。
- 启动脚本：`bin/ramdisk.img_unpacked_unpacked/init.arm-cxd90014.rc` 在 `on boot` 执行 `start adbd`；`init.usb.rc` 存在 `on property:sys.usb.config=adb` 配置（idVendor `18d1`、idProduct `D002`）；`bin/s_start_android.sh` 执行 `insmod /usr/kmod/usbg_adb.ko`（本次解包树中未找到该 .ko 文件，需从其他分区确认）。`android_console.sh` 是 `busybox chroot /android /system/bin/sh` 的调试脚本。
- 待验证的注入面候选（均未在真机测试，也未做任何写入）：
  1. 备用机连接 USB 后是否能枚举 ADB 接口/获得 `adb shell`（`sys.usb.config` 是否被上层服务改写为 MTP/MSC）；
  2. PMCA/PlayMemories 应用安装与运行路径（Android 4.1.2 `ScalarA` 系统应用框架）；
  3. 现有 Sony 调试/监视工具（`mpr_monio.elf`、`mwf_monio.elf`、`launch_shell.elf`、`android_console.sh`）的触发条件（按键组合/服务命令/USB 模式）。
- 若入口可行，目标形态对齐 Extra-Menu 的思路：RAM-only 加载器 + 原生 `libObj.so`/`viewUnified2.so` 菜单注入 + 管线 RAM 配置切换，退出/断电即恢复；先做只读枚举与内存映射核对，再考虑 RAM 写入试验。


