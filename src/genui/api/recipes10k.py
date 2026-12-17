"""만개의레시피: recipe search, ranking, saved recipes, reviews, shopping list and the user's own recipes."""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Literal, Optional, TypedDict

from ._core import TODAY, USER, Receipt, new_id, receipt, rng, state, write
from ._food import find

Difficulty = Literal["아무나", "초급", "중급", "고급"]
Category = Literal["밥·죽", "국·찌개", "반찬", "메인 요리", "간식"]


class Recipe(TypedDict):
    id: str
    title: str
    category: Category
    chef: str
    minutes: int
    difficulty: Difficulty
    servings: int
    rating: float
    ingredients: list[str]
    missing_ingredients: list[str]


class RecipeDetail(TypedDict):
    id: str
    title: str
    category: Category
    chef: str
    minutes: int
    difficulty: Difficulty
    servings: int
    rating: float
    ingredient_amounts: list[str]
    steps: list[str]
    saved: bool
    image_url: str


class RankedRecipe(TypedDict):
    rank: int
    recipe_id: str
    title: str
    chef: str
    minutes: int
    difficulty: Difficulty
    views: int


class Review(TypedDict):
    id: str
    recipe_id: str
    author: str
    rating: int
    text: str
    date: str


class ShoppingItem(TypedDict):
    id: str
    name: str
    bought: bool


class Chef(TypedDict):
    id: str
    name: str
    specialty: str
    recipe_count: int
    followers: int
    followed: bool


