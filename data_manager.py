"""Функции для проверки, добавления, изменения, удаления и хранения рецептов.
"""

import json
import math
from pathlib import Path


REQUIRED_INGREDIENT_FIELDS = [
    "name",
    "amount",
    "unit",
    "calories",
    "protein",
    "fat",
    "carbs",
]


def is_number(value):
    """Проверить, является ли значение числом, но не логическим значением.

    Args:
        value: Значение для проверки.

    Returns:
        True, если значение является целым или вещественным числом;
        иначе False.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def validate_ingredient(ingredient):
    """Проверить данные ингредиента и вернуть очищенную копию.

    Args:
        ingredient: Словарь с названием, количеством, единицей измерения
        и показателями КБЖУ.

    Returns:
        Новый словарь с проверенными данными ингредиента.

    Raises:
        ValueError: Если обязательное поле отсутствует или содержит
        неверное значение.
    """
    if not isinstance(ingredient, dict):
        raise ValueError("Ингредиент должен быть словарём.")

    for field in REQUIRED_INGREDIENT_FIELDS:
        if field not in ingredient:
            raise ValueError(
                "В ингредиенте отсутствует поле: " + field
            )

    name = ingredient["name"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("У ингредиента должно быть название.")

    unit = ingredient["unit"]
    if unit not in ("г", "мл", "шт"):
        raise ValueError(
            "Единица измерения должна быть 'г', 'мл' или 'шт'."
        )

    amount = ingredient["amount"]
    if not is_number(amount) or amount <= 0:
        raise ValueError(
            "Количество ингредиента должно быть больше нуля."
        )
    if unit == "шт" and not float(amount).is_integer():
        raise ValueError(
            "Количество штучного продукта должно быть целым числом."
        )

    cleaned = {
        "name": name.strip(),
        "amount": int(amount) if unit == "шт" else float(amount),
        "unit": unit,
    }

    # Миграция старых штучных продуктов: раньше их КБЖУ задавалось
    # на 100 г, а вес одной штуки хранился отдельно. Переводим в значения
    # на одну штуку и больше не сохраняем поле веса.
    legacy_piece_weight = ingredient.get("unit_weight_g") if unit == "шт" else None
    if legacy_piece_weight is not None:
        if not is_number(legacy_piece_weight) or legacy_piece_weight <= 0:
            raise ValueError("Старый вес одной штуки должен быть положительным числом.")

    for field in ("calories", "protein", "fat", "carbs"):
        value = ingredient[field]
        if not is_number(value) or value < 0:
            raise ValueError(
                "Показатель " + field + " не может быть отрицательным."
            )
        if legacy_piece_weight is not None:
            value = value * float(legacy_piece_weight) / 100
        cleaned[field] = float(value)

    return cleaned


def validate_recipe(recipe):
    """Проверить рецепт и привести его к общему формату проекта.

    Args:
        recipe: Словарь с названием рецепта, количеством порций и
        списком ингредиентов.

    Returns:
        Новый словарь с проверенными данными рецепта.

    Raises:
        ValueError: Если данные рецепта неверны или обязательные поля
        отсутствуют.
    """
    if not isinstance(recipe, dict):
        raise ValueError("Рецепт должен быть словарём.")

    if "name" not in recipe:
        raise ValueError("У рецепта отсутствует название.")
    if "servings" not in recipe:
        raise ValueError("У рецепта отсутствует количество порций.")
    if "ingredients" not in recipe:
        raise ValueError("У рецепта отсутствует список ингредиентов.")

    name = recipe["name"]
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Название рецепта не может быть пустым.")

    servings = recipe["servings"]
    if isinstance(servings, bool) or not isinstance(servings, int):
        raise ValueError(
            "Количество порций должно быть целым числом."
        )
    if servings <= 0:
        raise ValueError(
            "Количество порций должно быть больше нуля."
        )

    ingredients = recipe["ingredients"]
    if not isinstance(ingredients, list) or len(ingredients) == 0:
        raise ValueError(
            "В рецепте должен быть хотя бы один ингредиент."
        )

    calories_mode = recipe.get("calories_mode", "ingredients")
    if calories_mode not in ("ingredients", "per_100g", "none"):
        raise ValueError("Неизвестный режим расчёта калорийности.")

    calories_per_100g = recipe.get("calories_per_100g")
    if calories_mode == "per_100g":
        if not is_number(calories_per_100g) or calories_per_100g < 0:
            raise ValueError("Укажите калорийность готового блюда на 100 г.")
        calories_per_100g = float(calories_per_100g)
    else:
        calories_per_100g = None

    cleaned_ingredients = []
    for ingredient in ingredients:
        if not isinstance(ingredient, dict):
            raise ValueError("Ингредиент должен быть словарём.")
        ingredient_data = ingredient.copy()
        if calories_mode != "ingredients":
            for nutrient in ("calories", "protein", "fat", "carbs"):
                ingredient_data.setdefault(nutrient, 0)
        cleaned_ingredients.append(validate_ingredient(ingredient_data))

    instructions = recipe.get("instructions", "")
    if not isinstance(instructions, str):
        raise ValueError("Описание этапов приготовления должно быть текстом.")

    cleaned_recipe = {
        "name": name.strip(),
        "servings": servings,
        "ingredients": cleaned_ingredients,
        "instructions": instructions.strip(),
        "calories_mode": calories_mode,
        "calories_per_100g": calories_per_100g,
    }
    return cleaned_recipe


def find_recipe_index(recipes, recipe_name):
    """Найти позицию рецепта по названию без учёта регистра букв.

    Args:
        recipes: Список словарей с рецептами.
        recipe_name: Название, которое нужно найти.

    Returns:
        Индекс найденного рецепта или None, если рецепт не найден.

    Raises:
        ValueError: Если список рецептов имеет неверный формат или
        название пустое.
    """
    if not isinstance(recipes, list):
        raise ValueError(
            "Список рецептов имеет неправильный формат."
        )
    if not isinstance(recipe_name, str) or not recipe_name.strip():
        raise ValueError(
            "Введите название рецепта для поиска."
        )

    wanted_name = recipe_name.strip().lower()
    for index in range(len(recipes)):
        current = recipes[index]
        if isinstance(current, dict) and isinstance(current.get("name"), str):
            if current["name"].strip().lower() == wanted_name:
                return index
    return None


def add_recipe(recipes, recipe):
    """Проверить новый рецепт и добавить его в список.

    Args:
        recipes: Существующий список рецептов.
        recipe: Словарь с новым рецептом.

    Returns:
        Обновлённый список рецептов.

    Raises:
        ValueError: Если данные рецепта неверны или рецепт с таким
        названием уже существует.
    """
    if not isinstance(recipes, list):
        raise ValueError("Рецепты должны храниться в списке.")

    cleaned_recipe = validate_recipe(recipe)
    existing_index = find_recipe_index(recipes, cleaned_recipe["name"])
    if existing_index is not None:
        raise ValueError(
            "Рецепт с таким названием уже существует."
        )

    recipes.append(cleaned_recipe)
    return recipes


def edit_recipe(recipes, recipe_name, new_recipe):
    """Заменить существующий рецепт новыми проверенными данными.

    Args:
        recipes: Список сохранённых рецептов.
        recipe_name: Текущее название рецепта.
        new_recipe: Словарь с новыми данными рецепта.

    Returns:
        Обновлённый список рецептов.

    Raises:
        ValueError: Если исходный рецепт не найден, новые данные неверны
        или название занято другим рецептом.
    """
    if not isinstance(recipes, list):
        raise ValueError("Рецепты должны храниться в списке.")

    old_index = find_recipe_index(recipes, recipe_name)
    if old_index is None:
        raise ValueError("Рецепт не найден.")

    cleaned_recipe = validate_recipe(new_recipe)
    new_index = find_recipe_index(recipes, cleaned_recipe["name"])
    if new_index is not None and new_index != old_index:
        raise ValueError(
            "Другое блюдо уже использует это название."
        )

    recipes[old_index] = cleaned_recipe
    return recipes


def delete_recipe(recipes, recipe_name):
    """Удалить рецепт из списка и вернуть удалённый словарь.

    Args:
        recipes: Список сохранённых рецептов.
        recipe_name: Название рецепта, который нужно удалить.

    Returns:
        Словарь с удалённым рецептом.

    Raises:
        ValueError: Если рецепт с указанным названием не найден.
    """
    index = find_recipe_index(recipes, recipe_name)
    if index is None:
        raise ValueError("Нельзя удалить рецепт: он не найден.")

    removed_recipe = recipes.pop(index)
    return removed_recipe


def get_recipe_names(recipes):
    """Получить названия рецептов из списка.

    Args:
        recipes: Список словарей с рецептами.

    Returns:
        Список названий, найденных в словарях с текстовым полем name.

    Raises:
        ValueError: Если вместо списка передано другое значение.
    """
    if not isinstance(recipes, list):
        raise ValueError("Рецепты должны храниться в списке.")

    names = []
    for recipe in recipes:
        if isinstance(recipe, dict) and isinstance(recipe.get("name"), str):
            names.append(recipe["name"])
    return names


def save_recipes(recipes, file_path):
    """Сохранить список рецептов в файл JSON.

    Args:
        recipes: Список рецептов для сохранения.
        file_path: Относительный путь или путь к файлу, выбранный
        пользователем.

    Returns:
        Объект Path с путём к сохранённому файлу.

    Raises:
        ValueError: Если хотя бы один рецепт содержит неверные данные.
        OSError: Если файл не удалось создать или записать.
    """
    if not isinstance(recipes, list):
        raise ValueError("Рецепты должны храниться в списке.")

    cleaned_recipes = []
    for recipe in recipes:
        cleaned_recipes.append(validate_recipe(recipe))

    path = Path(file_path).expanduser()
    parent = path.parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_suffix(path.suffix + ".tmp")
    try:
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(cleaned_recipes, file, ensure_ascii=False, indent=4)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return path


def load_recipes(file_path):
    """Загрузить рецепты из файла JSON и проверить их данные.

        Если файл не существует, функция возвращает пустой список — так
        создаётся новая книга рецептов.

    Args:
        file_path: Относительный путь или путь к файлу, выбранный
        пользователем.

    Returns:
        Список рецептов с проверенными данными.

    Raises:
        ValueError: Если содержимое файла или данные рецептов имеют
        неверный формат.
        OSError: Если файл не удалось прочитать.
    """
    path = Path(file_path).expanduser()
    if not path.exists():
        return []

    try:
        with path.open("r", encoding="utf-8") as file:
            loaded_data = json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(
            "Файл рецептов содержит ошибку JSON."
        ) from error

    if not isinstance(loaded_data, list):
        raise ValueError(
            "В файле должен находиться список рецептов."
        )

    cleaned_recipes = []
    for recipe in loaded_data:
        cleaned_recipes.append(validate_recipe(recipe))

    names = []
    for recipe in cleaned_recipes:
        lowered_name = recipe["name"].lower()
        if lowered_name in names:
            raise ValueError(
                "В файле есть рецепты с одинаковыми названиями."
            )
        names.append(lowered_name)

    return cleaned_recipes
