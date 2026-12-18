"""Поиск, сортировка и текстовое представление рецептов."""


from data_manager import is_number


def _clean_search_text(value):
    """Подготовить поисковую строку для сравнения без учёта регистра букв.

    Args:
        value: Текст, введённый пользователем.

    Returns:
        Очищенный текст в нижнем регистре без пробелов в начале и конце.

    Raises:
        ValueError: Если передано не текстовое значение или строка
        пустая.
    """
    if not isinstance(value, str):
        raise ValueError("Поисковый запрос должен быть текстом.")
    cleaned = value.strip().lower()
    if not cleaned:
        raise ValueError("Поисковый запрос не может быть пустым.")
    return cleaned


def format_number(value):
    """Преобразовать число в текст без лишних нулей после запятой.

    Args:
        value: Число для преобразования.

    Returns:
        Текстовое представление числа.
    """
    if not is_number(value):
        raise ValueError("Значение должно быть конечным числом.")
    number = float(value)
    if number.is_integer():
        return str(int(number))
    if 0 < abs(number) < 0.01:
        return format(number, ".8g").replace(".", ",")
    return str(round(number, 2)).replace(".", ",")


def search_recipes(recipes, query):
    """Найти рецепты, в названии которых содержится поисковая строка.

        Поиск выполняется без учёта регистра букв.

    Args:
        recipes: Список словарей с рецептами.
        query: Часть названия рецепта, которую нужно найти.

    Returns:
        Список рецептов, подходящих под поисковый запрос.

    Raises:
        ValueError: Если поисковая строка пустая или вместо списка
        рецептов передано другое значение.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )
    wanted = _clean_search_text(query)
    result = []

    for recipe in recipes:
        if not isinstance(recipe, dict):
            continue
        name = recipe.get("name", "")
        if isinstance(name, str) and wanted in name.lower():
            result.append(recipe)

    return result


def search_by_ingredient(recipes, ingredient_name):
    """Найти рецепты, в которых используется указанный ингредиент.

        Можно указать полное название ингредиента или только его часть.
        Поиск выполняется без учёта регистра букв.

    Args:
        recipes: Список словарей с рецептами.
        ingredient_name: Полное или частичное название ингредиента.

    Returns:
        Список рецептов, содержащих подходящий ингредиент.

    Raises:
        ValueError: Если поисковая строка пустая или вместо списка
        рецептов передано другое значение.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )
    wanted = _clean_search_text(ingredient_name)
    result = []

    for recipe in recipes:
        if not isinstance(recipe, dict):
            continue
        ingredients = recipe.get("ingredients", [])
        if not isinstance(ingredients, list):
            continue
        found = False

        for ingredient in ingredients:
            if not isinstance(ingredient, dict):
                continue
            name = ingredient.get("name", "")
            if isinstance(name, str) and wanted in name.lower():
                found = True
                break

        if found:
            result.append(recipe)

    return result


