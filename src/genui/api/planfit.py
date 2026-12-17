"""플랜핏: personal workout plans with recommended weights, exercise guides, routines, records and body measurements."""
from __future__ import annotations

from datetime import date as _date
from typing import List, Literal, Optional, TypedDict

from ._core import TODAY, Receipt, new_id, receipt, rng, state, write
from ._health import above_zero, clock, days_between, find, last_days, not_future, shift

BodyPart = Literal["가슴", "등", "하체", "어깨", "팔", "코어"]
Goal = Literal["근비대", "근력", "다이어트"]
Level = Literal["초급", "중급", "고급"]
Equipment = Literal["바벨", "덤벨", "머신", "케이블", "맨몸"]


class Exercise(TypedDict):
    id: str
    guide_id: str                # for get_exercise_guide and list_exercise_records
    name: str
    sets: int
    reps: int                    # per set
    weight_kg: Optional[float]   # recommended weight; None = bodyweight
    rest_seconds: int
    completed: bool


class Workout(TypedDict):
    date: str
    body_part: str               # or the name of an applied routine; "휴식" on a rest day
    goal: str
    estimated_minutes: int
    exercises: List[Exercise]    # empty on a rest day


class WorkoutSummary(TypedDict):
    date: str
    body_part: str
    estimated_minutes: int
    exercise_count: int
    completed_count: int


class ExerciseInfo(TypedDict):
    id: str
    name: str
    body_part: str
    equipment: str
    muscles: str


class ExerciseGuide(ExerciseInfo):
    steps: List[str]
    caution: str
    image_url: str


class ExerciseRecord(TypedDict):
    date: str
    weight_kg: Optional[float]
    sets: int
    reps: int
    estimated_1rm_kg: Optional[float]  # estimate (Epley formula)


class BodyPartSets(TypedDict):
    body_part: str
    sets: int


class WorkoutStats(TypedDict):
    start_date: str
    end_date: str
    planned_workouts: int
    completed_workouts: int
    minutes: int
    total_volume_kg: int         # sets x reps x weight
    streak_workouts: int         # planned workouts in a row without missing one
    sets_by_body_part: List[BodyPartSets]


class BodyRecord(TypedDict):
    date: str
    weight_kg: float
    muscle_kg: Optional[float]
    body_fat_percent: Optional[float]


class Profile(TypedDict):
    goal: str
    level: str
    height_cm: int
    reminder_enabled: bool
    reminder_time: str


class Routine(TypedDict):
    id: str
    name: str
    exercises: List[ExerciseInfo]


