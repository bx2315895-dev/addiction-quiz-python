import os
import json
import base64
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path

from flask import Flask, render_template, request, jsonify, abort
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# ============ 数据配置 ============
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "quiz_data.db"

USE_SUPABASE = bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_ROLE_KEY"))

if USE_SUPABASE:
    from supabase import create_client

    supabase = create_client(
        os.getenv("SUPABASE_URL"),
        os.getenv("SUPABASE_SERVICE_ROLE_KEY"),
    )


# ============ 问卷数据 ============
MEDIA_LIST = [
    {
        "id": "short-video",
        "title": "短视频",
        "subtitle": "刷到停不下来？",
        "emoji": "📱",
        "verb": "刷",
        "noun": "短视频",
    },
    {
        "id": "game",
        "title": "手机游戏",
        "subtitle": "再来一局？",
        "emoji": "🎮",
        "verb": "打",
        "noun": "游戏",
    },
    {
        "id": "alcohol-tobacco",
        "title": "烟酒",
        "subtitle": "放松一下？",
        "emoji": "🍺",
        "verb": "用",
        "noun": "烟酒",
    },
    {
        "id": "betel-nut",
        "title": "槟榔",
        "subtitle": "嚼一颗提提神？",
        "emoji": "🌰",
        "verb": "嚼",
        "noun": "槟榔",
    },
]

MEDIA_MAP = {m["id"]: m for m in MEDIA_LIST}

OPTION_LABELS = ["几乎没有", "偶尔", "经常", "总是"]
OPTION_VALUES = [0, 1, 2, 3]


def get_questions(medium):
    verb = medium["verb"]
    noun = medium["noun"]
    return [
        {"id": 1, "text": f'即使没在{verb}，脑子里也常回放刚才的内容，或想着"再{verb}一会儿"。'},
        {"id": 2, "text": '一旦被迫停下（比如没电、被收手机、没东西可用），我会莫名烦躁、无聊或焦虑。'},
        {"id": 3, "text": f'{verb}{noun}的时间越来越长，以前半小时够，现在一小时也不满足。'},
        {"id": 4, "text": f'我试过"只{verb}10分钟"，但经常失败。'},
        {"id": 5, "text": f'以前喜欢的运动、画画、和朋友见面，现在觉得"没{verb}{noun}有意思"。'},
        {"id": 6, "text": "即使已经影响到睡眠、作业或心情，我还是停不下来。"},
        {"id": 7, "text": "我会对家人或朋友隐瞒自己实际花了多少时间在这件事上。"},
        {"id": 8, "text": '当我无聊、内疚、焦虑时，我会用它让自己暂时"关机"。'},
        {"id": 9, "text": "因为它，我耽误过学习、工作、重要约定或人际关系。"},
    ]


RESULT_PROFILES = [
    {
        "id": "sober",
        "label": "人间清醒",
        "mascot": "绿老头",
        "color_theme": "mint",
        "emoji": "🟢",
        "tagline": "你和使用习惯的距离，刚刚好",
        "description": "这件事能给你带来快乐，但不会替你做任何决定。你仍然保留着丰富的快乐来源，也能在想做停的时候停下来。",
        "fact": '小知识：能让人快乐的东西不一定危险，危险的是"只有它才能让你快乐"。',
        "suggestion": "继续保持你的多元快乐来源，偶尔也可以不带手机出门走走。",
    },
    {
        "id": "tipsy",
        "label": "微醺玩家",
        "mascot": "小黄鸭",
        "color_theme": "butter",
        "emoji": "🟡",
        "tagline": "偶尔上头，但还能自己踩刹车",
        "description": "它确实给了你不少即时满足，有时候你会比原计划多用一会儿。但总体上，方向盘还在你手里。",
        "fact": '小知识：大脑喜欢"不确定的奖励"，刷到下一个、再开一局、再来一口的期待感，比事情本身更容易让人停不下来。',
        "suggestion": '试试给自己定一个"结束仪式"，比如设闹钟、把 app 放到手机第二屏，或者用具体活动替代。',
    },
    {
        "id": "catcher",
        "label": "快乐捕手",
        "mascot": "小狐狸",
        "color_theme": "coral",
        "emoji": "🟠",
        "tagline": "习惯开始替你做一些决定了",
        "description": "你花在上面的时间和精力已经明显变多，有时也会因为它推掉其他事。你可能已经隐约觉得有点不对劲，但还没想好怎么办。",
        "fact": '小知识：当我们反复用同一种方式逃避压力，大脑会慢慢忘记其他解压方式，仿佛只有它才能"救命"。',
        "suggestion": '给自己设一个"无 X 时段"，同时找一个能替代它的具体活动，比如散步、打球、和朋友聊天。',
    },
    {
        "id": "trapped",
        "label": "困住的冒险家",
        "mascot": "蓝鲸",
        "color_theme": "ink",
        "emoji": "🔵",
        "tagline": "是时候给自己一个暂停键了",
        "description": "这件事已经在很大程度上影响了你的生活、情绪或人际关系。你可能试过很多次控制，但都失败了。这不是软弱，是大脑被反复训练成了这样。",
        "fact": '小知识：成瘾的本质不是"意志力差"，而是大脑的奖赏系统被反复激活后变得不敏感，需要更强的刺激才能感到满足。',
        "suggestion": "和信任的人聊聊，或寻求学校心理老师、医院心理科的帮助。求助是勇敢，不是羞耻。",
    },
]

