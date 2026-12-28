# 个人设计偏好沉淀

把反复确认的设计取舍保存成带场景、例外和证据的规则。只记录用户明确确认的决定，不从一次修改、Agent 自己的判断或页面扫描结果自动学习。

## 两层规则

- 内置默认：`preferences/defaults.json`，对应 `SKILL.md` 的 R01–R10。
- 个人偏好：默认写入 `preferences/decisions.jsonl`，追加保存确认、修订和撤回历史；`preferences list` 生成当前有效视图。

项目 `AGENTS.md`、设计系统和用户本次要求仍优先于个人偏好。规则离开原场景时先核对例外，不把偏好当成 WCAG 或平台规范。

## 查看当前偏好

```bash
audit=scripts/product_ui_audit.py
python3 "$audit" preferences list
```

输出 `product-ux-ui.preference-profile/1`，包含内置默认、有效个人偏好、已撤回规则和每条的确认次数。尚无账本时返回空个人列表，不自动创建文件。

## 记录一次明确确认

```bash
python3 "$audit" preferences record \
  --key compact-order-rows \
  --statement "高密度来自一致行高，不缩小点击区。" \
  --scenario "桌面订单列表" \
  --exception "触控设备使用至少 44px 的舒适目标。" \
  --evidence "订单列表改版走查记录" \
  --confirmed-by "roytong" \
  --platform web \
  --component order-table \
  --project "示例项目"
```

- `--key` 是稳定的小写标识；同一规则再次确认时重复使用它，`confirmation_count` 会增加。
- `--exception` 可重复传入。没有已知例外时也要写清适用边界，不能省略。
- `--evidence` 指向真实走查、版本 diff 或确认对话；不要写无法追溯的「经验」。
- `--confirmed-at` 可选，默认记录当前 UTC 时间。
- 可用 `--store 路径` 隔离项目或测试账本。

相同 `key` 但内容不同的记录会被拒绝，防止一次新决定静默覆盖旧规则。

## 修订与撤回

规则本身变化时用 `revise`，参数与 `record` 相同：

```bash
python3 "$audit" preferences revise \
  --key compact-order-rows \
  --statement "桌面订单行固定 48px。" \
  --scenario "桌面订单列表" \
  --exception "触控设备使用至少 44px 的舒适目标。" \
  --evidence "第二轮订单列表走查记录" \
  --confirmed-by "roytong"
```

修订增加 `revision`，旧记录保留，新内容的确认次数独立计算。规则不再适用时撤回：

```bash
python3 "$audit" preferences retract compact-order-rows \
  --reason "订单列表已改为桌面与触控两套密度。" \
  --confirmed-by "roytong"
```

撤回只从有效列表移除，不删除历史。日常设计时先运行 `preferences list`，再按场景与例外应用；无需在每个任务里重新询问已经确认的偏好。
