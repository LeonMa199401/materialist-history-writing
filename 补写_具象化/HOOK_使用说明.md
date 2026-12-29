# 具象化量产 Hook 线（车道名 `jxb`）使用说明（2026-12-29）

> 状态：**已注册、已绑定本会话，当前 `_jxb.pause` 暂停待命**（等换 DeepSeek API）。剩余 **346 篇 / 50 包**（试刀 11 篇已 PASS 入库）。

## 一、换好 API 后怎么启动

- **推荐**：在本会话直接说一句「**解除暂停，开始量产**」，主控会删掉 `_jxb.pause`（或者你自己删除这个文件也行：`补写_具象化/_jxb.pause`）。删掉后，本会话每次回合结束，Stop 调度器就会派下一轮写手续跑，直到全部完成自动停。
- 若换 API 时**新建了会话**（sid 变了）：
  - 车道白名单 `LANE_SID_LOCK["jxb"]` 目前只放本会话 `6b49d53a-f230-43da-aa1d-cecb7b90374d`；新会话要对主控说「把 jxb 绑定/白名单切到当前会话」（主控用 `--bind <新sid> jxb` 并把新 sid 加进 `_stop_dispatch.py` 的 `LANE_SID_LOCK["jxb"]` 即可），再删 `_jxb.pause`。

## 二、它会怎么跑（全程自动，落盘即进度）

1. **进度只认磁盘**：`补写_具象化/段/jx_<篇号>.md` 通过 `_check_jx.py`（字数 2,300—2,600／4—5 节／引号成对／无 ASCII 引号／无禁词版本串／**直引逐字命中原文**／**≥3 位数字出自原文**）。
2. **每轮派活**：主会话停顿时，子线 `_jxb_loop.py` 算出未 PASS 且不在写中的篇，分成 **6 组 × 每组 4 篇（共 24 篇）**，用 `continue:false` 经 `_stop_dispatch.py` 派给主会话 → 主会话**同一条消息前台并发派 6 个写手 Agent** → 全部返回后自检 → 回合结束再触发下一轮。约 **14—15 轮**写完剩余 346 篇。
3. **防抢车／防空转**：25 秒冷却、近 15 分钟写过但未 PASS 的篇列入「在写中保护」不重复派、连续 4 轮零新增 PASS 自动熔断（落 `_jxb_stall.flag` 停派）。
4. **全 357 PASS 后自动收尾**：子线不再派写作，改发收尾指令让主会话跑一条确定性命令 `_finalize_qsh_jx.py --run`（脚本内调 `_qsh_hook/_finalize_qsh_jx.py`），自动完成：
   合并合订本（含 4-2-3/4-2-4 新版、50 篇幕级件补导言、4-2-2 v166、总览与卷首字数重算、卷首说明更新、原正文不变断言）＋回写 `articles` → 全量结构断言（子幕具象化 859/859、幕级件导言 130/130、四段式 989/989、正文 v166=0）→ 全量重打 PDF → PDF 全量质检（残留须全 0）→ git commit（**只写不推**）→ 自动建 `_jxb_loop_off.flag` 停线。

## 三、人工干预（随时可用）

| 想干什么 | 操作 |
|---|---|
| **暂停** | 建文件 `补写_具象化/_jxb.pause`（或让主控建） |
| **恢复** | 删除 `_jxb.pause` |
| **彻底停线** | 建文件 `补写_具象化/_jxb_loop_off.flag` |
| **熔断后复位** | 查看 `_hook_trace_jxb.log` 与 `_jxb_stall.flag` 原因，处理后**删除 `_jxb_stall.flag`** |
| **查进度** | `python 补写_具象化/_jxb_loop.py --status` |

## 四、关键文件清单

- 子线脚本：`补写_具象化/_jxb_loop.py`（trace 日志：`补写_具象化/_hook_trace_jxb.log`；状态：`补写_具象化/_jxb_state.json`）
- 自检器：`补写_具象化/_check_jx.py`
- 合并脚本：`D:/WorkBuddy/网络互喷/_qsh_hook/_merge_qsh_final.py`（导言补丁：`_qsh_hook/_guide_gen.py`）
- 一键收尾：`D:/WorkBuddy/网络互喷/_qsh_hook/_finalize_qsh_jx.py`
- 调度器注册位置：`D:/WorkBuddy/网络互喷/_stop_dispatch.py` 的 `LANES`／`CWD_REQ`／`LANE_SID_LOCK`／`_EXTRA` 的 `jxb` 项；绑定表 `_hook_session_bind.json`（本会话 → `jxb`）。改前备份后缀 `.bak_20261229_jxb`。

---

## 参考信息

### 【参考文献】

- `_stop_dispatch.py` 源码协议（`parse_dispatch` 只认含 `continue` 键的 JSON；`continue:false` 转 `decision:block`；`_EXTRA` 已对本线置空）。

### 【相关案例】

- 同调度器内 `b56`、`wjn`、`qmj` 车道的注册方式（五元组＋CWD_REQ＋LANE_SID_LOCK 会话白名单）。

### 【数据与政策来源】

- 2026-12-29 实跑：`_stop_dispatch.py --selftest`（PASS）、`--heal`（`ok`）、`--status`（`jxb script=True pause=True`、绑定 `6b49d53a → jxb`），子线 `--dry-print` 输出经调度器 `parse_dispatch` 实测解析通过（`continue=false`）。

### 【说明】

- 未改 `settings.json`（统一调度器 SELFHEAL 保护，`Stop` 只留调度器一条）。
