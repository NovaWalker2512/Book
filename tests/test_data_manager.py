import json

import pytest

from data_manager import (
    add_recipe,
    delete_recipe,
    edit_recipe,
    find_recipe_index,
    get_recipe_names,
    load_recipes,
    save_recipes,
    validate_ingredient,
    validate_recipe,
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


def test_validate_ingredient_returns_copy(sample_ingredient):
    result = validate_ingredient(sample_ingredient)
    assert result["name"] == "Макароны"
    assert result["amount"] == 300.0
    assert result is not sample_ingredient


def test_validate_ingredient_rejects_negative_amount(sample_ingredient):
    sample_ingredient["amount"] = -1
    with pytest.raises(ValueError):
        validate_ingredient(sample_ingredient)


def test_validate_recipe_accepts_correct_data(sample_recipe):
    result = validate_recipe(sample_recipe)
    assert result["name"] == "Паста"
    assert result["servings"] == 3
    assert len(result["ingredients"]) == 1


def test_validate_recipe_rejects_empty_ingredients(sample_recipe):
    sample_recipe["ingredients"] = []
    with pytest.raises(ValueError):
        validate_recipe(sample_recipe)


def test_find_recipe_index_ignores_case(sample_recipe):
    assert find_recipe_index([sample_recipe], "пАСтА") == 0


def test_find_recipe_index_returns_none_for_missing_name(sample_recipe):
    assert find_recipe_index([sample_recipe], "Суп") is None


def test_add_recipe_adds_valid_recipe(sample_recipe):
    recipes = []
    add_recipe(recipes, sample_recipe)
    assert len(recipes) == 1
    assert recipes[0]["name"] == "Паста"


def test_add_recipe_rejects_duplicate_name(sample_recipe):
    recipes = [sample_recipe]
    with pytest.raises(ValueError):
        add_recipe(recipes, sample_recipe)


def test_edit_recipe_changes_existing_recipe(sample_recipe):
    recipes = [sample_recipe.copy()]
    changed = {
        "name": "Паста с сыром",
        "servings": 2,
        "ingredients": [sample_recipe["ingredients"][0]],
    }
    edit_recipe(recipes, "Паста", changed)
    assert recipes[0]["name"] == "Паста с сыром"


def test_edit_recipe_rejects_missing_recipe(sample_recipe):
    with pytest.raises(ValueError):
        edit_recipe([], "Паста", sample_recipe)


def test_delete_recipe_returns_removed_recipe(sample_recipe):
    recipes = [sample_recipe]
    removed = delete_recipe(recipes, "Паста")
    assert removed["name"] == "Паста"
    assert recipes == []


def test_delete_recipe_rejects_missing_recipe():
    with pytest.raises(ValueError):
        delete_recipe([], "Нет такого блюда")


def test_get_recipe_names_returns_names(sample_recipe):
    assert get_recipe_names([sample_recipe]) == ["Паста"]


def test_save_and_load_recipes(tmp_path, sample_recipe):
    file_path = tmp_path / "recipes.json"
    save_recipes([sample_recipe], file_path)
    loaded = load_recipes(file_path)
    assert loaded[0]["name"] == "Паста"
    assert loaded[0]["ingredients"][0]["amount"] == 300.0


def test_load_recipes_returns_empty_list_for_missing_file(tmp_path):
    assert load_recipes(tmp_path / "new.json") == []


def test_load_recipes_rejects_broken_json(tmp_path):
    file_path = tmp_path / "broken.json"
    file_path.write_text("{bad json", encoding="utf-8")
    with pytest.raises(ValueError):
        load_recipes(file_path)


def test_load_recipes_rejects_non_list_json(tmp_path):
    file_path = tmp_path / "wrong.json"
    file_path.write_text(json.dumps({"name": "Паста"}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_recipes(file_path)


def test_get_recipe_names_rejects_non_list():
    with pytest.raises(ValueError):
        get_recipe_names("Паста")


def test_save_recipes_rejects_invalid_recipe(tmp_path):
    file_path = tmp_path / "recipes.json"
    with pytest.raises(ValueError):
        save_recipes([{"name": "Паста"}], file_path)


def test_validate_ingredient_accepts_piece_unit():
    ingredient = {
        "name": "Яйца", "amount": 2, "unit": "шт",
        "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
    }
    from data_manager import validate_ingredient
    assert validate_ingredient(ingredient)["unit"] == "шт"


def test_validate_ingredient_rejects_fractional_piece_amount():
    ingredient = {
        "name": "Яйца", "amount": 1.5, "unit": "шт",
        "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
    }
    from data_manager import validate_ingredient
    with pytest.raises(ValueError):
        validate_ingredient(ingredient)


def test_validate_recipe_keeps_preparation_instructions():
    recipe = {
        "name": "Омлет", "servings": 1, "instructions": "Взбить яйца\\nОбжарить",
        "ingredients": [{
            "name": "Яйца", "amount": 2, "unit": "шт",
            "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
        }],
    }
    cleaned = validate_recipe(recipe)
    assert cleaned["instructions"] == "Взбить яйца\\nОбжарить"


def test_validate_old_recipe_adds_empty_instructions_and_piece_weight():
    recipe = {
        "name": "Омлет", "servings": 1,
        "ingredients": [{
            "name": "Яйца", "amount": 2, "unit": "шт",
            "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
        }],
    }
    cleaned = validate_recipe(recipe)
    assert cleaned["instructions"] == ""
    assert "unit_weight_g" not in cleaned["ingredients"][0]


def test_save_and_load_recipe_with_instructions_and_piece_ingredients(tmp_path):
    file_path = tmp_path / "recipes.json"
    recipes = [{
        "name": "Омлет",
        "servings": 2,
        "instructions": "Взбить яйца\\nОбжарить",
        "ingredients": [{
            "name": "Яйца", "amount": 4, "unit": "шт", "unit_weight_g": 50,
            "calories": 157, "protein": 13, "fat": 11, "carbs": 1.1,
        }],
    }]
    save_recipes(recipes, file_path)
    loaded = load_recipes(file_path)
    assert loaded[0]["instructions"] == "Взбить яйца\\nОбжарить"
    assert "unit_weight_g" not in loaded[0]["ingredients"][0]
    # Four 50 g eggs with old per-100 g data are migrated to per-piece values.
    assert loaded[0]["ingredients"][0]["calories"] == 78.5


def test_validate_recipe_accepts_manual_calories_per_100g():
    recipe = {
        "name": "Салат", "servings": 2, "calories_mode": "per_100g",
        "calories_per_100g": 120,
        "ingredients": [{"name": "Овощи", "amount": 100, "unit": "г"}],
    }
    from data_manager import validate_recipe
    cleaned = validate_recipe(recipe)
    assert cleaned["calories_per_100g"] == 120.0
    assert cleaned["ingredients"][0]["calories"] == 0.0


def test_validate_recipe_accepts_disabled_calorie_mode():
    recipe = {
        "name": "Салат", "servings": 2, "calories_mode": "none",
        "ingredients": [{"name": "Овощи", "amount": 100, "unit": "г"}],
    }
    from data_manager import validate_recipe
    cleaned = validate_recipe(recipe)
    assert cleaned["calories_mode"] == "none"


def test_validate_recipe_rejects_non_dictionary_ingredient(sample_recipe):
    sample_recipe["ingredients"] = [None]
    with pytest.raises(ValueError):
        validate_recipe(sample_recipe)
