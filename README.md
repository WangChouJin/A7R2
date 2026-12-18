# A7R2 固件研究（视频管线）

对 Sony ILCE-7RM2（A7 R II，固件 4.01 / IMX251 / CXD90014）进行离线固件静态研究，主要关注视频管线（VDF/VPH、IMX251 读出模式、编码器输入以及原生菜单扩展）。

> 非 Sony 官方项目；仅作个人研究记录。仓库不包含 Sony 固件镜像、固件解包树、解包/刷写工具密钥或任何私有拍摄素材。

## 当前状态

- **目标（F1）**：机内全画幅 1080P 超采样（高分辨率读出 → VPH/ISP 缩放 → 1920×1080 机内录制）。
- **状态**：仍处于离线静态分析与样本基线阶段；尚未在真机上实施任何 RAM 修改或刷写，静态关卡（G-static）尚未通过。
- **2026-12-18 进展**：
  - 备用机已安装 OpenMemories-Tweak 并开启 ADB（`10.202.57.105:5555`），但当前 shell 为 `uid=2000` 非 root，无法读取 `im.elf` 内存或 `/usr`、`/setting`、`/tmp`、`/log`；只读侦察未做任何写入。
  - 解出 IMX251 虚拟模式（`0x437149fc` → `0x437179d0`）的寄存器级落点：class 2 写 `0xf3123300` 块、class 3 写 `0xf3123200` 块，另有 `0xf3123000`、`0xf292b008/b004` 写入；并修正 `0x4388c628` 模式升级门控极性。
  - pass 数表已解码：FF 模式 2 pass（`0x68→0x69` 或 `0x6c→0x6d`），S35 1 pass（`0x6a/0x6e`）；定位编码器输出尺寸 1080P 覆写线索（`0x435f4e5c` / `0x435f6768`）。
  - 已追踪 `+0x4ee8` 写入者 `FUN_4388dea8` 与 `+0x4ed8` 写入者 `FUN_43873d90`；文件格式 → 虚拟 class → VDF/VPH/ADF → 编码器输入尺寸的端到端链路仍未闭合。
- 已确认的主要事实与未闭合问题见 `firmware/analysis/` 下的笔记（特别是 `a7r2-video-pipeline-notes.md` 第 11 节）。
- 样本视频只保留分析报告与指标，原始视频位于本地私有目录，不公开。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `docs/` | 计划、需求、证据日志、基线、风险登记、备用机只读检查清单 |
| `firmware/analysis/` | 离线静态分析笔记、扫描/探测 JSON、Ghidra 导出 TSV、少量反编译摘录 |
| `ghidra_scripts/` | 用于离线 Ghidra 分析的脚本 |
| `samples/reports/` | 视频探测/对比分析报告（不含原始视频） |
| `samples/target/` | 色靶生成目标（PNG/JSON） |
| `tools/` | 离线探测、解包/重打包校验与分析工具 |
| `tests/` | pytest 单元测试 |
| `third_party/fwtool.py/` | 第三方 Sony 固件工具（MIT，保留原始 LICENSE） |

## 本地校验

需要 Python 3.11+（开发时使用 Windows 嵌入式 Python 3.11 与 `requirements.lock.txt` 中的依赖）：

```bash
python -m pytest -q -p no:warnings
```

当前测试数量：15 项通过。私有固件/样本目录（`firmware/private/`、`samples/private/`、`.tools/`）已在 `.gitignore` 中排除。

## 主要文档入口

- `docs/plan.md`：工作流与关卡
- `docs/evidence-log.md`：按时间记录的证据与结论
- `firmware/analysis/a7r2-video-pipeline-notes.md`：视频管线静态分析主笔记
- `firmware/analysis/a7r2-native-menu-hook-notes.md`：原生菜单结构与 RAM hook 预研
- `firmware/analysis/a7r2-imx251-notes.md`：IMX251 模式/驱动参数线索

## 免责声明

本仓库仅为独立研究与技术记录，与 Sony 无关，不提供任何固件镜像或绕过授权的内容。涉及真机的修改存在损坏设备与保修风险，需自行评估并在可恢复的前提下操作。
