# DormTurn - 寝室外卖轮值系统

一个用于寝室室友轮流下单外卖的公平抽签系统。

## 功能

- 选择当天参与点餐的室友
- 自动追踪每个组合的轮次历史
- 随机抽签或手动指定下单人
- 无替换轮空策略：每轮每人只会被选中一次

## 运行

```bash
pip install flask
python app.py
```

然后访问 http://127.0.0.1:5000

## 配置

编辑 `users.json` 修改室友名字和头像：

```json
{
  "名字": {
    "avatar": "/static/avatars/头像文件名.jpg"
  }
}
```

头像图片放在 `static/avatars/` 文件夹下。
