"""
HTML 模板 - 高级二次元 UI 重构版 (精装毛玻璃 & 游戏UI排版)
包含玩家基础卡片 & 英雄详细卡片
"""
import time as _time
from typing import Dict, Any, List


def _esc(s: str) -> str:
    """基础 HTML 转义"""
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _grade_color(g: str) -> str:
    """段位颜色映射"""
    m = {
        "SSS": "#FF4A4A", "SS": "#FF7A4A", "S": "#FFB14A",
        "A": "#C084FC", "B": "#60A5FA", "C": "#34D399", "D": "#9CA3AF"
    }
    return m.get(str(g).upper().strip(), "#4B5563")


def _delta_html(d) -> str:
    """积分变动符号"""
    try:
        d = int(d)
    except Exception:
        return '<span class="delta none">--</span>'
    if d > 0:
        return f'<span class="delta up">+{d}</span>'
    if d < 0:
        return f'<span class="delta down">{d}</span>'
    return '<span class="delta flat">0</span>'


def _rank_bg(r: int, t: int) -> str:
    """排名背景渐变"""
    if r == 1:
        return "linear-gradient(135deg, rgba(250,204,21,0.2), rgba(202,138,4,0.1))"
    if r <= 3:
        return "linear-gradient(135deg, rgba(226,232,240,0.15), rgba(148,163,184,0.05))"
    if t > 0 and r <= max(3, int(t * 0.3)):
        return "linear-gradient(135deg, rgba(96,165,250,0.15), rgba(59,130,246,0.05))"
    return "background: rgba(255,255,255,0.02)"


def _rank_color(r: int, t: int) -> str:
    """排名数字颜色"""
    if r == 1: return "#FDE047"
    if r <= 3: return "#F1F5F9"
    if t > 0 and r <= max(3, int(t * 0.3)): return "#93C5FD"
    return "#9CA3AF"


