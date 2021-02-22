import pandas as pd
import numpy as np
import spacy
from spacy.lang.fr import French
from spacy.tokenizer import Tokenizer
from spacy.tokens import Doc
from spacy.vocab import Vocab
from spacy.matcher import Matcher
from spacy.matcher import PhraseMatcher
from textblob import TextBlob
from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import re
import pdb
import requests
import json

def get_foods():
  foods = requests.get('https://www.supernet.fr/api/v1/get_foods', verify=False).content
  foods = json.loads(foods)
  return foods['foods']

def get_units_dictionnary():
  units = requests.get('https://www.supernet.fr/api/v1/get_units', verify=False).content
  units = json.loads(units)
  units = units['units']
  units_dict = {unit: [unit] for unit in units}
  units_dict['g'] = ["g","gr.", "gr", "g.", "gramme"]
  units_dict['kg'] = ["kg", "kg.", "kilogramme"]
  units_dict['mg'] = ["mg", "mg.", "miligramme"]
  units_dict['ml'] = ["ml", "ml.", "mililitre"]
  units_dict['cl'] = ["cl", "cl.", "centilitre"]
  units_dict['l'] = ["l", "l.", "litre"]
  units_dict['cuillère à soupe'] = ["cuillère à soupe", "c. à soupe", "cuillère(s) à soupe", "cs", "cas", "càs", "c. à table", "cuillère à table", "c. à s."]
  units_dict['cuillère à café'] = ["cuillère à café", "c. à café", "cuillère(s) à café", "cc", "cac", "càc", "c. à thé", "cuillère à thé", "c. à c."]
  return units_dict

def get_quantities():
  return { "1/2": 0.5, "½": 0.5, "1½": 1.5, "1 1/2": 0.5, "⅓": 0.33, "1/3": 0.33, "1/4": 0.25, "¼": 0.25, "1/5": 0.2, "¼": 0.25, "un demi": 0.5, "une demi": 0.5,"un et demi": 1.5,
              "tiers": 0.33, "quart": 0.25, "zero": 0, "deux": 2, "trois": 3, "quatre": 4,"cinq": 5, "six": 6, "sept": 7,
              "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12, "treize": 13, "quatorze": 14, "quinze": 15, "seize": 16,
              "dix-sept": 17, "dix-huit": 18, "dix-neuf": 19, "vingt": 20, "trente": 30, "quarante": 40, "cinquante": 50,
              "soixante": 60, "soixante-dix": 70, "quatre-vingt": 80, "quatre-vingt-dix": 90, "dizaine": 10, "une dizaine": 10,
              "douzaine": 12, "une douzaine": 12, "demi-douzaine": 6, "une demi-douzaine": 6, "vingtaine": 20, "une vingtaine": 20,
              "trentaine": 30, "quarantaine": 40, "cinquantaine": 50, "centaine": 100, "une centaine": 100, "cent": 100,
              "un": 1, "une": 1}


# def convert_unit(value):
#   results = []
#   result = [unit for unit, item in units_dict.items() if value in item]
#   if len(result) > 0:
#     return result[0]

