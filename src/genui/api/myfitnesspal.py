"""MyFitnessPal: food search, calorie diary, saved meals, goals, water, exercise and weight."""
from __future__ import annotations

from typing import List, Literal, Optional, TypedDict

from ._core import TODAY, Receipt, new_id, receipt, rng, state, write
from ._health import above_zero, find, last_days, not_future, shift

Meal = Literal["breakfast", "lunch", "dinner", "snack"]
Activity = Literal["walking", "running", "cycling", "swimming", "strength_training", "yoga"]


class Food(TypedDict):
    id: str
    name: str
    serving: str        # what one serving is
    servings: float     # calories and macros below are for this many servings
    calories: int
    carbs_g: float
    protein_g: float
    fat_g: float


class FoodDetail(Food):
    fiber_g: Optional[float]   # None = unknown (foods the user created)
    sugar_g: Optional[float]
    saturated_fat_g: Optional[float]
    sodium_mg: Optional[float]


class DiaryEntry(TypedDict):
    id: str
    meal: str
    food: Food


class ExerciseEntry(TypedDict):
    id: str
    activity: str
    minutes: int
    estimated_calories: int


class Diary(TypedDict):
    date: str
    calorie_goal: int
    calories_eaten: int
    calories_burned: int  # estimate from logged exercise
    calories_left: int  # goal - eaten + burned; negative = over the goal
    carbs_g: float      # eaten so far
    protein_g: float
    fat_g: float
    carbs_goal_g: int
    protein_goal_g: int
    fat_goal_g: int
    water_ml: int
    water_goal_ml: int
    entries: List[DiaryEntry]
    exercises: List[ExerciseEntry]


class DayTotal(TypedDict):
    date: str
    calories_eaten: int
    calories_left: int


class NutritionSummary(TypedDict):
    start_date: str
    end_date: str
    calorie_goal: int
    average_calories: int   # averages and days_within_goal leave out today, which is not over, and days without food
    average_carbs_g: int
    average_protein_g: int
    average_fat_g: int
    days_within_goal: int
    days: List[DayTotal]


class SavedMeal(TypedDict):
    id: str
    name: str
    calories: int
    foods: List[Food]


class Goals(TypedDict):
    calorie_goal: int
    carbs_percent: int
    protein_percent: int
    fat_percent: int
    water_goal_ml: int
    target_weight_kg: float
    current_weight_kg: float


class Weight(TypedDict):
    date: str
    weight_kg: float


