import scrape_schema_recipe
from recipe_scrapers import scrape_me

import pandas as pd
import numpy as np
import requests
import json
import pdb
import html


def scrape_recipe(link):
  recipe_list = scrape_schema_recipe.scrape_url(link, python_objects=True)
  recipe_list_df = pd.DataFrame(recipe_list)
  # recipe = recipe_list[0]
  # recipe.keys()
  recipe = recipe_list_df.loc[:,recipe_list_df.columns.isin(['recipeYield', 'url', 'name', 'recipeIngredient', 'recipeInstructions', 'author', 'image', 'nutrition'])].tail(1)

  if len(recipe) > 0:
    get_name(recipe)
    get_recipeIngredient(recipe)
    get_recipeYield(recipe)
    get_recipeInsctructions(recipe)
    get_author(recipe)
    get_image(recipe)
    recipe = recipe.replace(np.nan, '', regex=True)
    return recipe


def get_name(recipe):
  recipe.name = recipe.name.apply(lambda x: html.unescape(x))

def get_recipeIngredient(recipe):
  recipe.recipeIngredient = recipe.recipeIngredient.apply(lambda x : [html.unescape(el) for el in x])

def get_recipeYield(recipe):
  try:
    recipe.recipeYield = recipe.recipeYield.apply(lambda x: x[-1] if isinstance(x, list) else x)
    if np.isnan(recipe.recipeYield.values[0]):
      if recipe.nutrition.values[0]["properties"]["servingSize"] is not None :
        recipe.recipeYield = recipe.nutrition.values[0]["properties"]["servingSize"]
    else:
      pass
    recipe.recipeYield = recipe.recipeYield.apply(lambda x: html.unescape(x))
  except:
    pass

def get_recipeInsctructions(recipe):
  try:
    if isinstance(recipe.iloc[0].recipeInstructions[0], str):
      recipe.recipeInstructions = recipe.recipeInstructions.apply(lambda x : html.unescape(x))
    elif "itemListElement" in recipe.recipeInstructions[0][0]:
      recipe.loc[:,'recipeInstructions'] = recipe.recipeInstructions.apply(lambda x: [child['text'] for elem in x for child in elem['itemListElement']])
      recipe.recipeInstructions = recipe.recipeInstructions.apply(lambda x : [html.unescape(el) for el in x])
    else:
      recipe.loc[:,'recipeInstructions'] = recipe.recipeInstructions.apply(lambda x: [d['text'] for d in x if 'text' in d])
      recipe.recipeInstructions = recipe.recipeInstructions.apply(lambda x : [html.unescape(el) for el in x])


  except:
    pass

def get_author(recipe):
  try:
    recipe.author = recipe.author.apply(lambda x: html.unescape(x["name"]) if isinstance(x, dict) else html.unescape(x))
  except:
    pass


def get_image(recipe):
  recipe.image = recipe.image.apply(lambda x:
                    [el for el in x if el.startswith('http')][0]
                    if isinstance(x, list)
                    else x)