def match(recipe):
  ingredients = recipe['ingredients'].split("\r\n")
  data = pd.DataFrame(ingredients, columns=['ingredients'])
  data['ingredients'] = data['ingredients'].str.replace("’","'")
  data['quantity_match'] = ""
  data['unit_match'] = ""
  data['food_match'] = ""

  foods = get_foods()
  quantities = get_quantities()
  char_list = [i for i in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZéèàâêïù▪️"]

  nlp = French()
  doc = list(nlp.pipe(data.ingredients))
  tokenizer = Tokenizer(nlp.vocab)

  units_dict = get_units_dictionnary()
  units = [item for sublist in units_dict.values() for item in sublist]

  match_food(data, nlp, doc, tokenizer, foods)
  match_quantity(data, nlp, doc, tokenizer, quantities, char_list)
  match_unit(data, nlp, doc, tokenizer, units)
  clean_item(data, nlp, doc, tokenizer, units)
  return data

def clean_item(data, nlp, doc, tokenizer, units):
  filtered_units = [item for item in units if len(item) > 5]

  for line in doc:
    remove_long_unit_names = re.sub(r'|'.join(map(re.escape, filtered_units)), '', line.text)
    clean_stopwords_digits = [t.text for t in line if not t.is_stop if t.is_alpha]
    clean_units = [t for t in clean_stopwords_digits if t not in units]
    # clean_line = [x for x in clean_units if x in remove_long_unit_names.split(" ")]
    clean_line = [x for x in clean_units if x in clean_stopwords_digits]
    data['clean_item'] = " ".join(clean_line)


def match_quantity(data, nlp, doc, tokenizer, quantities, char_list):
  quantity_phrasematcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  quantity_patterns = list(nlp.tokenizer.pipe(list(quantities.keys())))
  quantity_phrasematcher.add("QUANTITY_PATTERN", None, *quantity_patterns)

  quantity_matcher = Matcher(nlp.vocab)
  quantity_pattern = [{"LIKE_NUM": True}]
  quantity_matcher.add("NUM_PATTERN", None, quantity_pattern)

  quantity_parser = []

  for line in doc:
    elements = []
    matches = quantity_phrasematcher(line)
    if len(matches) > 0:
        for match_id, start, end in matches:
            span = line[start:end]
            elements.append(span.text.lower())
        try:
          quantity_parser.append(float(quantities["{}".format(elements[0])]))
        except:
          quantity_parser.append("")
    else:
        matches = quantity_matcher(line)
        if len(matches) > 0:
            for match_id, start, end in matches:
                span = line[start:end]
                elements.append(span.text)
            try:
              quantity_parser.append(float(elements[0]))
            except:
              quantity_parser.append("")
        else:
            line = re.sub("|".join(char_list), "", line.text)
            line = tokenizer(line)
            matches = quantity_phrasematcher(line)
            if len(matches) > 0:
                for match_id, start, end in matches:
                    span = line[start:end]
                    elements.append(span.text.lower())
                try:
                  quantity_parser.append(float(quantities["{}".format(elements[0])]))
                except:
                  quantity_parser.append("")
            else:
              matches = quantity_matcher(line)
              if len(matches) > 0:
                  for match_id, start, end in matches:
                      span = line[start:end]
                      elements.append(span.text)
                  try:
                    quantity_parser.append(float(elements[0]))
                  except:
                    quantity_parser.append("")
              else:
                  quantity_parser.append("")

  data['quantity_match'] = quantity_parser


def match_unit(data, nlp, doc, tokenizer, units):
  measurement_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  measurement_patterns = list(nlp.tokenizer.pipe(list(units)))
  measurement_matcher.add("MEASUREMENT_PATTERN", None, *measurement_patterns)

  measurement_parser = []

  for i in range(len(doc)):
    elements = []
    # line = data['ingredients'][i].replace(data['food_match'][i],'')
    line = data['ingredients'][i]
    line = tokenizer(re.sub('[0-9]', ' ', line))
    matches = measurement_matcher(line)
    if len(matches) > 0:
        for match_id, start, end in matches:
            span = line[start:end]
            elements.append(span.text.lower())
        try:
          # conversion = [unit for unit, item in units_dict.items() if elements[0] in item]
          measurement_parser.append(elements[0])
        except:
          measurement_parser.append("")
    else:
      text_blob_object = TextBlob(line.text)
      singular_line = ' '.join(text_blob_object.words.singularize())
      matches = measurement_matcher(tokenizer(singular_line))
      if len(matches) > 0:
          for match_id, start, end in matches:
              span = tokenizer(singular_line)[start:end]
              elements.append(span.text.lower())
          try:
            # conversion = [unit for unit, item in units_dict.items() if elements[0] in item]
            measurement_parser.append(elements[0])
          except:
            measurement_parser.append("")
      else:
          plural_line = ' '.join(text_blob_object.words.pluralize())
          matches = measurement_matcher(tokenizer(plural_line))
          if len(matches) > 0:
              for match_id, start, end in matches:
                  span = tokenizer(plural_line)[start:end]
                  elements.append(span.text.lower())
              try:
                # conversion = [unit for unit, item in units_dict.items() if elements[0] in item]
                measurement_parser.append(elements[0])
              except:
                measurement_parser.append("")
          else:
            ratios = process.extractOne(line.text.lower(), units)
            if len(ratios) > 0 and ratios[1] > 88:
              try:
                measurement_parser.append(ratios[0])
              except:
                measurement_parser.append("")
            else:
                 measurement_parser.append("")

  data['unit_match'] = measurement_parser


def match_food(data, nlp, doc, tokenizer, foods):
  matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  patterns = list(nlp.tokenizer.pipe(foods))
  matcher.add("FOOD_PATTERN", None, *patterns)

  food_parser = []
  for line in doc:
    matches = matcher(line)
    elements = []
    if len(matches) > 0:
      for match_id, start, end in matches:
          span = line[start:end]
          elements.append(span.text)
      try:
        food_parser.append(max(elements, key=len).lower())
      except:
        food_parser.append("Not found")
    else:
      text_blob_object = TextBlob(line.text)
      singular_line = ' '.join(text_blob_object.words.singularize())
      matches = matcher(tokenizer(singular_line))
      if len(matches) > 0:
        for match_id, start, end in matches:
            span = tokenizer(singular_line)[start:end]
            elements.append(span.text)
        try:
          food_parser.append(max(elements, key=len).lower())
        except:
          food_parser.append("Not found")
      else:
        plural_line = ' '.join(text_blob_object.words.pluralize())
        matches = matcher(tokenizer(plural_line))
        if len(matches) > 0:
          for match_id, start, end in matches:
              span = tokenizer(plural_line)[start:end]
              elements.append(span.text)
          try:
            food_parser.append(max(elements, key=len).lower())
          except:
            food_parser.append("Not found")
        else:
          food_parser.append("Not found")
          # ratios = process.extractOne(line.text.lower(), foods)
          # if len(ratios) > 0 and ratios[1] > 89:
          #   try:
          #     food_parser.append(ratios[0])
          #   except:
          #     food_parser.append("Not found")
          # else:
          #   food_parser.append("Not found")

  data['food_match'] = food_parser