DISCLAIMER = "本测试仅供科普与自我觉察使用，不能替代医学诊断。如果你或身边的人因为某种行为感到非常痛苦、无法自控，建议寻求专业心理或医疗机构的帮助。"


# ============ 工具函数 ============
def calculate_result(scores):
    total_score = sum(scores)
    high_items_count = sum(1 for s in scores if s >= 2)

    if total_score <= 6 and high_items_count <= 1:
        profile = RESULT_PROFILES[0]
    elif (7 <= total_score <= 12) or (2 <= high_items_count <= 3):
        profile = RESULT_PROFILES[1]
    elif (13 <= total_score <= 20) or (4 <= high_items_count <= 5):
        profile = RESULT_PROFILES[2]
    else:
        profile = RESULT_PROFILES[3]

    return {
        "profile": profile,
        "total_score": total_score,
        "high_items_count": high_items_count,
        "max_score": len(scores) * 3,
    }


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    if USE_SUPABASE:
        return
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                medium TEXT NOT NULL,
                scores TEXT NOT NULL,
                total_score INTEGER NOT NULL,
                high_items_count INTEGER NOT NULL,
                result_label TEXT NOT NULL,
                user_agent TEXT
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_quiz_results_medium_created ON quiz_results(medium, created_at DESC)"
        )


# ============ 路由 ============
@app.route("/")
def index():
    return render_template("index.html", media_list=MEDIA_LIST, disclaimer=DISCLAIMER)


@app.route("/quiz/<medium_id>")
def quiz_page(medium_id):
    medium = MEDIA_MAP.get(medium_id)
    if not medium:
        abort(404)
    questions = get_questions(medium)
    return render_template(
        "quiz.html",
        medium=medium,
        questions=questions,
        option_labels=OPTION_LABELS,
        option_values=OPTION_VALUES,
        disclaimer=DISCLAIMER,
    )


@app.route("/result")
def result_page():
    data_param = request.args.get("d")
    if not data_param:
        return render_template("error.html", message="没有找到测试结果", disclaimer=DISCLAIMER)

    try:
        decoded = json.loads(base64.b64decode(data_param).decode("utf-8"))
        medium_id = decoded.get("medium")
        scores = decoded.get("scores", [])
    except Exception:
        return render_template("error.html", message="测试结果链接无效", disclaimer=DISCLAIMER)

    medium = MEDIA_MAP.get(medium_id)
    if not medium or len(scores) != 9:
        return render_template("error.html", message="测试结果链接无效", disclaimer=DISCLAIMER)

    result = calculate_result(scores)
    result["medium"] = medium
    result["scores"] = scores

    return render_template(
        "result.html",
        result=result,
        disclaimer=DISCLAIMER,
    )


@app.route("/api/submit", methods=["POST"])
def submit_result():
    try:
        body = request.get_json(force=True)
        medium = body.get("medium")
        scores = body.get("scores", [])
        total_score = body.get("totalScore")
        high_items_count = body.get("highItemsCount")
        result_label = body.get("resultLabel")
        user_agent = request.headers.get("User-Agent")

        if not medium or not isinstance(scores, list) or not isinstance(total_score, int):
            return jsonify({"error": "Invalid payload"}), 400

        now = datetime.utcnow().isoformat()

        if USE_SUPABASE:
            supabase.table("quiz_results").insert(
                {
                    "created_at": now,
                    "medium": medium,
                    "scores": scores,
                    "total_score": total_score,
                    "high_items_count": high_items_count,
                    "result_label": result_label,
                    "user_agent": user_agent,
                }
            ).execute()
        else:
            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO quiz_results
                    (created_at, medium, scores, total_score, high_items_count, result_label, user_agent)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        now,
                        medium,
                        json.dumps(scores),
                        total_score,
                        high_items_count,
                        result_label,
                        user_agent,
                    ),
                )

        return jsonify({"success": True}), 200
    except Exception as e:
        app.logger.error(f"Submit error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/results")
def list_results():
    """简单的数据查询接口，可用于管理后台"""
    try:
        if USE_SUPABASE:
            res = supabase.table("quiz_results").select("*").order("created_at", desc=True).limit(100).execute()
            rows = res.data
        else:
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT * FROM quiz_results ORDER BY created_at DESC LIMIT 100"
                ).fetchall()
                rows = [dict(r) for r in rows]
                for r in rows:
                    r["scores"] = json.loads(r["scores"])
        return jsonify({"data": rows}), 200
    except Exception as e:
        app.logger.error(f"List error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/admin")
def admin_page():
    """极简数据看板"""
    try:
        if USE_SUPABASE:
            res = supabase.table("quiz_results").select("*").order("created_at", desc=True).limit(200).execute()
            rows = res.data
        else:
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT * FROM quiz_results ORDER BY created_at DESC LIMIT 200"
                ).fetchall()
                rows = [dict(r) for r in rows]
                for r in rows:
                    r["scores"] = json.loads(r["scores"])
        return render_template("admin.html", rows=rows, disclaimer=DISCLAIMER)
    except Exception as e:
        app.logger.error(f"Admin error: {e}")
        return render_template("error.html", message="无法加载数据看板", disclaimer=DISCLAIMER)


# ============ 启动 ============
init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
