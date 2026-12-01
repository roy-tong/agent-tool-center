# we-mp-rss 本地运行（无需 Docker）

这台机器没有装 Docker，所以用原生 Python 跑起来了。

## 结构
- `we-mp-rss/`  源码（git clone，已打补丁）
- `venv/`       Python 3.11 虚拟环境（uv 装的，不污染系统）
- `start.sh`    启动脚本
- `werss.log`   运行日志
- `we-mp-rss/data/we_mp_rss.db`  数据库

## 2026-11-18 环境清理

原 `venv/`（约 607 MiB）已在空间专项治理中移除；源码、数据库、配置、订阅和日志均保留。需要再次运行时先重建环境：

```bash
cd "/Users/tongxiarui/Documents/AI 工作台/05-工具中心/03-场景解决方案/iRead/runtime"
uv venv --python 3.11 venv
uv pip install --python venv/bin/python -r we-mp-rss/requirements.txt
```

原环境包清单与治理记录见 `tmp/空间治理-20261118/恢复说明.md`（工作区根目录下）。

## 启停
```bash
cd runtime && ./start.sh          # 前台启动
nohup ./start.sh > werss.log 2>&1 &   # 后台
lsof -ti tcp:8001 | xargs kill -9     # 停止
```

## 登录
浏览器打开 http://127.0.0.1:8001
账号 `admin` / 密码 `admin@123`

## 授权
需要微信扫码授权公众号账号，才能拉取文章。
若页面授权一直转圈，尝试「通过 Web 方式授权二维码」（config.yaml 里 auth_web: True 已开）。

## 已知问题
- Playwright 驱动登录页会超时（微信公众平台对自动化浏览器返回不同页面）；
- 你正常 Chrome 里同一页面能正常出二维码。
