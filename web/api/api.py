import os
import sys
import time
import random
import threading
from collections import OrderedDict
from flask import Flask, request

# Racine du projet
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

# Ajout du dossier racine au PYTHONPATH
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import load_config, build_components, evaluate_irrigation


config = load_config(os.path.join(PROJECT_ROOT, ".env"))

# Serveur Flask
app = Flask(__name__, static_folder="../build", static_url_path="/")

# Objets Ogarden (capteur GPIO 4, relais unique GPIO 17, météo Dakar Open-Meteo)
weather, sensor, irrigation, valve, log = build_components(config)

_valve_timer_lock = threading.Lock()
_valve_timer = None


def _cancel_valve_timer():
    global _valve_timer
    with _valve_timer_lock:
        if _valve_timer is not None:
            _valve_timer.cancel()
            _valve_timer = None


def _open_valve_for(duration):
    global _valve_timer
    _cancel_valve_timer()
    if duration <= 0:
        valve.off()
        return
    valve.on()
    with _valve_timer_lock:
        _valve_timer = threading.Timer(duration, valve.off)
        _valve_timer.daemon = True
        _valve_timer.start()


@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route('/api/time')
def api_time():
    return {'time': time.time()}


@app.route('/api/sensor')
def api_sensor():
    return sensor.status()


@app.route('/api/weather')
def api_weather():
    try:
        forecast = weather.fetch()
    except Exception as exc:
        return {'error': str(exc)}, 502
    return {
        'latitude': config['LATITUDE'],
        'longitude': config['LONGITUDE'],
        'forecast': forecast,
    }


@app.route('/api/auto', methods=['GET', 'POST'])
@app.route('/api/irrigate', methods=['GET', 'POST'])
def api_auto_irrigate():
    """Vérifie le seuil d'humidité (GPIO 4) + API météo ; ouvre le relais si besoin."""
    dry_run = str(request.args.get('dry_run', '')).lower() in ('1', 'true', 'yes', 'oui')
    try:
        results = evaluate_irrigation(weather, sensor, irrigation)
    except Exception as exc:
        return {'error': str(exc)}, 502

    if not dry_run:
        if results['should_open_valve']:
            _open_valve_for(results['valve_duration'])
        else:
            _cancel_valve_timer()
            valve.off()
        log.add(dict(results))

    return {
        **results,
        'dry_run': dry_run,
        'isValveOn': valve.status(),
    }


@app.route('/api/random')
def api_random():
    digits = int(request.args.get('round') or 2)
    return {'random': str(round(100 * random.random(), digits))}


@app.route('/api/log')
def api_log():
    """Renvoie l'historique au format JSON, limité par le paramètre limit
    (ex : http://localhost:5000/api/log?limit=50)
    """
    num = int(request.args.get('limit') or 60)
    lst = log.tail(num)

    od = OrderedDict()
    for d in lst:
        od[d['isodatetime']] = d

    return od


@app.route('/api/valve/on')
def api_valve_on():
    _cancel_valve_timer()
    valve.on()
    return {'isValveOn': valve.status()}


@app.route('/api/valve/off')
def api_valve_off():
    _cancel_valve_timer()
    valve.off()
    return {'isValveOn': valve.status()}


@app.route('/api/valve')
def api_valve_status():
    return {'isValveOn': valve.status()}
