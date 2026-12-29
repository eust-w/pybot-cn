<p align="center"><img src="assets/banner.svg" alt="PyBot 中文版：没有权重，没有训练，只有规则" width="100%"></p>

<p align="center">
  <img alt="Python 3.8+" src="https://img.shields.io/badge/Python-3.8%2B-22d3ee?logo=python&logoColor=white">
  <img alt="零依赖" src="https://img.shields.io/badge/%E4%BE%9D%E8%B5%96-0-a78bfa">
  <img alt="模型参数 0" src="https://img.shields.io/badge/%E6%A8%A1%E5%9E%8B%E5%8F%82%E6%95%B0-0-fb7185">
  <a href="LICENSE"><img alt="Apache-2.0" src="https://img.shields.io/badge/License-Apache--2.0-34d399"></a>
  <a href="https://github.com/huggingface/pybot"><img alt="上游 huggingface/pybot" src="https://img.shields.io/badge/%E4%B8%8A%E6%B8%B8-huggingface%2Fpybot-fbbf24?logo=huggingface&logoColor=white"></a>
</p>

<p align="center">
  <a href="#-30-秒上手">上手</a> ·
  <a href="#-它会什么">功能</a> ·
  <a href="#-它是怎么想的">原理</a> ·
  <a href="#-教它一句新话">教它说话</a> ·
  <a href="#-它不会什么">局限</a>
</p>

**没有 GPU，没有 API Key，没有一个浮点权重。** 你说的每句话，都由看得见、改得动的 Python 规则来回答。