# body part: (name, base weight in kg or None, weekly increase in kg, equipment, muscles, steps, caution)
_EXERCISES = {
    "가슴": [
        ("벤치프레스", 40, 2.5, "바벨", "대흉근, 삼두근", "벤치에 누워 어깨너비보다 조금 넓게 바를 잡는다|바를 가슴 중앙까지 천천히 내린다|가슴에 힘을 주며 밀어 올린다", "손목이 뒤로 꺾이지 않게 한다"),
        ("인클라인 덤벨프레스", 14, 1, "덤벨", "윗가슴, 앞어깨", "벤치를 30도로 세우고 덤벨을 어깨 옆에 둔다|덤벨을 위로 밀어 올린다|팔꿈치가 벤치 높이에 올 때까지 내린다", "허리가 벤치에서 많이 뜨지 않게 한다"),
        ("체스트프레스 머신", 35, 2.5, "머신", "대흉근", "손잡이가 가슴 높이에 오도록 의자를 맞춘다|등을 붙이고 앞으로 민다|천천히 되돌아온다", "팔꿈치를 끝까지 잠그지 않는다"),
        ("케이블 플라이", 10, 1, "케이블", "가슴 안쪽", "양손에 손잡이를 잡고 한 발 앞으로 선다|팔을 살짝 굽힌 채 앞으로 모은다|가슴이 늘어나는 느낌으로 벌린다", "팔꿈치 각도를 유지한다"),
        ("푸시업", None, 0, "맨몸", "대흉근, 삼두근, 코어", "손을 어깨너비보다 넓게 짚는다|몸을 일직선으로 유지하며 내려간다|바닥을 밀며 올라온다", "허리가 처지지 않게 한다")],
    "등": [
        ("랫풀다운", 40, 2.5, "머신", "광배근", "바를 넓게 잡고 허벅지를 고정한다|가슴을 펴고 바를 쇄골 쪽으로 당긴다|천천히 팔을 편다", "몸을 뒤로 크게 젖히지 않는다"),
        ("바벨로우", 35, 2.5, "바벨", "광배근, 등 중앙", "무릎을 살짝 굽히고 상체를 숙인다|바를 배꼽 쪽으로 당긴다|등의 긴장을 유지하며 내린다", "허리를 둥글게 말지 않는다"),
        ("시티드 케이블로우", 35, 2.5, "케이블", "등 중앙", "발판에 발을 대고 앉아 손잡이를 잡는다|가슴을 펴고 배 쪽으로 당긴다|어깨가 앞으로 나갈 때까지 편다", "반동을 쓰지 않는다"),
        ("원암 덤벨로우", 16, 1, "덤벨", "광배근", "한 손과 한 무릎을 벤치에 댄다|덤벨을 골반 쪽으로 당긴다|천천히 내린다", "몸통이 돌아가지 않게 한다"),
        ("백 익스텐션", None, 0, "맨몸", "척추기립근, 둔근", "골반을 패드에 대고 발을 고정한다|상체를 천천히 숙인다|몸이 일직선이 될 때까지 올라온다", "허리를 지나치게 젖히지 않는다")],
    "하체": [
        ("바벨 스쿼트", 50, 2.5, "바벨", "대퇴사두근, 둔근", "바를 등 위쪽에 얹고 어깨너비로 선다|엉덩이를 뒤로 빼며 허벅지가 수평이 될 때까지 앉는다|발바닥 전체로 밀며 일어난다", "무릎이 안쪽으로 모이지 않게 한다"),
        ("레그프레스", 90, 5, "머신", "대퇴사두근", "발판에 발을 어깨너비로 둔다|무릎이 90도가 될 때까지 내린다|발뒤꿈치로 밀어 올린다", "무릎을 완전히 잠그지 않는다"),
        ("루마니안 데드리프트", 45, 2.5, "바벨", "햄스트링, 둔근", "바를 허벅지 앞에 들고 선다|엉덩이를 뒤로 밀며 바를 정강이 중간까지 내린다|엉덩이를 조이며 일어난다", "등을 곧게 유지한다"),
        ("레그컬", 25, 2.5, "머신", "햄스트링", "패드를 발목 위에 맞춘다|발뒤꿈치를 엉덩이 쪽으로 당긴다|천천히 되돌린다", "골반이 들리지 않게 한다"),
        ("워킹 런지", None, 0, "맨몸", "둔근, 대퇴사두근", "한 발을 크게 앞으로 내딛는다|뒤쪽 무릎이 바닥에 닿기 직전까지 내려간다|앞발로 밀며 다음 걸음을 내딛는다", "상체를 세운다")],
    "어깨": [
        ("오버헤드프레스", 25, 2.5, "바벨", "어깨 전체, 삼두근", "바를 쇄골 앞에 든다|머리 위로 곧게 밀어 올린다|천천히 쇄골까지 내린다", "허리를 젖히지 않도록 배에 힘을 준다"),
        ("덤벨 숄더프레스", 12, 1, "덤벨", "앞어깨, 옆어깨", "덤벨을 귀 높이에 든다|위로 밀어 올린다|팔꿈치가 90도가 될 때까지 내린다", "목에 힘을 빼고 한다"),
        ("사이드 레터럴 레이즈", 6, 0.5, "덤벨", "옆어깨", "덤벨을 몸 옆에 든다|팔꿈치를 살짝 굽혀 어깨 높이까지 올린다|천천히 내린다", "반동과 어깨 으쓱임을 피한다"),
        ("페이스풀", 15, 1, "케이블", "뒤어깨", "로프를 얼굴 높이에 맞춘다|로프를 얼굴 쪽으로 당기며 벌린다|천천히 되돌린다", "허리로 당기지 않는다"),
        ("파이크 푸시업", None, 0, "맨몸", "어깨, 삼두근", "엉덩이를 높이 들어 몸을 거꾸로 된 V자로 만든다|머리를 바닥 쪽으로 내린다|손으로 밀며 올라온다", "목이 먼저 닿지 않게 한다")],
    "팔": [
        ("바벨컬", 20, 1, "바벨", "이두근", "바를 어깨너비로 잡고 선다|팔꿈치를 고정하고 들어 올린다|천천히 내린다", "상체를 흔들지 않는다"),
        ("케이블 푸시다운", 18, 1, "케이블", "삼두근", "팔꿈치를 옆구리에 붙인다|바를 아래로 끝까지 민다|팔이 90도가 될 때까지 올린다", "팔꿈치가 앞으로 나가지 않게 한다"),
        ("해머컬", 9, 0.5, "덤벨", "이두근, 전완근", "손바닥이 마주 보게 덤벨을 든다|팔꿈치를 고정하고 올린다|천천히 내린다", "손목을 곧게 유지한다"),
        ("라잉 트라이셉스 익스텐션", 15, 1, "바벨", "삼두근", "누워서 바를 어깨 위로 든다|팔꿈치만 굽혀 이마 위로 내린다|팔을 편다", "팔꿈치가 벌어지지 않게 한다"),
        ("벤치 딥스", None, 0, "맨몸", "삼두근", "벤치 끝을 손으로 짚고 엉덩이를 앞으로 뺀다|팔꿈치가 90도가 될 때까지 내려간다|팔로 밀며 올라온다", "어깨가 아프면 중단한다")],
    "코어": [
        ("케이블 크런치", 20, 1, "케이블", "복직근", "로프를 머리 옆에 잡고 무릎을 꿇는다|배를 말아 팔꿈치를 허벅지 쪽으로 내린다|천천히 올라온다", "엉덩이를 움직이지 않는다"),
        ("러시안 트위스트", 6, 0.5, "덤벨", "복사근", "앉아서 상체를 살짝 뒤로 기울인다|덤벨을 들고 몸통을 좌우로 돌린다|같은 속도로 반복한다", "허리가 굽지 않게 한다"),
        ("행잉 레그레이즈", None, 0, "맨몸", "아랫배", "철봉에 매달린다|다리를 모아 골반 높이까지 올린다|천천히 내린다", "몸을 흔들지 않는다"),
        ("바이시클 크런치", None, 0, "맨몸", "복직근, 복사근", "누워서 손을 머리 옆에 둔다|반대쪽 팔꿈치와 무릎을 가까이한다|좌우로 번갈아 한다", "손으로 목을 당기지 않는다")],
}
_GUIDES = {f"{part}_{i}": (part, *e) for part, rows in _EXERCISES.items() for i, e in enumerate(rows, 1)}
_WEEK = ["가슴", "등", "하체", "어깨", "팔", "코어", "휴식"]  # Monday to Sunday
_GOALS = {"근비대": (4, 10, 1.0, 90), "근력": (5, 5, 1.2, 150), "다이어트": (3, 15, 0.7, 45)}  # sets, reps, weight factor, rest
_LEVELS = {"초급": 0.8, "중급": 1.0, "고급": 1.2}
_PROFILE = {"goal": "근비대", "level": "중급", "height_cm": 165, "reminder_enabled": True, "reminder_time": "18:30"}
_BODY = [("2026-11-02", 62.6, 23.9, 25.4), ("2026-11-09", 62.3, 24.0, 25.0), ("2026-11-16", 62.1, 24.1, 24.7), ("2026-11-23", 61.9, 24.3, 24.2),
         ("2026-11-30", 61.8, 24.4, 24.0), ("2026-12-07", 61.6, 24.5, 23.7), ("2026-12-14", 61.4, 24.7, 23.3)]
