"""Функции для пересчёта количества ингредиентов и расчёта КБЖУ.
"""

import copy
import math
from decimal import Decimal, ROUND_HALF_UP


NUTRIENT_NAMES = ("calories", "protein", "fat", "carbs")


def _is_number(value):
    """Проверить, является ли значение числом, но не логическим значением.

        Аргументы:
            value: Значение для проверки.

        Возвращает:
            True, если значение является целым или вещественным числом; иначе False.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def _check_positive_number(value, field_name):
    """Проверить, что значение является числом больше нуля.

        Аргументы:
            value: Проверяемое значение.
            field_name: Название поля, которое будет использовано в сообщении об ошибке.

        Возвращает:
            Проверенное значение, преобразованное в число типа float.

        Исключения:
            ValueError: Если значение не является числом или не больше нуля.
    """
    if not _is_number(value):
        raise ValueError(field_name + " должно быть числом.")
    if value <= 0:
        raise ValueError(
            field_name + " должно быть больше нуля."
        )
    return float(value)


def _check_nonnegative_number(value, field_name):
    """Проверить, что значение является числом не меньше нуля.

        Аргументы:
            value: Проверяемое значение.
            field_name: Название поля, которое будет использовано в сообщении об ошибке.

        Возвращает:
            Проверенное значение, преобразованное в число типа float.

        Исключения:
            ValueError: Если значение не является числом или меньше нуля.
    """
    if not _is_number(value):
        raise ValueError(field_name + " должно быть числом.")
    if value < 0:
        raise ValueError(
            field_name + " не может быть отрицательным."
        )
    return float(value)


def round_kbju(values):
    """Округлить показатели КБЖУ до двух знаков после запятой.

        Аргументы:
            values: Словарь с калориями, белками, жирами и углеводами.

        Возвращает:
            Новый словарь с округлёнными показателями.

        Исключения:
            ValueError: Если обязательный показатель отсутствует или содержит неверное значение.
    """
    if not isinstance(values, dict):
        raise ValueError("Показатели КБЖУ должны быть словарём.")

    rounded = {}
    for nutrient in NUTRIENT_NAMES:
        if nutrient not in values:
            raise ValueError("Не указан показатель: " + nutrient)
        number = _check_nonnegative_number(values[nutrient], nutrient)
        rounded[nutrient] = round(number, 2)
    return rounded


def scale_ingredients(ingredients, original_servings, new_servings):
    """Создать копию списка ингредиентов с количеством для нового числа порций.

        Аргументы:
            ingredients: Список словарей с ингредиентами.
            original_servings: Исходное количество порций в сохранённом рецепте.
            new_servings: Желаемое количество порций.

        Возвращает:
            Новый список ингредиентов с пересчитанным количеством. Исходный список не изменяется.

        Исключения:
            ValueError: Если количество порций или количество одного из ингредиентов неверно.
    """
    original = _check_positive_number(
        original_servings, "Исходное число порций"
    )
    target = _check_positive_number(
        new_servings, "Новое число порций"
    )
    if not isinstance(ingredients, list):
        raise ValueError("Ингредиенты должны быть списком.")

    multiplier = target / original
    scaled = []
    for ingredient in ingredients:
        if not isinstance(ingredient, dict):
            raise ValueError(
                "Каждый ингредиент должен быть словарём."
            )
        if "amount" not in ingredient:
            raise ValueError(
                "У ингредиента не указано количество."
            )
        amount = _check_positive_number(
            ingredient["amount"], "Количество ингредиента"
        )
        new_ingredient = copy.deepcopy(ingredient)
        scaled_amount = amount * multiplier

        # Штучные продукты (например, яйца) нельзя делить на части.
        # Округляем до ближайшего целого; половины округляются вверх.
        if ingredient.get("unit") == "шт":
            scaled_amount = int(
                Decimal(str(scaled_amount)).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
            # Если исходное количество было положительным, сохраняем минимум 1 штуку.
            scaled_amount = max(1, scaled_amount)
        else:
            scaled_amount = round(scaled_amount, 2)

        new_ingredient["amount"] = scaled_amount
        scaled.append(new_ingredient)

    return scaled


def calculate_ingredient_kbju(ingredient):
    """Рассчитать КБЖУ для указанного количества одного ингредиента.

        Показатели КБЖУ в словаре ингредиента должны быть указаны на 100 г или 100 мл. Количество ингредиента должно быть задано в той же единице измерения.

        Аргументы:
            ingredient: Словарь с количеством продукта и четырьмя показателями КБЖУ.

        Возвращает:
            Словарь с показателями КБЖУ для указанного количества продукта.

        Исключения:
            ValueError: Если данные ингредиента неполные или содержат неверные значения.
    """
    if not isinstance(ingredient, dict):
        raise ValueError("Ингредиент должен быть словарём.")
    if "amount" not in ingredient:
        raise ValueError("У ингредиента не указано количество.")

    amount = _check_positive_number(
        ingredient["amount"], "Количество ингредиента"
    )
    # Для граммов и миллилитров показатели задаются на 100 единиц.
    # Для штучных продуктов показатели задаются на одну штуку.
    multiplier = amount if ingredient.get("unit") == "шт" else amount / 100

    result = {}
    for nutrient in NUTRIENT_NAMES:
        if nutrient not in ingredient:
            raise ValueError(
                "У ингредиента отсутствует показатель " + nutrient
            )
        value = _check_nonnegative_number(ingredient[nutrient], nutrient)
        result[nutrient] = value * multiplier
    return round_kbju(result)


def calculate_total_kbju(ingredients):
    """Сложить показатели КБЖУ всех ингредиентов рецепта.

        Аргументы:
            ingredients: Список словарей с ингредиентами.

        Возвращает:
            Словарь с общей калорийностью, количеством белков, жиров и углеводов всего блюда.

        Исключения:
            ValueError: Если список пуст или данные одного из ингредиентов неверны.
    """
    if not isinstance(ingredients, list) or len(ingredients) == 0:
        raise ValueError(
            "Для расчёта нужен хотя бы один ингредиент."
        )

    totals = {
        "calories": 0.0,
        "protein": 0.0,
        "fat": 0.0,
        "carbs": 0.0,
    }

    for ingredient in ingredients:
        ingredient_values = calculate_ingredient_kbju(ingredient)
        for nutrient in NUTRIENT_NAMES:
            totals[nutrient] += ingredient_values[nutrient]

    return round_kbju(totals)



def calculate_total_amount_by_unit(ingredients):
    """Сложить количества ингредиентов отдельно для граммов и миллилитров.

        Аргументы:
            ingredients: Список словарей с ингредиентами.

        Возвращает:
            Словарь с суммарными количествами по ключам 'г' и 'мл'.

        Исключения:
            ValueError: Если количество или единица измерения одного из ингредиентов указаны неверно.
    """
    if not isinstance(ingredients, list):
        raise ValueError("Ингредиенты должны быть списком.")

    totals = {"г": 0.0, "мл": 0.0}
    for ingredient in ingredients:
        if not isinstance(ingredient, dict):
            raise ValueError("Ингредиент должен быть словарём.")
        if "amount" not in ingredient or "unit" not in ingredient:
            raise ValueError("У ингредиента не хватает данных.")
        amount = _check_positive_number(
            ingredient["amount"], "Количество ингредиента"
        )
        unit = ingredient["unit"]
        if unit not in ("г", "мл", "шт"):
            raise ValueError("Единица измерения должна быть 'г', 'мл' или 'шт'.")
        if unit not in totals:
            totals[unit] = 0.0
        totals[unit] += amount

    return {unit: round(amount, 2) for unit, amount in totals.items()}

def calculate_per_serving(total_values, servings):
    """Рассчитать показатели КБЖУ для одной порции блюда.

        Аргументы:
            total_values: Словарь с общими показателями КБЖУ всего блюда.
            servings: Количество порций в рецепте.

        Возвращает:
            Словарь с показателями КБЖУ одной порции.

        Исключения:
            ValueError: Если общие показатели или количество порций указаны неверно.
    """
    serving_count = _check_positive_number(
        servings, "Количество порций"
    )
    checked_values = round_kbju(total_values)
    per_serving = {}

    for nutrient in NUTRIENT_NAMES:
        per_serving[nutrient] = checked_values[nutrient] / serving_count

    return round_kbju(per_serving)


def calculate_recipe_kbju(recipe):
    """Рассчитать общие показатели КБЖУ блюда и показатели одной порции.

        Аргументы:
            recipe: Словарь с количеством порций и списком ингредиентов.

        Возвращает:
            Словарь с двумя вложенными словарями: total — показатели всего блюда, per_serving — показатели одной порции.

        Исключения:
            ValueError: Если в рецепте недостаточно данных для расчёта или они неверны.
    """
    if not isinstance(recipe, dict):
        raise ValueError("Рецепт должен быть словарём.")
    if "servings" not in recipe or "ingredients" not in recipe:
        raise ValueError(
            "В рецепте не хватает данных для расчёта."
        )

    mode = recipe.get("calories_mode", "ingredients")
    if mode == "none":
        return {"mode": "none", "calories_per_100g": None}
    if mode == "per_100g":
        value = _check_nonnegative_number(
            recipe.get("calories_per_100g"), "Калорийность на 100 г"
        )
        return {"mode": "per_100g", "calories_per_100g": round(value, 2)}

    servings = _check_positive_number(
        recipe["servings"], "Количество порций"
    )
    total_values = calculate_total_kbju(recipe["ingredients"])
    per_serving = calculate_per_serving(total_values, servings)

    return {
        "mode": "ingredients",
        "total": total_values,
        "per_serving": per_serving,
    }


def format_kbju(values):
    """Подготовить краткий текст с показателями КБЖУ.

        Аргументы:
            values: Словарь с калориями, белками, жирами и углеводами.

        Возвращает:
            Многострочный текст с показателями КБЖУ.

        Исключения:
            ValueError: Если показатели отсутствуют или содержат неверные значения.
    """
    checked = round_kbju(values)
    lines = []
    lines.append("Калории: " + str(checked["calories"]) + " ккал")
    lines.append("Белки: " + str(checked["protein"]) + " г")
    lines.append("Жиры: " + str(checked["fat"]) + " г")
    lines.append("Углеводы: " + str(checked["carbs"]) + " г")
    return "\n".join(lines)


def compare_recipe_kbju(first_recipe, second_recipe):
    """Сравнить калорийность двух рецептов в расчёте на одну порцию.

        Аргументы:
            first_recipe: Словарь с первым рецептом.
            second_recipe: Словарь со вторым рецептом.

        Возвращает:
            Текст с указанием, какой рецепт менее калорийный, либо сообщение о равной калорийности.

        Исключения:
            ValueError: Если для одного из рецептов невозможно выполнить расчёт.
    """
    first_values = calculate_recipe_kbju(first_recipe)["per_serving"]
    second_values = calculate_recipe_kbju(second_recipe)["per_serving"]

    first_name = first_recipe.get("name", "Первый рецепт")
    second_name = second_recipe.get("name", "Второй рецепт")
    first_calories = first_values["calories"]
    second_calories = second_values["calories"]

    if first_calories < second_calories:
        return (
            first_name + " менее калорийный на одну порцию."
        )
    if second_calories < first_calories:
        return (
            second_name + " менее калорийный на одну порцию."
        )
    return (
        "У рецептов одинаковая калорийность на одну порцию."
    )
