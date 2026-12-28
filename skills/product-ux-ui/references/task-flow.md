# 产品任务流走查

单页无溢出、控件有标签，不代表任务容易完成。任务流走查以一次真实主任务为单位，记录从发起到完成信号的步骤，不把所有页面访问都算进步数。

## 先锁定任务

写清谁、要完成什么、什么可见结果代表完成。只记录实际执行的步骤；计划中的步骤设 `observed: false`，不能用来宣称已走通。

```bash
audit=scripts/product_ui_audit.py
python3 "$audit" flow --template > task-flow.json
# 按真实走查修改 task-flow.json
python3 "$audit" flow task-flow.json
```

输入为 `product-ux-ui.task-flow/1`，输出为 `product-ux-ui.task-flow-audit/1`。有 error 时命令返回 2，JSON 仍正常输出；输入或执行失败返回 1；其余返回 0。`flow_verdict` 描述这份走查记录，`verdict` 在没有具名接受前最多为 `UNPROVEN`。

## 最小记录示例

```json
{
  "schema": "product-ux-ui.task-flow/1",
  "task": {
    "id": "create-project",
    "actor": "运营",
    "goal": "创建一个项目",
    "completion_signal": "新项目出现在项目列表"
  },
  "steps": [
    {
      "id": "enter-name",
      "action": "填写项目名称",
      "kind": "input",
      "inputs": [{"key": "name", "label": "项目名称"}],
      "observed": true
    },
    {
      "id": "create",
      "action": "创建项目",
      "kind": "submit",
      "feedback": "已创建项目「春季活动」",
      "completion_observed": true,
      "repeat_submission": "prevented",
      "observed": true
    }
  ]
}
```

`inputs.key` 是跨步骤对齐用的稳定字段标识，不填写字段值。报告不应保存密码、令牌、个人资料或业务敏感内容。

## 自动检查

| 检查 | 记录方式 | 判断 |
| --- | --- | --- |
| 步数 | 每个实测步骤一条 | 默认超过 7 步给复核提示；可用 `--max-steps` 调整，这不是通用上限 |
| 重复输入 | 各步骤的 `inputs` | 同一 `key` 跨步骤出现时列出步骤，检查能否自动带出 |
| 返回成本 | `kind: back`、`back_cost` | 返回超过 1 步给提示；输入丢失为 error |
| 失败恢复 | `kind: error`、`preserves_input`、`recovery` | 输入丢失或无重试、撤销、替代路径为 error |
| 结果反馈 | 提交步骤的 `feedback` | 未记录明确结果时提示复核 |
| 重复提交 | `repeat_submission: prevented/allowed/UNCHECKED` | 有副作用且允许重复提交为 error |
| 危险操作 | `destructive`、`reversible`、`confirmation`、`recovery.undo` | 可撤销优先补 undo；不可撤销必须一次说清对象与后果 |
| 完成信号 | `completion_observed: true` | 整个流程未观察到完成信号时保持 `UNCHECKED` |

布尔值以外的未测项使用字符串 `UNCHECKED`。不要为了方便把未测项写成 `false`：前者是尚未检查，后者是已观察到问题。

## 必须实际制造的状态

- 填完关键字段后返回上一步，再回来，逐字段核对 `preserves_input`。
- 用受控错误、断网或无效输入制造失败，记录是否保留内容、焦点到哪里、如何重试。
- 对创建、付款、发布等有副作用的动作连续触发两次，记录按钮和业务记录，而不只看 toast。
- 对删除、覆盖和放权记录可撤销性；可撤销时优先 undo，不用额外确认代替恢复能力。
- 只用键盘完成同一流程，单独记录阻断点。自动分析器不会把这条标记为已测。

## 如何读结果

- `repeated_input` 指出重复录入，不要求一律删除第二次确认；安全或信息变化确有要求时保留，并记录理由。
- `control_moved` 不属于本报告；任务流中的「返回」与「失败恢复」也不能从一次 DOM 快照推断。
- 步数少不一定更好。把相互依赖的信息拆到多页、把必填项藏进高级设置，都可能让任务更差。
- 自动结果只是走查证据，最终仍需具名用户或负责人判断任务是否可接受。
