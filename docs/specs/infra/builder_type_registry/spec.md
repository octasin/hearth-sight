# builder_type_registry — CardTextBuilderType 枚举缓存

对 `enum_extractor.extract("Assets.Card.CardTextBuilderType")` 的薄封装，模块级缓存，进程生命周期内只调一次 exe。

## API

```python
from src.infra.builder_type_registry import get_builder_type_names

names = get_builder_type_names()
# {0: "DEFAULT", 1: "JADE_GOLEM", ..., 46: "SILVER_HAND_RECRUIT"}
```

- 成功：返回 `{int: str}`
- 失败：返回 error tuple（透传 enum_extractor 的错误）
- 缓存：模块级全局变量，首次调用后命中缓存。错误也缓存（进程内不会恢复）

## 消费者

| 模块 | 用途 |
|------|------|
| `server/api/card_text_debug.py` | 侧边栏 builder type 名称 + C# class 名映射 |
| `server/api/cards.py` | card detail text tab 的 `text_builder_name` 字段 |
| `pipeline/card_text/_codegen.py` | 注入 prompt 的 builder type 映射表 |
