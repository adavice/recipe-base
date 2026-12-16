"""Estimate per-serving macros for all 500 recipes from USDA SR Legacy data.

The mapping is intentionally explicit: each generated ingredient name is matched
to a food composition record (or a documented proxy) rather than guessed by an
unreviewed fuzzy search. Values are estimates, not laboratory analysis.
"""

import csv
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ZIP = ROOT / "nutrition_usda_sr_legacy.zip"
RECIPES = ROOT / "data" / "recipes"

# USDA FoodData Central SR Legacy FDC IDs, per 100 g. Generic recipe terms use
# a representative food; see PROXIES below for terms without an exact entry.
IDS = dict(line.split(":") for line in """
all-purpose flour:169761
almonds:170567
apple:171688
apricot:171697
arborio rice:168877
artichoke:169205
arugula:169387
asparagus:168389
avocado:171706
bagels:167533
baking powder:172803
balsamic vinegar:172241
banana:173944
barley:170284
basil:172232
beef:171796
beets:169145
black beans:175238
black pepper:170931
blackberry:173946
blueberry:171711
bok choy:170390
bread:174924
breadcrumbs:174924
broccoli:170379
brussels sprouts:170383
buckwheat:170286
bulgur:170688
burrata:170845
butter:173430
butter beans:174253
butternut squash:169295
cabbage:169975
calamari:174223
cannellini:175204
caraway:170918
cardamom:170919
carrots:170393
cauliflower:169986
chai:173227
cheddar:173414
cherry:171719
chia:170554
chicken:171077
chickpeas:173757
chili:170106
chives:169994
chocolate:170271
cinnamon:171320
cocoa:169593
coconut:170173
cod:171955
coffee:171890
cold water:173183
corn:169998
cornmeal:168870
cottage cheese:172179
couscous:169699
cranberry:171723
cream:170859
cream cheese:173418
cucumber:168409
cumin:170923
dates:168191
dill:172233
dry yeast:175043
edamame:168410
eggplant:169228
eggs:171287
farro:169745
fennel:169385
feta:173420
fig:173021
fish:171955
garlic:169230
ginger:169231
gnocchi:168928
goat cheese:173435
gochujang:171186
granola:171646
granola clusters:171646
grapefruit:173033
green beans:169961
halloumi:173414
harissa:171604
hazelnut:170581
hibiscus:171946
honey:169640
kale:168421
kefir:170904
lasagna:168927
lavender:173227
leek:169246
lemon:167746
lemon juice:167747
lemongrass:168573
lentils:172421
lettuce:169247
lime:168155
linguine:168927
mango:169910
maple syrup:170276
milk:171265
mint:173474
miso:172442
mozzarella:170845
mushrooms:169251
nectarine:169914
noodles:169731
oats:173904
olive:169094
olive oil:171413
onion:170000
orange:169097
orzo:168927
paprika:171329
parmesan:170848
parsley:170416
parsnips:170417
pasta:168927
peach:169928
peanut:172430
peanut butter:172470
pear:169118
peas:170419
pecan:170182
penne:168927
pepper:170108
pesto:171579
phyllo:172791
pineapple:169124
pistachio:170184
pita:172816
plum:169949
polenta:171672
pomegranate:169134
poppy seed:171330
potatoes:170026
pumpkin:168448
pumpkin seed:170556
quinoa:168874
radish:169276
raspberry:167755
ravioli:173328
red pepper:170108
rice:168877
rice cakes:167967
ricotta:170851
rooibos:173227
rosemary:173473
rye:168884
rye flour:168886
sage:170935
salmon:175167
salt:173468
sausage:172952
scallion:170005
sesame:170150
sesame oil:171016
shrimp:175179
soba:168906
soy sauce:174277
sparkling water:173183
spinach:168462
spinach artichoke:168462
strawberry:167762
sugar:169655
sweet potato:168482
sweet potatoes:168482
tahini:168604
tea:173227
tempeh:174272
thyme:173470
tofu:172475
tomatoes:170457
tortilla:167535
tuna:173709
turkey:171505
turmeric:172231
udon:168919
vanilla:173471
vegetable broth:171583
walnuts:170187
warm water:173183
watermelon:167765
white beans:175204
white fish:171955
whole wheat flour:168893
whole-grain bread:172688
wraps:167535
yogurt:170886
zucchini:169291
""".strip().splitlines())

# Closest available generic proxy for names absent from USDA SR Legacy.
PROXIES = {
    "arborio rice": "dry white rice", "burrata": "whole-milk mozzarella",
    "butter beans": "cooked lima beans", "cannellini": "canned white beans",
    "chai": "brewed black tea", "farro": "dry spelt", "fish": "raw cod",
    "gnocchi": "cooked pasta", "gochujang": "sriracha sauce",
    "granola clusters": "granola cereal", "halloumi": "cheddar cheese",
    "harissa": "hot chili pepper sauce", "lasagna": "dry pasta",
    "lavender": "brewed tea", "linguine": "dry pasta", "orzo": "dry pasta",
    "penne": "dry pasta", "polenta": "cooked cornmeal",
    "rooibos": "brewed tea", "spinach artichoke": "raw spinach",
    "udon": "cooked egg noodles", "white fish": "raw cod",
    "wraps": "flour tortillas",
}

# Coconut is ambiguous in generated ingredient text. These titles clearly use
# coconut flakes; the remaining titles use canned coconut milk as an estimate.
COCONUT_FLAKE_TITLES = {
    "Coconut Lime Banana Bread", "Roasted Pineapple Coconut Sundaes",
    "Toasted Coconut Hot Chocolate", "Coconut Mango Banana Bread",
    "Strawberry Coconut Crumble", "Cocoa Coconut Energy Balls",
}
COCONUT_FLAKES_ID = "170170"