# ==================== CSS 共享样式 ====================
CSS = """
/* ===== CSS Reset & Fonts ===== */
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Helvetica Neue", sans-serif;
    background: #09090B;
    min-height: 100vh;
    padding: 32px 24px;
    color: #F8FAFC;
    position: relative;
    overflow-x: hidden;
    line-height: 1.5;
}
body::before {
    content: ''; position: fixed; top: -20vh; right: -10vw;
    width: 60vw; height: 60vh;
    background: radial-gradient(ellipse at center, rgba(159,18,57,0.15) 0%, transparent 60%);
    border-radius: 50%; pointer-events: none; z-index: 0; filter: blur(60px);
}
body::after {
    content: ''; position: fixed; bottom: -20vh; left: -10vw;
    width: 50vw; height: 50vh;
    background: radial-gradient(ellipse at center, rgba(30,58,138,0.15) 0%, transparent 60%);
    border-radius: 50%; pointer-events: none; z-index: 0; filter: blur(60px);
}

.container {
    max-width: 800px; margin: 0 auto;
    position: relative; z-index: 1;
    display: flex; flex-direction: column; gap: 20px;
}

/* ===== iOS Glassmorphism Card ===== */
.glass-card {
    background: rgba(20, 20, 25, 0.6);
    backdrop-filter: blur(24px) saturate(180%);
    -webkit-backdrop-filter: blur(24px) saturate(180%);
    border-radius: 28px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    box-shadow: 0 16px 40px rgba(0, 0, 0, 0.4), inset 0 1px 0 rgba(255, 255, 255, 0.05);
    padding: 28px; position: relative; overflow: hidden;
}

.acg-title {
    font-size: 16px; font-weight: 800; color: #fff;
    letter-spacing: 2px; text-transform: uppercase;
    display: flex; align-items: center; gap: 12px;
    margin-bottom: 20px;
}
.acg-title::before {
    content: ''; display: block; width: 4px; height: 16px;
    background: #E11D48; border-radius: 2px;
    box-shadow: 0 0 10px rgba(225, 29, 72, 0.6);
}

/* Profile */
.profile-header { display: flex; align-items: center; gap: 28px; }
.avatar-frame { position: relative; width: 100px; height: 100px; flex-shrink: 0; }
.avatar-frame img {
    width: 100%; height: 100%; object-fit: cover;
    border-radius: 24px;
    background: #1E1E24;
    clip-path: polygon(10% 0, 90% 0, 100% 10%, 100% 90%, 90% 100%, 10% 100%, 0 90%, 0 10%);
}
.profile-info { flex: 1; min-width: 0; }
.player-name {
    font-size: 28px; font-weight: 900; color: #FFF;
    line-height: 1.1; margin-bottom: 10px;
    -webkit-text-stroke: 0.5px rgba(255,255,255,0.2);
    text-shadow: 0 4px 16px rgba(0,0,0,0.6), 0 0 8px rgba(255,255,255,0.1);
}
.tags-row { display: flex; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; }
.tag {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px; padding: 4px 10px;
    font-size: 13px; font-weight: 600; color: #E2E8F0;
    display: flex; align-items: center; gap: 6px;
}
.tag.rank { background: rgba(225, 29, 72, 0.1); border-color: rgba(225, 29, 72, 0.2); color: #FDA4AF; }
.tag img { width: 18px; height: 18px; object-fit: contain; }

.role-id-text {
    font-size: 13px; font-weight: 600; color: #64748B;
    display: flex; align-items: center; gap: 4px;
    margin-bottom: 8px;
}

/* Stats Grid */
.stats-grid {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 12px;
}
.stat-card {
    background: rgba(0, 0, 0, 0.2);
    border: 1px solid rgba(255, 255, 255, 0.03);
    border-radius: 16px; padding: 16px;
    display: flex; flex-direction: column; gap: 4px;
}
.stat-label { font-size: 12px; color: #64748B; font-weight: 500; }
.stat-value {
    font-size: 20px; font-weight: 800; color: #F8FAFC;
    font-family: "DIN Alternate", -apple-system, sans-serif;
}

/* Matches */
.matches-list { display: flex; flex-direction: column; gap: 8px; }
.match-row {
    display: flex; align-items: stretch;
    background: rgba(255, 255, 255, 0.02);
    border: 1px solid rgba(255, 255, 255, 0.04);
    border-radius: 16px; overflow: hidden;
}
.match-rank {
    width: 64px; display: flex; flex-direction: column; align-items: center; justify-content: center;
    border-right: 1px solid rgba(255,255,255,0.03);
}
.rank-num { font-size: 20px; font-weight: 900; font-family: "DIN Alternate"; line-height: 1; }
.rank-total { font-size: 11px; color: rgba(255,255,255,0.4); margin-top: 4px; font-weight: 600; }

.match-body {
    flex: 1; display: flex; align-items: center; padding: 12px 16px; gap: 16px;
}
.hero-avatar {
    width: 48px; height: 48px; border-radius: 12px; object-fit: cover;
    background: #27272A;
    -webkit-mask-image: linear-gradient(to bottom, #000 70%, transparent);
}
.match-details { flex: 1; display: flex; flex-direction: column; gap: 6px; }
.data-row { display: flex; align-items: center; gap: 16px; font-size: 14px; font-weight: 600; }
.data-item { display: flex; align-items: center; gap: 6px; color: #94A3B8; }
.data-item span { color: #F8FAFC; font-family: "DIN Alternate"; font-size: 15px; }

.meta-row { display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: #64748B; font-weight: 500; }
.delta.up { color: #34D399; }
.delta.down { color: #F87171; }
.delta.flat { color: #9CA3AF; }

/* Heroes Grid (用于基础卡片) */
.heroes-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
.hero-card {
    background: rgba(0,0,0,0.2); border-radius: 20px; border: 1px solid rgba(255,255,255,0.04);
    overflow: hidden; display: flex; flex-direction: column;
}
.hero-banner {
    height: 90px; position: relative;
    -webkit-mask-image: linear-gradient(to bottom, #000 40%, transparent 100%);
}
.hero-banner img { width: 100%; height: 100%; object-fit: cover; }
.hero-name {
    position: absolute; bottom: 8px; left: 16px; font-size: 18px; font-weight: 900;
    -webkit-text-stroke: 0.5px rgba(0,0,0,0.5); text-shadow: 0 2px 8px rgba(0,0,0,0.8);
}
.hero-data { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; padding: 0 12px 12px; }
.hd-item { display: flex; flex-direction: column; align-items: center; }
.hd-val { font-size: 13px; font-weight: 700; color: #F1F5F9; font-family: "DIN Alternate"; }
.hd-lbl { font-size: 10px; color: #64748B; font-weight: 500; transform: scale(0.9); }

/* Weapons Grid */
.weapons-grid { display: flex; flex-direction: column; gap: 12px; }
.weapon-card {
    display: flex; align-items: center; gap: 16px; padding: 12px 16px;
    background: rgba(0,0,0,0.2); border-radius: 16px; border: 1px solid rgba(255,255,255,0.04);
}
.weapon-icon { width: 48px; height: 48px; object-fit: contain; filter: drop-shadow(0 4px 8px rgba(0,0,0,0.5)); }
.weapon-name { width: 80px; font-size: 15px; font-weight: 700; color: #F8FAFC; }
.weapon-data { flex: 1; display: flex; justify-content: space-between; font-size: 13px; color: #94A3B8; font-weight: 500; }
.weapon-data span { color: #FFF; font-weight: 700; font-family: "DIN Alternate"; margin-left: 4px; }

/* 英雄详细卡片专用样式 */
.hero-detail-grid {
    display: flex;
    flex-direction: column;
    gap: 24px;
}
.hero-detail-card {
    background: rgba(30, 30, 35, 0.6);
    backdrop-filter: blur(20px);
    border-radius: 28px;
    border: 1px solid rgba(255,255,255,0.05);
    overflow: hidden;
}
.hero-detail-header {
    position: relative;
    height: 120px;
    background-size: cover;
    background-position: center;
    mask-image: linear-gradient(to bottom, #000 50%, transparent 100%);
    display: flex;
    align-items: flex-end;
    padding: 20px;
}
.hero-detail-avatar {
    width: 80px; height: 80px; border-radius: 20px; border: 2px solid rgba(255,255,255,0.1);
    object-fit: cover; background: #1E1E24;
}
.hero-detail-name {
    font-size: 28px; font-weight: 900; color: #fff;
    margin-left: 20px;
    text-shadow: 0 4px 12px rgba(0,0,0,0.8);
}
.hero-stats-row {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 12px; padding: 20px;
}
.hero-stat {
    text-align: center;
    background: rgba(0,0,0,0.3);
    border-radius: 16px; padding: 12px 8px;
}
.hero-stat-value {
    font-size: 22px; font-weight: 800; font-family: "DIN Alternate";
    color: #F8FAFC;
}
.hero-stat-desc {
    font-size: 11px; color: #64748B; font-weight: 600; margin-top: 4px;
}

.footer { text-align: center; margin-top: 10px; font-size: 12px; color: #475569; font-weight: 600; letter-spacing: 1px; }
"""