def sort_recipes_by_name(recipes):
    """Вернуть новый список рецептов, отсортированный по названию.

    Args:
        recipes: Список словарей с рецептами.

    Returns:
        Новый отсортированный список. Исходный список не изменяется.

    Raises:
        ValueError: Если вместо списка рецептов передано другое
        значение.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )

    valid_recipes = []
    for recipe in recipes:
        if isinstance(recipe, dict) and isinstance(recipe.get("name"), str):
            valid_recipes.append(recipe)

    return sorted(valid_recipes, key=lambda item: item["name"].lower())


def format_ingredient(ingredient):
    """Подготовить текстовую строку с информацией об одном ингредиенте.

    Args:
        ingredient: Словарь с данными ингредиента.

    Returns:
        Строка с названием, количеством и единицей измерения
        ингредиента.

    Raises:
        ValueError: Если обязательные поля ингредиента отсутствуют или
        содержат неверные значения.
    """
    if not isinstance(ingredient, dict):
        raise ValueError("Ингредиент должен быть словарём.")

    required = ("name", "amount", "unit")
    for field in required:
        if field not in ingredient:
            raise ValueError(
                "Не указано поле ингредиента: " + field
            )

    name = ingredient["name"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("У ингредиента должно быть название.")

    amount = ingredient["amount"]
    if not is_number(amount):
        raise ValueError(
            "Количество ингредиента должно быть числом."
        )
    if amount <= 0:
        raise ValueError(
            "Количество ингредиента должно быть больше нуля."
        )

    unit = ingredient["unit"]
    if unit not in ("г", "мл", "шт"):
        raise ValueError("Неизвестная единица измерения.")

    if unit == "шт" and not float(amount).is_integer():
        raise ValueError("Количество штук должно быть целым.")

    line = "- " + name.strip() + ": " + format_number(amount) + " " + unit
    return line


def format_recipe(recipe):
    """Сформировать многострочное описание одного рецепта.

    Args:
        recipe: Словарь с данными рецепта.

    Returns:
        Текст с названием блюда, количеством порций и списком
        ингредиентов.

    Raises:
        ValueError: Если данные рецепта неполные или имеют неверный
        формат.
    """
    if not isinstance(recipe, dict):
        raise ValueError("Рецепт должен быть словарём.")

    name = recipe.get("name")
    servings = recipe.get("servings")
    ingredients = recipe.get("ingredients")

    if not isinstance(name, str) or not name.strip():
        raise ValueError("У рецепта должно быть название.")
    if (
        isinstance(servings, bool)
        or not isinstance(servings, int)
        or servings <= 0
    ):
        raise ValueError(
            "Количество порций должно быть положительным целым числом."
        )
    if not isinstance(ingredients, list):
        raise ValueError(
            "Список ингредиентов имеет неправильный формат."
        )

    lines = []
    lines.append("Рецепт: " + name.strip())
    lines.append("Количество порций: " + str(servings))
    lines.append("Ингредиенты:")

    if len(ingredients) == 0:
        lines.append("- Ингредиенты пока не добавлены")
    else:
        for ingredient in ingredients:
            lines.append(format_ingredient(ingredient))

    instructions = recipe.get("instructions", "")
    if not isinstance(instructions, str):
        raise ValueError("Описание этапов приготовления должно быть текстом.")
    if instructions.strip():
        lines.extend(["", "Этапы приготовления:", instructions.strip()])

    return "\n".join(lines)


def format_recipe_list(recipes):
    """Сформировать нумерованный список названий рецептов.

    Args:
        recipes: Список словарей с рецептами.

    Returns:
        Нумерованный список названий или сообщение об отсутствии
        сохранённых рецептов.

    Raises:
        ValueError: Если вместо списка рецептов передано другое
        значение.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )
    if len(recipes) == 0:
        return "Сохранённых рецептов пока нет."

    lines = []
    number = 1
    for recipe in recipes:
        if isinstance(recipe, dict) and isinstance(recipe.get("name"), str):
            lines.append(str(number) + ". " + recipe["name"])
            number += 1

    if len(lines) == 0:
        return "Сохранённых рецептов пока нет."
    return "\n".join(lines)


def count_recipes(recipes):
    """Посчитать словари, в которых указано непустое название рецепта.

    Args:
        recipes: Список словарей с рецептами.

    Returns:
        Количество словарей с непустым текстовым полем name.

    Raises:
        ValueError: Если вместо списка рецептов передано другое
        значение.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )

    count = 0
    for recipe in recipes:
        if not isinstance(recipe, dict):
            continue
        name = recipe.get("name")
        if isinstance(name, str) and name.strip():
            count += 1
    return count


def filter_by_servings(recipes, minimum, maximum):
    """Найти рецепты, количество порций в которых попадает в заданный диапазон.

    Args:
        recipes: Список словарей с рецептами.
        minimum: Минимальное допустимое количество порций.
        maximum: Максимальное допустимое количество порций.

    Returns:
        Список рецептов, количество порций в которых находится в
        заданном диапазоне включительно.

    Raises:
        ValueError: Если границы диапазона заданы неверно или минимум
        больше максимума.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )
    if (
        isinstance(minimum, bool)
        or not isinstance(minimum, int)
        or minimum <= 0
    ):
        raise ValueError(
            "Минимальное число порций должно быть положительным."
        )
    if (
        isinstance(maximum, bool)
        or not isinstance(maximum, int)
        or maximum <= 0
    ):
        raise ValueError(
            "Максимальное число порций должно быть положительным."
        )
    if minimum > maximum:
        raise ValueError("Минимум не может быть больше максимума.")

    result = []
    for recipe in recipes:
        if not isinstance(recipe, dict):
            continue
        servings = recipe.get("servings")
        if isinstance(servings, int) and not isinstance(servings, bool):
            if minimum <= servings <= maximum:
                result.append(recipe)
    return result
