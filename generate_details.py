"""Build editable, original full recipe drafts for the 250-item catalog.

This script is intentionally deterministic: it uses the catalog titles and the
ingredient/method rules below, never the text of the BigOven sample recipes.
Review cooking times and quantities before publishing the recipes as final.
"""

import html
import json
import re
import sys
import difflib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding="utf-8")
CATALOG = [item for path in sorted((ROOT / "data").glob("recipes-*-*.json"))
           for item in json.loads(path.read_text(encoding="utf-8"))["Results"]]
DETAIL_EXAMPLE = json.loads((ROOT / "bigOven/198644.json").read_text(encoding="utf-8"))
NUTRITION_KEYS = DETAIL_EXAMPLE["NutritionInfo"].keys()

# Quantity and unit are for four servings unless the category is Drinks.
FOODS = {
    "peanut butter": (100, "g", "Dry Goods"),
    "lemongrass": (20, "g", "Produce"),
    "caraway": (5, "g", "Spices"),
    "rye flour": (180, "g", "Baking"),
    "black pepper": (3, "g", "Spices"), "red pepper": (2, "piece", "Produce"),
    "olive oil": (40, "ml", "Oils"), "sesame oil": (20, "ml", "Oils"),
    "leek": (2, "piece", "Produce"), "pumpkin": (450, "g", "Produce"),
    "butternut squash": (500, "g", "Produce"),
    "green pea": (250, "g", "Frozen"), "green bean": (350, "g", "Produce"),
    "poppy seed": (25, "g", "Baking"), "hazelnut": (100, "g", "Dry Goods"),
    "cream cheese": (250, "g", "Dairy"), "breadcrumbs": (80, "g", "Dry Goods"),
    "whole wheat flour": (300, "g", "Baking"), "bell pepper": (2, "piece", "Produce"),
    "nectarine": (3, "piece", "Produce"), "olive": (120, "g", "Canned Goods"),
    "olives": (120, "g", "Canned Goods"), "rice cakes": (8, "piece", "Dry Goods"),
    "granola": (180, "g", "Dry Goods"), "granola clusters": (180, "g", "Dry Goods"),
    "arugula": (100, "g", "Produce"), "lettuce": (150, "g", "Produce"),
    "celery": (150, "g", "Produce"), "apple cider": (150, "ml", "Beverages"),
    "spinach artichoke": (300, "g", "Produce"),
    "sparkling water": (400, "ml", "Beverages"),
    "maple syrup": (40, "ml", "Baking"),
    "soy sauce": (30, "ml", "Condiments"),
    "balsamic vinegar": (30, "ml", "Condiments"),
    "salmon": (500, "g", "Seafood"), "cod": (500, "g", "Seafood"),
    "white fish": (500, "g", "Seafood"), "fish": (500, "g", "Seafood"),
    "shrimp": (500, "g", "Seafood"), "calamari": (400, "g", "Seafood"),
    "tuna": (300, "g", "Seafood"), "chicken": (500, "g", "Meat"),
    "turkey": (500, "g", "Meat"), "beef": (500, "g", "Meat"),
    "pork": (500, "g", "Meat"), "lamb": (500, "g", "Meat"),
    "sausage": (400, "g", "Meat"), "tofu": (450, "g", "Refrigerated"),
    "tempeh": (400, "g", "Refrigerated"), "eggs": (4, "piece", "Dairy"),
    "egg": (4, "piece", "Dairy"), "ricotta": (200, "g", "Dairy"),
    "feta": (150, "g", "Dairy"), "halloumi": (200, "g", "Dairy"),
    "burrata": (200, "g", "Dairy"), "mozzarella": (150, "g", "Dairy"),
    "cheddar": (120, "g", "Dairy"), "parmesan": (60, "g", "Dairy"),
    "goat cheese": (120, "g", "Dairy"), "cottage cheese": (200, "g", "Dairy"),
    "yogurt": (240, "g", "Dairy"), "kefir": (300, "ml", "Dairy"),
    "butter": (40, "g", "Dairy"), "cream": (120, "ml", "Dairy"),
    "milk": (240, "ml", "Dairy"), "chickpeas": (400, "g", "Canned Goods"),
    "chickpea": (400, "g", "Canned Goods"), "cannellini": (400, "g", "Canned Goods"),
    "white beans": (400, "g", "Canned Goods"), "white bean": (400, "g", "Canned Goods"),
    "black beans": (400, "g", "Canned Goods"), "black bean": (400, "g", "Canned Goods"),
    "butter beans": (400, "g", "Canned Goods"), "lentils": (300, "g", "Dry Goods"),
    "lentil": (300, "g", "Dry Goods"), "edamame": (300, "g", "Frozen"),
    "potatoes": (600, "g", "Produce"), "potato": (600, "g", "Produce"),
    "sweet potatoes": (600, "g", "Produce"), "sweet potato": (600, "g", "Produce"),
    "tomatoes": (500, "g", "Produce"), "tomato": (500, "g", "Produce"),
    "carrots": (400, "g", "Produce"), "carrot": (400, "g", "Produce"),
    "zucchini": (400, "g", "Produce"), "broccoli": (450, "g", "Produce"),
    "cauliflower": (500, "g", "Produce"), "cabbage": (400, "g", "Produce"),
    "kale": (200, "g", "Produce"), "spinach": (200, "g", "Produce"),
    "mushrooms": (350, "g", "Produce"), "mushroom": (350, "g", "Produce"),
    "cucumber": (350, "g", "Produce"), "beets": (400, "g", "Produce"),
    "beet": (400, "g", "Produce"), "parsnips": (400, "g", "Produce"),
    "eggplant": (450, "g", "Produce"), "asparagus": (300, "g", "Produce"),
    "brussels sprouts": (450, "g", "Produce"), "green beans": (350, "g", "Produce"),
    "peas": (250, "g", "Frozen"), "corn": (300, "g", "Produce"),
    "pepper": (300, "g", "Produce"), "fennel": (250, "g", "Produce"),
    "artichoke": (250, "g", "Canned Goods"), "bok choy": (300, "g", "Produce"),
    "avocado": (2, "piece", "Produce"), "radish": (150, "g", "Produce"),
    "onion": (1, "piece", "Produce"), "scallion": (4, "piece", "Produce"),
    "garlic": (3, "clove", "Produce"), "ginger": (25, "g", "Produce"),
    "lemon": (1, "piece", "Produce"), "lime": (2, "piece", "Produce"),
    "orange": (2, "piece", "Produce"), "grapefruit": (2, "piece", "Produce"),
    "apple": (2, "piece", "Produce"), "pear": (2, "piece", "Produce"),
    "peach": (3, "piece", "Produce"), "plum": (4, "piece", "Produce"),
    "apricot": (4, "piece", "Produce"), "banana": (2, "piece", "Produce"),
    "pineapple": (300, "g", "Produce"), "mango": (2, "piece", "Produce"),
    "watermelon": (500, "g", "Produce"), "strawberry": (250, "g", "Produce"),
    "blueberry": (250, "g", "Produce"), "raspberry": (250, "g", "Produce"),
    "blackberry": (250, "g", "Produce"), "cherry": (250, "g", "Produce"),
    "cranberry": (150, "g", "Produce"), "grapes": (250, "g", "Produce"),
    "pomegranate": (1, "piece", "Produce"), "fig": (4, "piece", "Produce"),
    "dates": (150, "g", "Dry Goods"), "mint": (15, "g", "Produce"),
    "basil": (20, "g", "Produce"), "parsley": (20, "g", "Produce"),
    "dill": (20, "g", "Produce"), "chives": (15, "g", "Produce"),
    "rosemary": (10, "g", "Produce"), "thyme": (10, "g", "Produce"),
    "sage": (10, "g", "Produce"), "cilantro": (20, "g", "Produce"),
    "oats": (160, "g", "Dry Goods"), "oat": (160, "g", "Dry Goods"),
    "quinoa": (200, "g", "Dry Goods"), "farro": (250, "g", "Dry Goods"),
    "couscous": (250, "g", "Dry Goods"), "bulgur": (250, "g", "Dry Goods"),
    "barley": (250, "g", "Dry Goods"), "orzo": (320, "g", "Dry Goods"),
    "pasta": (320, "g", "Dry Goods"), "gnocchi": (500, "g", "Dry Goods"),
    "linguine": (320, "g", "Dry Goods"), "penne": (320, "g", "Dry Goods"),
    "ravioli": (500, "g", "Refrigerated"), "lasagna": (250, "g", "Dry Goods"),
    "udon": (400, "g", "Dry Goods"), "soba": (320, "g", "Dry Goods"),
    "noodles": (320, "g", "Dry Goods"), "rice": (300, "g", "Dry Goods"),
    "polenta": (250, "g", "Dry Goods"), "buckwheat": (180, "g", "Dry Goods"),
    "cornmeal": (180, "g", "Dry Goods"), "rye": (180, "g", "Dry Goods"),
    "bread": (4, "slice", "Bakery"), "bagels": (4, "piece", "Bakery"),
    "pita": (4, "piece", "Bakery"), "wraps": (4, "piece", "Bakery"),
    "tortilla": (4, "piece", "Bakery"), "phyllo": (8, "sheet", "Frozen"),
    "almonds": (100, "g", "Dry Goods"), "almond": (100, "g", "Dry Goods"),
    "walnuts": (100, "g", "Dry Goods"), "walnut": (100, "g", "Dry Goods"),
    "pecan": (100, "g", "Dry Goods"), "pistachio": (100, "g", "Dry Goods"),
    "sesame": (20, "g", "Dry Goods"), "chia": (35, "g", "Dry Goods"),
    "pumpkin seed": (60, "g", "Dry Goods"), "tahini": (45, "g", "Dry Goods"),
    "peanut": (80, "g", "Dry Goods"), "coconut": (120, "g", "Dry Goods"),
    "honey": (40, "g", "Baking"), "maple": (40, "ml", "Baking"),
    "chocolate": (120, "g", "Baking"), "cocoa": (30, "g", "Baking"),
    "vanilla": (5, "ml", "Baking"), "cinnamon": (5, "g", "Spices"),
    "cardamom": (3, "g", "Spices"), "turmeric": (4, "g", "Spices"),
    "cumin": (4, "g", "Spices"), "paprika": (4, "g", "Spices"),
    "chili": (4, "g", "Spices"), "harissa": (25, "g", "Condiments"),
    "gochujang": (25, "g", "Condiments"), "miso": (30, "g", "Condiments"),
    "pesto": (80, "g", "Condiments"), "soy": (30, "ml", "Condiments"),
    "mustard": (25, "g", "Condiments"), "balsamic": (30, "ml", "Condiments"),
    "tea": (10, "g", "Beverages"), "coffee": (30, "g", "Beverages"),
    "rooibos": (10, "g", "Beverages"), "hibiscus": (10, "g", "Beverages"),
    "lavender": (3, "g", "Beverages"), "chai": (10, "g", "Beverages"),
}

