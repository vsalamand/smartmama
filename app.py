from flask import Flask, url_for, request, jsonify, render_template, make_response
import requests
import json
import pdb
import os
from matcher import match
from parser import parse
from scraper import scrape_recipe
from gensim.models import Word2Vec
import pickle

app = Flask(__name__)


@app.route("/")
def index():
  return "hello world of mama intelligence and genius !"


@app.route('/api/v1/parse/items', methods=['GET'])
def items():
  if 'query' in request.args:
      queries = request.args.getlist('query')
  else:
      return "Error: No query field provided. Please specify a query."

  results = parse(queries).to_dict(orient='records')
  return make_response(jsonify(results), 201)

@app.route('/api/v1/parse/recipe', methods=['GET'])
def recipe():
  if 'id' in request.args:
      id = int(request.args['id'])
  else:
      return "Error: No id field provided. Please specify an id."
  data = requests.get('https://www.clubmama.co/api/v1/get_recipe?id={}'.format(id)).content
  # data = requests.get('http://localhost:3000/api/v1/get_recipe?id={}'.format(id)).content
  recipe = json.loads(data)
  results = match(recipe).to_dict(orient='records')
  return make_response(jsonify(results), 201)



@app.route('/api/v1/predict', methods=['GET'])
def predict():
  if 'item' in request.args:
      items = request.args.getlist('item')
  else:
      return make_response(jsonify("Error: No items provided. Please specify one or more items."), 201)

  w2v_model = pickle.load(open("model.pkl","rb"))

  # filter items not in vocab to prevent KeyError not in vocabulary
  items = list(filter(lambda x: x in w2v_model.wv.vocab, items))

  try:
      data = w2v_model.wv.most_similar(positive=items, topn=30, restrict_vocab=None, indexer=None)
      del w2v_model
  except ValueError:
      del w2v_model
      return make_response(jsonify("Error: Item not in vocabulary"), 201)

  suggested_foods = []
  for foods in data:
      food = {
          "name": foods[0],
          "score": foods[1]
      }
      suggested_foods.append(food)

  return make_response(jsonify(suggested_foods), 201)


@app.route('/api/v1/scrape', methods=['GET'])
def scrape():
  if 'link' in request.args:
      link = request.args['link']
  else:
      return "Error: No link field provided. Please specify a link."
  try:
    results = scrape_recipe(link).to_dict(orient='records')
    return make_response(jsonify(results), 201)
     # json_response = json.dumps(results)
  except:
    return make_response(jsonify("Website is not supported."), 201)


if __name__ == '__main__':
  app.run(debug=True)