# SR Legacy does not report total sugars for these foods. Small estimates per
# 100 g keep a complete sugar field without treating missing data as zero.
SUGAR_FALLBACK = {
    "buckwheat": 0.4, "cardamom": 0.7, "chia": 0, "coconut": 1.5,
    "cornmeal": 0.6, "couscous": 0.1, "dill": 0, "mint": 0,
    "pita": 1.5, "quinoa": 0, "rice cakes": 0.9,
    "rosemary": 0, "shrimp": 0, "soba": 0.6, "tahini": 0.5,
    "tempeh": 0, "thyme": 0, "tofu": 0.3,
}

PIECE_GRAMS = {
    "apple": 182, "apricot": 35, "avocado": 150, "bagels": 95,
    "banana": 118, "eggs": 50, "fig": 50, "grapefruit": 230,
    "leek": 90, "lemon": 65, "lime": 45, "mango": 200,
    "nectarine": 140, "onion": 110, "orange": 130, "peach": 150,
    "pear": 178, "pita": 60, "plum": 66, "pomegranate": 170,
    "red pepper": 120, "rice cakes": 9, "scallion": 15,
    "tortilla": 50, "wraps": 60,
}
ML_GRAMS = {
    "balsamic vinegar": 1.01, "kefir": 1.03, "lemon juice": 1.03,
    "maple syrup": 1.33, "milk": 1.03, "olive oil": 0.91,
    "sesame oil": 0.92, "soy sauce": 1.16, "vanilla": 0.95,
    "cream": 0.99,
}


def rows(archive, basename):
    member = next(name for name in archive.namelist() if name.endswith("/" + basename))
    return csv.DictReader(io.TextIOWrapper(archive.open(member), encoding="utf-8-sig"))


def load_usda():
    with zipfile.ZipFile(ZIP) as archive:
        selected = set(IDS.values()) | {COCONUT_FLAKES_ID}
        foods = {row["fdc_id"]: row["description"] for row in rows(archive, "food.csv") if row["fdc_id"] in selected}
        nutrients = defaultdict(dict)
        for row in rows(archive, "food_nutrient.csv"):
            if row["fdc_id"] in selected and row["nutrient_id"] in {"1008", "1003", "1004", "1005", "2000", "1063"}:
                nutrients[row["fdc_id"]][row["nutrient_id"]] = float(row["amount"])
    missing = selected - foods.keys()
    if missing:
        raise ValueError(f"USDA FDC IDs not found: {sorted(missing)}")
    return foods, nutrients


def grams(ingredient):
    name = ingredient["Name"].strip().lower()
    amount = float(ingredient["Quantity"])
    unit = ingredient["Unit"]
    if unit == "g":
        return amount
    if unit == "ml":
        return amount * ML_GRAMS.get(name, 1.0)
    if unit == "piece":
        return amount * PIECE_GRAMS[name]
    if unit == "clove" and name == "garlic":
        return amount * 3
    if unit == "slice":
        return amount * 30
    if unit == "sheet" and name == "phyllo":
        return amount * 20
    raise ValueError(f"Unknown ingredient unit: {name}, {unit}")


def main():
    recipes = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(RECIPES.glob("*.json"))]
    names = {ingredient["Name"].strip().lower() for recipe in recipes for ingredient in recipe["Ingredients"]}
    if names != IDS.keys():
        raise ValueError(f"Ingredient mapping mismatch. Missing: {sorted(names - IDS.keys())}; unused: {sorted(IDS.keys() - names)}")
    foods, nutrients = load_usda()
    for recipe in recipes:
        totals = defaultdict(float)
        for ingredient in recipe["Ingredients"]:
            name = ingredient["Name"].strip().lower()
            fdc_id = COCONUT_FLAKES_ID if name == "coconut" and recipe["Title"] in COCONUT_FLAKE_TITLES else IDS[name]
            values = nutrients[fdc_id]
            weight = grams(ingredient) / 100
            for field, nutrient_id in (("TotalCalories", "1008"), ("Protein", "1003"), ("TotalFat", "1004"), ("TotalCarbs", "1005")):
                if nutrient_id not in values:
                    raise ValueError(f"Missing USDA {field} for {name}: {IDS[name]}")
                totals[field] += values[nutrient_id] * weight
            totals["Sugar"] += values.get("2000", values.get("1063", SUGAR_FALLBACK.get(name, 0))) * weight

        servings = float(recipe["YieldNumber"])
        nutrition = recipe["NutritionInfo"]
        nutrition["TotalCalories"] = round(totals["TotalCalories"] / servings)
        for field in ("Protein", "TotalFat", "TotalCarbs", "Sugar"):
            nutrition[field] = round(totals[field] / servings, 1)
        nutrition["CaloriesFromFat"] = round(nutrition["TotalFat"] * 9)
        path = RECIPES / f'{recipe["RecipeID"]}.json'
        path.write_text(json.dumps(recipe, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    reference = {name: {"FdcId": int(fdc_id), "Food": foods[fdc_id], **({"Proxy": PROXIES[name]} if name in PROXIES else {})}
                 for name, fdc_id in sorted(IDS.items())}
    reference["coconut"]["AlternateForSomeTitles"] = {"FdcId": int(COCONUT_FLAKES_ID), "Food": foods[COCONUT_FLAKES_ID], "Titles": sorted(COCONUT_FLAKE_TITLES)}
    (ROOT / "data" / "nutrition-reference.json").write_text(json.dumps(reference, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {len(recipes)} recipes with per-serving calorie, protein, fat, carbs, and sugar estimates.")


if __name__ == "__main__":
    main()
