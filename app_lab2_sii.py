from pyswip import Prolog

# парсит строку которую ввел игрок в начале диалога для указания своего уровня, предпочтений и т д
def parse_level(input_str):
    text = input_str.strip().lower()

    # отсекаем лишнее
    if text.startswith("я "):
        text = text[2:]

    # делит строку на части по разделителю запятая
    parts = [p.strip() for p in text.split(",")]
    if len(parts) < 2:
        # если какой то не тот формат просто ставим дефолтные настройки
        print("неверный формат ввода, установлен дефолтный профиль")
        return "intermediate", "safe"

    #делим на 2 части - уровень и предпочтения
    raw_level, raw_pref = parts[0], parts[1]

    # определяем уровень
    if "новичок" in raw_level:
        player_level = "beginner"
    elif "профессионал" in raw_level:
        player_level = "pro"
    else:
        player_level = "intermediate"

    # предпочтения - любит игрок рисковать во время игры или нужна безопасность
    if "безопасн" in raw_pref:
        preference = "safe"
    elif "риск" in raw_pref:
        preference = "risky"
    else:
        preference = "any"

    return player_level, preference

# функция которая выводит пользователю формат ввода запроса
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

# обработка запросов про предмет
def handle_item(prolog, player_level, preference, item, requests):
    print(f"информация о предмете: {item}")

    if "в каких измерениях можно добыть" in requests:

        # полчлучает список измерений, где спавнится моб с которого можно фармить заданный предмет (использует правило из пролога)
        dims = [d["Dim"] for d in prolog.query(f"can_farm_item({item}, Dim)")]
        print(
            f"он есть в измерениях: {', '.join(set(dims)) if dims else 'нет информации'}"
        )

    if "c каких мобов можно добыть" in requests:
        # получает 2 списка - мобы с которых дропается предмет и мобы, с которыми можно торговаться
        mobs = [m["Mob"] for m in prolog.query(f"mob_drop(Mob, {item})")]
        mobs_barter = [m["Mob"] for m in prolog.query(f"barter_drop(Mob, {item})")]
        sources = set(mobs + mobs_barter)
        print(f"мобы-источники: {', '.join(sources) if sources else 'нет мобов'}")

    # добывается ли предмет с мобов которые нейтральные
    if "можно ли добыть с нейтральных мобов" in requests:
        safe = list(prolog.query(f"safe_farm_item({item})"))
        print(f"добыча с нейтральных мобов: {'да' if safe else 'нет'}")

    # получает список мобов с которых предмет добывается, а затем для каждого моба сравнивается сложность с уровнем игрока - если режим риска допускаются мобы на 1 уровень выше, если безопасный - такой же уровень и ниже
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
        # если не нашлось подходящего под условия моба, то пытаться добыть не стоит
        print(
            "стоит ли пытаться (доступность по вашему опыту и предпочтениям):"
            f" {'да' if accessible else 'слишком сложно, лучше не надо'}"
        )


# обработка запросов про моба
def handle_mob(prolog, player_level, preference, mob, requests):
    print(f"информация о мобе: {mob}")

    # что дропается с него
    if "что с него можно добыть" in requests:
        drops = [d["Item"] for d in prolog.query(f"mob_drop({mob}, Item)")]
        print(f"дроп: {', '.join(set(drops)) if drops else 'пусто'}")
        
    if "в каких измерениях он спавнится" in requests:
        dims = [d["Dim"] for d in prolog.query(f"mob_dimension({mob}, Dim)")]
        print(f"спавнится в измерениях: {', '.join(set(dims)) if dims else 'нет'}")
        
    # та же проверка на сложность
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


# обработка запросов про измерение
def handle_dimension(prolog, player_level, preference, dimension, requests):
    print(f"информация об измерении: {dimension}")

    if "какие мобы тут есть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_dimension(Mob, {dimension})")]
        print(f"мобы: {', '.join(set(mobs)) if mobs else 'нет'}")

    # что дропается с мобов которые спавнятся в этом измерении
    if "что тут можно добыть" in requests:
        mobs = [m["Mob"] for m in prolog.query(f"mob_dimension(Mob, {dimension})")]
        resources = set()
        for m in mobs:
            for d in prolog.query(f"mob_drop({m}, Item)"):
                resources.add((d["Item"], m))
        print("ресурсы:")
        for item, mob in resources:
            print(f"   - {item} (с моба {mob})")
    
    # предметы которые можно добыть толкьо с мобов которые спавнятся только в этом измерении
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