# id, title, category, chef, minutes, difficulty, servings, rating, "main ingredient amount, ...", seasonings, steps
_RECIPES = [
    ("rc1", "김치볶음밥", "밥·죽", "자취요리사", 15, "초급", 2, 4.8, "김치 1컵, 밥 2공기, 계란 2개", "식용유, 간장, 참기름",
     ["김치를 잘게 썬다.", "기름을 두르고 김치를 3분 볶는다.", "밥과 간장을 넣고 볶은 뒤 계란 프라이를 올린다."]),
    ("rc2", "간장계란밥", "밥·죽", "자취요리사", 5, "아무나", 1, 4.6, "밥 1공기, 계란 1개", "간장, 참기름",
     ["계란을 반숙으로 부친다.", "밥 위에 계란을 올린다.", "간장과 참기름을 넣고 비빈다."]),
    ("rc3", "김치계란죽", "밥·죽", "집밥연구원", 25, "초급", 2, 4.5, "김치 반 컵, 밥 1공기, 계란 1개", "국간장, 참기름",
     ["김치를 참기름에 볶는다.", "물 3컵과 밥을 넣고 15분 끓인다.", "계란을 풀어 넣고 간을 맞춘다."]),
    ("rc4", "김치 오므라이스", "밥·죽", "주말셰프", 30, "중급", 2, 4.7, "김치 1컵, 밥 2공기, 계란 4개", "케첩, 식용유",
     ["김치와 밥을 케첩에 볶는다.", "계란을 얇게 부친다.", "볶음밥을 계란으로 감싼다."]),
    ("rc5", "김치계란말이", "반찬", "집밥연구원", 15, "중급", 2, 4.4, "김치 3큰술, 계란 4개", "소금, 식용유",
     ["김치의 물기를 짜고 다진다.", "계란에 김치와 소금을 섞는다.", "약한 불에서 돌돌 만다."]),
    ("rc6", "김치치즈주먹밥", "간식", "자취요리사", 10, "아무나", 2, 4.6, "김치 반 컵, 밥 2공기, 치즈 2장", "참기름, 김가루",
     ["김치를 다져 물기를 짠다.", "밥에 김치와 참기름을 섞는다.", "치즈를 넣고 동그랗게 뭉친다."]),
    ("rc7", "돼지고기 김치찌개", "국·찌개", "든든한식탁", 40, "초급", 3, 4.9, "김치 2컵, 돼지고기 200g, 두부 반 모", "고춧가루, 다진 마늘",
     ["돼지고기와 김치를 볶는다.", "물 3컵을 넣고 25분 끓인다.", "두부를 넣고 5분 더 끓인다."]),
    ("rc8", "두부조림", "반찬", "집밥연구원", 20, "초급", 2, 4.6, "두부 1모, 양파 반 개", "간장, 고춧가루, 다진 마늘",
     ["두부를 썰어 노릇하게 부친다.", "양파를 깔고 양념장을 붓는다.", "중불에서 10분 조린다."]),
    ("rc9", "감자채볶음", "반찬", "집밥연구원", 15, "초급", 3, 4.5, "감자 2개, 양파 반 개", "소금, 식용유",
     ["감자를 채 썰어 물에 헹군다.", "감자를 5분 볶는다.", "양파와 소금을 넣고 3분 더 볶는다."]),
    ("rc10", "닭볶음탕", "메인 요리", "든든한식탁", 50, "중급", 4, 4.8, "닭고기 1kg, 감자 2개, 양파 1개", "고추장, 고춧가루, 간장",
     ["닭고기를 한 번 데친다.", "양념과 물을 넣고 20분 끓인다.", "감자와 양파를 넣고 20분 더 끓인다."]),
    ("rc11", "토마토 계란볶음", "반찬", "자취요리사", 10, "아무나", 2, 4.7, "토마토 2개, 계란 3개", "소금, 식용유",
     ["계란을 스크램블로 익혀 덜어 둔다.", "토마토를 볶는다.", "계란을 다시 넣고 소금으로 간한다."]),
    ("rc12", "소갈비찜", "메인 요리", "주말셰프", 120, "고급", 4, 4.9, "소고기 1.5kg, 무 반 개, 당근 1개", "간장, 배즙, 다진 마늘",
     ["갈비의 핏물을 빼고 데친다.", "양념을 넣고 1시간 끓인다.", "무와 당근을 넣고 40분 더 조린다."]),
    ("rc13", "소고기 미역국", "국·찌개", "든든한식탁", 40, "초급", 4, 4.8, "미역 20g, 소고기 150g", "국간장, 참기름, 다진 마늘",
     ["미역을 20분 불린다.", "소고기와 미역을 참기름에 볶는다.", "물 6컵을 넣고 20분 끓인 뒤 간을 맞춘다."]),
    ("rc14", "국물 떡볶이", "간식", "자취요리사", 20, "초급", 2, 4.7, "떡 300g, 어묵 2장, 대파 1대", "고추장, 고춧가루, 설탕",
     ["물 3컵에 양념을 풀고 끓인다.", "떡과 어묵을 넣고 10분 끓인다.", "대파를 넣고 2분 더 끓인다."]),
    ("rc15", "베이컨 크림파스타", "메인 요리", "주말셰프", 25, "중급", 2, 4.6, "파스타면 200g, 베이컨 4줄, 우유 2컵, 양파 1개", "소금, 후추",
     ["파스타면을 8분 삶는다.", "베이컨과 양파를 볶고 우유를 넣어 끓인다.", "면을 넣고 소스가 졸아들 때까지 섞는다."]),
    ("rc16", "바나나 팬케이크", "간식", "주말셰프", 15, "아무나", 2, 4.5, "바나나 2개, 계란 2개", "식용유, 꿀",
     ["바나나를 으깬다.", "계란을 섞어 반죽을 만든다.", "약한 불에서 앞뒤로 굽는다."]),
]
_KOREAN = {"egg": "계란", "달걀": "계란", "kimchi": "김치", "rice": "밥", "쌀": "밥", "cheese": "치즈", "pork": "돼지고기",
           "tofu": "두부", "onion": "양파", "potato": "감자", "potatoe": "감자", "chicken": "닭고기", "닭": "닭고기",
           "tomato": "토마토", "tomatoe": "토마토", "beef": "소고기", "radish": "무", "carrot": "당근", "seaweed": "미역",
           "rice cake": "떡", "fish cake": "어묵", "green onion": "대파", "파": "대파", "pasta": "파스타면", "bacon": "베이컨",
           "milk": "우유", "banana": "바나나"}