ALIAS = {"chickpea": "chickpeas", "white bean": "white beans", "black bean": "black beans",
         "green pea": "peas", "green bean": "green beans",
         "lentil": "lentils", "egg": "eggs", "oat": "oats", "beet": "beets",
         "mushroom": "mushrooms", "potato": "potatoes", "tomato": "tomatoes",
         "carrot": "carrots", "walnut": "walnuts", "almond": "almonds",
         "maple": "maple syrup", "soy": "soy sauce", "balsamic": "balsamic vinegar"}

def featured(title):
    text = title.casefold()
    spans, found = [], []
    for phrase in sorted(FOODS, key=len, reverse=True):
        for match in re.finditer(r"\b" + re.escape(phrase) + r"\b", text):
            if not any(match.start() < end and match.end() > start for start, end in spans):
                spans.append((match.start(), match.end()))
                name = ALIAS.get(phrase, phrase)
                if name not in [entry[1] for entry in found]:
                    found.append((match.start(), name))
    return [name for _, name in sorted(found)]


def add(items, name, amount=None, unit=None, department=None):
    if name in items:
        return
    spec = FOODS.get(name)
    if spec:
        amount = spec[0] if amount is None else amount
        unit = spec[1] if unit is None else unit
        department = spec[2] if department is None else department
    items[name] = (amount, unit, department)