_ROUTINES = [{"id": "rt1", "name": "30분 전신 루틴", "guide_ids": ["하체_1", "가슴_1", "등_1"]},
             {"id": "rt2", "name": "집에서 맨몸 운동", "guide_ids": ["가슴_5", "하체_5", "팔_5", "코어_4"]}]


def _ids(part: str) -> list:
    return [g for g, e in _GUIDES.items() if e[0] == part]


def _day(date: str) -> dict:
    """The plan of a date in this session: title, guide ids and the user's changes per exercise."""
    part = _WEEK[_date.fromisoformat(date).weekday()]
    done = date < TODAY and rng("planfit", date).random() < 0.85  # some past workouts were missed
    return state("planfit.days", {}).setdefault(
        date, {"title": part, "ids": _ids(part), "changes": {g: {"completed": True} for g in _ids(part)} if done else {}})


def _append(day: dict, guide_id: str) -> None:
    day["ids"].append(guide_id)
    if day["title"] == "휴식":
        day["title"] = "개인 운동"


def _profile() -> dict:
    return state("planfit.profile", _PROFILE)


def _routines() -> list:
    return state("planfit.routines", _ROUTINES)


def _guide(guide_id: str) -> tuple:
    if guide_id not in _GUIDES:
        raise ValueError(f"unknown guide_id: {guide_id}")
    return _GUIDES[guide_id]


