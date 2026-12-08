# Agent Harness Lab

Agent Harness Lab 用于设计、比较和评测 Agent Harness 策略。第一版以一个 Python 修复任务为基线，记录模型动作、工具观察、停止原因和评测结果。

## 运行示例

使用 Python 3.10 或更新版本。在仓库根目录运行，无需安装依赖或提供 API 密钥。

```sh
python3 -m harness
python3 -m harness --max-steps 2
```

第一条命令用固定动作演示一次完整的修复。第二条命令在修复前触发步数上限，退出码为 1。每次运行都会创建一份干净的临时工作区，并把 JSON 轨迹写入 `runs/`。可以用 `--trace 路径` 指定输出文件。退出码 0 表示 Agent 主动结束且最终评测通过。

配置 `OPENAI_API_KEY` 环境变量后，可以运行 `python3 -m harness --model 模型ID`。请选择支持 Chat Completions JSON 模式的 OpenAI 模型。这会把示例任务及其工具观察发送给 OpenAI。

## 从哪里读代码

| 文件 | 职责 |
| --- | --- |
| `harness/loop.py` | 执行循环和上下文策略。默认把完整历史交给模型。 |
| `harness/models.py` | 固定动作模型和 OpenAI 接口。两者使用相同的动作格式。 |
| `harness/demo.py` | 示例工作区、文件读取、文本补丁以及函数评测。工具只操作示例文件。 |
| `harness/__main__.py` | 命令行、单次运行配置和 JSON 轨迹。 |

示例任务要求修复空列表求平均值时的错误。Agent 可以运行空列表检查，收尾时评测器还会独立检查非空列表。评测器只接受这个任务所需的一小部分 Python 语法。

后续实验可以固定模型、任务和预算，只替换 `run` 的上下文策略，并比较最终通过率和轨迹。新的任务或环境可以提供自己的执行入口和独立评测，沿用同一个执行循环。