_REVIEWS = [("초보요리", 5, "따라 하기 쉽고 맛있어요."), ("저녁당번", 4, "간을 조금 줄이니 딱 좋았어요."), ("냉장고털이", 5, "있는 재료로 금방 만들었어요."),
            ("두아이집", 4, "아이들도 잘 먹어요."), ("천천히", 3, "적힌 시간보다 조금 더 걸렸어요.")]
_CHEFS = [("ch1", "자취요리사", "간단한 한 그릇", 12400), ("ch2", "집밥연구원", "매일 반찬", 30800), ("ch3", "주말셰프", "특별한 날 요리", 8700),
          ("ch4", "든든한식탁", "국과 찌개", 21500)]
_SHOPPING = [{"id": "sh1", "name": "우유", "bought": False}, {"id": "sh2", "name": "대파", "bought": True}]
_AMOUNT = re.compile(r"(.+?) +(반|\d+(?:\.\d+|/[1-9]\d*)?) *(.*)")  # "두부 반 모" -> 두부, 반, 모


def _ko(name: str) -> str:
    key = name.strip().lower()
    return _KOREAN.get(key) or _KOREAN.get(key.rstrip("s")) or key


def _scale(text: str, factor: Fraction) -> str:
    m = _AMOUNT.fullmatch(text)
    if not m or factor == 1:
        return text
    amount = factor * (Fraction(1, 2) if m[2] == "반" else Fraction(m[2]))
    return f"{m[1]} {round(float(amount), 1):g}{m[3]}"


def _recipes() -> list[dict]:
    keys = ("id", "title", "category", "chef", "minutes", "difficulty", "servings", "rating", "main", "seasonings", "steps")
    return state("recipes10k.recipes", [{**dict(zip(keys, r)), "main": r[8].split(", "), "seasonings": r[9].split(", ")}
                                        for r in _RECIPES])


def _row(r: dict, have: set = frozenset()) -> Recipe:
    names = [_ko(m[1] if m else x) for x in r["main"] for m in [_AMOUNT.fullmatch(x)]]
    return {**{k: r[k] for k in ("id", "title", "category", "chef", "minutes", "difficulty", "servings", "rating")},
            "ingredients": names, "missing_ingredients": [x for x in names if x not in have] if have else []}


def _saved() -> list[str]:
    return state("recipes10k.saved", ["rc7", "rc11"])


def _mine(recipe_id: str) -> dict:
    r = find(_recipes(), recipe_id)
    if r["chef"] != USER["name"]:
        raise ValueError("only the user's own recipes can be changed")
    return r


def _validate(r: dict) -> None:
    if not r["title"].strip() or not r["main"] or not r["steps"] or r["minutes"] < 1 or r["servings"] < 1:
        raise ValueError("a recipe needs a title, ingredients, steps, minutes and servings")


def search_recipes(ingredients: Optional[list[str]] = None, query: str = "", difficulty: Optional[Difficulty] = None,
                   max_minutes: Optional[int] = None, max_missing: int = 0, category: Optional[Category] = None,
                   chef: Optional[str] = None, sort: Literal["rating", "minutes"] = "rating", limit: int = 10) -> list[Recipe]:
    """Search recipes by name, chef, difficulty, time and ingredients at home (max_missing: how many more may be needed)."""
    have, found = {_ko(x) for x in ingredients or []}, []
    for r in _recipes():
        row = _row(r, have)
        missing, main = len(row["missing_ingredients"]), row["ingredients"]
        if ((query in r["title"] or _ko(query) in main) and difficulty in (None, r["difficulty"])
                and category in (None, r["category"]) and chef in (None, r["chef"])
                and (max_minutes is None or r["minutes"] <= max_minutes)
                and missing <= max_missing and (not have or missing < len(main))):
            found.append(row)
    return sorted(found, key=lambda x: (len(x["missing_ingredients"]), -x["rating"] if sort == "rating" else x["minutes"]))[:limit]