[huggingface/pybot](https://github.com/huggingface/pybot) 证明了纯规则也能聊天，可惜它只懂英文，对它说中文只会换来一句 “I'm listening”。这个项目给它装上了**原生的中文引擎**：不经过翻译，直接听懂中文。英文仍由原版引擎回答，一场对话里可以随时混着说。

<p align="center"><img src="assets/demo.svg" alt="终端对话演示" width="820"></p>

## 🚀 30 秒上手

```sh
git clone https://github.com/eust-w/pybot-cn
cd pybot-cn
python3 -m pybot
```

就这样，不用 `pip install` 任何东西。

```sh
python3 -m pybot -p "2027年春节是哪天"        # 只问一句
echo "两斤三两是多少克" | python3 -m pybot    # 接进管道，每行一答
pip install . && pybot-cn                     # 装成随处可用的命令
```

<details>
<summary><b>全部参数和聊天命令</b></summary>

| 参数 | 作用 |
|---|---|
| `-p TEXT` | 只回答这一句，然后退出 |
| `-i` | 和 `-p` 一起用，答完继续聊 |
| `-l auto\|zh\|en` | 默认 `auto` 按语言自动选；`zh`、`en` 固定用一个引擎 |
| `-s N` | 固定随机种子，让措辞可以重现 |
| `-v` | 显示每句回复来自哪个模块、用了多久 |

聊天时可以输入 `/重置`、`/帮助`、`/退出`，英文的 `/reset`、`/help`、`/exit` 也行。

</details>

## ✨ 它会什么

| | 能力 | 试着说 |
|:-:|---|---|
| 🧠 | **记住你**：名字、城市、喜好、过敏、宠物，只在本次对话里有效 | `我叫小明，在杭州工作` → `我叫什么` |
| 🔗 | **接着聊**：听得懂省略的追问 | `法国的首都是哪里` → `那日本呢` |
| 🧮 | **精确计算**：全程用分数，0.1+0.2 就是 0.3 | `9.11和9.9哪个大` |
| 📏 | **市制单位**：斤、两、亩、里、尺 | `两斤三两是多少克` |
| 🏮 | **农历节气**：覆盖 1900 到 2100 年，不用联网 | `1990年属什么` |
| 📜 | **诗词成语**：58 首诗词接上下句，还能玩接龙 | `床前明月光` |
| 🌏 | **地理**：120 个国家、34 个省级行政区 | `請問臺灣有什麼好吃的` |
| 🍳 | **生活常识**：270 多个主题，做饭、清洁、健康、职场 | `水壶里有水垢怎么办` → `要多久` |
| 🎲 | **解闷**：谜语、猜数字、笑话、绕口令 | `猜个谜语` |
| 💛 | **陪你说说话**：难过、失恋、压力大的时候 | `今天好累` |
| 🚨 | **紧急优先**：遇到自杀危机、胸痛、煤气泄漏，先给求助电话 | |

繁体字和全角字符也能读懂，回复用简体。

## ⚙️ 它是怎么想的

```mermaid
flowchart LR
    U([你说的话]) --> D{什么语言?}
    D -- 英文 --> EN[原版英文引擎<br/>64 万行规则]
    D -- 中文 --> N[归一化<br/>繁转简 · 全角转半角]
    N --> M1[安全]
    N --> M2[记忆]
    N --> M3[计算 · 单位]
    N --> M4[农历 · 地理]
    N --> M5[诗词 · 常识]
    N --> M6[闲聊 · 兜底]
    M1 & M2 & M3 & M4 & M5 & M6 --> A{{得分最高者胜出}}
    A --> R([回复])
    EN --> R
```

每个模块都对这句话提一个候选回复并打分，最高分胜出，没被选中的不留痕迹。加上 `-v` 就能看到是谁答的，每句回复都有据可查。

中文引擎约 0.1 秒启动。英文引擎有 64 万行代码，第一次说英文时才载入，要等几秒。

| 路径 | 内容 |
|---|---|
| [`bot_cn/`](bot_cn) | 中文引擎，约 1700 行 Python |
| [`bot_cn/data/`](bot_cn/data) | 它知道的一切，都是能直接编辑的文本 |
| [`bot_cn/router.py`](bot_cn/router.py) | 按语言选引擎，让两边共享你的名字 |
| [`bot/`](bot) | 原版英文引擎，一字未改 |
| [`pybot.py`](pybot.py) | 命令行 |

## 🎓 教它一句新话

不用训练，不用写代码。打开 `bot_cn/data/know_home.txt`，加几行：

```text
T 水壶除水垢
? 水壶|热水壶 & 水垢|除垢
= 水和白醋按一比一倒半壶……
+ 多久 | 泡半小时左右。
```

| 标记 | 意思 |
|:-:|---|
| `T` | 标题 |
| `?` | 什么时候触发：`&` 隔开的每组都要命中，每组是一个正则 |
| `=` | 回答，写多行就随机挑一句 |
| `+` | 追问「要多久」「为什么」时的回答 |

保存，重启，它就会了。完整格式见 [`scripted.py`](bot_cn/modules/scripted.py) 开头。

## 🙅 它不会什么

规则里没有的，它答不上来，会直接说不知道，偶尔也会答偏。中文规则的规模远小于原版英文，问题稍偏一点就可能没有答案。

它不能写代码和长文，不能翻译整句，也查不到天气、新闻、股价。

> [!IMPORTANT]
> 健康、法律、理财内容只是一般常识，不能代替专业意见。求助电话和急救建议在 2026 年 12 月对照公开资料核对过，其余条目没有逐条查证。遇到紧急情况请直接拨打 120、110 或 119。

## 🧪 测试

```sh
python3 -m unittest tests.test_cn     # 中文引擎，几秒
python3 -m unittest tests.test_cli    # 命令行和英文引擎，约半分钟
```

## 🙏 来源和许可

[Apache License 2.0](LICENSE)。

- `bot/` 原样取自 [huggingface/pybot](https://github.com/huggingface/pybot) 的 `7d63c7f`；`pybot.py` 和 `tests/test_cli.py` 由它的同名文件修改而来。
- 繁简对照表取自 [OpenCC](https://github.com/BYVoid/OpenCC)（Apache-2.0）。
- 农历表由 lunar_python 生成，并用 lunardate 核对。

<p align="center"><sub>如果它答对了，是规则写得好。如果答错了，你可以打开文件改掉它。</sub></p>
