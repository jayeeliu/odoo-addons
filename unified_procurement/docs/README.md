# Unified Procurement Platform (Odoo Module)

## 简介

本项目是一个基于 Odoo 19 构建的**建材与家具统一采购中间商平台**。旨在为装修/建筑项目客户提供一站式的采购体验，涵盖需求清单导入、智能商品匹配、自动拆单采购以及全程状态追踪。

## 业务背景

连接上游客户（B端/大C端）与下游数百家供货商。平台作为中间商，提供统一接口，简化客户操作，优化采购流程。

## 核心功能

* **客户门户 (Portal)**: 极简操作界面，支持需求清单导入与状态追踪。
* **智能匹配引擎**: 辅助将非标需求描述转换为系统标准商品 (SKU)。
* **自动拆单**: 基于供应商自动把销售订单 (SO) 拆分为采购订单 (PO)。
* **流程同步**: SO 与 PO 之间的价格、数量、状态实时双向同步。

## 架构概览

```mermaid
graph TD
    Client[客户 (Portal)] <-->|提交需求/确认报价| OdooWeb
    OdooWeb <-->|处理业务逻辑| OdooServer
    OdooServer <-->|数据存储/搜索| DB[(PostgreSQL)]
    
    subgraph "Unified Procurement Module"
        Matching[智能匹配向导]
        Split[自动拆单逻辑]
        Sync[SO-PO 同步机制]
    end
    
    OdooServer --> Matching
    OdooServer --> Split
    OdooServer --> Sync
```

## 技术栈

* **Framework**: Odoo 19.0 (Enterprise/Community)
* **Language**: Python 3.10+, JavaScript (OWL), XML
* **Database**: PostgreSQL 14+
* **Search**: PostgreSQL Trigram (MVP), Meilisearch (Future)

## 快速开始

1. 克隆仓库到 Odoo addons 目录。
2. 安装依赖: `pip install -r requirements.txt` (如有)。
3. 在 Odoo 中更新应用列表并安装 `unified_procurement` 模块。
