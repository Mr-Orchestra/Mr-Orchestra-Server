# 白景文 — WebSocket 层需求

## 1. 背景

项目已有 REST API（workspace / node CRUD）。现需 WebSocket 长连接承载实时双向通信。

## 2. 交付物

- `api/protocol.py` — 所有 WS 消息类型的 Pydantic 模型
- `api/connection.py` — 全局连接池 + `send_json` / `wait_for_human`

WS 端点写在 `api/server.py`。

---

## 3. WS 端点

```
ws://localhost:8000/ws/{workspace_id}
```

- 前端进入 workspace 后建连接
- 每 workspace 一条连接
- 服务端维护 `dict[str, WebSocket]` 全局连接池

---

## 4. 核心规则

- 每条消息最外层必有 `type` 字段（discriminator）
- 每条 Server → Client 消息必带 `agent_id`，标识来自哪个 agent（orchestrator / 住宿Agent / 美食Agent）
- 无需 `node_status` 类型 — 前端根据收到什么消息自行推断 agent 状态（收到 `StreamChunk`→`thinking`，收到 `Choices`→`waiting_human`，收到 `SubAgents`→`done`）

---

## 5. Server → Client（7 种）

### `message` — 流式文本块（仿 OpenAI ChatCompletionChunk）

- `agent_id: str`
- `choices: list[{index, delta, finish_reason}]`

Delta 帧策略：
- 第一帧：`delta: {role: "assistant", content: ""}`，`finish_reason: null`
- 中间帧：`delta: {content: "文本增量"}`，`finish_reason: null`
- 最后一帧：`delta: {}`，`finish_reason: "stop"`

### `tool_status` — 工具执行事件

- `agent_id: str`
- `action: "executing" | "done"`
- `name: str` — 工具名
- `params: dict | null` — 执行参数（executing 时有值）
- `tool_call_id: str | null` — done 时必填
- `result: str | null` — 执行结果（done 时有值）

### `choices` — 让人类做选择

- `agent_id: str`
- `question: str` — 问题文本
- `options: list[str]` — 选项列表
- `allow_custom: bool` — 是否允许自定义输入

### `sub_agents` — orchestrator 产出子 Agent 阵容

- `agent_id: str`
- `agents: list[{agent_id, label, role, description}]`

前端收到后渲染对应 subagent 节点。

### `error` — agent 执行出错

- `agent_id: str`
- `message: str` — 错误描述

### `phase_change` — 宏观阶段切换

- `from_phase: str` — 当前阶段
- `to_phase: str` — 下一阶段

不绑定 agent_id（全局信号）。

### `heartbeat` — 保活（15s）

- `ts: str` — ISO 时间戳

不绑定 agent_id（全局信号）。

---

## 6. Client → Server（3 种）

### `message` — 人类输入文本

- `content: str`

### `choice` — 人类选择结果

- `selected: str`
- `custom: str | null`

### `confirm` — 确认 sub_agents

无额外字段。

---

## 7. 消息示例

### `message`（流式文本）

第一帧：
```json
{
  "type": "message",
  "agent_id": "orch_01",
  "choices": [{"index": 0, "delta": {"role": "assistant", "content": ""}, "finish_reason": null}]
}
```

中间帧：
```json
{
  "type": "message",
  "agent_id": "orch_01",
  "choices": [{"index": 0, "delta": {"content": "你好"}, "finish_reason": null}]
}
```

最后一帧：
```json
{
  "type": "message",
  "agent_id": "orch_01",
  "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]
}
```

### `tool_status`

```json
{"type": "tool_status", "agent_id": "food_02", "action": "executing", "name": "web_search", "params": {"query": "重庆火锅"}, "tool_call_id": "call_001"}
{"type": "tool_status", "agent_id": "food_02", "action": "done", "name": "web_search", "tool_call_id": "call_001", "result": "3家店：佩姐、邓莽子、珮姐"}
```

### `choices`

```json
{"type": "choices", "agent_id": "orch_01", "question": "选住宿偏好", "options": ["解放碑", "观音桥", "南滨路"], "allow_custom": true}
```

