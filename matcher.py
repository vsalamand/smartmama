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


foods = pd.read_csv('food_export.csv')
foods = foods.name

measurements = ["gr.", "gr", "g", "g.", "gramme",
                "kg.", "kg", "kilogramme",
                "mg.", "mg", "miligramme",
                "ml.", "ml", "mililitre",
                "cl.", "cl", "centilitre",
                "l.", "l", "litre",
                "c. à soupe", "cuillère à soupe", "cs", "cas", "càs", "c. à table", "cuillère à table",
                "c. à café", "cuillère à café", "cc", "cac", "càc", "c. à thé", "cuillère à thé",
                "tasse", "bol", "verre", "filet", "zeste",
                "noisette", "noix", "pincée", "pointe", "poignée",
                "feuille", "branche", "gousse", "tranche", "cube",
                "boîte", "barquette", "pot", "bâtonnet", "boule", "rouleau"
]

quantities = ["½","1½", "⅓", "¼", "un demi", "une demi","un et demi","tiers", "quart","zero","deux","trois","quatre",
              "cinq", "six", "sept","huit","neuf","dix","onze","douze","treize","quatorze","quinze","seize","dix-sept",
              "dix-huit","dix-neuf","vingt","trente","quarante","cinquante","soixante","soixante-dix","quatre-vingt",
              "quatre-vingt-dix","dizaine","une dizaine","douzaine","une douzaine","demi-douzaine","une demi-douzaine","vingtaine","une vingtaine", "trentaine","quarantaine",
              "cinquantaine","centaine","une centaine", "cent", "un", "une"
              ]

char_list = [i for i in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZéèàâêïù▪️"]


def match(recipe):
  ingredients = recipe['ingredients'].split("\r\n")
  data = pd.DataFrame(ingredients, columns=['ingredients'])
  data['ingredients'] = data['ingredients'].str.replace("’","'")
  data['quantity_match'] = ""
  data['unit_match'] = ""
  data['food_match'] = ""

  nlp = spacy.load('fr')
  doc = list(nlp.pipe(data.ingredients))
  match_quantity(data, nlp, doc)
  match_unit(data, nlp, doc)
  match_food(data, nlp, doc)
  return data


def match_quantity(data, nlp, doc):
  quantity_phrasematcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  quantity_patterns = list(nlp.tokenizer.pipe(quantities))
  quantity_phrasematcher.add("MEASUREMENT_PATTERN", None, *quantity_patterns)
  tokenizer = Tokenizer(nlp.vocab)

  quantity_matcher = Matcher(nlp.vocab)
  quantity_pattern = [{"LIKE_NUM": True}]
  quantity_matcher.add("NUM_PATTERN", None, quantity_pattern)

  quantity_parser = []

  for line in doc:
    matches = quantity_phrasematcher(line)
    elements = []
    if len(matches) > 0:
        for match_id, start, end in matches:
            span = line[start:end]
            elements.append(span.text)
        quantity_parser.append(elements[0])
    else:
        matches = quantity_matcher(line)
        elements = []
        if len(matches) > 0:
            for match_id, start, end in matches:
                span = line[start:end]
                elements.append(span.text)
            quantity_parser.append(elements[0])
        else:
            strip_line = re.sub("|".join(char_list), "", line.text)
            matches = quantity_matcher(tokenizer(strip_line))
            elements = []
            if len(matches) > 0:
                for match_id, start, end in matches:
                    span = tokenizer(strip_line)[start:end]
                    elements.append(span.text)
                quantity_parser.append(elements[0])
            else:
                quantity_parser.append("")

  data['quantity_match'] = quantity_parser


def match_unit(data, nlp, doc):
  measurement_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  measurement_patterns = list(nlp.tokenizer.pipe(measurements))
  measurement_matcher.add("MEASUREMENT_PATTERN", None, *measurement_patterns)
  tokenizer = Tokenizer(nlp.vocab)

  measurement_parser = []

  for line in doc:
    line = tokenizer(re.sub('[0-9]', ' ', line.text))
    matches = measurement_matcher(line)
    elements = []
    if len(matches) > 0:
        for match_id, start, end in matches:
            span = line[start:end]
            elements.append(span.text)
        measurement_parser.append(elements[0].lower())
    else:
        text_blob_object = TextBlob(line.text)
        singular_line = ' '.join(text_blob_object.words.singularize())
        matches = measurement_matcher(tokenizer(singular_line))
        if len(matches) > 0:
            for match_id, start, end in matches:
                span = tokenizer(singular_line)[start:end]
                elements.append(span.text)
            measurement_parser.append(elements[0].lower())
        else:
            plural_line = ' '.join(text_blob_object.words.pluralize())
            matches = measurement_matcher(tokenizer(plural_line))
            if len(matches) > 0:
                for match_id, start, end in matches:
                    span = tokenizer(plural_line)[start:end]
                    elements.append(span.text)
                measurement_parser.append(elements[0].lower())
            else:
                 measurement_parser.append("")

  data['unit_match'] = measurement_parser


def match_food(data, nlp, doc):
  matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
  patterns = list(nlp.tokenizer.pipe(foods))
  matcher.add("FOOD_PATTERN", None, *patterns)
  tokenizer = Tokenizer(nlp.vocab)

  food_parser = []
  for line in doc:
    matches = matcher(line)
    elements = []
    if len(matches) > 0:
      for match_id, start, end in matches:
          span = line[start:end]
          elements.append(span.text)
      food_parser.append(max(elements, key=len).lower())
    else:
      text_blob_object = TextBlob(line.text)
      singular_line = ' '.join(text_blob_object.words.singularize())
      matches = matcher(tokenizer(singular_line))
      if len(matches) > 0:
        for match_id, start, end in matches:
            span = tokenizer(singular_line)[start:end]
            elements.append(span.text)
        food_parser.append(max(elements, key=len).lower())
      else:
        plural_line = ' '.join(text_blob_object.words.pluralize())
        matches = matcher(tokenizer(plural_line))
        if len(matches) > 0:
          for match_id, start, end in matches:
              span = tokenizer(plural_line)[start:end]
              elements.append(span.text)
          food_parser.append(max(elements, key=len).lower())
        else:
          ratios = process.extractOne(line.text.lower(), foods)
          if len(ratios) > 0:
            food_parser.append(ratios[0])
          else:
            food_parser.append("")

  data['food_match'] = food_parser


