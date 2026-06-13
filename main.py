from flask import Flask, render_template, request, jsonify
import json
import re
import pandas as pd
import requests
from bs4 import BeautifulSoup
from pyngrok import ngrok

app = Flask(__name__)

# ========== ГЛОБАЛЬНАЯ ПЕРЕМЕННАЯ ДЛЯ РЕЦЕПТОВ ==========
# Загружаем рецепты ОДИН РАЗ при запуске сервера
print("Загрузка датасета...")
RECIPES = []


def load_recipes_once():
    """Загружает рецепты из CSV файла один раз при старте"""
    global RECIPES
    try:
        df = pd.read_csv('povarenok_recipes_2021_06_16.csv')
        print(f"Загружено строк: {len(df)}")

        for _, row in df.iterrows():
            try:
                # Обрабатываем ингредиенты
                ingredients_str = row['ingredients']
                if isinstance(ingredients_str, str):
                    # Преобразуем строку в словарь
                    ingredients_dict = eval(ingredients_str)
                    ingredients_list = list(ingredients_dict.keys())
                else:
                    ingredients_list = []

                # Получаем ссылку на рецепт
                recipe_url = row['url']

                recipe = {
                    'id': len(RECIPES) + 1,
                    'name': row['name'],
                    'ingredients': ingredients_list,
                    'instructions': f"👉 Полный рецепт: {recipe_url}",
                    'time': 30
                }
                RECIPES.append(recipe)
            except Exception as e:
                # Пропускаем проблемные рецепты
                continue

        print(f"✅ Загружено рецептов: {len(RECIPES)}")

    except FileNotFoundError:
        print("❌ Файл povarenok_recipes_2021_06_16.csv не найден!")
    except Exception as e:
        print(f"❌ Ошибка при загрузке: {e}")


# Загружаем рецепты при старте
load_recipes_once()


# ========== ОБРАБОТКА ВВОДА ПОЛЬЗОВАТЕЛЯ ==========
def parse_ingredients(user_input):
    """Превращает строку пользователя в список продуктов"""
    text = user_input.lower()
    # Удаляем цифры и знаки препинания
    text = re.sub(r'[0-9.,!?;:]', '', text)
    # Разбиваем по запятым и убираем лишние пробелы
    ingredients = [word.strip() for word in text.split(',') if word.strip()]
    return ingredients


# ========== ПОИСК РЕЦЕПТОВ (хотя бы 2 продукта) ==========
def find_recipes(user_ingredients, all_recipes):
    """Ищет рецепты, где есть хотя бы 2 продукта из введённых (или 1, если ввели 1 продукт)"""
    results = []

    # Приводим все продукты пользователя к нижнему регистру
    user_ingredients = [ing.lower().strip() for ing in user_ingredients]

    for recipe in all_recipes:
        recipe_ingredients = [ing.lower().strip() for ing in recipe['ingredients']]

        # Считаем, сколько продуктов пользователя есть в рецепте
        matches = 0
        for user_ing in user_ingredients:
            for recipe_ing in recipe_ingredients:
                if user_ing in recipe_ing or recipe_ing in user_ing:
                    matches += 1
                    break

        # ПОКАЗЫВАЕМ, ЕСЛИ СОВПАЛО ХОТЯ БЫ 2 ПРОДУКТА (ИЛИ 1, ЕСЛИ ВВЕЛИ 1)
        min_matches = min(2, len(user_ingredients))

        if matches >= min_matches:
            percent = int((matches / len(user_ingredients)) * 100)
            results.append({
                'recipe': recipe,
                'matches': matches,
                'percent': percent
            })

    results.sort(key=lambda x: x['matches'], reverse=True)
    return results[:20]


# ========== ГЛАВНАЯ СТРАНИЦА ==========
@app.route('/')
def index():
    return render_template('index.html')


# ========== ПОИСК РЕЦЕПТОВ (API) ==========
@app.route('/search', methods=['POST'])
def search():
    user_input = request.form.get('ingredients', '')

    if not user_input:
        return jsonify({'error': 'Пожалуйста, введите продукты'})

    user_ingredients = parse_ingredients(user_input)
    print(f"Ищем: {user_ingredients}")

    found_recipes = find_recipes(user_ingredients, RECIPES)

    print(f"Найдено: {len(found_recipes)} рецептов")

    if not found_recipes:
        return jsonify({'error': 'Ничего не найдено. Попробуйте другие продукты.'})

    return jsonify({
        'ingredients': user_ingredients,
        'recipes': found_recipes
    })


# ========== ЗАПУСК САЙТА ==========
if __name__ == '__main__':

    app.run(debug=True, host='0.0.0.0')