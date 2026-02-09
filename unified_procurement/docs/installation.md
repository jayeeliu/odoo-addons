# 安装指南

## 方式一：Docker 快速部署 (推荐)

最简单的本地运行方式是使用 Docker。项目根目录已包含配置好的 `docker-compose.yml`。

### 前置要求

- 已安装 Docker Desktop (Windows/Mac) 或 Docker Engine (Linux).
- 已安装 Docker Compose.

### 启动步骤

1. 打开终端（PowerShell 或 CMD），进入项目根目录：
   ```powershell
   cd d:\code\indo\odoo
   ```

2. 启动服务：
   ```bash
   docker-compose up -d
   ```
   *(首次运行会自动下载 Odoo 19 和 PostgreSQL 镜像，可能需要一些时间)*

3. 访问 Odoo：
   打开浏览器访问 [http://localhost:8069](http://localhost:8069)
   - **Master Password**: admin
   - **Database Name**: 自定义 (e.g. `dev_db`)
   - **Email**: admin
   - **Password**: admin

4. 安装模块：
   - 登录后激活 **Developer Mode** (Settings -> Developer Tools).
   - 进入 **Apps**，点击 "Update Apps List"。
   - 搜索 `Unified Procurement Platform` 并安装。

### 常用命令

- 停止服务: `docker-compose stop`
- 重启服务: `docker-compose restart`
- 查看日志: `docker-compose logs -f`

---

## 方式二：源码安装 (高级)

### 1. 基础环境准备 (Windows/Linux)

#### Python 3.10+
- 确保安装了 Python 3.10 或更高版本。
- Windows: 下载安装包并勾选 "Add Python to PATH"。

#### PostgreSQL 14+
- 安装 PostgreSQL 数据库。
- 创建一个数据库用户 `odoo`，密码设为 `odoo` (或自定义)：
  ```sql
  CREATE USER odoo WITH PASSWORD 'odoo' SUPERUSER;
  ```

#### Git
- 安装 Git 客户端用于拉取源码。

#### wkhtmltopdf (可选)
- 如果需要生成 PDF 报表，需安装推荐的 wkhtmltopdf 0.12.6 版本。

### 2. 获取 Odoo 源码

```bash
git clone https://github.com/odoo/odoo.git --depth 1 --branch master
```

### 3. 项目安装配置

#### 步骤 3.1: 下载本模块源码
将本项目代码放置到本地目录，例如 `d:\code\indo\odoo\unified_procurement`。

#### 步骤 3.2: 安装 Python 依赖
```bash
cd d:\code\odoo
pip install -r requirements.txt
```

### 4. 运行 Odoo

#### 方式 A: 命令行直接运行
```bash
python odoo-bin -r odoo -w odoo --addons-path="addons,d:\code\indo\odoo" -d odoo_dev
```
- `-r`: 数据库用户名
- `-w`: 数据库密码
- `-d`: 数据库名称 (自动创建)
- `--addons-path`: 模块搜索路径

#### 方式 B: 使用配置文件 (odoo.conf)
1. 创建 `odoo.conf` 文件：
   ```ini
   [options]
   admin_passwd = admin
   db_host = localhost
   db_port = 5432
   db_user = odoo
   db_password = odoo
   addons_path = addons,d:\code\indo\odoo
   ```

2. 启动时加载配置：
   ```bash
   python odoo-bin -c odoo.conf
   ```

### 5. 初始化模块

1. 服务启动后，访问 `http://localhost:8069`。
2. 进入 Apps 菜单，搜索 `unified_procurement`。
3. 如果找不到，请确保：
   - 已开启 Developer Mode。
   - 点击了 "Update Apps List"。
   - `addons_path` 配置正确包含了模块的上级目录。
