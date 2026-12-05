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

GOAL_META = [
    {"key": "lootbox", "name": "Контейнеры", "icon": "🎁"},
    {"key": "fragment", "name": "Фрагмент", "icon": "🧩"},
    {"key": "gold", "name": "Золото", "icon": "🟡"},
    {"key": "crystal", "name": "Боны", "icon": "🎟️"},
    {"key": "freeXP", "name": "Своб. опыт", "icon": "⭐"},
    {"key": "credits", "name": "Кредиты", "icon": "🪙"},
    {"key": "premium", "name": "Премиум", "icon": "⏳"},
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
    for base in WOTSTAT_ENDPOINTS:
        url = base + "?" + urllib.parse.urlencode(
            {"user": "public", "database": "WOT", "default_format": "JSON"}
        )
        try:
            req = urllib.request.Request(
                url,
                data=sql.strip().rstrip(";").encode("utf-8"),
                method="POST",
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
        if rk == "currency" and rtg in ("gold", "crystal", "freeXP", "credits"):
            return rtg
        if rk == "resource" and rtg in ("premium", "premiumPlus"):
            return "premium"
    return None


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
            for grp in ldata.get("groups") or []:
                gkey = str(grp.get("key") or "")
                if gkey not in GOAL_MAP:
                    continue
                for entry in grp.get("recipes") or []:
                    rec = l_recipes[int(entry["recipe"])]
                    ings_raw = rec.get("ingredients") or []
                    key_ings = tuple(sorted((_extract_lebwa_tag(i[3], i[0]), int(i[1])) for i in ings_raw))
                    ing_str = " + ".join(
                        f"{i[0]} ×{int(i[1]):,}".replace(",", " ")
                        if int(i[1]) < 1000
                        else f"{i[0]} {int(i[1]):,}".replace(",", " ")
                        for i in ings_raw
                    )
                    drops = entry.get("drops") or []
                    t_raids = max(1, int(rec.get("total") or 1))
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
                        "chance": round(float(entry.get("chance") or 0), 1),
                        "raids": int(entry.get("raids") or 0),
                        "total_raids": int(rec.get("total") or 0),
                        "is_server": False,
                        "sources": ["LeBwa"],
                    }
    except Exception as e:
        print(f"LeBwa error: {e}")

    # 2. WotStat
    ws_sql = """
    SELECT
        outcomes.ingredients AS ingredients,
        outcomes.rewards AS rewards,
        outcomeRaids,
        sum(outcomeRaids) OVER (PARTITION BY outcomes.ingredients) AS totalRaids,
        isServerRecipe,
        wsRecipeId
    FROM
    (
        SELECT
            ingredients,
            rewards,
            countMerge(raidCount) AS outcomeRaids,
            max(toUInt8(isRecipe = 'true')) AS isServerRecipe,
            any(toString(recipeId)) AS wsRecipeId
        FROM WOT.RaccoonRecipeOutcomes
        WHERE region = 'RU' AND season = 'ny27' AND length(ingredients) = 3
        GROUP BY ingredients, rewards
    ) AS outcomes
    WHERE isServerRecipe = 1 OR outcomeRaids >= 2
    """
    ws_rows = _wotstat_query(ws_sql, timeout=20)
    if ws_rows:
        wotstat_meta = {"total_rows": len(ws_rows), "ok": True}

    server_ing_keys: set[tuple] = set()
    for r in ws_rows:
        ings = r.get("ingredients") or []
        rews = r.get("rewards") or []
        key_ings = tuple(sorted((str(i.get("tag") or "").removesuffix("_common"), int(float(i.get("amount") or 0))) for i in ings))
        is_srv = bool(r.get("isServerRecipe"))
        if is_srv:
            server_ing_keys.add(key_ings)
        gkey = _ws_goal(rews)
        if not gkey:
            continue
        mkey = (gkey, key_ings)
        o_raids = int(r.get("outcomeRaids") or 0)
        t_raids = max(1, int(r.get("totalRaids") or 1))
        ch = round(o_raids / t_raids * 100, 1)

        ws_rid = str(r.get("wsRecipeId") or "").strip()
        if mkey in merged:
            if "WotStat" not in merged[mkey]["sources"]:
                merged[mkey]["sources"].append("WotStat")
            if ws_rid and not merged[mkey].get("ws_recipe_id"):
                merged[mkey]["ws_recipe_id"] = ws_rid
            if is_srv:
                merged[mkey]["is_server"] = True
        else:
            ing_str = " + ".join(
                f"{_label(str(i.get('kind') or ''), str(i.get('tag') or ''))} {int(float(i.get('amount') or 0)):,}".replace(",", " ")
                for i in ings
            )
            rew_str = ", ".join(
                f"{_label(str(rw.get('kind') or ''), str(rw.get('tag') or ''))} {int(float(rw.get('amount') or 0)):,}".replace(",", " ")
                for rw in rews[:3]
            )
            merged[mkey] = {
                "goal": gkey,
                "ing_key": "|".join(f"{t}:{q}" for t, q in key_ings),
                "ws_recipe_id": ws_rid,
                "ingredients": ing_str,
                "rewards": rew_str,
                "chance": ch,
                "raids": o_raids,
                "total_raids": t_raids,
                "is_server": is_srv,
                "sources": ["WotStat"],
            }

    for (_gk, k_ings), rec in merged.items():
        if k_ings in server_ing_keys:
            rec["is_server"] = True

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
