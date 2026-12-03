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
if hasattr(app, "json"):
    app.json.sort_keys = False
else:
    app.config["JSON_SORT_KEYS"] = False

# Objets Ogarden (capteur GPIO 4, relais unique GPIO 17, météo Dakar Open-Meteo)
weather, sensor, irrigation, valve, log = build_components(config)

_valve_timer_lock = threading.Lock()
_valve_timer = None
_valve_stop_event = None


def _cancel_valve_timer():
    global _valve_timer, _valve_stop_event
    with _valve_timer_lock:
        if _valve_stop_event is not None:
            _valve_stop_event.set()
            _valve_stop_event = None
        if _valve_timer is not None:
            _valve_timer.cancel()
            _valve_timer = None


def _watch_moisture_during_watering(stop_event):
    """Coupe la vanne immédiatement si le capteur détecte de l'eau pendant l'arrosage auto."""
    while not stop_event.wait(0.5):
        sensor.measure()
        if not sensor.is_dry:
            _cancel_valve_timer()
            valve.off()
            break


def _open_valve_for(duration):
    global _valve_timer, _valve_stop_event
    _cancel_valve_timer()
    if duration <= 0:
        valve.off()
        return
    valve.on()
    stop_event = threading.Event()

    def _finish():
        _cancel_valve_timer()
        valve.off()

    with _valve_timer_lock:
        _valve_stop_event = stop_event
        _valve_timer = threading.Timer(duration, _finish)
        _valve_timer.daemon = True
        _valve_timer.start()

    watcher = threading.Thread(
        target=_watch_moisture_during_watering, args=(stop_event,), daemon=True
    )
    watcher.start()


@app.after_request
def add_cors_headers(response):
    response.headers.setdefault('Access-Control-Allow-Origin', '*')
    response.headers.setdefault('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
    response.headers.setdefault('Access-Control-Allow-Headers', 'Content-Type')
    return response


@app.route('/')
def index():
    index_path = os.path.join(app.static_folder or '', 'index.html')
    if os.path.isfile(index_path):
        return app.send_static_file('index.html')
    return {
        'status': 'ok',
        'message': 'API Ogarden opérationnelle (interface React non compilée dans web/build)',
        'endpoints': [
            '/api/time',
            '/api/sensor',
            '/api/weather',
            '/api/auto',
            '/api/irrigate',
            '/api/valve',
            '/api/valve/on',
            '/api/valve/off',
            '/api/log',
            '/api/random',
        ],
    }


@app.route('/api/time')
def api_time():
    return {'time': time.time()}


@app.route('/api/sensor')
def api_sensor():
    return sensor.status()


@app.route('/api/sensor/simulate', methods=['POST'])
def api_sensor_simulate():
    """Permet de simuler un sol sec ou humide (pour tests sans capteur physique)."""
    payload = request.get_json(silent=True) or {}
    val = payload.get('is_dry', request.args.get('is_dry'))

    if val is None or str(val).lower() in ('none', 'null', 'reset', ''):
        sensor.debug = None
    elif isinstance(val, bool):
        sensor.debug = val
    elif str(val).lower() in ('1', 'true', 'yes', 'oui', 'dry', 'sec'):
        sensor.debug = True
    elif str(val).lower() in ('0', 'false', 'no', 'non', 'wet', 'humide'):
        sensor.debug = False
    else:
        return {'error': 'Paramètre is_dry invalide'}, 400

    status = sensor.status()
    if not status['is_dry']:
        with _valve_timer_lock:
            auto_active = _valve_timer is not None
        if auto_active:
            _cancel_valve_timer()
            valve.off()
    return {**status, 'isValveOn': valve.status()}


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
    raw_digits = request.args.get('round')
    try:
        digits = int(raw_digits) if raw_digits is not None and raw_digits != '' else 2
    except ValueError:
        return {'error': 'Paramètre round invalide'}, 400
    return {'random': str(round(100 * random.random(), digits))}


@app.route('/api/log')
def api_log():
    """Renvoie l'historique au format JSON, limité par le paramètre limit
    (ex : http://localhost:5000/api/log?limit=50)
    """
    raw_limit = request.args.get('limit')
    try:
        num = int(raw_limit) if raw_limit is not None and raw_limit != '' else 60
    except ValueError:
        return {'error': 'Paramètre limit invalide'}, 400
    lst = log.tail(num)

    od = OrderedDict()
    for d in lst:
        od[d['isodatetime']] = d

    return od


@app.route('/api/valve/on', methods=['GET', 'POST'])
def api_valve_on():
    _cancel_valve_timer()
    valve.on()
    return {'isValveOn': valve.status()}


@app.route('/api/valve/off', methods=['GET', 'POST'])
def api_valve_off():
    _cancel_valve_timer()
    valve.off()
    return {'isValveOn': valve.status()}


@app.route('/api/valve')
def api_valve_status():
    return {'isValveOn': valve.status()}


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