def build_ingredients(item):
    title, category = item["Title"].casefold(), item["Category"]
    names = featured(item["Title"])
    ingredients = {}
    for name in names:
        if category == "Bread" and name == "bread":
            continue
        if category == "Bread" and name == "rye":
            name = "rye flour"
        add(ingredients, name)
    if category == "Breakfast":
        if "breakfast rice" in title:
            add(ingredients, "milk", 300, "ml")
        if "french toast" in title:
            add(ingredients, "eggs", 2, "piece")
            add(ingredients, "milk", 180, "ml")
            add(ingredients, "butter", 20, "g")
            add(ingredients, "bread", 4, "slice")
        if "granola" in title:
            add(ingredients, "oats", 200, "g")
            add(ingredients, "honey", 50, "g")
        if "hash" in title:
            add(ingredients, "onion", 1, "piece")
            add(ingredients, "eggs", 4, "piece")
            add(ingredients, "olive oil", 25, "ml")
        if "taco" in title:
            add(ingredients, "tortilla", 4, "piece")
        if "smoothie bowl" in title:
            add(ingredients, "yogurt", 250, "g")
        if any(word in title for word in ("pancake", "waffle", "fritter", "muffin", "bars", "scone", "cookie")):
            add(ingredients, "all-purpose flour", 180, "g", "Baking")
            add(ingredients, "eggs", 2, "piece")
            add(ingredients, "milk", 220, "ml")
            add(ingredients, "baking powder", 8, "g", "Baking")
        elif "oats" in title or "porridge" in title:
            add(ingredients, "milk", 320, "ml")
        elif "toast" in title or "bagel" in title or "wrap" in title:
            add(ingredients, "whole-grain bread", 4, "slice", "Bakery")
        elif ("egg" in title or "omelet" in title or "scramble" in title or "frittata" in title) and "tofu" not in title:
            add(ingredients, "eggs", 6, "piece")
    elif category == "Appetizers":
        if "hummus" in title:
            add(ingredients, "chickpeas", 400, "g")
            add(ingredients, "tahini", 45, "g")
        if "crostini" in title or "toast" in title:
            add(ingredients, "bread", 8, "slice")
        add(ingredients, "olive oil", 30, "ml", "Oils")
        if "dip" in title or "spread" in title or "hummus" in title:
            add(ingredients, "lemon juice", 20, "ml", "Produce")
    elif category == "Salad":
        if "soba" in title:
            add(ingredients, "cucumber", 200, "g")
            add(ingredients, "carrots", 150, "g")
            add(ingredients, "soy sauce", 20, "ml")
            add(ingredients, "sesame oil", 20, "ml")
        if "tabbouleh" in title:
            add(ingredients, "bulgur", 200, "g")
        if "greek" in title:
            add(ingredients, "cucumber", 200, "g")
            add(ingredients, "tomatoes", 250, "g")
        add(ingredients, "olive oil", 30, "ml", "Oils")
        add(ingredients, "lemon juice", 25, "ml", "Produce")
    elif category == "Soups, Stews and Chili":
        if "meatball" in title:
            add(ingredients, "eggs", 1, "piece")
            add(ingredients, "breadcrumbs", 60, "g")
        if "ratatouille" in title:
            add(ingredients, "zucchini", 300, "g")
            add(ingredients, "eggplant", 300, "g")
            add(ingredients, "tomatoes", 400, "g")
            add(ingredients, "white beans", 400, "g")
        add(ingredients, "onion", 1, "piece")
        add(ingredients, "garlic", 2, "clove")
        add(ingredients, "vegetable broth", 800, "ml", "Canned Goods")
        add(ingredients, "olive oil", 20, "ml", "Oils")
    elif category == "Main Dish":
        if item["Cuisine"] == "Italian":
            if not any(x in title for x in ("pasta", "gnocchi", "orzo", "risotto", "polenta", "lasagna", "linguine", "penne", "ravioli", "farro", "fish", "shells", "skillet")):
                add(ingredients, "pasta", 320, "g")
            if "risotto" in title:
                add(ingredients, "arborio rice", 300, "g", "Dry Goods")
                add(ingredients, "vegetable broth", 900, "ml", "Canned Goods")
        else:
            if not any(x in title for x in ("rice", "noodle", "udon", "soba", "wrap", "cake")):
                add(ingredients, "rice", 300, "g")
            add(ingredients, "soy sauce", 30, "ml", "Condiments")
        add(ingredients, "olive oil", 25, "ml", "Oils")
        add(ingredients, "garlic", 2, "clove")
    elif category == "Side Dish":
        if "gratin" in title:
            add(ingredients, "cream", 200, "ml")
            add(ingredients, "cheddar", 100, "g")
        if "crumb" in title:
            add(ingredients, "breadcrumbs", 80, "g")
        add(ingredients, "olive oil", 25, "ml", "Oils")
    elif category == "Bread":
        if "cheese" in title and not any(x in title for x in ("cheddar", "feta", "parmesan", "ricotta")):
            add(ingredients, "cheddar", 120, "g")
        add(ingredients, "salt", 5, "g", "Spices")
        if "pumpkin spice" in title:
            add(ingredients, "cinnamon", 5, "g")
        if "whole wheat" in title or "whole grain" in title:
            add(ingredients, "whole wheat flour", 150, "g")
        add(ingredients, "all-purpose flour", 150 if "whole wheat" in title or "whole grain" in title else 300, "g", "Baking")
        if "potato" in title:
            ingredients["potatoes"] = (200, "g", "Produce")
        if any(x in title for x in ("loaf", "roll", "bun", "focaccia", "pita", "naan")):
            add(ingredients, "dry yeast", 7, "g", "Baking")
            add(ingredients, "warm water", 100 if "potato" in title else 220, "ml", "Beverages")
        else:
            add(ingredients, "baking powder", 10, "g", "Baking")
            add(ingredients, "milk", 180, "ml")
    elif category == "Desserts":
        if "popsicle" in title:
            add(ingredients, "yogurt", 300, "g")
        if "fritter" in title:
            add(ingredients, "all-purpose flour", 160, "g", "Baking")
            add(ingredients, "eggs", 2, "piece")
            add(ingredients, "milk", 150, "ml")
        if "shortbread" in title:
            add(ingredients, "butter", 150, "g")
        if "fudge" in title:
            add(ingredients, "cream", 120, "ml")
        if "chia" in title:
            add(ingredients, "milk", 250, "ml")
        if "energy bites" in title:
            add(ingredients, "dates", 180, "g")
        if "cheesecake" in title:
            add(ingredients, "cream cheese", 250, "g")
        if "crumble" in title or "crisp" in title:
            add(ingredients, "oats", 100, "g")
        if any(x in title for x in ("cake", "cookie", "bars", "crisp", "crumble", "galette", "biscotti", "clafoutis", "oat cups")):
            add(ingredients, "all-purpose flour", 180, "g", "Baking")
            add(ingredients, "sugar", 80, "g", "Baking")
            add(ingredients, "eggs", 2, "piece")
        else:
            add(ingredients, "sugar", 40, "g", "Baking")
    elif category == "Drinks":
        if "cold brew" in title:
            add(ingredients, "coffee", 30, "g")
        if "lemonade" in title:
            add(ingredients, "lemon", 2, "piece")
        if "lassi" in title:
            add(ingredients, "yogurt", 250, "g")
        if any(x in title for x in ("smoothie", "shake", "lassi")):
            add(ingredients, "milk", 300, "ml")
        elif any(x in title for x in ("cocoa", "chocolate", "chai")):
            add(ingredients, "milk", 400, "ml")
        elif not ("warm" in title and "milk" in title):
            add(ingredients, "sparkling water" if any(x in title for x in ("sparkler", "spritzer", "fizz", "sparkling")) else "cold water", 400, "ml", "Beverages")
    if category not in ("Desserts", "Drinks", "Bread"):
        add(ingredients, "salt", 4, "g", "Spices")
    if not ingredients:
        raise ValueError(f"No ingredients for {item['Title']}")
    return ingredients, names