def _info(guide_id: str) -> ExerciseInfo:
    part, name, _, _, equipment, muscles, *_ = _guide(guide_id)
    return {"id": guide_id, "name": name, "body_part": part, "equipment": equipment, "muscles": muscles}


def _split(exercise_id: str) -> tuple:
    """"2026-12-16_하체_1" -> date, guide id, name."""
    date, _, guide_id = exercise_id.partition("_")
    if guide_id not in _GUIDES:
        raise ValueError(f"unknown exercise_id: {exercise_id}")
    _date.fromisoformat(date)
    return date, guide_id, _GUIDES[guide_id][1]


def _exercise(date: str, guide_id: str, goal: str) -> Exercise:
    _, name, kg, step, *_ = _guide(guide_id)
    sets, reps, factor, rest = _GOALS[goal]
    if kg is not None:
        weeks = max(-6, min(6, days_between("2026-12-14", date) // 7))  # weights grow week by week
        level = _LEVELS[_profile()["level"]] if date >= TODAY else 1
        kg = round((kg + step * weeks) * factor * level / step) * step
    return {"id": f"{date}_{guide_id}", "guide_id": guide_id, "name": name, "sets": sets, "reps": reps, "weight_kg": kg,
            "rest_seconds": rest, "completed": False, **_day(date)["changes"].get(guide_id, {})}


def _minutes(exercises: list) -> int:
    return round(sum(e["sets"] * (e["rest_seconds"] + 45) for e in exercises) / 60)


def get_workout(date: str = TODAY, body_part: Optional[BodyPart] = None, goal: Optional[Goal] = None) -> Workout:
    """Get the workout of a date; without body_part it is the planned one, and without goal it uses the user's goal."""
    day = _day(date)
    goal = goal or (_profile()["goal"] if date >= TODAY else _PROFILE["goal"])
    title = body_part or day["title"]
    ids = day["ids"] if title == day["title"] else _ids(title)
    exercises = [_exercise(date, g, goal) for g in ids]
    return {"date": date, "body_part": title, "goal": goal, "estimated_minutes": _minutes(exercises), "exercises": exercises}


def list_workouts(start_date: str = TODAY, days: int = 7) -> list[WorkoutSummary]:
    """List the planned workout of each day from start_date, with how many exercises are completed."""
    rows = [get_workout(d) for d in last_days(shift(start_date, days - 1), days, 14)]
    return [{"date": w["date"], "body_part": w["body_part"], "estimated_minutes": w["estimated_minutes"],
             "exercise_count": len(w["exercises"]), "completed_count": sum(e["completed"] for e in w["exercises"])} for w in rows]


@write
def move_workout(date: str, to_date: str) -> Receipt:
    """Move a planned workout to another day, swapping it with that day's plan."""
    a, b, days = _day(date), _day(to_date), state("planfit.days", {})
    if min(date, to_date) < TODAY or date == to_date or not a["ids"]:
        raise ValueError("needs a planned workout and two different dates from today on")
    if any(c.get("completed") for d in (a, b) for c in d["changes"].values()):
        raise ValueError("a workout with completed exercises cannot be moved")
    days[date], days[to_date] = b, a
    return receipt("workout", f"{a['title']} 운동 이동: {date} → {to_date}", id=to_date)


@write
def complete_exercise(exercise_id: str, completed: bool = True) -> Receipt:
    """Mark an exercise of a workout as completed, or as not completed."""
    date, guide_id, name = _split(exercise_id)
    day = _day(not_future(date))
    if guide_id not in day["ids"]:
        _append(day, guide_id)  # done on top of the plan
    day["changes"].setdefault(guide_id, {})["completed"] = completed
    return receipt("workout", f"{date} {name} {'완료' if completed else '완료 취소'}", id=exercise_id)


@write
def update_exercise(exercise_id: str, sets: Optional[int] = None, reps: Optional[int] = None,
                    weight_kg: Optional[float] = None) -> Receipt:
    """Change the sets, reps or weight of an exercise in a workout."""
    date, guide_id, name = _split(exercise_id)
    above_zero(sets=sets, reps=reps, weight_kg=weight_kg)
    new = {k: v for k, v in (("sets", sets), ("reps", reps), ("weight_kg", weight_kg)) if v is not None}
    if not new:
        raise ValueError("nothing to change")
    _day(date)["changes"].setdefault(guide_id, {}).update(new)
    text = ", ".join(f"{v:g}{u}" for v, u in ((weight_kg, "kg"), (sets, "세트"), (reps, "회")) if v is not None)
    return receipt("workout", f"{date} {name} 변경: {text}", id=exercise_id)


@write
def add_exercise(guide_id: str, date: str = TODAY) -> Receipt:
    """Add an exercise from the library to a day's workout."""
    name, day = _guide(guide_id)[1], _day(date)
    if guide_id in day["ids"]:
        raise ValueError(f"already in the workout: {name}")
    _append(day, guide_id)
    return receipt("workout", f"{date} 운동에 {name} 추가", id=f"{date}_{guide_id}")


@write
def remove_exercise(exercise_id: str) -> Receipt:
    """Remove an exercise from a day's workout."""
    date, guide_id, name = _split(exercise_id)
    day = _day(date)
    if guide_id not in day["ids"]:
        raise ValueError(f"not in the workout: {name}")
    day["ids"].remove(guide_id)
    day["changes"].pop(guide_id, None)
    return receipt("workout", f"{date} 운동에서 {name} 제외", id=exercise_id)


def search_exercises(query: str = "", body_part: Optional[BodyPart] = None, equipment: Optional[Equipment] = None,
                     limit: int = 12) -> list[ExerciseInfo]:
    """Search the exercise library by name or muscle, body part and equipment."""
    rows = [_info(g) for g in _GUIDES]
    return [r for r in rows if query in r["name"] + r["muscles"] and body_part in (None, r["body_part"])
            and equipment in (None, r["equipment"])][:max(limit, 0)]


def get_exercise_guide(guide_id: str) -> ExerciseGuide:
    """Get how to do an exercise: steps, caution and image."""
    *_, steps, caution = _guide(guide_id)
    return {**_info(guide_id), "steps": steps.split("|"), "caution": caution,
            "image_url": f"/img/planfit/{list(_GUIDES).index(guide_id) + 1}.jpg"}


def list_exercise_records(guide_id: str, limit: int = 8) -> list[ExerciseRecord]:
    """List the user's completed records of one exercise with the estimated one-rep maximum, latest first."""
    _guide(guide_id)
    rows = [e for d in last_days(TODAY, 120, 120)[::-1] for e in get_workout(d)["exercises"] if e["guide_id"] == guide_id and e["completed"]]
    return [{"date": e["id"][:10], "weight_kg": e["weight_kg"], "sets": e["sets"], "reps": e["reps"],
             "estimated_1rm_kg": None if e["weight_kg"] is None else round(e["weight_kg"] * (1 + e["reps"] / 30), 1)}
            for e in rows[:max(0, min(limit, 12))]]


def get_workout_stats(end_date: str = TODAY, days: int = 7) -> WorkoutStats:
    """Get workout statistics for the days up to end_date: workouts, minutes, volume, streak and sets per body part."""
    dates = last_days(not_future(end_date), days)
    plans = {d: get_workout(d)["exercises"] for d in last_days(end_date, 120, 120)}
    done = [e for d in dates for e in plans[d] if e["completed"]]
    streak = 0
    for d in reversed(list(plans)):
        if any(e["completed"] for e in plans[d]):
            streak += 1
        elif plans[d] and d != TODAY:  # today can still be done; rest days do not count
            break
    sets = {p: sum(e["sets"] for e in done if _GUIDES[e["guide_id"]][0] == p) for p in _EXERCISES}
    return {"start_date": dates[0], "end_date": end_date, "planned_workouts": sum(bool(plans[d]) for d in dates),
            "completed_workouts": len({e["id"][:10] for e in done}), "minutes": _minutes(done),
            "total_volume_kg": round(sum(e["sets"] * e["reps"] * (e["weight_kg"] or 0) for e in done)), "streak_workouts": streak,
            "sets_by_body_part": [{"body_part": p, "sets": n} for p, n in sets.items() if n]}


def list_routines() -> list[Routine]:
    """List the user's saved routines."""
    return [{"id": r["id"], "name": r["name"], "exercises": [_info(g) for g in r["guide_ids"]]} for r in _routines()]


@write
def create_routine(name: str, guide_ids: List[str]) -> Receipt:
    """Create a routine from exercises of the library."""
    if not name.strip() or not guide_ids or len(set(guide_ids)) < len(guide_ids):
        raise ValueError("a routine needs a name and different exercises")
    names, rid = [_guide(g)[1] for g in guide_ids], new_id("routine")
    _routines().append({"id": rid, "name": name, "guide_ids": list(guide_ids)})
    return receipt("routine", f"루틴 '{name}' 저장: {', '.join(names)}", id=rid)


@write
def apply_routine(routine_id: str, date: str = TODAY) -> Receipt:
    """Use a saved routine as the workout of a day, replacing that day's plan."""
    r, day = find(_routines(), routine_id), _day(date)
    if date < TODAY or any(c.get("completed") for c in day["changes"].values()):
        raise ValueError("needs a date from today on without completed exercises")
    day.update(title=r["name"], ids=list(r["guide_ids"]), changes={})
    return receipt("workout", f"{date} 운동을 '{r['name']}'(으)로 변경", id=date)


@write
def delete_routine(routine_id: str) -> Receipt:
    """Delete a saved routine."""
    r = find(_routines(), routine_id)
    _routines().remove(r)
    return receipt("routine", f"루틴 '{r['name']}' 삭제", id=routine_id)


def _body() -> dict:
    return state("planfit.body", {d: {"date": d, "weight_kg": w, "muscle_kg": m, "body_fat_percent": f} for d, w, m, f in _BODY})


def list_body_records(limit: int = 8) -> list[BodyRecord]:
    """List body measurements (weight, muscle, body fat), latest first."""
    return [{**_body()[d]} for d in sorted(_body(), reverse=True)][:max(0, min(limit, 12))]


@write
def log_body_record(weight_kg: float, muscle_kg: Optional[float] = None, body_fat_percent: Optional[float] = None,
                    date: str = TODAY) -> Receipt:
    """Record body measurements for a date, replacing an earlier record of that date."""
    above_zero(weight_kg=weight_kg, muscle_kg=muscle_kg, body_fat_percent=body_fat_percent)
    _body()[not_future(date)] = {"date": date, "weight_kg": weight_kg, "muscle_kg": muscle_kg, "body_fat_percent": body_fat_percent}
    extra = (f", 골격근 {muscle_kg:g}kg" if muscle_kg else "") + (f", 체지방률 {body_fat_percent:g}%" if body_fat_percent else "")
    return receipt("body", f"{date} 체중 {weight_kg:g}kg{extra} 기록", id=date)


def get_profile() -> Profile:
    """Get the user's goal, level, height and workout reminder."""
    return {**_profile()}


@write
def update_profile(goal: Optional[Goal] = None, level: Optional[Level] = None, height_cm: Optional[int] = None,
                   reminder_enabled: Optional[bool] = None, reminder_time: Optional[str] = None) -> Receipt:
    """Change the goal or level (later workouts adapt), the height, or the workout reminder."""
    above_zero(height_cm=height_cm)
    given = {"goal": goal, "level": level, "height_cm": height_cm, "reminder_enabled": reminder_enabled,
             "reminder_time": clock(reminder_time) if reminder_time else None}
    new = {k: v for k, v in given.items() if v is not None}
    if not new:
        raise ValueError("nothing to change")
    _profile().update(new)
    p = _profile()
    return receipt("profile", f"설정 저장: 목표 {p['goal']}, 수준 {p['level']}, 키 {p['height_cm']}cm, "
                              f"운동 알림 {p['reminder_time'] if p['reminder_enabled'] else '꺼짐'}", id="profile")
