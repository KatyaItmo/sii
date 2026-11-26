from pyswip import Prolog


def parse_level(input_str):
    text = input_str.strip().lower()
    if text.startswith("я "):
        text = text[2:]

    parts = [p.strip() for p in text.split(",")]
    if len(parts) < 2:
        print("неверный формат ввода, установлен дефолтный профиль")
        return "intermediate", "safe"

    raw_level, raw_pref = parts[0], parts[1]

    if "новичок" in raw_level:
        player_level = "beginner"
    elif "профессионал" in raw_level:
        player_level = "pro"
    else:
        player_level = "intermediate"

    if "безопасн" in raw_pref:
        preference = "safe"
    elif "риск" in raw_pref:
        preference = "risky"
    else:
        preference = "any"

    return player_level, preference


def print_help():
    print("держи справку по форматам:")
    print(
        "хочу узнать про [предмет/моба/измерение]"
        " [название на английском], [параметр1, параметр2, ...]"
    )
    print(
        "параметры для предмета:"
        " в каких измерениях можно добыть, c каких мобов можно добыть, можно ли добыть с"
        " нейтральных мобов, стоит ли пытаться его добыть"
    )
    print(
        "параметры для моба: что с него можно добыть, в каких измерениях он"
        " спавнится, стоит ли мне с ним связываться"
    )
    print(
        "параметры для измерения: какие мобы тут есть, что тут можно добыть,"
        " предметы которые есть только только в этом измерении"
    )


def handle_item(prolog, player_level, preference, item, requests):
    print(f"информация о предмете: {item}")

    if "в каких измерениях можно добыть" in requests:
        dims = [d["Dim"] for d in prolog.query(f"can_farm_item({item}, Dim)")]
        print(
            f"он есть в измерениях: {', '.join(set(dims)) if dims else 'нет информации'}"
        )

    if "c каких мобов можно добыть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_drop(Mob, {item})")]
        mobs_barter = [m["Mob"] for m in prolog.query(f"barter_drop(Mob, {item})")]
        sources = set(mobs + mobs_barter)
        print(f"мобы-источники: {', '.join(sources) if sources else 'нет мобов'}")

    if "можно ли добыть с нейтральных мобов" in requests:
        safe = list(prolog.query(f"safe_farm_item({item})"))
        print(f"добыча с нейтральных мобов: {'да' if safe else 'нет'}")

    if "стоит ли пытаться его добыть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_drop(Mob, {item})")]
        mobs_barter = [m["Mob"] for m in prolog.query(f"barter_drop(Mob, {item})")]
        candidates = set(mobs + mobs_barter)
        accessible = any(
            list(
                prolog.query(
                    f"mob_difficulty({m}, Diff),"
                    f" allowed_mob_level({player_level}, {preference}, Diff)"
                )
            )
            for m in candidates
        )
        print(
            "стоит ли пытаться (доступность по вашему опыту и предпочтениям):"
            f" {'да' if accessible else 'слишком сложно, лучше не надо'}"
        )


def handle_mob(prolog, player_level, preference, mob, requests):
    print(f"информация о мобе: {mob}")

    if "что с него можно добыть" in requests:
        drops = [d["Item"] for d in prolog.query(f"mob_drop({mob}, Item)")]
        print(f"дроп: {', '.join(set(drops)) if drops else 'пусто'}")

    if "в каких измерениях он спавнится" in requests:
        dims = [d["Dim"] for d in prolog.query(f"mob_dimension({mob}, Dim)")]
        print(f"спавнится в измерениях: {', '.join(set(dims)) if dims else 'нет'}")

    if "стоит ли мне с ним связываться" in requests:
        diff_res = list(prolog.query(f"mob_difficulty({mob}, Diff)"))
        if diff_res:
            diff = diff_res[0]["Diff"]
            allowed = list(
                prolog.query(
                    f"allowed_mob_level({player_level}, {preference}, {diff})"
                )
            )
            status = (
                "в целом могно взаимодействовать"
                if allowed
                else "не стоит связываться"
            )
            print(f"рекомендация (сложность {diff}): {status}")


def handle_dimension(prolog, player_level, preference, dimension, requests):
    print(f"информация об измерении: {dimension}")

    if "какие мобы тут есть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_dimension(Mob, {dimension})")]
        print(f"мобы: {', '.join(set(mobs)) if mobs else 'нет'}")

    if "что тут можно добыть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_dimension(Mob, {dimension})")]
        resources = set()
        for m in mobs:
            for d in prolog.query(f"mob_drop({m}, Item)"):
                resources.add((d["Item"], m))
        print("ресурсы:")
        for item, mob in resources:
            print(f"   - {item} (с моба {mob})")

    if "предметы которые есть только только в этом измерении" in requests:
        ex = [e["Item"] for e in prolog.query(f"exclusive_item(Item, {dimension})")]
        print(
            "эксклюзивные предметы:"
            f" {', '.join(set(ex)) if ex else 'нет эксклюзивов'}"
        )


prolog = Prolog()
prolog.consult("minecraft_mobs.pl")

print("система поддержки игроков майнкрафт: как фармить предметы с мобов")
print(
    "укажите профиль (формат: я [новичок/опытный/профессионал],"
    " [безопасно/рискованно/все равно]):"
)
init_str = input("->    ")
player_level, preference = parse_level(init_str)

print(f"ваш профиль: уровень: {player_level} | режим риска: {preference}")
print("введите 'помощь' для справки, 'выход' для завершения")

while True:
    user_input = input("запрос ->   ").strip()

    if not user_input:
        continue
    if user_input.lower() in ["выход", "exit"]:
        break
    if user_input.lower() == "помощь":
        print_help()
        continue

    if "хочу узнать про" not in user_input:
        print("неверный формат, введите 'помощь', чтобы узнать о форматах")
        continue

    try:
        _, rest = user_input.split("хочу узнать про", 1)
        target_part, requests_part = rest.split(",", 1)

        target_tokens = target_part.strip().split()
        target_type = target_tokens[0].lower()
        target_name = target_tokens[1].lower()

        requests = [r.strip().lower() for r in requests_part.split(",")]

        if target_type in ["предмет", "item"]:
            handle_item(prolog, player_level, preference, target_name, requests)
        elif target_type in ["моба", "mob"]:
            handle_mob(prolog, player_level, preference, target_name, requests)
        elif target_type in ["измерение", "dimension"]:
            handle_dimension(
                prolog, player_level, preference, target_name, requests
            )
        else:
            print(f"неизвестная категория: {target_type}")

        print("-" * 50)

    except Exception as e:
        print("не выйдет сломать мою лабу")