def instructions(item, names):
    title, category = item["Title"].casefold(), item["Category"]
    feature = ", ".join(names[:4]) or item["Title"].lower()
    if category == "Breakfast":
        if "frittata" in title or "egg cups" in title:
            return "Heat the oven to 180°C. Cook the vegetables until tender, then combine with beaten eggs, herbs and cheese. Pour into a skillet or muffin tin and bake until just set, about 15 to 25 minutes."
        if "baked french toast" in title:
            return "Heat the oven to 180°C. Whisk eggs and milk, soak the bread and arrange it in a baking dish with berries and nuts. Bake until puffed and golden, about 25 to 35 minutes."
        if "french toast" in title:
            return "Whisk the eggs, milk and cardamom. Dip the bread on both sides, then cook in a lightly buttered skillet until golden and set. Top with orange and serve warm."
        if "hash" in title:
            return "Dice the potatoes and onion. Cook them in olive oil over medium heat until the potatoes are tender and browned. Make four spaces, add the eggs and cook until set. Season and serve warm."
        if "taco" in title:
            return "Warm the tortillas. Heat the beans and other savory ingredients in a skillet until hot. Spoon into tortillas, add fresh toppings and serve immediately."
        if "granola" in title:
            return "Heat the oven to 160°C. Toss the oats, seeds and other dry ingredients with honey. Spread on a lined tray and bake until golden, stirring once, about 20 minutes. Cool fully to form clusters."
        if "tofu" in title and "scramble" in title:
            return "Drain and crumble the tofu. Warm a lightly oiled skillet, cook the vegetables until soft, then add tofu and seasonings. Stir until hot and lightly browned; serve warm."
        if "overnight" in title:
            return f"Stir the oats, milk and {feature} together in a covered bowl. Refrigerate overnight. Stir again and serve chilled."
        if "breakfast rice" in title:
            return "Cook the rice in milk over low heat until tender and creamy. Stir in coconut and pineapple near the end, then serve warm."
        if "smoothie bowl" in title:
            return "Blend the fruit and yogurt until thick and spoonable. Divide between bowls and add the remaining fruit, nuts or seeds on top. Serve cold."
        if "porridge" in title or "oatmeal" in title:
            return "Combine the grains and milk in a saucepan and cook gently, stirring until tender and creamy. Add the fruit, vegetables or seasonings near the end. Serve warm."
        if any(x in title for x in ("pancake", "waffle", "fritter")):
            return "Whisk the flour, baking powder, eggs and milk into a thick batter. Fold in the fruit, vegetables or cheese. Cook small portions in a lightly oiled skillet or waffle iron until browned and cooked through. Serve warm."
        if "muffin" in title or "bars" in title or "baked" in title or "scone" in title or "cookie" in title:
            return "Heat the oven to 180°C. Mix the wet ingredients, then fold in the dry ingredients and any fruit or vegetables. Spread in a lined baking dish or muffin tin and bake until the center is set, about 20 to 30 minutes. Cool before serving."
        if "egg" in title or "omelet" in title or "scramble" in title:
            return "Beat the eggs with a pinch of salt. Cook the vegetables in a lightly oiled skillet, add the eggs and stir or fold gently until set. Add cheese or herbs near the end and serve immediately."
        if "toast" in title or "bagel" in title or "wrap" in title or "pita" in title:
            return "Wash and slice the fresh ingredients. Toast or warm the bread, bagel or wrap. Layer the toppings evenly, season to taste and serve immediately."
        return "Prepare the fruit and grains. Combine with the remaining ingredients, adjusting the liquid until the texture is spoonable. Serve fresh or chilled."
    if category == "Appetizers":
        if "cucumber" in title and "cups" in title:
            return "Cut the cucumber into thick rounds and hollow each round slightly. Toss the chickpeas with mint, olive oil and seasoning. Spoon into the cucumber cups and serve chilled."
        if "lettuce cups" in title or "lettuce boats" in title:
            if "chickpea" in title:
                return "Heat the oven to 200°C. Toss the chickpeas with olive oil and roast until crisp, about 20 minutes. Wash and dry the lettuce leaves, spoon in the chickpeas and serve immediately."
            return "Cook the filling ingredients until any raw protein is cooked through. Separate, wash and dry the lettuce leaves. Spoon the warm filling into the leaves and serve immediately."
        if "whipped feta" in title:
            return "Roast the tomatoes with olive oil at 200°C until they soften, about 15 minutes. Whip the feta with a little water until creamy. Spoon the tomatoes over the feta and serve."
        if any(x in title for x in ("dip", "spread", "hummus")):
            return "Cook any raw vegetables until tender. Blend or mash the main ingredients with olive oil and lemon juice until spreadable. Season and serve with vegetables or bread."
        if any(x in title for x in ("baked", "roasted", "skewer", "skins", "cups", "fritter", "coins", "stuffed mushrooms", "tart")):
            return "Heat the oven to 200°C. Cut the main ingredients into bite-size portions. Toss or brush with olive oil, arrange on a tray and cook until browned and cooked through, 15 to 25 minutes. Serve warm."
        return "Cut the main ingredients into small serving pieces. Cook any raw protein or vegetables until done, combine with the remaining ingredients and serve warm or chilled as appropriate."
    if category == "Salad":
        return "Cook any grains or raw protein separately and cool slightly. Chop the vegetables and fruit. Whisk olive oil with lemon juice and salt, toss everything together and serve."
    if category == "Soups, Stews and Chili":
        return "Heat olive oil in a pot and soften the onion and garlic. Add the remaining ingredients and vegetable broth. Simmer until the vegetables and any protein are tender and cooked through, about 20 to 35 minutes. Blend if a smooth soup is wanted; season and serve."
    if category == "Main Dish":
        if item["Cuisine"] == "Italian":
            if "fish" in title and "farro" in title:
                return "Cook the farro according to the package. Season the fish and bake with garlic and olive oil at 200°C until opaque and easily flaked, about 15 to 20 minutes. Serve over the farro with lemon."
            if "skillet" in title and not any(x in title for x in ("pasta", "gnocchi", "orzo", "farro")):
                return "Heat olive oil in a skillet and cook the chicken or other protein through. Add the vegetables, beans and herbs, then simmer briefly until tender. Season and serve warm."
            if "fish" in title:
                return "Heat the oven to 200°C. Season the fish and place in a baking dish with the vegetables, olive oil and garlic. Bake until the fish is opaque and flakes easily, about 15 to 20 minutes. Serve warm."
            if "risotto" in title:
                return "Warm the broth. Soften the vegetables in olive oil, add the arborio rice and stir for 2 minutes. Add hot broth gradually, stirring until the rice is creamy and tender. Cook any protein separately, fold it in and serve."
            if any(x in title for x in ("baked", "lasagna", "shells")):
                return "Heat the oven to 190°C. Chop the vegetables and cook any raw protein through. Layer with the remaining ingredients in a baking dish. Bake until bubbling and browned, about 25 to 35 minutes."
            return "Cook the pasta, gnocchi or grain according to its package, reserving a little cooking water. Sauté the vegetables and any protein with garlic and olive oil until cooked through. Toss together, loosen with cooking water if needed and serve warm."
        if "noodle salad" in title:
            return "Cook the noodles and rinse until cool. Cook any raw shrimp or protein through, then toss with vegetables and a lime dressing. Serve chilled or at room temperature."
        if "soup" in title:
            return "Cook the noodles separately. Simmer the broth with ginger, vegetables and fish or tofu until cooked through. Add noodles, seasonings and herbs, then serve hot."
        if "wrap" in title or "lettuce" in title:
            return "Cook the protein in a lightly oiled skillet until cooked through. Add the vegetables and sauce ingredients and toss until coated. Spoon into warmed wraps or lettuce leaves and serve."
        if any(x in title for x in ("salmon", "cod", "fish")):
            return "Cook the rice or noodles according to the package. Season and cook the fish until opaque and easily flaked. Warm the sauce ingredients briefly, then serve with the rice or noodles and vegetables."
        return "Cook the rice or noodles according to the package. Stir-fry vegetables and any raw protein in a lightly oiled pan until cooked through, add the sauce ingredients and toss until coated. Serve hot."
    if category == "Side Dish":
        if "gratin" in title:
            return "Heat the oven to 190°C. Slice the potatoes thinly and layer in a baking dish with cream, dill and cheese. Bake until the potatoes are tender and the top is golden, about 45 minutes."
        if "salad" in title:
            return "Cook the potatoes or grains until tender, then drain and cool. Chop any raw vegetables and herbs. Toss everything with olive oil and season to taste before serving."
        if any(x in title for x in ("roasted", "oven", "crispy", "smashed", "wedges")):
            return "Heat the oven to 220°C. Cut the vegetables or potatoes into even pieces and toss with olive oil and salt. Roast on a tray, turning once, until tender and browned, about 25 to 40 minutes."
        return "Cook any grains according to the package and vegetables until tender. Toss with olive oil, herbs and seasonings before serving."
    if category == "Bread":
        if "cracker" in title:
            return "Heat the oven to 180°C. Mix the flour, fat, liquid and seasonings into a firm dough. Roll very thin, cut into squares and bake until crisp and golden, about 12 to 18 minutes. Cool before serving."
        if "skillet" in title or "pan bread" in title:
            return "Mix the flour, liquid and remaining ingredients into a soft dough. Rest for 20 minutes, divide into portions and roll thin. Cook in a lightly oiled skillet over medium heat until browned on both sides and cooked through."
        if any(x in title for x in ("loaf", "roll", "bun", "focaccia", "pita", "naan")):
            return "Mix flour, yeast, warm water and the other ingredients into a soft dough. Knead until smooth, cover and let rise until doubled. Shape, rest for 20 minutes, then bake at 200°C until browned and cooked through."
        return "Heat the oven to 180°C. Mix the dry ingredients, then stir in milk and the flavor ingredients just until combined. Portion into a greased pan or muffin tin and bake until golden and a skewer comes out clean, about 20 to 35 minutes."
    if category == "Desserts":
        if "fritter" in title:
            return "Whisk flour, eggs and milk into a thick batter and fold in the banana and flavor ingredients. Fry small spoonfuls in a lightly oiled skillet until golden on both sides and cooked through. Serve warm."
        if any(x in title for x in ("cake", "cookie", "bars", "crisp", "crumble", "galette", "biscotti", "clafoutis", "oat cups")):
            return "Heat the oven to 180°C. Mix the dry ingredients and combine with the wet ingredients and fruit, nuts or chocolate. Spread or portion into a lined pan. Bake until golden and the center is set, about 20 to 35 minutes; cool before serving."
        if any(x in title for x in ("frozen", "sundae", "popsicle")):
            return "Prepare the fruit and flavor ingredients. Mix with the remaining ingredients, chill thoroughly and freeze until scoopable. Serve cold."
        return "Prepare the fruit and flavor ingredients. Gently combine with the remaining ingredients until smooth, then divide among serving dishes. Chill until set and serve cold."
    if category == "Drinks":
        if "warm" in title and "milk" in title:
            return "Warm the milk gently with vanilla and cinnamon, stirring until fragrant. Pour into mugs and serve warm."
        if "cold brew" in title:
            return "Combine the coffee with cold water and refrigerate for 12 hours. Strain, stir in any flavor ingredients and pour over ice."
        if "juice" in title:
            return "Wash and chop the fruit and vegetables. Juice them, or blend with cold water and strain. Divide between two glasses and serve immediately."
        if any(x in title for x in ("tea", "chai", "coffee", "cold brew")):
            return "Brew the tea or coffee, then strain. Stir in the fruit, spices or other flavor ingredients. Sweeten lightly if desired and serve warm, or cool and pour over ice."
        if any(x in title for x in ("smoothie", "shake", "lassi")):
            return "Prepare the fruit and other flavor ingredients. Blend with milk until smooth, adding a little cold water if needed. Divide between two glasses and serve immediately."
        if any(x in title for x in ("cocoa", "hot chocolate")):
            return "Warm the milk gently and whisk in cocoa or chocolate with the other flavor ingredients until smooth. Do not boil. Pour into two mugs and serve warm."
        return "Prepare the fruit and herbs. Combine with cold or sparkling water, stir or muddle lightly to release the flavors and strain if desired. Pour over ice and serve."
    raise ValueError(f"Unknown category {category}")


