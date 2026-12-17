# Beaune SPS/PPS 与 10bit 语法静态记录（2026-12-15）

## 地址映射修正

`beaune/firmware.bin` 不是可直接从文件偏移线性映射到运行地址的裸镜像。文件头 `0x10` 起保存了加载段表（三段一组，按“大小、目标地址、累计文件结尾偏移”排列）：

- 第一段：文件偏移 `0x100`，大小 `0x208860`，目标运行地址 `0x80000000`；因此该段内：
  - 运行地址 `VA = 0x80000000 + (file_offset - 0x100)`
  - 文件偏移 `file_offset = VA - 0x80000000 + 0x100`
- 后续还有多段加载到 `0x802ba000`、`0x802bb000`、`0x80335000`、`0x80336000`、`0x803b0000`、`0x803b2000`、`0x804fd000`、`0x804ff000` 等地址。

`firmware/private/ghidra-projects/BeauneA` 是按原始文件从 `0x80000000` 直接加载的，段 0 中所有地址比真实运行地址高 `0x100`，此前的反编译和函数边界因此存在偏移误差。后续 Ghidra 分析应把 raw image base 设为 `0x7fffff00`，或先按段表还原镜像；本文地址均为修正后的运行地址（用 Capstone 直接按段映射解码并用人可读调用目标交叉验证：例如 `jal 0x801c0158` 对应文件 `0x1c0258` 的函数序言 `addiu sp,sp,-0x20`）。

## SPS 写入函数：运行地址 `0x8013d5e4`

该函数写 AVC SPS NAL（调用 `0x8013c7f0`，参数 `nal_ref_idc=1`、`nal_unit_type=7`）：

1. `0x8013d624`：`0x8013ca78(buf, lbu 8(config))` 写入 8bit `profile_idc`。
2. `0x8013d62c-0x8013d660`：从 `lw 8(config)` 取 constraint flags 四个位并写 1 字节。
3. `0x8013d664-0x8013d670`：`ext(...,0x0c,8)` 写入 `level_idc`。
4. `0x8013d674-0x8013d680`：`ue(ext(...,7,5))` 写入 `seq_parameter_set_id`。
5. `0x8013d684-0x8013d6b8`：检查 `profile_idc`：
   - 命中 `0x64`（100 High）、`0x6e`（110 High 10）、`0x7a`（122 High 4:2:2）、`0xf4`（244 High 4:4:4）时进入高 profile 分支 `0x8013d8d4/0x8013d8d8`；
   - 否则跳过高 profile 字段，从 `0x8013d6bc` 继续写常规 SPS 字段。
6. 高 profile 分支 `0x8013d8d4` 起读取 `lw 0xc(config)`：
   - `0x8013d8dc`：`chroma_format_idc = v0 >> 30`（2 bit，0..3），随后 `ue` 写入；
   - 若 `chroma_format_idc == 3`，`0x8013d9e4` 写 `separate_colour_plane_flag = ext(v0,0x1d,1)`；
   - `0x8013d8fc`：`ue(ext(v0,0x19,3))` → `bit_depth_luma_minus8` 候选（最多 7，即最高可声明 15bit）；
   - `0x8013d90c`：`ue(ext(v0,0x16,3))` → `bit_depth_chroma_minus8` 候选；
   - `0x8013d920`：1bit `ext(v0,0x15,1)`（`qpprime_y_zero_transform_bypass_flag` 位置）；
   - `0x8013d92c`：1bit `ext(v0,0x14,1)`（`seq_scaling_matrix_present_flag` 位置），若非 0 则在 `0x8013d984` 循环写入 8 个 scaling list 存在位及列表数据。
7. 结论：**Beaune 的 AVC 语法/SPS 写入层不是硬编码 8bit**，它具备按配置写出 High 10/High 4:2:2/High 4:4:4 profile_idc 和高 profile 语法字段的代码分支（位深字段来自配置字 `config+0xc` 的位域，而非硬编码 0）。

## PPS 写入函数：运行地址 `0x8013dae4`

- `0x8013dae4` 函数写 NAL 类型 8（PPS）；`0x8013dc30-0x8013dc60` 也按 `profile_idc` 判断 100/110/122/244；
- 高 profile 分支 `0x8013dc94` 写配置字 `config+0x520` 的 bit7/bit6 及 scaling list 存在位循环；
- 这是 PPS 扩展语法路径，不直接证明编码核心支持 10bit 残差/输入。

## 对 H2 判定含义

- 之前“Beaune 没有任何 10bit/High10 字符串”只能说明没有明文字符串；实际代码存在 profile_idc=110 的语法分支，因此 **不能再用“静态确认编码器硬限制 8bit”作为冻结 H2 的依据**。
- 目前仍缺少正向可达证据：
  - A7 R II 主机侧（`av-cam.bin`/录制参数）是否有路径把 `profile_idc=110` 且 `bit_depth_luma_minus8>0` 写入该配置结构；
  - 编码核心（Mbp/Enc/AVC 及 Beaune 的输入像素格式）是否接受 10bit 输入并实际编码 10bit 残差，而不只是写出合法 SPS 语法；
  - 现有官方素材均为 8bit 4:2:0 High，无运行时证据。
- 因此 H2 仍处于“静态关卡未通过/未确认硬限制”，不应投入 RAM 试验；下一步应沿配置结构来源（谁设置 `config+8`、`config+0xc` 位域）和编码输入格式做局部追踪，再做结论。
