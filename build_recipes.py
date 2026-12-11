"""
Генератор статической объединённой базы рецептов Енота Матраса (LeBwa + WotStat)
для публикации на GitHub Pages / Cloudflare Pages.
Использует только стандартную библиотеку Python.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(BASE_DIR, "data", "recipes.json")

WOTSTAT_ENDPOINTS = (
    "https://ru.wotstat.info/api/db/",
    "https://mtstat.info/api/db/",
)
REBALANCE_UTC = "2026-12-09 05:15:00"

GOAL_META = [
    {"key": "lootbox", "name": "Контейнеры", "icon": "🎁"},
    {"key": "fragment", "name": "Фрагмент", "icon": "🧩"},
    {"key": "gold", "name": "Золото", "icon": "🟡"},
    {"key": "crystal", "name": "Боны", "icon": "🎟️"},
    {"key": "freeXP", "name": "Своб. опыт", "icon": "⭐"},
    {"key": "credits", "name": "Кредиты", "icon": "🪙"},
    {"key": "premium", "name": "Премиум", "icon": "⏳"},
    {"key": "equipCoin", "name": "Компоненты", "icon": "⚙️"},
    {"key": "other", "name": "Прочее", "icon": "🧰"},
]
GOAL_MAP = {g["key"]: g for g in GOAL_META}

LABELS = {
    "credits": "Кредиты",
    "gold": "Золото",
    "crystal": "Боны",
    "freeXP": "Свободный опыт",
    "equipCoin": "Компоненты",
    "premium": "Дни танкового премиум аккаунта",
    "premiumPlus": "Дни танкового премиум аккаунта",
    "nyLootboxFragment": "Фрагмент новогоднего контейнера",
    "demountKit": "Демонтажный набор",
    "recertificationForm": "Бланк переподготовки",
    "booster_credits": "Личный резерв к серебру (+50%)",
    "booster_xp": "Улучшенный личный резерв (+100% к боевому опыту)",
    "booster_free_xp_and_crew_xp": "Улучшенный личный резерв (+300% к своб. опыту и опыту экипажа)",
    "universalBrochure": "Универсальная брошюра",
    "universalGuide": "Универсальное руководство",
    "universalBook": "Универсальное пособие",
    "personalBook": "Персональное учебное пособие",
    "brochure:ussr": "Учебная брошюра (СССР)",
    "sixthSenseBattleBooster": "Повышенное внимание",
    "fireFightingBattleBooster": "Искусство сбивать пламя",
    "pedantBattleBooster": "Разложить снаряды",
    "rancorousBattleBooster": "Концентрация на цели",
    "lastEffortBattleBooster": "Долг превыше всего",
    "camouflageBattleBooster": "Укрытия на местности",
    "improvedVentilationBattleBooster": "Продувка воздуховодов",
    "improvedSightsBattleBooster": "Очистка линз",
    "aimingStabilizerBattleBooster": "Смазка стабилизаторов",
    "coatedOpticsBattleBooster": "Калибровка оптики",
    "rammerBattleBooster": "Рациональная боеукладка",
    "smoothDrivingBattleBooster": "Тонкости работы КПП",
    "smoothTurretBattleBooster": "Без резких движений",
    "virtuosoBattleBooster": "Полоса препятствий",
    "enhancedAimDrivesBattleBooster": "Настройка прицела",
    "improvedConfigurationBattleBooster": "Предбоевое ТО",
    "additInvisibilityDeviceBattleBooster": "Асбестовая обмотка",
    "turbochargerBattleBooster": "Замена топливных фильтров",
    "xpDirectivesBattleBooster1": "Руководство по тактике, тип 1",
    "creditsDirectivesBattleBooster1": "Доплата за выслугу, тип 1",
    "comboXpDirectivesBattleBooster1": "Данные аэрофотосъёмки, тип 1",
    "xpDirectivesBattleBooster2": "Руководство по тактике, тип 2",
    "creditsDirectivesBattleBooster2": "Доплата за выслугу, тип 2",
    "comboXpDirectivesBattleBooster2": "Данные аэрофотосъёмки, тип 2",
    "modernizedAimDrivesAimingStabilizer1": "Система управления огнём Т1",
    "modernizedDamageVentilation1": "Расточка каморы Т1",
    "modernizedExtraHealthReserveAntifragmentationLining1": "Комплекс улучшения выживаемости Т1",
    "modernizedTankRammerSights1": "Многозубая каретка досылателя Т1",
    "modernizedTurbochargerRotationMechanism1": "Система повышения мобильности Т1",
}


def _extract_lebwa_tag(img_path: str, fallback_name: str) -> str:
    m = re.search(r"/([^/]+)\.(?:webp|png|jpg)$", str(img_path or ""))
    tag = m.group(1) if m else fallback_name
    return tag.removesuffix("_common")


def _wotstat_query(sql: str, timeout: int = 20) -> list[dict]:
    clean_sql = sql.strip().rstrip(";")
    for base in WOTSTAT_ENDPOINTS:
        url = base + "?" + urllib.parse.urlencode(
            {"user": "public", "database": "WOT", "default_format": "JSON", "query": clean_sql}
        )
        try:
            req = urllib.request.Request(
                url,
                method="GET",
                headers={"User-Agent": "RaccoonRecipesWeb/1.0"},
            )
            raw = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")
            return json.loads(raw).get("data", [])
        except Exception:
            continue
    return []


def _label(kind: str, tag: str) -> str:
    clean = tag.removesuffix("_common")
    if clean in LABELS:
        return LABELS[clean]
    if kind == "lootbox":
        if "legendary" in clean.lower():
            return "Легендарный контейнер"
        if "arsenal" in clean.lower():
            return "Контейнер «Арсенал»"
        return "Новогодний контейнер"
    return clean


def _ws_goal(rews: list) -> str | None:
    for r in rews:
        rk = str(r.get("kind") or "")
        rtg = str(r.get("tag") or "")
        if rk == "lootbox":
            return "lootbox"
        if rtg == "nyLootboxFragment":
            return "fragment"
        if rk == "currency" and rtg in ("gold", "crystal", "freeXP", "credits", "equipCoin"):
            return rtg
        if rk == "resource" and rtg in ("premium", "premiumPlus"):
            return "premium"
    return "other" if rews else None


def _add_lebwa_item(
    merged: dict[tuple, dict],
    gkey: str,
    ings_raw: list,
    drops: list,
    o_raids_raw: int,
    t_raids_raw: int,
    chance_val: float,
) -> None:
    key_ings = tuple(sorted((_extract_lebwa_tag(i[3], i[0]), int(i[1])) for i in ings_raw))
    ing_str = " + ".join(
        f"{i[0]} ×{int(i[1]):,}".replace(",", " ")
        if int(i[1]) < 1000
        else f"{i[0]} {int(i[1]):,}".replace(",", " ")
        for i in ings_raw
    )
    t_raids = max(1, t_raids_raw)
    drops_map: dict[str, int] = {}
    for d in drops:
        lbl = f"{d[0]} {int(d[1]):,}".replace(",", " ")
        drops_map[lbl] = drops_map.get(lbl, 0) + int(d[2])
    drop_str = ", ".join(
        (
            f"{round(int(d[2]) / t_raids * 100)}% {d[0]} {int(d[1]):,}".replace(",", " ") + f" ({d[2]}×)"
            if len(drops) > 1
            else f"{d[0]} {int(d[1]):,}".replace(",", " ")
        )
        for d in drops[:3]
    )
    merged[(gkey, key_ings)] = {
        "goal": gkey,
        "ing_key": "|".join(f"{t}:{q}" for t, q in key_ings),
        "ingredients": ing_str,
        "rewards": drop_str,
        "_drops": drops_map,
        "chance": round(float(chance_val or 0), 1),
        "raids": o_raids_raw,
        "total_raids": t_raids_raw,
        "lb_raids": o_raids_raw,
        "lb_total": t_raids_raw,
        "ws_raids": 0,
        "ws_total": 0,
        "is_server": False,
        "sources": ["LeBwa"],
    }


def _fetch_lebwa_group(gkey: str) -> list[dict]:
    collected: list[dict] = []
    headers = {"User-Agent": "RaccoonRecipesWeb/1.0", "Accept": "application/json"}

    def _get_page(sort_by: str, offset: int) -> dict:
        url = f"https://lebwa.tv/hub/raccoon-recipes/group?group={urllib.parse.quote(gkey)}&sort={sort_by}&min=1&offset={offset}"
        last_err = None
        for attempt in range(4):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=15) as resp:
                    return json.loads(resp.read().decode("utf-8", "ignore"))
            except Exception as exc:
                last_err = exc
                time.sleep(0.5 * (attempt + 1))
        raise last_err

    # Fetch recipes sorted by raids descending with min=2 (avoids hundreds of 1-raid pages)
    offset = 0
    for _ in range(30):
        data = _get_page("raids", offset)
        items = data.get("items") or []
        if not items:
            break
        collected.extend(items)
        count = int(data.get("count") or 0)
        offset += len(items)
        if offset >= count:
            break
        time.sleep(0.1)

    return collected


def _extract_event_rewards(row: dict) -> list[dict]:
    rews: list[dict] = []
    for col, kind, tag in (
        ("freeXP", "currency", "freeXP"),
        ("credits", "currency", "credits"),
        ("gold", "currency", "gold"),
        ("crystal", "currency", "crystal"),
        ("equipCoin", "currency", "equipCoin"),
        ("lootboxFragments", "resource", "nyLootboxFragment"),
        ("premiumPlus", "resource", "premiumPlus"),
        ("premium", "resource", "premium"),
    ):
        val = int(row.get(col) or 0)
        if val > 0:
            rews.append({"kind": kind, "tag": tag, "amount": val})
    for t_col, c_col, kind in (
        ("lb_tag", "lb_cnt", "lootbox"),
        ("cb_tag", "cb_cnt", "crewBook"),
        ("bs_tag", "bs_cnt", "booster"),
        ("it_tag", "it_cnt", "item"),
        ("eq_tag", "eq_cnt", "equip"),
    ):
        tags = row.get(t_col) or []
        cnts = row.get(c_col) or []
        for tg, cn in zip(tags, cnts):
            if int(cn or 0) > 0:
                rews.append({"kind": kind, "tag": str(tg), "amount": int(cn)})
    return rews


def _fetch_rebalance_overrides() -> dict[str, dict]:
    """
    Определяет рецепты, у которых после ребаланса (REBALANCE_UTC) заметно изменились шансы,
    и собирает для них чистую статистику отдельно ДО и ПОСЛЕ ребаланса.
    """
    sql_detect = f"""
    SELECT
        arrayMap(x -> (x.1, toInt64(x.2)), arraySort(arrayZip(ingredients.tag, ingredients.amount))) AS ings,
        countIf(dateTime < toDateTime('{REBALANCE_UTC}')) AS pre_total,
        countIf(dateTime < toDateTime('{REBALANCE_UTC}') AND freeXP > 0) AS pre_fxp,
        countIf(dateTime >= toDateTime('{REBALANCE_UTC}')) AS post_total,
        countIf(dateTime >= toDateTime('{REBALANCE_UTC}') AND freeXP > 0) AS post_fxp,
        countIf(dateTime < toDateTime('{REBALANCE_UTC}') AND credits > 0) AS pre_cred,
        countIf(dateTime >= toDateTime('{REBALANCE_UTC}') AND credits > 0) AS post_cred
    FROM WOT.Event_OnRaccoonRaidReward
    WHERE region = 'RU' AND dateTime >= toDateTime('2026-12-01 00:00:00') AND length(ingredients.tag) = 3
    GROUP BY ings
    HAVING pre_total >= 10 AND post_total >= 10
    """
    detect_rows = _wotstat_query(sql_detect, timeout=30)
    rebal_keys: set[str] = set()
    for r in detect_rows:
        pre_t = max(1, int(r.get("pre_total") or 0))
        post_t = max(1, int(r.get("post_total") or 0))
        pre_fxp = int(r.get("pre_fxp") or 0)
        post_fxp = int(r.get("post_fxp") or 0)
        pre_cred = int(r.get("pre_cred") or 0)
        post_cred = int(r.get("post_cred") or 0)
        fxp_diff = abs(pre_fxp / pre_t - post_fxp / post_t)
        cred_diff = abs(pre_cred / pre_t - post_cred / post_t)
        if (fxp_diff >= 0.12 and (pre_fxp >= 5 or post_fxp >= 5)) or (
            cred_diff >= 0.12 and (pre_cred >= 5 or post_cred >= 5)
        ):
            key_ings = sorted((str(t).removesuffix("_common"), int(a)) for t, a in (r.get("ings") or []))
            rebal_keys.add("|".join(f"{t}:{q}" for t, q in key_ings))

    if not rebal_keys:
        return {}

    sql_outcomes = f"""
    SELECT
        arrayMap(x -> (x.1, toInt64(x.2)), arraySort(arrayZip(ingredients.tag, ingredients.amount))) AS ings,
        dateTime >= toDateTime('{REBALANCE_UTC}') AS is_post,
        freeXP, credits, gold, crystal, equipCoin, premium, premiumPlus, lootboxFragments,
        crewBooks.tag AS cb_tag, crewBooks.count AS cb_cnt,
        boosters.tag AS bs_tag, boosters.count AS bs_cnt,
        items.tag AS it_tag, items.count AS it_cnt,
        lootboxes.tag AS lb_tag, lootboxes.count AS lb_cnt,
        equip.tag AS eq_tag, equip.count AS eq_cnt,
        count() AS cnt
    FROM WOT.Event_OnRaccoonRaidReward
    WHERE region = 'RU' AND dateTime >= toDateTime('2026-12-01 00:00:00') AND length(ingredients.tag) = 3
    GROUP BY ings, is_post, freeXP, credits, gold, crystal, equipCoin, premium, premiumPlus, lootboxFragments,
        cb_tag, cb_cnt, bs_tag, bs_cnt, it_tag, it_cnt, lb_tag, lb_cnt, eq_tag, eq_cnt
    """
    outcome_rows = _wotstat_query(sql_outcomes, timeout=45)
    by_ing: dict[str, dict] = {}
    for r in outcome_rows:
        key_ings = sorted((str(t).removesuffix("_common"), int(a)) for t, a in (r.get("ings") or []))
        ing_key = "|".join(f"{t}:{q}" for t, q in key_ings)
        if ing_key not in rebal_keys:
            continue
        is_post = bool(r.get("is_post"))
        cnt = int(r.get("cnt") or 0)
        if cnt <= 0:
            continue
        entry = by_ing.setdefault(ing_key, {"pre_total": 0, "post_total": 0, "goals": {}})
        if is_post:
            entry["post_total"] += cnt
        else:
            entry["pre_total"] += cnt

        rews = _extract_event_rewards(r)
        gkey = _ws_goal(rews)
        if not gkey:
            continue
        g_entry = entry["goals"].setdefault(gkey, {"pre_raids": 0, "post_raids": 0, "post_drops": {}})
        if is_post:
            g_entry["post_raids"] += cnt
            rew_str = ", ".join(
                f"{_label(rw['kind'], rw['tag'])} {int(rw['amount']):,}".replace(",", " ")
                for rw in rews[:3]
            )
            if rew_str:
                g_entry["post_drops"][rew_str] = g_entry["post_drops"].get(rew_str, 0) + cnt
        else:
            g_entry["pre_raids"] += cnt

    return by_ing


def build() -> dict:
    merged: dict[tuple, dict] = {}
    lebwa_meta = {"total_raids": 0, "own_raids": 0, "total_recipes": 0, "ok": False}
    wotstat_meta = {"total_rows": 0, "ok": False}

    # 1. WotStat (LeBwa data is already included in WotStat)
    ws_sql = """
    SELECT
        arrayMap(x -> map('kind', x.kind, 'tag', x.tag, 'amount', x.amount), ingredients) AS ingredients,
        arrayMap(x -> map('kind', x.kind, 'tag', x.tag, 'amount', x.amount), rewards) AS rewards,
        outcomeRaids,
        totalRaids,
        toUInt8(isMastered) AS isServerRecipe,
        toString(recipeId) AS wsRecipeId,
        baseDuration
    FROM RaccoonRecipes.RaccoonRecipeOutcomesCombined
    WHERE region = 'RU' AND season = 'ny27' AND length(ingredients) = 3
    """
    ws_rows = _wotstat_query(ws_sql, timeout=45)
    if ws_rows:
        wotstat_meta = {"total_rows": len(ws_rows), "ok": True}

    lb_total_by_ing: dict[tuple, int] = {}
    for (_gk, k_ings), rec in merged.items():
        lb_total_by_ing[k_ings] = max(lb_total_by_ing.get(k_ings, 0), rec["lb_total"])

    server_ing_keys: set[tuple] = set()
    ws_total_by_ing: dict[tuple, int] = {}
    ws_dur_by_ing: dict[tuple, int] = {}
    for r in ws_rows:
        ings = r.get("ingredients") or []
        rews = r.get("rewards") or []
        key_ings = tuple(sorted((str(i.get("tag") or "").removesuffix("_common"), int(float(i.get("amount") or 0))) for i in ings))
        is_srv = bool(r.get("isServerRecipe"))
        if is_srv:
            server_ing_keys.add(key_ings)
        o_raids = int(r.get("outcomeRaids") or 0)
        t_raids = max(1, int(r.get("totalRaids") or 1))
        ws_total_by_ing[key_ings] = max(ws_total_by_ing.get(key_ings, 0), t_raids)
        dur_sec = int(round(float(r.get("baseDuration") or 0)))
        if dur_sec > 0 and key_ings not in ws_dur_by_ing:
            ws_dur_by_ing[key_ings] = dur_sec

        gkey = _ws_goal(rews)
        if not gkey:
            continue
        mkey = (gkey, key_ings)
        ch = round(o_raids / t_raids * 100, 1)

        ws_rid = str(r.get("wsRecipeId") or "").strip()
        rew_str = ", ".join(
            f"{_label(str(rw.get('kind') or ''), str(rw.get('tag') or ''))} {int(float(rw.get('amount') or 0)):,}".replace(",", " ")
            for rw in rews[:3]
        )
        if mkey in merged:
            if "WotStat" not in merged[mkey]["sources"]:
                merged[mkey]["sources"].append("WotStat")
            if ws_rid and not merged[mkey].get("ws_recipe_id"):
                merged[mkey]["ws_recipe_id"] = ws_rid
            if is_srv:
                merged[mkey]["is_server"] = True
            merged[mkey]["ws_raids"] = merged[mkey].get("ws_raids", 0) + o_raids
            merged[mkey]["ws_total"] = max(merged[mkey].get("ws_total", 0), t_raids)
            if rew_str:
                dmap = merged[mkey].setdefault("_drops", {})
                dmap[rew_str] = dmap.get(rew_str, 0) + o_raids
        else:
            ing_str = " + ".join(
                f"{_label(str(i.get('kind') or ''), str(i.get('tag') or ''))} {int(float(i.get('amount') or 0)):,}".replace(",", " ")
                for i in ings
            )
            merged[mkey] = {
                "goal": gkey,
                "ing_key": "|".join(f"{t}:{q}" for t, q in key_ings),
                "ws_recipe_id": ws_rid,
                "ingredients": ing_str,
                "rewards": rew_str,
                "_drops": {rew_str: o_raids} if rew_str else {},
                "chance": ch,
                "raids": o_raids,
                "total_raids": t_raids,
                "lb_raids": 0,
                "lb_total": lb_total_by_ing.get(key_ings, 0),
                "ws_raids": o_raids,
                "ws_total": t_raids,
                "is_server": is_srv,
                "sources": ["WotStat"],
            }

    for (_gk, k_ings), rec in merged.items():
        if k_ings in server_ing_keys:
            rec["is_server"] = True
        if not rec.get("duration") and k_ings in ws_dur_by_ing:
            rec["duration"] = ws_dur_by_ing[k_ings]
        lb_t = lb_total_by_ing.get(k_ings, rec.get("lb_total", 0))
        ws_t = ws_total_by_ing.get(k_ings, rec.get("ws_total", 0))
        rec["lb_total"] = lb_t
        rec["ws_total"] = ws_t
        combined_total = lb_t + ws_t
        if combined_total > 0:
            combined_raids = rec.get("lb_raids", 0) + rec.get("ws_raids", 0)
            rec["raids"] = combined_raids
            rec["total_raids"] = combined_total
            rec["chance"] = round(combined_raids / combined_total * 100, 1)
        dmap = rec.pop("_drops", None)
        if dmap:
            sorted_drops = sorted(dmap.items(), key=lambda x: -x[1])
            if len(sorted_drops) == 1:
                rec["rewards"] = sorted_drops[0][0]
            else:
                denom = max(1, rec["total_raids"])
                rec["rewards"] = ", ".join(
                    f"{round(cnt / denom * 100)}% {lbl} ({cnt}×)"
                    for lbl, cnt in sorted_drops[:3]
                )

    rebal_data = _fetch_rebalance_overrides()
    for (_gk, _k_ings), rec in merged.items():
        rb = rebal_data.get(rec.get("ing_key", ""))
        if not rb or rb["post_total"] <= 0 or rb["pre_total"] <= 0:
            continue
        g_info = rb["goals"].get(rec["goal"])
        if not g_info:
            continue
        pre_t = rb["pre_total"]
        post_t = rb["post_total"]
        old_ch = round(g_info["pre_raids"] / pre_t * 100, 1)
        new_ch = round(g_info["post_raids"] / post_t * 100, 1)
        rec["rebalanced"] = True
        rec["old_chance"] = old_ch
        rec["chance_diff"] = round(new_ch - old_ch, 1)
        rec["chance"] = new_ch
        rec["raids"] = g_info["post_raids"]
        rec["total_raids"] = post_t
        rec["ws_raids"] = g_info["post_raids"]
        rec["ws_total"] = post_t
        if g_info["post_drops"]:
            sorted_post = sorted(g_info["post_drops"].items(), key=lambda x: -x[1])
            if len(sorted_post) == 1:
                rec["rewards"] = sorted_post[0][0]
            else:
                rec["rewards"] = ", ".join(
                    f"{round(cnt / post_t * 100)}% {lbl} ({cnt}×)"
                    for lbl, cnt in sorted_post[:3]
                )

    all_list = list(merged.values())
    if len(all_list) < 100:
        print(f"SKIPPING write: got only {len(all_list)} recipes (WotStat API failed or returned empty). Keeping existing {OUT_PATH}.")
        return {}
    for rec in all_list:
        rec["source_label"] = " + ".join(rec["sources"])

    all_list.sort(key=lambda x: (-int(x["is_server"]), -x["chance"], -x["total_raids"], -x["raids"]))

    rebal_count = sum(1 for r in all_list if r.get("rebalanced"))
    payload = {
        "updated_ts": int(time.time()),
        "lebwa": lebwa_meta,
        "wotstat": wotstat_meta,
        "total_unique": len(merged),
        "rebalanced_count": rebal_count,
        "rebalance_date": "2026-12-09 08:15 МСК",
        "goals": GOAL_META,
        "recipes": all_list,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print(f"Wrote {len(all_list)} recipes (total_unique={len(merged)}) to {OUT_PATH}")
    return payload


if __name__ == "__main__":
    build()