def sentence_spacing(text):
    """Use the two-space sentence separator expected by the recipe list UI."""
    return re.sub(r"(?<=[.!?]) +(?=[A-Z])", "  ", text)


def build(item):
    ingredients, names = build_ingredients(item)
    recipe_id = item["RecipeID"]
    category = item["Category"]
    total = {"Breakfast": 25, "Appetizers": 30, "Salad": 20,
             "Soups, Stews and Chili": 45, "Main Dish": 40,
             "Side Dish": 30, "Bread": 55, "Desserts": 40, "Drinks": 10}[category]
    active = min(total, 20 if category != "Drinks" else 10)
    if "overnight" in item["Title"].casefold():
        total, active = 480, 10
    elif "cold brew" in item["Title"].casefold():
        total, active = 720, 10
    elif category == "Bread" and any(x in item["Title"].casefold() for x in ("loaf", "roll", "bun", "focaccia", "pita", "naan")):
        total, active = 100, 25
    elif category == "Desserts" and any(x in item["Title"].casefold() for x in ("frozen", "sundae", "popsicle")):
        total, active = 240, 20
    records = []
    for index, (name, (quantity, unit, department)) in enumerate(ingredients.items()):
        display = f"{quantity:g} {unit}" if isinstance(quantity, float) else f"{quantity} {unit}"
        records.append({
            "IngredientID": recipe_id * 100 + index, "DisplayIndex": index,
            "IsHeading": False, "Name": name, "HTMLName": html.escape(name),
            "Quantity": float(quantity), "DisplayQuantity": display,
            "Unit": unit, "MetricQuantity": float(quantity),
            "MetricDisplayQuantity": display, "MetricUnit": unit,
            "PreparationNotes": "", "IngredientInfo": {
                "Name": name, "Department": department,
                "MasterIngredientID": None, "UsuallyOnHand": False},
            "IsLinked": False})
    nutrition = {key: None for key in NUTRITION_KEYS}
    nutrition["SingularYieldUnit"] = "1 Serving"
    detail = {
        "RecipeID": recipe_id, "Title": item["Title"],
        "Description": f"A home-style {item['Category'].lower()} recipe with {', '.join(names[:3])}.",
        "Cuisine": item["Cuisine"], "Category": category,
        "Subcategory": item["Subcategory"], "Microcategory": item["Microcategory"],
        "PrimaryIngredient": names[0] if names else next(iter(ingredients)),
        "StarRating": 0.0, "WebURL": item["WebURL"], "ImageURL": "",
        "ReviewCount": 0, "MedalCount": 0, "FavoriteCount": 0,
        "Poster": {"UserID": 1, "UserName": "RecipeBase", "PhotoUrl": "",
                   "IsPremium": False, "IsKitchenHelper": False,
                   "PremiumExpiryDate": None, "MemberSince": "2026-11-27T00:00:00.000Z",
                   "IsUsingRecurly": False, "FirstName": "Recipe", "LastName": "Base"},
        "Ingredients": records, "Steps": None,
        "Instructions": sentence_spacing(instructions(item, names)),
        "YieldNumber": float(item["Servings"]), "YieldUnit": "Serving",
        "TotalMinutes": total, "ActiveMinutes": active,
        "NutritionInfo": nutrition, "IsPrivate": False,
        "CreationDate": item["CreationDate"], "LastModified": item["CreationDate"],
        "IsBookmark": False, "BookmarkURL": None, "BookmarkSiteLogo": "",
        "BookmarkImageURL": None, "IsRecipeScan": None, "MenuCount": 0,
        "NotesCount": 0, "AdTags": None, "IngredientsTextBlock": None,
        "AllCategoriesText": "|".join([category.casefold(), item["Cuisine"].casefold()]),
        "IsSponsored": False, "VariantOfRecipeID": None, "Collection": "",
        "CollectionID": None, "AdminBoost": 0, "VerifiedDateTime": None,
        "MaxImageSquare": 0, "ImageSquares": [], "PhotoUrl": "",
        "VerifiedByClass": None}
    assert set(detail) == set(DETAIL_EXAMPLE)
    assert set(detail["Poster"]) == set(DETAIL_EXAMPLE["Poster"])
    assert set(records[0]) == set(DETAIL_EXAMPLE["Ingredients"][0])
    existing = ROOT / "data/recipes" / f"{recipe_id}.json"
    if existing.is_file():
        previous = json.loads(existing.read_text(encoding="utf-8"))
        for field in ("ImageURL", "PhotoUrl", "MaxImageSquare", "ImageSquares", "NutritionInfo"):
            detail[field] = previous.get(field, detail[field])
    return detail


