import pytest

from user_interface import (
    create_ingredient,
    create_recipe,
    filter_recipe_list,
    format_number,
    format_recipe_details,
    load_app_settings,
    save_app_settings,
    parse_nonnegative_float,
    parse_positive_int,
)


@pytest.fixture
def sample_ingredient():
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
def sample_recipe(sample_ingredient):
    return {
        "name": "Паста",
        "servings": 3,
        "ingredients": [sample_ingredient],
    }


def test_parse_positive_int_accepts_positive_value():
    assert parse_positive_int(" 4 ") == 4


def test_parse_positive_int_rejects_zero_and_text():
    with pytest.raises(ValueError):
        parse_positive_int("0")
    with pytest.raises(ValueError):
        parse_positive_int("три")


def test_parse_nonnegative_float_accepts_comma():
    assert parse_nonnegative_float("12,5") == 12.5


def test_parse_nonnegative_float_rejects_negative_and_text():
    with pytest.raises(ValueError):
        parse_nonnegative_float("-1")
    with pytest.raises(ValueError):
        parse_nonnegative_float("abc")


def test_create_ingredient_returns_dictionary():
    ingredient = create_ingredient("Сыр", "100", "г", "300", "20", "25", "1")
    assert ingredient["name"] == "Сыр"
    assert ingredient["amount"] == 100
    assert ingredient["calories"] == 300


def test_create_ingredient_rejects_empty_name_and_wrong_unit():
    with pytest.raises(ValueError):
        create_ingredient("", "100", "г", "300", "20", "25", "1")
    with pytest.raises(ValueError):
        create_ingredient("Сыр", "100", "кг", "300", "20", "25", "1")


def test_create_ingredient_rejects_zero_amount():
    with pytest.raises(ValueError):
        create_ingredient("Сыр", "0", "г", "300", "20", "25", "1")


def test_create_recipe_returns_expected_dictionary(sample_ingredient):
    result = create_recipe("Паста", "3", [sample_ingredient])
    assert result["name"] == "Паста"
    assert result["servings"] == 3
    assert len(result["ingredients"]) == 1


def test_create_recipe_rejects_empty_fields():
    with pytest.raises(ValueError):
        create_recipe("", "2", [{"name": "Сыр"}])
    with pytest.raises(ValueError):
        create_recipe("Паста", "0", [{"name": "Сыр"}])
    with pytest.raises(ValueError):
        create_recipe("Паста", "2", [])


def test_filter_recipe_list_searches_by_name(sample_recipe):
    result = filter_recipe_list([sample_recipe], "пас")
    assert result == [sample_recipe]


def test_filter_recipe_list_searches_by_ingredient(sample_recipe):
    result = filter_recipe_list([sample_recipe], "макар", "По ингредиенту")
    assert result == [sample_recipe]


def test_filter_recipe_list_returns_sorted_list_when_query_is_empty():
    recipes = [
        {"name": "Суп", "servings": 2, "ingredients": []},
        {"name": "Борщ", "servings": 2, "ingredients": []},
    ]
    result = filter_recipe_list(recipes, "")
    assert [recipe["name"] for recipe in result] == ["Борщ", "Суп"]


def test_format_number_removes_extra_zeroes():
    assert format_number(12.0) == "12"
    assert format_number(12.5) == "12,5"


def test_format_recipe_details_contains_recipe_and_kbju(sample_recipe):
    result = format_recipe_details(sample_recipe)
    assert "Паста" in result
    assert "Макароны" in result
    assert "КБЖУ на одну порцию" in result


def test_format_recipe_details_uses_scaled_values(sample_recipe):
    changed_ingredient = sample_recipe["ingredients"][0].copy()
    changed_ingredient["amount"] = 600
    result = format_recipe_details(sample_recipe, [changed_ingredient], 6)
    assert "Количество порций: 6" in result
    assert "600 г" in result


def test_create_ingredient_accepts_piece_unit():
    ingredient = create_ingredient("Яйца", "2", "шт", "157", "13", "11", "1.1")
    assert ingredient["amount"] == 2
    assert ingredient["unit"] == "шт"


def test_create_ingredient_rejects_fractional_piece_amount():
    with pytest.raises(ValueError):
        create_ingredient("Яйца", "1.5", "шт", "157", "13", "11", "1.1")


def test_create_recipe_saves_preparation_instructions():
    ingredient = create_ingredient("Яйца", "2", "шт", "157", "13", "11", "1.1")
    recipe = create_recipe("Омлет", "1", [ingredient], "Взбить яйца\\nОбжарить")
    assert recipe["instructions"] == "Взбить яйца\\nОбжарить"


def test_format_recipe_details_shows_preparation_instructions(sample_recipe):
    recipe = sample_recipe.copy()
    recipe["instructions"] = "1. Вскипятить воду.\\n2. Добавить макароны."
    result = format_recipe_details(recipe)
    assert "Этапы приготовления" in result
    assert "Добавить макароны" in result


def test_create_ingredient_does_not_need_piece_weight():
    ingredient = create_ingredient("Банан", "1", "шт", "89", "1.1", "0.3", "23")
    assert ingredient["amount"] == 1
    assert "unit_weight_g" not in ingredient


def test_recipe_details_show_manual_calories_per_100g(sample_recipe):
    recipe = sample_recipe.copy()
    recipe.update({"calories_mode": "per_100g", "calories_per_100g": 185})
    text = format_recipe_details(recipe)
    assert "185 ккал на 100 г" in text
    assert "КБЖУ всего блюда" not in text


def test_recipe_details_show_calorie_calculation_disabled(sample_recipe):
    recipe = sample_recipe.copy()
    recipe["calories_mode"] = "none"
    text = format_recipe_details(recipe)
    assert "Расчёт калорийности отключён" in text
    assert "КБЖУ всего блюда" not in text


def test_app_settings_remember_selected_recipe_file(tmp_path):
    settings_path = tmp_path / "config" / "settings.json"
    selected_file = tmp_path / "my_recipes.json"
    save_app_settings({"recipe_file": str(selected_file)}, settings_path)
    loaded = load_app_settings(settings_path)
    assert loaded["recipe_file"] == str(selected_file)


def test_recipe_details_show_total_amount_by_unit(sample_recipe):
    result = format_recipe_details(sample_recipe)
    assert "Всего ингредиентов: 300 г" in result


def test_create_recipe_rejects_unknown_calorie_mode(sample_ingredient):
    with pytest.raises(ValueError):
        create_recipe("Блюдо", 2, [sample_ingredient], calories_mode="bad")
