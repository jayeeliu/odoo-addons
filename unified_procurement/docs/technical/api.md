# API Reference

## Models

### `sale.order`
- `action_smart_matching()`: 触发智能匹配流程。
- `action_generate_pos()`: 打开拆单向导。
- `quote_status`: [Draft, Matching, Review, Confirm].

### `sale.order.line`
- `original_name`: 客户导入时的原始产品名称。
- `original_specs`: 客户导入时的原始规格。
- `match_score`: 匹配置信度 (0-100).

## Wizards

### `import.requirement.wizard`
- `input_text`: 文本输入域。
- `file_upload`: 文件上传域。
- `process_import()`: 解析数据并写入 SO Lines。