_FOODS = [  # id, name, serving, calories, carbs, protein, fat, fiber, sugar, saturated fat (g), sodium (mg)
    ("mf1", "Bibimbap with beef (비빔밥)", "1 bowl (450 g)", 587, 88, 22, 16, 7, 9, 4, 1050),
    ("mf2", "Vegetable bibimbap (야채비빔밥)", "1 bowl (420 g)", 498, 87, 13, 11, 8, 9, 2, 930),
    ("mf3", "Hot stone bibimbap (돌솥비빔밥)", "1 bowl (480 g)", 648, 92, 23, 21, 7, 9, 5, 1120),
    ("mf4", "Kimchi stew (김치찌개)", "1 bowl (400 g)", 243, 13, 19, 13, 4, 5, 4, 1650),
    ("mf5", "Steamed white rice (공깃밥)", "1 bowl (210 g)", 313, 69, 6, 1, 1, 0, 0, 5),
    ("mf6", "Gimbap (김밥)", "1 roll (230 g)", 406, 62, 13, 12, 4, 6, 3, 890),
    ("mf7", "Ramyeon (라면)", "1 bowl (550 g)", 504, 79, 11, 16, 3, 5, 8, 1780),
    ("mf8", "Grilled chicken salad (닭가슴살 샐러드)", "1 plate (300 g)", 291, 14, 35, 11, 5, 7, 2, 520),
    ("mf9", "Cheeseburger (치즈버거)", "1 burger (150 g)", 403, 35, 20, 20, 2, 7, 9, 780),
    ("mf14", "Tteokbokki (떡볶이)", "1 plate (300 g)", 451, 90, 10, 6, 4, 17, 1, 1290),
    ("mf15", "Fried chicken (후라이드치킨)", "3 pieces (240 g)", 630, 24, 48, 38, 1, 1, 9, 1180),
    ("mf16", "Pepperoni pizza (페퍼로니 피자)", "2 slices (220 g)", 598, 66, 26, 25, 4, 7, 11, 1340),
    ("mf17", "Spaghetti with tomato sauce (토마토 스파게티)", "1 plate (350 g)", 456, 80, 15, 8, 7, 12, 2, 740),
    ("mf18", "Grilled salmon (연어구이)", "1 fillet (150 g)", 309, 0, 33, 19, 0, 0, 4, 110),
    ("mf19", "Grilled chicken breast (닭가슴살)", "1 piece (120 g)", 198, 0, 37, 4, 0, 0, 1, 90),
    ("mf20", "Oatmeal (오트밀)", "1 bowl (240 g)", 154, 27, 6, 3, 4, 1, 1, 10),
    ("mf21", "Avocado toast (아보카도 토스트)", "1 slice (130 g)", 253, 26, 7, 14, 7, 3, 2, 360),
    ("mf10", "Greek yogurt (그릭요거트)", "1 cup (150 g)", 141, 8, 14, 6, 0, 6, 4, 55),
    ("mf11", "Banana (바나나)", "1 medium (118 g)", 107, 27, 1, 0, 3, 14, 0, 1),
    ("mf22", "Apple (사과)", "1 medium (180 g)", 99, 25, 0.5, 0.3, 4, 19, 0, 2),
    ("mf12", "Boiled egg (삶은 계란)", "1 egg (50 g)", 77, 1, 6, 5, 0, 1, 2, 62),
    ("mf23", "Protein shake (프로틴 쉐이크)", "1 bottle (330 ml)", 162, 8, 25, 3, 1, 5, 1, 210),
    ("mf13", "Caffe latte (카페라떼)", "1 cup (355 ml)", 184, 15, 10, 9, 0, 14, 5, 150),
    ("mf24", "Americano (아메리카노)", "1 cup (355 ml)", 10, 1, 1, 0, 0, 0, 0, 10),
]
_MENU = {  # what the user ate on past days: one of these combinations per meal
    "breakfast": [["mf10", "mf11"], ["mf20", "mf12"], ["mf21", "mf24"]], "lunch": [["mf6", "mf12"], ["mf4", "mf5"], ["mf8", "mf5"], ["mf2"]],
    "dinner": [["mf1"], ["mf7", "mf6"], ["mf18", "mf5", "mf22"], ["mf16", "mf8"], ["mf9", "mf8"]], "snack": [["mf13", "mf11"], ["mf23", "mf22"], ["mf13"]]}
_SAVED = [{"id": "sm1", "name": "Quick breakfast", "foods": [("mf20", 1), ("mf11", 1), ("mf12", 2)]},
          {"id": "sm2", "name": "Post-workout meal", "foods": [("mf19", 1), ("mf5", 1)]}]
_GOALS = {"calorie_goal": 1900, "carbs_percent": 50, "protein_percent": 20, "fat_percent": 30, "water_goal_ml": 2000, "target_weight_kg": 59.0}
_WEIGHTS = {"2026-11-09": 62.3, "2026-11-16": 62.1, "2026-11-23": 61.9, "2026-11-30": 61.8, "2026-12-07": 61.6, "2026-12-14": 61.4}
_MET = {"walking": 3.5, "running": 9.0, "cycling": 7.0, "swimming": 7.0, "strength_training": 4.5, "yoga": 2.5}  # effort relative to rest


def _foods() -> list:
    return state("myfitnesspal.my_foods", [])[::-1] + _FOODS


def _goals() -> dict:
    return state("myfitnesspal.goals", _GOALS)


def _weights() -> dict:
    return state("myfitnesspal.weights", _WEIGHTS)


def _saved() -> list:
    return state("myfitnesspal.saved_meals", _SAVED)


