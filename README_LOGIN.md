# 小红书自动化：Spider_XHS + 扫码登录

## 安装

```bash
cd Spider_XHS
pip install -r requirements.txt
pip install playwright python-dotenv
playwright install chromium
```

## 用法

### 1. 扫码登录（首次或 cookie 过期时）

```bash
python login.py
```

会弹出浏览器窗口，用小红书 App 扫码。登录成功后 cookie 自动保存。

### 2. 检查 cookie 是否有效

```bash
python login.py --check
```

### 3. 导出 cookie 到 .env

```bash
python login.py --export
```

这步是可选的——`login.py` 登录后已经保存了 cookie，`--export` 只是额外写一份 `.env` 文件。

### 4. 运行 Spider_XHS 采集/发布

```bash
python main.py
```

## 工作流

```
login.py (Playwright 扫码)
    ↓ 保存 .cookies.json
login.py --export
    ↓ 写入 .env (COOKIES=...)
main.py (Spider_XHS)
    ↓ 读取 .env → 调小红书 API
```

## 文件说明

- `login.py` — 扫码登录桥接器
- `.cookies.json` — cookie 缓存（不要提交到 Git）
- `.env` — Spider_XHS 读取的 cookie 文件
- `main.py` — Spider_XHS 主入口（采集/搜索/发布）
