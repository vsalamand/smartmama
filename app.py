from flask import Flask, url_for, request, jsonify, render_template, make_response
import requests
import json
import pdb
import os
from matcher import match

app = Flask(__name__)


@app.route("/")
def index():
  return "hello world of mama intelligence and genius !"



# @app.route('/api/v1/parse/recipe', methods=['GET'])
# def recipe():
#   if 'id' in request.args:
#       id = int(request.args['id'])
#   else:
#       return "Error: No id field provided. Please specify an id."
#   data = requests.get('http://localhost:3000/api/v1/get_recipe?id={}'.format(id)).content
#   recipe = json.loads(data)
#   results = match(recipe).to_dict(orient='records')
#   return make_response(jsonify(results), 201)



if __name__ == '__main__':
  port = int(os.environ.get("PORT", 5000))
  app.run(host='0.0.0.0', port=port)
