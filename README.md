# vue-event-archive

活动档案协作平台，用来把活动创建、场次安排、报名确认、素材收集、审阅留痕和历史回看放到同一个工作区里，方便直接录入、查询、筛选和追溯。

## 技术栈

- 前端：Vue 3 + Vue Router + Vite（端口 8230）
- 后端：Python + FastAPI（端口 8131）
- 数据库：SQLite

## 目录结构

```
vue-event-archive/
├── backend/                 # Python 后端
│   ├── main.py              # API 入口与路由
│   ├── database.py          # 数据库初始化与连接
│   ├── requirements.txt     # Python 依赖
│   └── event_archive.db     # SQLite 数据库（首次运行后自动生成）
└── frontend/                # Vue 3 前端
    ├── src/
    │   ├── views/           # 页面：工作台、活动详情
    │   ├── components/      # 组件：场次编辑、素材区域、审阅侧栏、历史记录
    │   ├── api.js           # 接口封装
    │   ├── router.js        # 路由
    │   └── style.css        # 全局样式
    ├── index.html
    ├── vite.config.js
    └── package.json
```

## 启动方式

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python main.py
```

后端服务监听 `http://localhost:8131`，首次启动会在 `backend/event_archive.db` 自动创建 SQLite 数据库和所有表。

### 2. 启动前端

新开一个终端：

```bash
cd frontend
npm install
npm run dev
```

前端开发服务监听 `http://localhost:8230`，浏览器直接访问该地址即可进入工作台。

前端通过 Vite 代理把 `/api` 请求转发到后端 8131 端口，无需额外配置跨域。

## 数据库位置

SQLite 数据库文件位于：

```
backend/event_archive.db
```

包含以下核心表：

- `events`：活动（状态：draft / published / archived）
- `sessions`：场次（状态：planning / open / closed / cancelled）
- `registrations`：报名（状态：pending / confirmed / rejected / checked_in）
- `materials`：活动素材
- `reviews`：审阅意见
- `history`：所有实体的操作历史与快照

## 核心页面

- **工作台（首页 `/`）**：活动列表，支持按状态筛选、关键词搜索、新建活动
- **活动详情（`/events/:id`）**：
  - 活动基本信息编辑、状态切换（草稿→发布→归档）
  - 场次安排：添加/编辑/删除场次，每个场次可展开管理报名名单
  - 报名管理：新增报名、确认/拒绝/签到状态切换
  - 素材区域：登记活动或场次级素材（文件、图片、视频、链接等）
  - 审阅侧栏：对活动整体或某个场次写审阅意见，支持通过/驳回/意见三种结果
  - 历史记录：查看该活动下所有操作轨迹，包括字段变更内容

## 完整验证流程

从新建活动到查看审阅历史的完整步骤：

1. 浏览器打开 `http://localhost:8230`，直接进入工作台。
2. 点击右上角「+ 新建活动」，填写标题（如"2026 秋季发布会"）、描述和负责人，点击「创建」。
3. 进入活动详情页，在「场次安排」卡片点击「+ 添加场次」，填写场次名称、时间、地点和容量，保存。
4. 点击场次卡片展开，点击「+ 新增报名」，填写报名人姓名、手机、公司，提交报名。
5. 在报名列表中把该报名状态从「待确认」改为「已确认」。
6. 在「素材区域」点击「+ 登记素材」，填写标题、选择类型、关联刚才创建的场次，填写链接后保存。
7. 在右侧「审阅意见」区域填写作者和意见内容，结果选择「通过」，点击「提交审阅」。
8. 回到活动顶部，点击「发布活动」把状态从草稿改为已发布。
9. 点击页面上方的「历史记录」标签，可看到从活动创建、场次添加、报名新增、状态变更、素材登记到审阅提交的完整操作记录，每条记录显示操作时间、操作人和变更字段。
