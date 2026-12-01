# 霜线 · 市郊园区玻璃步桥结露开放交班

霜岸园区的教学步桥有东、西两端和单独登记的玻璃片区。过去总务只签一张湿度表，擦拭后的复查时间难追、单端封闭后另一端仍可能提交开班、气温变化也没有记录。本服务把当前片区时窗、条件结露模型、擦后的现场表面和两桥头实物确认写入同一开班凭据。数据和门槛均为合成教学演示。

| 身份 | 工作 |
|---|---|
| operator | 开交班窗口，登传感器、擦拭后复查、两桥头检查 |
| admin | 录结露历史、按原编号更正错标样本、独立签开放 |
| viewer | 查片区、传感器、标签沿革、风险和签发 |

1. 08:00 安排 `SB-PANE-1` 玻璃段复查。
2. 08:03 记表面温度 7 °C、露点 9 °C，模型显示待持留。
3. 08:05 擦拭初轮，08:15 仍见两处湿迹。
4. 08:17 再擦，08:27 跟进无湿迹，重录气象样本。
5. 08:31 看见东端通道临时关，保留现状。
6. 08:33 东边恢复通行并补查，西边随后确认。
7. 08:40 主管核对新风险报告、擦派签与两个桥头编号，批准交班。

## 启动与接口

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

使用 `docker compose port gateway 80`、`GET /health`、`GET /openapi.json`。通过 `POST /auth/login` 的 `username`、`password` 获取 Bearer Token。演示账号 `admin`、`operator`、`viewer` 对应密码 `admin-wangxu-demo`、`operator-wangxu-demo`、`viewer-wangxu-demo`。

`GET /glass-spans` 看片区； `POST /span-checks` 建窗，子路由 `/window` 和 `/transition` 登环境并提交模型。 `/wipe`、`/gate-heads` 写现场两类证据，再由管理员在 `/opening` 签放。 `GET /jobs/{id}` 与 `GET /span-checks/{code}` 查回执。

复核发现历史样本湿面误记为干面时，管理员按原编号在 `POST /glass-spans/{code}/transition-history/{reference}/correction` 更正，历次标签留在 `GET .../labels`。更正入账即把用过错标的未签风险报告停用并自动重算：更正与签放同时到达时更正先入账，旧报告签不成；重算途中样本再被更正，旧标签算出的报告同样不能签放。重算中断可恢复，同一旧报告按同版档案重试不会重复出替代报告；`GET /jobs/{id}` 的 `superseded_by` 与 `supersedes` 双向追替代报告。已签凭据快照签发时的概率、结论与档案标签版本（`wet_probability`、`finding`、`archive_version`、`archive_sha256`），后续更正不改写已签记录。

| 技术 | 职责 |
|---|---|
| Python 3.12 / FastAPI | 观察、擦拭、通道签单 |
| scikit-learn | 标准化条件逻辑回归 |
| PostgreSQL | 片区、现场样本、签放 |
| Redis / Nginx | 心跳和网关 |
| Docker Compose | 五服务 |

`.env.example` 含端口、数据库、JWT、样例开关。初入 seed 可覆写 `DEMO_ADMIN_PASSWORD`、`DEMO_OPERATOR_PASSWORD`、`DEMO_VIEWER_PASSWORD`，关闭用 `SEED_DEMO=false`。本机在 `backend/` 安装依赖，设 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`、`PROJECT_ID` 后分别运行 `uvicorn main:app` 和 `python -m core.queue_worker`。

按当前已湿与否、表层和露点间距、气温和露点差、风速估计下一窗是否结露。适合同段历史的两个类别，输入不足拒算。现场开班还要求重擦后等待够时、复查无水痕、新气候并预测小于 0.45、双端开放。 `Side`、`GateState` 见 `backend/domain/contracts.py` 与迁移 020。MIT License，见 [LICENSE](LICENSE)。
