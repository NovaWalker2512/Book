import pytest

from calculations import (
    calculate_ingredient_kbju,
    calculate_per_serving,
    calculate_recipe_kbju,
    calculate_total_amount_by_unit,
    calculate_total_kbju,
    compare_recipe_kbju,
    format_kbju,
    round_kbju,
    scale_ingredients,
)


@pytest.fixture
def ingredient():
    return {
        "name": "Макароны",
        "amount": 300,
        "unit": "г",
        "calories": 350,
        "protein": 12,
        "fat": 1.5,
        "carbs": 70,
    }


@pytest.fixture
def recipe(ingredient):
    return {"name": "Паста", "servings": 3, "ingredients": [ingredient]}


def test_round_kbju_rounds_values():
    values = {"calories": 10.126, "protein": 2, "fat": 1.556, "carbs": 3}
    result = round_kbju(values)
    expected = {"calories": 10.13, "protein": 2.0, "fat": 1.56, "carbs": 3.0}
    assert result == expected


def test_round_kbju_rejects_negative_values():
    with pytest.raises(ValueError):
        round_kbju({"calories": -1, "protein": 2, "fat": 1, "carbs": 3})


def test_scale_ingredients_doubles_amount(ingredient):
    result = scale_ingredients([ingredient], 2, 4)
    assert result[0]["amount"] == 600
    assert ingredient["amount"] == 300


def test_scale_ingredients_rejects_zero_servings(ingredient):
    with pytest.raises(ValueError):
        scale_ingredients([ingredient], 2, 0)


def test_calculate_ingredient_kbju(ingredient):
    result = calculate_ingredient_kbju(ingredient)
    assert result["calories"] == 1050
    assert result["protein"] == 36
    assert result["fat"] == 4.5
    assert result["carbs"] == 210


def test_calculate_ingredient_kbju_rejects_missing_field(ingredient):
    del ingredient["protein"]
    with pytest.raises(ValueError):
        calculate_ingredient_kbju(ingredient)


def test_calculate_total_kbju_adds_ingredients(ingredient):
    second = dict(ingredient)
    second["name"] = "Сыр"
    result = calculate_total_kbju([ingredient, second])
    assert result["calories"] == 2100
    assert result["protein"] == 72


def test_calculate_total_kbju_rejects_empty_list():
    with pytest.raises(ValueError):
        calculate_total_kbju([])


def test_calculate_per_serving_divides_values():
    total = {"calories": 900, "protein": 30, "fat": 15, "carbs": 120}
    result = calculate_per_serving(total, 3)
    assert result["calories"] == 300
    assert result["protein"] == 10


def test_calculate_per_serving_rejects_zero():
    total = {"calories": 900, "protein": 30, "fat": 15, "carbs": 120}
    with pytest.raises(ValueError):
        calculate_per_serving(total, 0)


def test_calculate_recipe_kbju_returns_two_results(recipe):
    result = calculate_recipe_kbju(recipe)
    assert result["total"]["calories"] == 1050
    assert result["per_serving"]["calories"] == 350


def test_calculate_recipe_kbju_rejects_incomplete_recipe():
    with pytest.raises(ValueError):
        calculate_recipe_kbju({"name": "Паста"})


def test_format_kbju_returns_text():
    values = {"calories": 100, "protein": 5, "fat": 2, "carbs": 10}
    assert "Калории: 100.0 ккал" in format_kbju(values)


def test_compare_recipe_kbju_selects_lower_calorie_recipe(recipe, ingredient):
    other = {
        "name": "Лёгкая паста",
        "servings": 3,
        "ingredients": [dict(ingredient,calories=100)],
    }
    assert "Лёгкая паста" in compare_recipe_kbju(recipe, other)


def test_calculate_total_amount_by_unit_adds_only_matching_units():
    ingredients = [
        {"name": "Мука", "amount": 100, "unit": "г"},
        {"name": "Молоко", "amount": 200, "unit": "мл"},
        {"name": "Сахар", "amount": 50, "unit": "г"},
    ]
    result = calculate_total_amount_by_unit(ingredients)
    assert result == {"г": 150.0, "мл": 200.0}


def test_calculate_total_amount_by_unit_rejects_wrong_unit():
    ingredients = [{"name": "Мука", "amount": 100, "unit": "кг"}]
    with pytest.raises(ValueError):
        calculate_total_amount_by_unit(ingredients)


def test_format_kbju_rejects_missing_nutrient():
    values = {"calories": 100, "protein": 5, "fat": 2}
    with pytest.raises(ValueError):
        format_kbju(values)


def test_compare_recipe_kbju_rejects_invalid_recipe(recipe):
    with pytest.raises(ValueError):
        compare_recipe_kbju(recipe, {"name": "Без данных"})


def test_scale_piece_ingredients_to_whole_numbers():
    eggs = {"name": "Яйца", "amount": 2, "unit": "шт"}
    result = scale_ingredients([eggs], 2, 3)
    assert result[0]["amount"] == 3
    assert isinstance(result[0]["amount"], int)


def test_scale_piece_ingredients_rounds_half_up():
    eggs = {"name": "Яйца", "amount": 1, "unit": "шт"}
    result = scale_ingredients([eggs], 2, 3)
    assert result[0]["amount"] == 2


def test_scale_piece_ingredients_never_returns_zero():
    eggs = {"name": "Яйца", "amount": 1, "unit": "шт"}
    result = scale_ingredients([eggs], 10, 1)
    assert result[0]["amount"] == 1


def test_calculate_total_amount_by_unit_includes_pieces():
    ingredients = [
        {"name": "Яйца", "amount": 2, "unit": "шт"},
        {"name": "Мука", "amount": 100, "unit": "г"},
    ]
    result = calculate_total_amount_by_unit(ingredients)
    assert result == {"г": 100.0, "мл": 0.0, "шт": 2.0}


def test_piece_kbju_uses_weight_per_piece():
    egg = {
        "name": "Яйцо", "amount": 2, "unit": "шт", "unit_weight_g": 50,
        "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
    }
    result = calculate_ingredient_kbju(egg)
    assert result == {
        "calories": 314.0, "protein": 26.0, "fat": 22.0, "carbs": 2.2
    }


def test_piece_kbju_uses_values_per_piece():
    egg = {
        "name": "Яйцо", "amount": 2, "unit": "шт",
        "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
    }
    assert calculate_ingredient_kbju(egg)["calories"] == 314.0


def test_recipe_can_disable_calorie_calculation():
    result = calculate_recipe_kbju({
        "servings": 2,
        "ingredients": [{"name": "Соль", "amount": 1, "unit": "г",
                         "calories": 0, "protein": 0, "fat": 0, "carbs": 0}],
        "calories_mode": "none",
    })
    assert result == {"mode": "none", "calories_per_100g": None}


def test_recipe_can_use_manual_calories_per_100g():
    result = calculate_recipe_kbju({
        "servings": 2, "ingredients": [],
        "calories_mode": "per_100g", "calories_per_100g": 230,
    })
    assert result == {"mode": "per_100g", "calories_per_100g": 230.0}