def _day(date: str) -> dict:
    """The diary of a date in this session: entries, exercises and water."""
    eaten = ({"breakfast": ["mf10"]} if date == TODAY else  # it is 10:00 today
             {m: rng("diary", date, m).choice(_MENU[m]) for m in _MENU} if shift(date, 0) < TODAY else {})
    return state("myfitnesspal.days", {}).setdefault(date, {
        "entries": [{"id": f"{date}-{m}" + (f"-{n}" if n > 1 else ""), "meal": m, "food_id": f, "servings": 1}
                    for m, foods in eaten.items() for n, f in enumerate(foods, 1)],
        "exercises": [], "water": rng("water", date).randrange(1000, 2300, 250) if date < TODAY else 250 if date == TODAY else 0})


def _find_entry(entry_id: str) -> tuple:
    """(rows that hold the entry, entry)"""
    _day(TODAY)
    if entry_id[:10].count("-") == 2:  # an entry that was there before this session
        _day(entry_id[:10])
    for day in state("myfitnesspal.days", {}).values():
        for rows in (day["entries"], day["exercises"]):
            for e in rows:
                if e["id"] == entry_id:
                    return rows, e
    raise ValueError(f"unknown entry_id: {entry_id}")


def _left(date: str) -> str:
    return f"{get_diary(date)['calories_left']} kcal left"


def get_food(food_id: str, servings: float = 1) -> FoodDetail:
    """Get a food's full nutrition for the given number of servings, with fiber, sugar, saturated fat and sodium."""
    above_zero(servings=servings)
    for i, n, s, *nut in _foods():
        if i == food_id:
            kcal, carbs, protein, fat, fiber, sugar, saturated, sodium = (None if x is None else round(x * servings, 1) for x in nut)
            return {"id": i, "name": n, "serving": s, "servings": servings, "calories": round(kcal), "carbs_g": carbs, "protein_g": protein,
                    "fat_g": fat, "fiber_g": fiber, "sugar_g": sugar, "saturated_fat_g": saturated, "sodium_mg": sodium}
    raise ValueError(f"unknown food_id: {food_id}")


def _food(food_id: str, servings: float = 1) -> Food:
    detail = get_food(food_id, servings)
    return {k: detail[k] for k in Food.__annotations__}


def search_foods(query: str = "", servings: float = 1, max_calories: Optional[int] = None, limit: int = 10) -> list[Food]:
    """Search foods by name, with calories and macros for the given number of servings."""
    foods = [_food(f[0], servings) for f in _foods()]
    return [f for f in foods if all(w in f["name"].lower() for w in query.lower().split())
            and (max_calories is None or f["calories"] <= max_calories)][:max(limit, 0)]


@write
def create_food(name: str, serving: str, calories: int, carbs_g: float, protein_g: float, fat_g: float) -> Receipt:
    """Create the user's own food, with nutrition for one serving."""
    if not name.strip() or min(calories, carbs_g, protein_g, fat_g) < 0:
        raise ValueError("a food needs a name and no negative values")
    fid = new_id("food")
    state("myfitnesspal.my_foods", []).append((fid, name, serving, calories, carbs_g, protein_g, fat_g, None, None, None, None))
    return receipt("food", f"Created {name}: {calories} kcal per {serving}", id=fid)


def list_recent_foods(meal: Optional[Meal] = None, limit: int = 8) -> list[Food]:
    """List foods the user logged in the last two weeks, latest first, optionally for one meal."""
    ids = [e["food_id"] for d in last_days(TODAY, 14)[::-1] for e in _day(d)["entries"][::-1] if meal in (None, e["meal"])]
    return [_food(i) for i in dict.fromkeys(ids)][:max(limit, 0)]


