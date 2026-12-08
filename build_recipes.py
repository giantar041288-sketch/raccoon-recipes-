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
    "https://ru.wotstat.info/api/db",
    "https://mtstat.info/api/db",
)

GOAL_META = [
    {"key": "lootbox", "name": "Контейнеры", "icon": "🎁"},
    {"key": "fragment", "name": "Фрагмент", "icon": "🧩"},
    {"key": "gold", "name": "Золото", "icon": "🟡"},
    {"key": "crystal", "name": "Боны", "icon": "🎟️"},
    {"key": "freeXP", "name": "Своб. опыт", "icon": "⭐"},
    {"key": "credits", "name": "Кредиты", "icon": "🪙"},
    {"key": "premium", "name": "Премиум", "icon": "⏳"},
    {"key": "equipCoin", "name": "Компоненты", "icon": "⚙️"},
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
    "xpDirectivesBattleBooster1": "Данные аэрофотосъёмки, тип 1",
    "creditsDirectivesBattleBooster1": "Доплата за выслугу, тип 1",
    "comboXpDirectivesBattleBooster1": "Руководство по тактике, тип 1",
    "xpDirectivesBattleBooster2": "Данные аэрофотосъёмки, тип 2",
    "creditsDirectivesBattleBooster2": "Доплата за выслугу, тип 2",
    "comboXpDirectivesBattleBooster2": "Руководство по тактике, тип 2",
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
    return None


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


def build() -> dict:
    merged: dict[tuple, dict] = {}
    lebwa_meta = {"total_raids": 0, "own_raids": 0, "total_recipes": 0, "ok": False}
    wotstat_meta = {"total_rows": 0, "ok": False}

    # 1. LeBwa
    try:
        req = urllib.request.Request(
            "https://lebwa.tv/hub/raccoon-recipes",
            headers={"User-Agent": "RaccoonRecipesWeb/1.0"},
        )
        html = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")
        m = re.search(r'<script[^>]*id="raccoon-recipes-data"[^>]*>(.*?)</script>', html, re.S)
        if m:
            ldata = json.loads(m.group(1))
            lebwa_meta = {
                "total_raids": int(ldata.get("totalRaids") or 0),
                "own_raids": int(ldata.get("ownRaids") or 0),
                "total_recipes": int(ldata.get("totalRecipes") or 0),
                "ok": True,
            }
            l_recipes = ldata.get("recipes") or []
            if l_recipes:
                for grp in ldata.get("groups") or []:
                    gkey = str(grp.get("key") or "")
                    if gkey not in GOAL_MAP:
                        continue
                    for entry in grp.get("recipes") or []:
                        rec = l_recipes[int(entry["recipe"])]
                        _add_lebwa_item(
                            merged,
                            gkey,
                            rec.get("ingredients") or [],
                            entry.get("drops") or [],
                            int(entry.get("raids") or 0),
                            int(rec.get("total") or 0),
                            float(entry.get("chance") or 0),
                        )
            else:
                from concurrent.futures import ThreadPoolExecutor
                goal_keys = [
                    str(grp.get("key") or "")
                    for grp in (ldata.get("groups") or [])
                    if str(grp.get("key") or "") in GOAL_MAP
                ]
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(_fetch_lebwa_group, goal_keys))
                for gkey, items in zip(goal_keys, results):
                    for it in items:
                        _add_lebwa_item(
                            merged,
                            gkey,
                            it.get("ingredients") or [],
                            it.get("drops") or [],
                            int(it.get("raids") or 0),
                            int(it.get("total") or 0),
                            float(it.get("chance") or 0),
                        )
    except Exception as e:
        print(f"LeBwa error: {e}")

    # Fallback: if LeBwa returned 0 recipes (e.g. temporary 502), preserve cached LeBwa recipes from OUT_PATH
    if not merged and os.path.exists(OUT_PATH):
        try:
            with open(OUT_PATH, "r", encoding="utf-8") as f:
                prev = json.load(f)
            if prev.get("lebwa", {}).get("ok"):
                lebwa_meta = prev["lebwa"]
            for r in prev.get("recipes") or []:
                if "LeBwa" not in (r.get("sources") or []):
                    continue
                gkey = r.get("goal") or ""
                ing_key_str = r.get("ing_key") or ""
                if not gkey or not ing_key_str:
                    continue
                key_ings = tuple(
                    (part.rsplit(":", 1)[0], int(part.rsplit(":", 1)[1]))
                    for part in ing_key_str.split("|") if ":" in part
                )
                lb_r = int(r.get("lb_raids") if r.get("lb_raids") is not None else (r.get("raids") or 0))
                lb_t = int(r.get("lb_total") if r.get("lb_total") is not None else (r.get("total_raids") or 0))
                merged[(gkey, key_ings)] = {
                    "goal": gkey,
                    "ing_key": ing_key_str,
                    "ingredients": r.get("ingredients") or "",
                    "rewards": r.get("rewards") or "",
                    "chance": round(lb_r / max(1, lb_t) * 100, 1),
                    "raids": lb_r,
                    "total_raids": lb_t,
                    "lb_raids": lb_r,
                    "lb_total": lb_t,
                    "ws_raids": 0,
                    "ws_total": 0,
                    "duration": int(r.get("duration") or 0),
                    "is_server": bool(r.get("is_server")),
                    "sources": ["LeBwa"],
                }
            print(f"Loaded {len(merged)} cached LeBwa recipes from {OUT_PATH}")
        except Exception as fe:
            print(f"Cached LeBwa fallback error: {fe}")

    # 2. WotStat
    ws_sql = """
    SELECT
        arrayMap(x -> map('kind', x.kind, 'tag', x.tag, 'amount', x.amount), ingredients) AS ingredients,
        arrayMap(x -> map('kind', x.kind, 'tag', x.tag, 'amount', x.amount), rewards) AS rewards,
        outcomeRaids,
        totalRaids,
        toUInt8(isMastered) AS isServerRecipe,
        toString(recipeId) AS wsRecipeId,
        baseDuration
    FROM WOT.RaccoonRecipeOutcomesCombined
    WHERE region = 'RU' AND season = 'ny27' AND length(ingredients) = 3
      AND (isMastered OR (totalRaids >= 3 AND outcomeRaids * 100 >= totalRaids * 45))
    """
    ws_rows = _wotstat_query(ws_sql, timeout=20)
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

    all_list = [
        r for r in merged.values()
        if r["is_server"] or (r["chance"] >= 45.0 and r["total_raids"] >= 3)
    ]
    for rec in all_list:
        rec["source_label"] = " + ".join(rec["sources"])

    all_list.sort(key=lambda x: (-int(x["is_server"]), -x["chance"], -x["total_raids"], -x["raids"]))

    payload = {
        "updated_ts": int(time.time()),
        "lebwa": lebwa_meta,
        "wotstat": wotstat_meta,
        "total_unique": len(merged),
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