def _format_time(time_val) -> str:
    """格式化时间：兼容字符串和时间戳"""
    if not time_val:
        return "--"
    time_val = str(time_val).strip()
    # 尝试作为时间戳解析（整数或浮点数）
    try:
        ts = float(time_val)
        if ts > 1000000000:  # 可能是毫秒/秒级时间戳
            if ts > 1e12:
                ts = ts / 1000
            return _time.strftime("%m-%d %H:%M", _time.localtime(ts))
    except:
        pass
    # 尝试作为 datetime 字符串解析，保留月-日 时:分
    try:
        from datetime import datetime
        if "T" in time_val:
            dt = datetime.strptime(time_val, "%Y-%m-%dT%H:%M:%S")
        else:
            dt = datetime.strptime(time_val, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%m-%d %H:%M")
    except:
        pass
    # 直接返回前16个字符（如果长度够）
    return time_val[:16] if len(time_val) >= 16 else time_val


def build_player_card_html(
    data: dict,
    show_heroes: bool = False,
    show_weapons: bool = False,
    max_matches: int = 10,
    viewport_width: int = 800,
) -> str:
    """生成玩家战绩卡片 HTML"""
    nickname = _esc(data.get("nickname", "Unknown"))
    rank_str = _esc(data.get("rank", "--"))
    score = _esc(data.get("score", "0"))
    games = _esc(data.get("games", "0"))
    server_desc = _esc(data.get("server_desc", "Unknown"))
    avatar_url = str(data.get("icon", "") or "").strip()
    detail = data.get("detail") or {}
    level_img = str(detail.get("level_img", "") or "").strip()
    role_id = _esc(str(data.get("role_id", "N/A")))

    avatar_html = f'<img src="{avatar_url}" />' if avatar_url else '<div style="width:100%;height:100%;background:#333;"></div>'
    rank_img_tag = f'<img src="{level_img}" />' if level_img else ""

    # Overview stats
    overview_items = data.get("overview") or []
    stat_cards = ""
    for it in overview_items:
        v = _esc(str(it.get("value", "--")))
        d = _esc(str(it.get("desc", "")))
        stat_cards += f'<div class="stat-card"><span class="stat-label">{d}</span><div class="stat-value">{v}</div></div>'

    # Match history
    matches = (data.get("matches") or [])[:max_matches]
    match_rows = ""
    for m in matches:
        r = int(m.get("rank", 0) or 0)
        t = int(m.get("total_users_count", 60) or 60)
        ha = str(m.get("hero_avatar", "") or "").strip()
        kill = int(m.get("kill_times", 0) or 0)
        dmg = int(m.get("damage", 0) or 0)
        g = str(m.get("grade", "") or "")
        rd = m.get("rating_delta", 0)
        mr = _esc(str(m.get("rating", "") or ""))
        time_val = m.get("time", "")
        tstr = _format_time(time_val)

        hi = f'<img class="hero-avatar" src="{ha}" />' if ha else '<div class="hero-avatar"></div>'
        gc = _grade_color(g)

        match_rows += f"""
        <div class="match-row">
            <div class="match-rank" style="{_rank_bg(r, t)}">
                <span class="rank-num" style="color:{_rank_color(r,t)}">#{r}</span>
                <span class="rank-total">/ {t}</span>
            </div>
            <div class="match-body">
                {hi}
                <div class="match-details">
                    <div class="data-row">
                        <div class="data-item">击杀 <span>{kill}</span></div>
                        <div class="data-item">伤害 <span>{dmg:,}</span></div>
                        <div class="data-item">评级 <span style="color:{gc}">{g or '-'}</span></div>
                    </div>
                    <div class="meta-row">
                        <span>{tstr}</span>
                        <span>{mr} {_delta_html(rd)}</span>
                    </div>
                </div>
            </div>
        </div>"""

    matches_block = f'<div class="glass-card"><div class="acg-title">Match History</div><div class="matches-list">{match_rows}</div></div>' if match_rows else ""

    # Heroes (Compact)
    heroes_block = ""
    if show_heroes and data.get("heroes"):
        hc = ""
        for h in data.get("heroes"):
            hn = _esc(str(h.get("name", "?")))
            hi = str(h.get("img", "") or h.get("hero_avatar", "") or "").strip()
            hd = h.get("data") or {}
            hc += f"""
            <div class="hero-card">
                <div class="hero-banner">
                    <img src="{hi}" />
                    <div class="hero-name">{hn}</div>
                </div>
                <div class="hero-data">
                    <div class="hd-item"><span class="hd-val">{_esc(str(hd.get('game_count',0)))}</span><span class="hd-lbl">场次</span></div>
                    <div class="hd-item"><span class="hd-val">{_esc(str(hd.get('use_percent','0%')))}</span><span class="hd-lbl">使用率</span></div>
                    <div class="hd-item"><span class="hd-val">{_esc(str(hd.get('kd','0')))}</span><span class="hd-lbl">K/D</span></div>
                    <div class="hd-item"><span class="hd-val">{_esc(str(hd.get('avg_damage',0)))}</span><span class="hd-lbl">均伤</span></div>
                    <div class="hd-item"><span class="hd-val">{_esc(str(hd.get('rank_1_rate','0%')))}</span><span class="hd-lbl">夺冠率</span></div>
                </div>
            </div>"""
        heroes_block = f'<div class="glass-card"><div class="acg-title">Hero Statistics</div><div class="heroes-grid">{hc}</div></div>'

    # Weapons
    weapons_block = ""
    if show_weapons and data.get("weapons"):
        wc = ""
        for w in data.get("weapons"):
            wn = _esc(str(w.get("name", "")))
            wi = str(w.get("img", "") or w.get("weapon_icon", "") or "").strip()
            wd = w.get("data") or {}
            wc += f"""
            <div class="weapon-card">
                <img class="weapon-icon" src="{wi}" />
                <div class="weapon-name">{wn}</div>
                <div class="weapon-data">
                    <div>场次<span>{_esc(str(wd.get('game_count',0)))}</span></div>
                    <div>均伤<span>{_esc(str(wd.get('avg_damage',0)))}</span></div>
                    <div>最高<span>{_esc(str(wd.get('max_weapon_damage',0)))}</span></div>
                    <div>击杀<span>{_esc(str(wd.get('kill_times',0)))}</span></div>
                </div>
            </div>"""
        weapons_block = f'<div class="glass-card"><div class="acg-title">Weapon Analytics</div><div class="weapons-grid">{wc}</div></div>'

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width={viewport_width}, initial-scale=1.0">
<style>{CSS}</style>
</head>
<body>
<div class="container">
    <div class="glass-card">
        <div class="profile-header">
            <div class="avatar-frame">{avatar_html}</div>
            <div class="profile-info">
                <div class="player-name">{nickname}</div>
                <div class="role-id-text">ID: {role_id}</div>
                <div class="tags-row">
                    <div class="tag rank">{rank_img_tag} {rank_str}</div>
                    <div class="tag">Server | {server_desc}</div>
                </div>
                <div class="tags-row" style="margin-bottom:0;">
                    <div class="tag">积分 {score}</div>
                    <div class="tag">总场次 {games}</div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="glass-card">
        <div class="acg-title">Data Overview</div>
        <div class="stats-grid">{stat_cards}</div>
    </div>
    
    {matches_block}
    {heroes_block}
    {weapons_block}
    
    <div class="footer">NARAKA: BLADEPOINT · DATA PROVIDED BY API</div>
</div>
</body>
</html>"""
    return html


def build_hero_detail_html(
    data: dict = None,
    player_name: str = None,
    hero_data: dict = None,
    hero_id: str = None,
    viewport_width: int = 800,
    **kwargs
) -> str:
    """
    生成英雄详细数据卡片（用于 /naraka_detail 命令）
    """
    # ---- 解析实际数据来源 ----
    if hero_data is not None:
        heroes_list = hero_data.get("heroes", [])
        nickname = player_name or hero_data.get("player_name", "Unknown")
    elif data is not None:
        nickname = data.get("nickname", "Unknown")
        heroes_list = data.get("heroes", [])
    else:
        return f"""<html><head><meta charset="UTF-8"><style>{CSS}</style></head><body>
        <div class="container"><div class="glass-card" style="text-align:center;padding:40px;">
        未提供任何数据。
        </div></div></body></html>"""

    if not heroes_list:
        return f"""<html><head><meta charset="UTF-8"><style>{CSS}</style></head><body>
        <div class="container"><div class="glass-card" style="text-align:center;padding:40px;">
        暂无英雄详细数据（当前数据源可能不支持）。
        </div></div></body></html>"""

    # 如果指定了 hero_id，只显示该英雄
    if hero_id:
        heroes_list = [h for h in heroes_list if str(h.get("hero_id", "")) == hero_id]
        if not heroes_list:
            return f"""<html><head><meta charset="UTF-8"><style>{CSS}</style></head><body>
            <div class="container"><div class="glass-card" style="text-align:center;padding:40px;">
            未找到英雄 ID: {_esc(hero_id)}
            </div></div></body></html>"""

    # ---- 构建英雄卡片 ----
    # 【注意！】这里必须严格顶格缩进，与上面的 if 同级
    cards_html = ""

    for h in heroes_list:
        name = _esc(str(h.get("name", "?")))
        img = str(h.get("img", "") or h.get("hero_avatar", "") or "").strip()
        raw_data = h.get("data", {})

        # 兼容列表/字典格式
        if isinstance(raw_data, list):
            d = {}
            for item in raw_data:
                key = item.get("name", "")
                val = item.get("value", 0)
                key_map = {
                    "场次": "game_count",
                    "使用率": "use_percent",
                    "K/D": "kd",
                    "场均伤害": "avg_damage",
                    "夺冠率": "rank_1_rate",
                    "前五率": "top_5_rate",
                    "场均存活": "avg_survive_time",
                    "最高击杀": "max_kill",
                }
                mapped = key_map.get(key, key)
                d[mapped] = val
        elif isinstance(raw_data, dict):
            d = raw_data
        else:
            d = {}

        stats_items = [
            ("场次", d.get("game_count", 0)),
            ("使用率", d.get("use_percent", "0%")),
            ("K/D", d.get("kd", 0)),
            ("场均伤害", d.get("avg_damage", 0)),
            ("夺冠率", d.get("rank_1_rate", "0%")),
            ("前五率", d.get("top_5_rate", "0%")),
            ("场均存活", d.get("avg_survive_time", "0s")),
            ("最高击杀", d.get("max_kill", 0)),
        ]
        stat_html = ""
        for label, val in stats_items:
            stat_html += f"""
            <div class="hero-stat">
                <div class="hero-stat-value">{_esc(str(val))}</div>
                <div class="hero-stat-desc">{label}</div>
            </div>"""

        bg_style = f'background-image: url("{img}");' if img else "background: #1e1e24;"
        cards_html += f"""
        <div class="hero-detail-card">
            <div class="hero-detail-header" style="{bg_style}">
                {f'<img class="hero-detail-avatar" src="{img}" />' if img else ''}
                <div class="hero-detail-name">{name}</div>
            </div>
            <div class="hero-stats-row">{stat_html}</div>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width={viewport_width}, initial-scale=1.0">
<style>{CSS}</style>
</head>
<body>
<div class="container">
    <div class="glass-card" style="margin-bottom:20px;">
        <div class="acg-title">Hero Report · {_esc(nickname)}</div>
        <div class="hero-detail-grid">{cards_html}</div>
    </div>
    <div class="footer">NARAKA: BLADEPOINT · DETAILED HERO ANALYSIS</div>
</div>
</body>
</html>"""
    return html