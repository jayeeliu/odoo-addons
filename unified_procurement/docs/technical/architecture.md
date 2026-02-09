# 技术架构

## 1. 模块结构 (`unified_procurement`)

- **Models**:
  - `sale.order`: 扩展字段 `po_ids` (One2many), `procurement_state` (Selection).
  - `sale.order.line`: 扩展字段 `original_description` (Char), `supplier_id` (Many2one).
  - `purchase.order`: 扩展字段 `sale_source_id` (Many2one).
- **Wizards**:
  - `import.requirement.wizard`: 处理 Excel/Text 导入.
  - `product.matching.wizard`: 辅助匹配逻辑.
  - `generate.po.wizard`: 拆单向导.
- **Controllers**: Portal 路由扩展，处理 `/my/quotes` 的自定义逻辑。

## 2. 关键流程逻辑

### 2.1 智能匹配 (Smart Matching)
1. 读取 `sale.order.line` 中没有 `product_id` 但有 `name` 的行。
2. 使用 PostgreSQL `ilike` 或 Trigram 相似度搜索 `product.product`。
   - 优先匹配 `default_code` (Internal Reference)。
   - 其次匹配 `name`。
3. 匹配成功则填入 `product_id`，否则标记 "Requires Manual Intervention"。

### 2.2 拆单 (PO Generation)
1. 遍历 `sale.order.line`。
2. 按 `line.product_id.seller_ids[0]` (首选供应商) 进行 GroupBy。
3. 对每个 Group 创建一个 `purchase.order`。
4. 建立 `purchase_order_line` <-> `sale_order_line` 的关联。

### 2.3 双向同步 (Sync)
利用 Odoo 的 `write` 方法覆写或 `@api.constrains`。
- **PO -> SO**: 监听 `purchase.order.line` 的 `price_unit` 修改 -> 更新 `sale.order.line` 的 `price_unit`。
- **Status**: `purchase.order` state 变为 `purchase` -> 更新 SO 相关状态。