def get_diary(date: str = TODAY) -> Diary:
    """Get the diary of a date: goals, calories and macros eaten, calories left, food entries, exercise and water."""
    day, g = _day(date), _goals()
    entries = [{"id": e["id"], "meal": e["meal"], "food": _food(e["food_id"], e["servings"])}
               for e in sorted(day["entries"], key=lambda e: list(_MENU).index(e["meal"]))]
    total = {k: round(sum(e["food"][k] for e in entries), 1) for k in ("calories", "carbs_g", "protein_g", "fat_g")}
    eaten, burned, goal = total.pop("calories"), sum(x["estimated_calories"] for x in day["exercises"]), g["calorie_goal"]
    return {"date": date, "calorie_goal": goal, "calories_eaten": eaten, "calories_burned": burned, "calories_left": goal - eaten + burned, **total,
            "carbs_goal_g": round(goal * g["carbs_percent"] / 400), "protein_goal_g": round(goal * g["protein_percent"] / 400),
            "fat_goal_g": round(goal * g["fat_percent"] / 900), "water_ml": day["water"], "water_goal_ml": g["water_goal_ml"],
            "entries": entries, "exercises": [{**x} for x in day["exercises"]]}


@write
def log_food(food_id: str, meal: Meal, servings: float = 1, date: str = TODAY) -> Receipt:
    """Log a food to a meal in the diary."""
    f, eid = _food(food_id, servings), new_id("entry")
    _day(date)["entries"].append({"id": eid, "meal": meal, "food_id": food_id, "servings": servings})
    return receipt("entry", f"{f['name']} x {servings:g}, {meal} on {date}: {f['calories']} kcal logged, {_left(date)}", id=eid)


@write
def update_diary_entry(entry_id: str, servings: Optional[float] = None, meal: Optional[Meal] = None) -> Receipt:
    """Change the servings or the meal of a logged food."""
    above_zero(servings=servings)
    _, e = _find_entry(entry_id)
    if "food_id" not in e:
        raise ValueError("only food entries can be changed")
    e.update(servings=servings or e["servings"], meal=meal or e["meal"])
    f = _food(e["food_id"], e["servings"])
    return receipt("entry", f"{f['name']} changed to {e['servings']:g} servings, {e['meal']}: {f['calories']} kcal", id=entry_id)


@write
def delete_diary_entry(entry_id: str) -> Receipt:
    """Delete a food or exercise entry from the diary."""
    rows, e = _find_entry(entry_id)
    rows.remove(e)
    return receipt("entry", f"Deleted {_food(e['food_id'])['name'] if 'food_id' in e else e['activity'].replace('_', ' ')} from the diary", id=entry_id)


@write
def log_exercise(activity: Activity, minutes: int, date: str = TODAY) -> Receipt:
    """Log exercise; the burned calories are an estimate from the activity and the user's weight."""
    above_zero(minutes=minutes)
    kcal, eid = round(_MET[activity] * 3.5 * get_goals()["current_weight_kg"] / 200 * minutes), new_id("exercise")
    _day(not_future(date))["exercises"].append({"id": eid, "activity": activity, "minutes": minutes, "estimated_calories": kcal})
    return receipt("exercise", f"{activity.replace('_', ' ').capitalize()} {minutes} min on {date}: about {kcal} kcal burned (estimate), {_left(date)}", id=eid)


@write
def log_water(amount_ml: int, date: str = TODAY) -> Receipt:
    """Add water to the diary of a date; a negative amount corrects a mistake."""
    day = _day(not_future(date))
    if amount_ml == 0 or day["water"] + amount_ml < 0:
        raise ValueError("amount_ml must not be 0 or bring the total below 0")
    day["water"] += amount_ml
    return receipt("water", f"Water {amount_ml:+d} ml on {date}: {day['water']} of {_goals()['water_goal_ml']} ml", id=date)


def list_saved_meals() -> list[SavedMeal]:
    """List meals the user saved to log again, with their foods and total calories."""
    rows = [(m, [_food(i, n) for i, n in m["foods"]]) for m in _saved()]
    return [{"id": m["id"], "name": m["name"], "calories": sum(f["calories"] for f in foods), "foods": foods} for m, foods in rows]


@write
def create_saved_meal(name: str, meal: Meal, date: str = TODAY) -> Receipt:
    """Save the foods of a meal in the diary under a name, to log them together later."""
    foods = [(e["food_id"], e["servings"]) for e in _day(date)["entries"] if e["meal"] == meal]
    if not foods or not name.strip():
        raise ValueError(f"needs a name and a logged {meal} on {date}")
    mid = new_id("meal")
    _saved().append({"id": mid, "name": name, "foods": foods})
    return receipt("meal", f"Saved meal \"{name}\" with {len(foods)} food(s) from {meal} on {date}", id=mid)


