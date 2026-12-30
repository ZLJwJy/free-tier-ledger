# Free Tier Ledger（免费资源台账）

[English](README.md) · MIT 许可 · Python 3.10+ · 零依赖

**别再把还没到手的免费资源算成自己的库存。**

独立开发者收集免费档跟浏览器攒标签页一样：这里一个 GPU Notebook，
那里一笔 API 额度，还有一台卡在绑卡验证的永久免费机、一张下周过期的券。
清单越来越长，但一半从没真正领过、卡在某一步、或者几个月前就悄悄过期了。

Free Tier Ledger 是一个小 CLI，专门让这份清单保持诚实。每一项只能处于
三种状态之一：

| 状态 | 含义 |
|---|---|
| `verified`（已验真在用） | 已领取、已实测、现在就能用（必须填上次验证日期） |
| `waiting`（未验等动作） | 已申请或已领取，但卡在一个明确的下一步动作上 |
| `lead`（纯线索） | 只是看到的帖子、教程或计划，什么都还没领。不算库存。 |

所有报告都带分母报三数，比如「共 11 项：已验真在用 4、未验等动作 5、
纯线索 2」，不让「11 项免费资源」偷偷变成「4 项能用、7 项想象」。

## 快速开始

```sh
git clone https://github.com/ZLJwJy/free-tier-ledger
cd free-tier-ledger

python -m free_tier_ledger init ledger.json
python -m free_tier_ledger list ledger.json
python -m free_tier_ledger check ledger.json
python -m free_tier_ledger report ledger.json -o REPORT.md
```

## 健康检查

`check` 会标出免费资源悄悄失效的四种情况：

- **expired（已过期）**：过期日已过（退出码 2，方便定时任务报警）
- **expiring（即将过期）**：N 天内到期（默认 14 天）
- **stuck（卡太久）**：`waiting` 超过 N 天（默认 30 天）——要么去推进，
  要么降回线索。放了一个月的收藏夹不是库存。
- **stale（验证过期）**：`verified` 但超过 N 天没复查（默认 30 天）。
  免费档会被回收、额度会重置、区域会满员。

台账就是普通 JSON（格式见 `examples/ledger.example.json`），适合放进
git 里 diff，也方便手改。`validate` 会拦住「标了已验真却没填验证日期」
和「标了等动作却没写卡在哪」这类自欺欺人。

## 为什么做这个

它最初是作者自己管理免费算力的台账：GPU Notebook、永久免费机、云厂商
代金券、API 额度计划，横跨十几家。做这个工具的原因很简单——「我拥有的
资源」和「我曾经看过的资源」总会不知不觉合并成一份乐观清单。
工具本身刻意保持无聊：一个 JSON 文件、不要账号、无遥测、不联网。

## 开发

```sh
python -m unittest discover -s tests -v
```

欢迎 issue 和 PR。

## 许可

MIT
