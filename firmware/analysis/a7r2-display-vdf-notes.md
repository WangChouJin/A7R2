# A7 R II av-cam 显示/VDF 命令静态记录（W1，2026-12-15）

## 镜像映射与指令模式

- `av-cam.bin`（13,386,980 字节）头部 `0x0c` 起是函数指针表（如 `0x43541044` 指向文件偏移 `0x44` 的函数入口），文件整体线性映射到运行地址 `0x43541000`，即 `VA = 0x43541000 + file_offset`。已通过文件 `0x8e0` 字面量 `0x43541058` 与头部指针一致确认。
- 代码主体为 **Thumb-2**（函数指针最低位为 1，例如 `0x436c001d` 的实际入口是 `0x436c001c`），启动段有 ARM 指令；此前只按 ARM 模式的反汇编需要改为 Thumb 优先/ARM-Thumb 混合分析。
- 早前按“文件偏移即指针值”的 `find_literal_refs.py` 不适用于本镜像，需使用 base `0x43541000` 和正确的 Thumb 入口。

## 官方 DisplayManager 侧（此前已记录）

`libscalar_displaymanager.so` 仅暴露显示输出/状态/OSD/省电/屏幕增益控制类型/TC-UB 等接口；没有色温、gamma、3×3 CCM 或 monitor LUT 接口。纯 Android/PMCA 官方 API 不足以做后屏 3×3 色彩校准，需要进入 A7 R II 自身显示/VDF 路径。

## A7 R II 自身 VDF 显示命令（RTTI/命令表定位）

通过 `av-cam.bin` 的 RTTI 类型名、typeinfo 引用和 vtable 定位到以下显示命令处理器（运行地址，均为文件偏移 + `0x43541000`）：

### VdfDisplayCmdSetPanelColor（vtable 方法表文件偏移 `0xc53760`）

- 命令 ID 查询方法 `0x43b68608`：输出两个 16bit ID：`0x2001` 和 `0x0104`。
- 参数校验 `0x43b68618`：通过参数对象虚函数 `+8` 取 2 字节参数；`param[0]` 必须在 `1..3`，`param[1]` 被限制为 `<=0x0f`（0..15），然后调用对象虚表 `+0x70` 返回状态。
- 执行方法 `0x436c951c`：
  - 取参数对象后，发送/通知显示对象虚函数 `+0x654`；
  - 用 `param[1]` 查表（文件偏移 `0x7176a0`，映射 0..15 → 0..15）并调用 `0x436b6648`；
  - 根据 `param[0]` 分派：1 → 对象虚函数 `+0x550`；2 → `+0x558`；3 → 先 `+0x550` 再 `+0x558`，参数均为 `param[1]`。

### VdfDisplayCmdSetPanelColorTemperature（vtable 方法表文件偏移 `0xc53780`）

- 命令 ID 查询方法 `0x43b68648`：输出 `0x2001` 和 `0x0117`。
- 参数校验 `0x43b68670`：要求 `param[0] & 2 != 0`，且 `param[1] <= 0x0f`；不合法走错误上报 `0x43b68658`（该函数使用 `movw r1,#0x1117` 作为上报/消息 ID）。
- 执行方法 `0x436c9584`：
  - 取参数对象，调用显示对象虚函数 `+0x65c`；
  - 调用 `0x43b635e2` 与对象虚函数 `+0x414` 后接 `0x43b62afc` 做前置检查；
  - 用 `param[1]` 查表（文件偏移 `0x7176e0`，0..15 → 0..15）放进 12 字节栈结构，经 `0x436b66f4` 下发；
  - 核心动作是调用显示对象虚函数 `+0x538`，入参 `r1 = param[1]`（0..15 索引，是否对应色温/预设枚举待确认）；
  - 成功/失败均调用 `0x43b68658` 上报，返回状态。

### VdfDisplayCmdSetMonitorLut（vtable 方法表文件偏移 `0xc536e0`）

- 命令 ID：`0x2001` / `0x011d`（方法 `0x43b684b4`）。
- 校验 `0x43b68510`：`param[0] <= 2`。
- 方法 `0x43b684e0`：取 `param[0]`，调用 `0x436c9380(r5, param[0])`，经 `0x436b6cc4`、`0x43b684c4` 返回。`0x436c9380` 将 1/2 参数映射为表项（文件偏移 `0x717698` 附近：1→1，2→2；0→0）。
- 该命令的参数/动作名称表明其是显示端 monitor LUT 控制入口，但尚未确认其是否实际改变后屏 LCD，或仅用于 HDMI/监视输出。

### 其他相关显示命令类（已在 RTTI 中确认存在）

`VdfDisplayCmdSetPanelOut`、`VdfDisplayCmdSetPanelBrightness`、`VdfDisplayCmdSetPanelBrightnessSlope`、`VdfDisplayCmdSetOutputColorimetryPolicy`、`VdfDisplayCmdGetPanelColor`、`VdfDisplayCmdSetPanelColorTemperature`、`VdfDisplayCmdSetOsdAlpha` 等。

## 当前结论与缺口

- **正向进展**：已找到 A7 R II（CXD90014）自身固件中的显示面板色彩/色温/监视 LUT 命令类、命令 ID 和参数约束，可作为 C1 插件优先考虑的“走现有 VDF 命令/对象接口”路线，而不必一开始就盲写 VPH MMIO。
- **关键缺口**：显示对象虚函数偏移 `+0x538`（色温）、`+0x550/+0x558`（面板色彩）当前没有绑定到具体实现类；需要继续在 vtable/接口表中定位这些偏移对应的真实方法，追踪到 VPH 寄存器写入或命令发送，并确认真实硬件地址/参数含义（当前严禁写入真机）。
- 插件入口侧仍需按备用机只读清单验证 PMCA 应用/开发者 shell 及原生 helper 加载方式；只有找到可调用命令对象或 VPH 写入点后，才能进入 RAM-only 原型阶段。
- 一个待验证的架构问题：`av-cam.bin` 与 `libObj.so` 是否在同一进程/地址空间；若不在同一进程，PMCA 应用/Android 侧原生 helper 需要通过何种 IPC/daemon API 触达这些 VDF 命令，仍需确认。