@write
def log_saved_meal(saved_meal_id: str, meal: Meal, date: str = TODAY) -> Receipt:
    """Log all foods of a saved meal to the diary."""
    m = find(_saved(), saved_meal_id)
    for food_id, servings in m["foods"]:
        _day(date)["entries"].append({"id": new_id("entry"), "meal": meal, "food_id": food_id, "servings": servings})
    return receipt("meal", f"\"{m['name']}\" logged to {meal} on {date}, {_left(date)}", id=saved_meal_id)


@write
def delete_saved_meal(saved_meal_id: str) -> Receipt:
    """Delete a saved meal."""
    m = find(_saved(), saved_meal_id)
    _saved().remove(m)
    return receipt("meal", f"Deleted saved meal \"{m['name']}\"", id=saved_meal_id)


def get_nutrition_summary(end_date: str = TODAY, days: int = 7) -> NutritionSummary:
    """Get calories per day and average calories and macros for up to 14 days that end on end_date."""
    rows = [get_diary(d) for d in last_days(end_date, days, 14)]
    logged = [r for r in rows if r["entries"]]
    logged = [r for r in logged if r["date"] < TODAY] or logged
    avg = {k: round(sum(r[k] for r in logged) / max(len(logged), 1)) for k in ("calories_eaten", "carbs_g", "protein_g", "fat_g")}
    return {"start_date": rows[0]["date"], "end_date": end_date, "calorie_goal": _goals()["calorie_goal"],
            "average_calories": avg["calories_eaten"], "average_carbs_g": avg["carbs_g"], "average_protein_g": avg["protein_g"],
            "average_fat_g": avg["fat_g"], "days_within_goal": sum(r["calories_left"] >= 0 for r in logged),
            "days": [{k: r[k] for k in DayTotal.__annotations__} for r in rows]}


def get_goals() -> Goals:
    """Get the daily calorie, macro and water goals, and the target and current weight."""
    return {**_goals(), "current_weight_kg": _weights()[max(_weights())]}


@write
def update_goals(calorie_goal: Optional[int] = None, carbs_percent: Optional[int] = None, protein_percent: Optional[int] = None,
                 fat_percent: Optional[int] = None, water_goal_ml: Optional[int] = None, target_weight_kg: Optional[float] = None) -> Receipt:
    """Change daily goals or the target weight; the three macro percentages must add up to 100."""
    given = {"calorie_goal": calorie_goal, "carbs_percent": carbs_percent, "protein_percent": protein_percent, "fat_percent": fat_percent,
             "water_goal_ml": water_goal_ml, "target_weight_kg": target_weight_kg}
    above_zero(**given)
    if calorie_goal is not None and calorie_goal < 1200:
        raise ValueError("calorie_goal below 1200 is not supported")
    new = {**_goals(), **{k: v for k, v in given.items() if v is not None}}
    if new["carbs_percent"] + new["protein_percent"] + new["fat_percent"] != 100:
        raise ValueError("carbs_percent + protein_percent + fat_percent must be 100")
    _goals().update(new)
    return receipt("goals", f"Goals: {new['calorie_goal']} kcal, carbs {new['carbs_percent']}%, protein {new['protein_percent']}%, fat {new['fat_percent']}%, "
                            f"water {new['water_goal_ml']} ml, weight {new['target_weight_kg']:g} kg", id="goals")


def list_weights(limit: int = 8) -> list[Weight]:
    """List weight records, latest first."""
    return [{"date": d, "weight_kg": _weights()[d]} for d in sorted(_weights(), reverse=True)][:max(0, min(limit, 12))]


@write
def log_weight(weight_kg: float, date: str = TODAY) -> Receipt:
    """Record the weight for a date."""
    above_zero(weight_kg=weight_kg)
    _weights()[not_future(date)] = weight_kg
    return receipt("weight", f"Weight {weight_kg:g} kg on {date}, target {_goals()['target_weight_kg']:g} kg", id=date)