Client 回：
```json
{"type": "choice", "selected": "观音桥", "custom": null}
```

### `sub_agents`

```json
{"type": "sub_agents", "agent_id": "orch_01", "agents": [
  {"agent_id": "a1", "label": "住宿Agent", "role": "accommodation", "description": "推荐酒店民宿"},
  {"agent_id": "a2", "label": "美食Agent", "role": "food", "description": "推荐餐厅小吃"}
]}
```

Client 回：
```json
{"type": "confirm"}
```

### `error`

```json
{"type": "error", "agent_id": "food_02", "message": "搜索超时，请重试"}
```

### `phase_change`

```json
{"type": "phase_change", "from_phase": "alignment", "to_phase": "research"}
```

### `heartbeat`

```json
{"type": "heartbeat", "ts": "2026-06-24T12:00:00Z"}
```

---

## 8. `api/connection.py` 接口

```python
async def register(workspace_id: str, ws: WebSocket) -> None
async def unregister(workspace_id: str) -> None
async def send_json(workspace_id: str, payload: BaseModel) -> None
async def wait_for_human(workspace_id: str, timeout: float = 300) -> dict
```

- `send_json` — `payload.model_dump()` 后 `ws.send_json()`
- `wait_for_human` — 从该 workspace 的消息队列取一条 Client → Server 消息。超时抛 `TimeoutError`

内部数据结构：
- `_connections: dict[str, WebSocket]` — 全局连接池
- `_queues: dict[str, asyncio.Queue]` — 每 workspace 一个消息队列
- `register` 时创建 queue，`unregister` 时销毁

---

## 9. `api/server.py` 端点

`@app.websocket("/ws/{workspace_id}")` 流程：

1. `await ws.accept()` → `await register(workspace_id, ws)`
2. 启动 `_heartbeat_loop(workspace_id)`（asyncio task）
3. 循环 `await ws.receive_json()` → 放入该 workspace queue
4. `WebSocketDisconnect` → `await unregister(workspace_id)`，cancel heartbeat

---

## 10. 与 agent 层对接（不在白景文范围）

当前 `agent/nodes/alignment.py` 用 `print` + `input`，WS 就绪后替换为：

`print` → 
```python
await send_json(ws_id, StreamChunk(
    agent_id=agent_id,
    choices=[Choice(index=0, delta=Delta(content=text), finish_reason=None)]
))
```

`input` →
```python
msg = await wait_for_human(ws_id)
user_text = msg["content"]
```

---

## 11. `protocol.py` Pydantic 模型提示

```python
class Delta(BaseModel):
    role: str | None = None
    content: str | None = None

class Choice(BaseModel):
    index: int = 0
    delta: Delta
    finish_reason: str | None = None

class StreamChunk(BaseModel):
    type: Literal["message"] = "message"
    agent_id: str
    choices: list[Choice]

class ToolStatus(BaseModel):
    type: Literal["tool_status"] = "tool_status"
    agent_id: str
    action: Literal["executing", "done"]
    name: str
    params: dict | None = None
    tool_call_id: str | None = None
    result: str | None = None

class Choices(BaseModel):
    type: Literal["choices"] = "choices"
    agent_id: str
    question: str
    options: list[str]
    allow_custom: bool = True

class SubAgents(BaseModel):
    type: Literal["sub_agents"] = "sub_agents"
    agent_id: str
    agents: list[dict]

class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    agent_id: str
    message: str

class PhaseChange(BaseModel):
    type: Literal["phase_change"] = "phase_change"
    from_phase: str
    to_phase: str

class Heartbeat(BaseModel):
    type: Literal["heartbeat"] = "heartbeat"
    ts: str

# --- Client → Server ---

class HumanInput(BaseModel):
    type: Literal["message"] = "message"
    content: str

class ChoiceResult(BaseModel):
    type: Literal["choice"] = "choice"
    selected: str
    custom: str | None = None

class Confirm(BaseModel):
    type: Literal["confirm"] = "confirm"
```
