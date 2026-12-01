# 目标配置示例

在会话里用 `aip_target action=add id=<名字> target={...}` 添加（作用于当前产品），
或先 `aip_product action=activate id=askovo` 切到某个产品再改它自己的
`.aip-debug/config.json`。

## 1. OpenAI 兼容服务（Ollama / LM Studio / vLLM / 自建 FastAPI）

```json
{
  "local": {
    "type": "openai",
    "label": "本地产品",
    "baseUrl": "http://127.0.0.1:11434/v1",
    "model": "qwen3:8b",
    "params": { "temperature": 0.7, "max_tokens": 1024 },
    "timeoutMs": 180000
  }
}
```

请求：`POST <baseUrl>/chat/completions`，标准 `messages` 结构。

## 2. 自定义 HTTP 接口

服务端若只提供业务接口：

```json
{
  "biz": {
    "type": "http",
    "label": "业务接口",
    "url": "http://127.0.0.1:8000/api/chat",
    "method": "POST",
    "headers": { "x-debug": "1" },
    "body": {
      "query": "{{input}}",
      "system": "{{system}}",
      "session": "debug"
    },
    "responsePath": "data.answer",
    "timeoutMs": 60000
  }
}
```

`responsePath` 用点号取嵌套字段；响应本身就是纯文本时可以省略。

## 3. 命令行产品

```json
{
  "cli": {
    "type": "command",
    "label": "CLI 产品",
    "command": "python -m my_product --once",
    "cwd": ".",
    "useStdin": true
  }
}
```

- 默认把输入写进 stdin，取 stdout 作为输出；
- `useStdin: false` 时用 `{{input}}` 拼进命令行；
- 非 0 退出码记为失败，stderr 会写进运行记录；
- `cwd` 相对项目目录。

示例（把输入直接当参数）：

```json
{
  "cli-arg": {
    "type": "command",
    "label": "参数式 CLI",
    "command": "node ./scripts/ask.mjs --prompt {{input}}",
    "useStdin": false
  }
}
```

## 4. 只用提示词迭代（mock 之外最轻的起点）

产品还没接好时，先用 `mock` 把用例和流程跑顺；接好后切换目标：

```text
aip_target action=activate id=local
aip_suite
```

## 5. 提示词文件

目标没有单独指定 `systemPromptFile` 时，统一读 `<项目>/.aip-debug/prompts/system.md`。
在网页调试台里改完点「保存并留档」，旧版本进 `prompts/history/`，每轮运行的
`systemHash` 会变，对比时能直接看出「这轮差异来自提示词」。
