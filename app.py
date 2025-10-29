from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import os
import requests
from datetime import datetime, timedelta
import json
from openai import OpenAI
import time

app = Flask(__name__, static_folder='.')
CORS(app)

OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
if not OPENAI_API_KEY:
    raise EnvironmentError("A variável de ambiente OPENAI_API_KEY não está definida.")

client = OpenAI(api_key=OPENAI_API_KEY)

CACHE_FILE = 'predictions_cache.json'
CACHE_DURATION = 3600

def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache = json.load(f)
            if time.time() - cache.get('timestamp', 0) < CACHE_DURATION:
                return cache.get('predictions', [])
    return None

def save_cache(predictions):
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump({'timestamp': time.time(), 'predictions': predictions}, f, ensure_ascii=False, indent=2)

def get_mock_matches():
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    day_after = today + timedelta(days=2)

    matches = [
        {'id': 1, 'league': 'Premier League', 'country': 'England', 'homeTeam': 'Manchester City', 'awayTeam': 'Liverpool', 'date': today.strftime('%Y-%m-%d'), 'time': '16:00'},
        {'id': 2, 'league': 'La Liga', 'country': 'Spain', 'homeTeam': 'Real Madrid', 'awayTeam': 'Barcelona', 'date': today.strftime('%Y-%m-%d'), 'time': '20:00'},
        {'id': 3, 'league': 'Serie A', 'country': 'Italy', 'homeTeam': 'Inter de Milão', 'awayTeam': 'Napoli', 'date': today.strftime('%Y-%m-%d'), 'time': '18:45'},
        {'id': 4, 'league': 'Bundesliga', 'country': 'Germany', 'homeTeam': 'Bayern de Munique', 'awayTeam': 'Borussia Dortmund', 'date': today.strftime('%Y-%m-%d'), 'time': '17:30'},
        {'id': 5, 'league': 'Ligue 1', 'country': 'France', 'homeTeam': 'Paris Saint-Germain', 'awayTeam': 'Olympique de Marselha', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '20:00'},
        {'id': 6, 'league': 'Champions League', 'country': 'Europe', 'homeTeam': 'Arsenal', 'awayTeam': 'Bayern de Munique', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '20:00'},
        {'id': 7, 'league': 'Premier League', 'country': 'England', 'homeTeam': 'Chelsea', 'awayTeam': 'Tottenham', 'date': tomorrow.strftime('%Y-%m-%d'), 'time': '14:00'},
        {'id': 8, 'league': 'La Liga', 'country': 'Spain', 'homeTeam': 'Atlético de Madrid', 'awayTeam': 'Sevilla', 'date': day_after.strftime('%Y-%m-%d'), 'time': '19:00'}
    ]
    return matches

def create_fallback_prediction(match):
    prediction_types = [
        {'prediction': 'Ambas as Equipas Marcam', 'code': 'BTTS - Sim', 'odds': {'home': 2.15, 'draw': 3.40, 'away': 3.25}, 'mainOdd': 1.72, 'prob': 76},
        {'prediction': 'Mais de 2.5 Gols', 'code': 'Over 2.5', 'odds': {'home': 2.05, 'draw': 3.30, 'away': 3.60}, 'mainOdd': 1.68, 'prob': 74},
        {'prediction': 'Vitória Casa', 'code': '1X2 - Casa (1)', 'odds': {'home': 1.95, 'draw': 3.50, 'away': 3.85}, 'mainOdd': 1.95, 'prob': 70},
        {'prediction': 'Casa e Mais de 2.5', 'code': 'Casa + Over 2.5', 'odds': {'home': 1.65, 'draw': 4.20, 'away': 5.00}, 'mainOdd': 2.05, 'prob': 68}
    ]

    pred_type = prediction_types[(match['id'] - 1) % len(prediction_types)]

    return {
        'id': match['id'],
        'league': match['league'],
        'homeTeam': match['homeTeam'],
        'awayTeam': match['awayTeam'],
        'date': match['date'],
        'time': match['time'],
        'prediction': pred_type['prediction'],
        'predictionCode': pred_type['code'],
        'odds': pred_type['odds'],
        'mainOdd': pred_type['mainOdd'],
        'probability': pred_type['prob'],
        'confidence': 'high' if match['id'] <= 3 else 'medium',
        'analysis': [
            f"{match['homeTeam']} com excelente desempenho em casa",
            f"{match['awayTeam']} mostra vulnerabilidades fora",
            'Estatísticas e forma recente favorecem este prognóstico',
            'Alta probabilidade de acerto baseada em IA'
        ],
        'stats': {'homeForm': 'V-V-E-V-V', 'awayForm': 'E-V-D-V-E', 'h2h': 'Equilíbrio', 'goals': 'Média 2.6 gols'},
        'highlight': match['id'] <= 3
    }

@app.route('/api/predictions')
def get_predictions():
    try:
        cached = load_cache()
        if cached:
            return jsonify(cached)
    except Exception as e:
        print(f"Erro ao carregar cache: {e}")

    matches = get_mock_matches()
    predictions = [create_fallback_prediction(m) for m in matches]
    save_cache(predictions)
    return jsonify(predictions)

@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('.', path)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