def get_recipe(recipe_id: str, servings: Optional[int] = None) -> RecipeDetail:
    """Get a recipe's ingredient amounts, seasonings and cooking steps, scaled to a number of servings if given."""
    r = find(_recipes(), recipe_id)
    if servings is not None and servings < 1:
        raise ValueError("servings must be at least 1")
    n = servings or r["servings"]
    return {**{k: r[k] for k in ("id", "title", "category", "chef", "minutes", "difficulty", "rating")}, "servings": n,
            "ingredient_amounts": [_scale(x, Fraction(n, r["servings"])) for x in r["main"]] + [f"{s} 약간" for s in r["seasonings"]],
            "steps": list(r["steps"]), "saved": recipe_id in _saved(), "image_url": f"/img/recipes10k/{recipe_id}.jpg"}


def list_ranking(period: Literal["daily", "weekly", "monthly"] = "weekly", category: Optional[Category] = None,
                 limit: int = 10) -> list[RankedRecipe]:
    """List the most viewed recipes of the day, week or month."""
    days = {"daily": 1, "weekly": 7, "monthly": 30}[period]
    rows = [(int(days * rng("views", r["id"]).randint(800, 2400) * rng(period, r["id"]).uniform(0.8, 1.2)), r)
            for r in _recipes() if category in (None, r["category"]) and r["chef"] != USER["name"]]
    return [{"rank": k, "recipe_id": r["id"], "title": r["title"], "chef": r["chef"], "minutes": r["minutes"],
             "difficulty": r["difficulty"], "views": v}
            for k, (v, r) in enumerate(sorted(rows, key=lambda x: -x[0])[:limit], 1)]


def list_reviews(recipe_id: str) -> list[Review]:
    """List cooking reviews of a recipe, newest first."""
    chef, g = find(_recipes(), recipe_id)["chef"], rng("rc-review", recipe_id)
    seed = [{"id": f"{recipe_id}-v{n}", "recipe_id": recipe_id, "author": a, "rating": s, "text": t, "date": f"2026-{13 - n}-{g.randint(1, 14):02d}"}
            for n, (a, s, t) in enumerate(g.sample(_REVIEWS, 3), 1)] if chef != USER["name"] else []
    return [dict(v) for v in state("recipes10k.my_reviews", [])[::-1] if v["recipe_id"] == recipe_id] + seed


@write
def post_review(recipe_id: str, rating: int, text: str) -> Receipt:
    """Post a cooking review of a recipe (rating 1-5)."""
    title = find(_recipes(), recipe_id)["title"]
    if not 1 <= rating <= 5 or not text.strip():
        raise ValueError("a review needs a rating of 1-5 and text")
    vid = new_id("review")
    state("recipes10k.my_reviews", []).append({"id": vid, "recipe_id": recipe_id, "author": USER["name"], "rating": rating,
                                               "text": text, "date": TODAY})
    return receipt("review", f"{title} 후기 {rating}점: {text}", id=vid)


@write
def delete_review(review_id: str) -> Receipt:
    """Delete one of the user's own reviews."""
    rows = state("recipes10k.my_reviews", [])
    v = find(rows, review_id)
    rows.remove(v)
    return receipt("review", f"{find(_recipes(), v['recipe_id'])['title']} 후기 삭제", id=review_id)


def list_saved_recipes() -> list[Recipe]:
    """List the recipes the user saved (스크랩)."""
    return [_row(find(_recipes(), i)) for i in _saved()]


@write
def save_recipe(recipe_id: str, saved: bool = True) -> Receipt:
    """Save a recipe, or remove it from the saved list with saved=False."""
    title, ids = find(_recipes(), recipe_id)["title"], _saved()
    if recipe_id in ids:
        ids.remove(recipe_id)
    if saved:
        ids.insert(0, recipe_id)
    return receipt("saved", f"{title} {'스크랩' if saved else '스크랩 해제'}", id=recipe_id)


def list_shopping_items() -> list[ShoppingItem]:
    """List the shopping list, with what is already bought."""
    return [dict(i) for i in state("recipes10k.shopping", _SHOPPING)]


