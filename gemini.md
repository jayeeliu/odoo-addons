# Agentic Coding Guidelines for Unified Procurement

## 1. 技术栈规范

- **Odoo Version**: 19.0
- **Python**: 3.10+
- **DB**: PostgreSQL
- **Frontend**: Odoo OWL (Odoo Web Library) framework for views/widgets.

## 2. 代码风格 (Review Standard)

**Python**:

- 遵循 **PEP8**。
- 使用 Odoo 官方推荐的 import 顺序 (标准库 -> 第三方 -> Odoo -> 本模块)。
- 类名使用 `CamelCase`，模型 `_name` 使用点分小写 (e.g. `unified.procurement`).
- 尽量使用 Odoo 原生装饰器 (`@api.depends`, `@api.onchange`, `@api.constrains`).

**XML**:

- ID 命名规范: `model_name_view_type_suffix` (e.g. `sale_order_view_form_inherit`).
- 使用 XPath 进行视图继承修改。

**JS**:

- 使用 ES6+ 语法。
- 遵循 Odoo JS 模块化规范 (`odoo.define` / ESM).

## 3. 开发原则 (MVP)

- **原生优先**: 尽可能继承 (`_inherit`) 现有模型 (Sale, Purchase)，避免重复造轮子。
- **数据隔离**: 严格检查 Portal 用户的 `ir.rule` 权限，防止数据泄露。
- **逻辑解耦**: 复杂的业务逻辑（如匹配、拆单）应封装在 Model 方法或 Wizard 中，Controller 仅负责路由转发。

## 4. 测试

- 每个核心业务逻辑（拆单、同步）必须包含对应的 `TransactionCase` 单元测试。
- 测试文件置于 `tests/` 目录下。