## 显示对象虚函数实现（SubsystemAccessor 链）

大 vtable 扫描找到两个 714 项代码指针表（文件 `0xc50f78`、`0xc51aa8`，地址点 `0x44191f78`/`0x44192aa8`），对应：

- `VDF::SubsystemAccessor`（typeinfo 文件 `0xc734a4`，名称 `N3VDF17SubsystemAccessorE`）
- `VDF::SubsystemAccessorIf`（typeinfo 文件 `0xc73498`，名称 `N3VDF19SubsystemAccessorIfE`）

两者目标虚方法解析到同一组实现（运行地址）：

| 虚表偏移 | 实现地址 | 作用 |
|---|---|---|
| `+0x8b4` | `0x43b615dc` | 返回对象内嵌访问器指针：`this + 4` |
| `+0x538` | `0x43b5fd24` | 将 `r1`（0..15）写入 `accessor + 0x1000 + 0x27` |
| `+0x550` | `0x43b5fda2` | 将 `r1` 写入 `accessor + 0x1000 + 0x25` |
| `+0x558` | `0x43b5fdcc` | 将 `r1` 写入 `accessor + 0x1000 + 0x26` |
| `+0x654` | `0x43b60916` | 解析参数结构并写入 `accessor + 0x1300 + 0x34..0x37`（按 param[0] 的 bit1/bit2 设置存在标志与取值） |
| `+0x65c` | `0x43b60966` | 解析参数结构并写入 `accessor + 0x1300 + 0x38..0x3d`（按 param[0] 的 bit1/bit2/bit8 设置存在标志与取值） |

按 `accessor = this + 4`，实际对象字段偏移为：
- 面板色温（`SetPanelColorTemperature`，校验要求 `param[0] & 0x02`）：`+0x65c` 分支写对象 `+0x133e`（存在标志=1）、`+0x133f`（值=`param[1]`）；`+0x538` 写对象 `+0x102b`（值=`param[1]`）。
- 面板色彩（`SetPanelColor`，`param[0]` 为 1/2/3）：`+0x654` 按 bit0 写对象 `+0x1338`（标志）/`+0x1339`（值），按 bit1 写 `+0x133a`（标志）/`+0x133b`（值）；执行分派 `+0x550` 写对象 `+0x1029`（值），`+0x558` 写对象 `+0x102a`（值）。
- 监视 LUT 等命令的字段偏移尚未逐一解析。

这些方法只是写入 VDF 对象内嵌显示参数块，尚未看到直接 VPH MMIO 写入；下一步应继续追踪这些字段（偏移 `0x1029/0x102a/0x102b` 与 `0x1338..0x1341` 一带）由哪个显示更新/PanelOut 路径读取并转化为 VPH 命令或寄存器写入。LCD/EVF 选择语义、参数值 0..15 的硬件含义、以及是否足以实现任意 3×3 CCM 仍待确认。

### SubsystemAccessor 显示字段 getter/setter 映射（对象字段 = `this + 4 + 0x1000 + off`）

| 对象字段 | vtable getter 偏移/实现 | vtable setter 偏移/实现 |
|---|---|---|
| `+0x1025`（accessor+0x1021） | `0x524` → `0x43b5fcbc` | `0x528` → `0x43b5fcd0` |
| `+0x1026`（+0x1022） | `0x52c` → `0x43b5fce6` | `0x530` → `0x43b5fcfa` |
| `+0x102b`（+0x1027，色温命令写入） | `0x534` → `0x43b5fd10` | `0x538` → `0x43b5fd24` |
| `+0x1027`（+0x1023） | `0x53c` → `0x43b5fd3a` | `0x540` → `0x43b5fd4e` |
| `+0x1028`（+0x1024） | `0x544` → `0x43b5fd64` | `0x548` → `0x43b5fd78` |
| `+0x1029`（+0x1025，SetPanelColor 写入） | `0x54c` → `0x43b5fd8e` | `0x550` → `0x43b5fda2` |
| `+0x102a`（+0x1026，SetPanelColor 写入） | `0x554` → `0x43b5fdb8` | `0x558` → `0x43b5fdcc` |
| `+0x102c`（+0x1028） | `0x55c` → `0x43b5fe26` | `0x560` → `0x43b5fe3a` |

### 候选消费路径（初步）

- 函数 `0x436cb5e0` 根据 `r1 == 1` 选择读取 getter `+0x54c`（字段 `+0x1029`）或 `+0x554`（字段 `+0x102a`）；用返回值 0..15 查询 identity 表（文件 `0x717734`，0..15 → 0..15），写入栈上 4 字节结构后调用 `0x436b6648`；返回状态。
- 函数区域 `0x436bce..`（`0x436bceda` 附近）在条件分支中读取 getter `+0x55c`（字段 `+0x102c`）并根据返回值分派后续处理。
- 这些函数位于显示命令/显示处理代码区附近，说明显示参数块字段确实会被消费；但尚未定位到最终 VPH 写入，也尚未确认这些字段与 `VphSetColorTemperatureCall` / VPH CCM 的直接对应关系。