@write
def add_shopping_items(names: list[str]) -> Receipt:
    """Add ingredients to the shopping list, e.g. a recipe's missing ingredients."""
    rows = state("recipes10k.shopping", _SHOPPING)
    waiting = {i["name"] for i in rows if not i["bought"]}
    new = [n for n in dict.fromkeys(x.strip() for x in names) if n and n not in waiting]
    if not new:
        raise ValueError("nothing to add: no names, or all are on the list")
    added = [{"id": new_id("shopping"), "name": n, "bought": False} for n in new]
    rows.extend(added)
    return receipt("shopping", f"장보기 목록에 추가: {', '.join(new)}", id=added[0]["id"])


@write
def mark_shopping_item(item_id: str, bought: bool = True) -> Receipt:
    """Mark a shopping list item as bought, or not bought."""
    i = find(state("recipes10k.shopping", _SHOPPING), item_id)
    i["bought"] = bought
    return receipt("shopping", f"{i['name']} {'구매 완료' if bought else '구매 전'}", id=item_id)


@write
def remove_shopping_item(item_id: str) -> Receipt:
    """Remove an item from the shopping list."""
    rows = state("recipes10k.shopping", _SHOPPING)
    i = find(rows, item_id)
    rows.remove(i)
    return receipt("shopping", f"장보기 목록에서 {i['name']} 삭제", id=item_id)


@write
def create_recipe(title: str, ingredients: list[str], steps: list[str], minutes: int, difficulty: Difficulty = "초급",
                  servings: int = 2, category: Category = "메인 요리") -> Receipt:
    """Publish the user's own recipe; ingredients include amounts, e.g. "감자 2개"."""
    r = {"title": title, "category": category, "chef": USER["name"], "minutes": minutes, "difficulty": difficulty,
         "servings": servings, "rating": 0.0, "main": list(ingredients), "seasonings": [], "steps": list(steps)}
    _validate(r)
    r["id"] = new_id("recipe")
    _recipes().append(r)
    return receipt("recipe", f"레시피 등록: {title}, {minutes}분, {difficulty}", id=r["id"])


@write
def update_recipe(recipe_id: str, title: Optional[str] = None, ingredients: Optional[list[str]] = None,
                  steps: Optional[list[str]] = None, minutes: Optional[int] = None, difficulty: Optional[Difficulty] = None,
                  servings: Optional[int] = None) -> Receipt:
    """Change the given parts of one of the user's own recipes."""
    r = _mine(recipe_id)
    changes = {"title": title, "main": ingredients, "steps": steps, "minutes": minutes, "difficulty": difficulty, "servings": servings}
    changes = {k: v for k, v in changes.items() if v is not None}
    _validate({**r, **changes})
    r.update(changes)
    return receipt("recipe", f"레시피 수정: {r['title']}", id=recipe_id)


@write
def delete_recipe(recipe_id: str) -> Receipt:
    """Delete one of the user's own recipes."""
    r = _mine(recipe_id)
    _recipes().remove(r)
    if recipe_id in _saved():
        _saved().remove(recipe_id)
    mine = state("recipes10k.my_reviews", [])
    mine[:] = [v for v in mine if v["recipe_id"] != recipe_id]
    return receipt("recipe", f"레시피 삭제: {r['title']}", id=recipe_id)


def list_chefs(followed_only: bool = False) -> list[Chef]:
    """List chefs with their specialty, recipe count and followers, most followed first."""
    followed = state("recipes10k.followed", ["ch2"])
    rows = [{"id": i, "name": n, "specialty": s, "recipe_count": sum(r["chef"] == n for r in _recipes()),
             "followers": f + (i in followed), "followed": i in followed} for i, n, s, f in _CHEFS]
    return sorted((c for c in rows if c["followed"] or not followed_only), key=lambda c: -c["followers"])


@write
def follow_chef(chef_id: str, followed: bool = True) -> Receipt:
    """Follow a chef, or stop following with followed=False."""
    name, ids = find(list_chefs(), chef_id)["name"], state("recipes10k.followed", ["ch2"])
    if chef_id in ids:
        ids.remove(chef_id)
    if followed:
        ids.append(chef_id)
    return receipt("chef", f"{name} {'소식 받기' if followed else '소식 받기 해제'}", id=chef_id)