if __name__ == "__main__":
    target = ROOT / "data/recipes"
    if len(sys.argv) == 4 and sys.argv[1] == "--patch":
        start, count = int(sys.argv[2]), int(sys.argv[3])
        print("*** Begin Patch")
        for item in CATALOG[start:start + count]:
            print(f"*** Add File: data/recipes/{item['RecipeID']}.json")
            for line in json.dumps(build(item), ensure_ascii=True, indent=2).splitlines():
                print("+" + line)
        print("*** End Patch")
    elif len(sys.argv) == 4 and sys.argv[1] == "--patch-update":
        start, count = int(sys.argv[2]), int(sys.argv[3])
        print("*** Begin Patch")
        for item in CATALOG[start:start + count]:
            path = target / f"{item['RecipeID']}.json"
            old = path.read_text(encoding="utf-8").splitlines()
            new = json.dumps(build(item), ensure_ascii=True, indent=2).splitlines()
            if old == new:
                continue
            print(f"*** Update File: data/recipes/{item['RecipeID']}.json")
            for line in list(difflib.unified_diff(old, new, n=2, lineterm=""))[2:]:
                print("@@" if line.startswith("@@") else line)
        print("*** End Patch")
    elif len(sys.argv) == 3 and sys.argv[1] == "--from-id":
        first_id = int(sys.argv[2])
        target.mkdir(parents=True, exist_ok=True)
        selected = [item for item in CATALOG if item["RecipeID"] >= first_id]
        for item in selected:
            path = target / f"{item['RecipeID']}.json"
            if path.exists():
                raise ValueError(f"Detail already exists: {path}")
            path.write_text(json.dumps(build(item), ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
        print(f"Created {len(selected)} recipe detail files in {target}")
    else:
        target.mkdir(parents=True, exist_ok=True)
        for item in CATALOG:
            path = target / f"{item['RecipeID']}.json"
            path.write_text(json.dumps(build(item), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Created {len(CATALOG)} recipe detail files in {target}")
