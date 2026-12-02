# Automatisation d'arrosage avec Raspberry Pi 3 (Ogarden)

## Présentation
Ogarden est une application simple pour automatiser l'arrosage d'un jardin avec un Raspberry Pi 3.

Elle combine :
- Les prévisions météo en ligne via **Open-Meteo** (configuré par défaut pour **Dakar, Sénégal**)
- La détection de seuil d'humidité du sol via un capteur numérique (`VCC`, `GND`, `DO`) sur **GPIO 4**

Si le capteur détecte un sol sec sous le seuil et que les prévisions météo confirment le besoin en eau, un **relais unique** sur **GPIO 17** ouvre l'électrovanne pendant la durée calculée.

---

## Câblage matériel (Raspberry Pi 3)

| Composant | Broche du module | Broche Raspberry Pi 3 |
| :--- | :--- | :--- |
| **Capteur d'humidité du sol** | `VCC` | **Broche 1** (`3.3V`) |
| **Capteur d'humidité du sol** | `GND` | **Broche 9** (`GND`) |
| **Capteur d'humidité du sol** | `DO` | **Broche 7** (`GPIO 4`) |
| **Relais (1 canal)** | `VCC` | **Broche 2** ou **4** (`5V`) |
| **Relais (1 canal)** | `GND` | **Broche 6** (`GND`) |
| **Relais (1 canal)** | `Signal` | **Broche 11** (`GPIO 17`) |

---

## Configuration (`.env`)

Créez ou modifiez le fichier `.env` à la racine du projet :

```env
USER_AGENT="OgardenDakar/1.0"
LATITUDE=14.7167
LONGITUDE=-17.4677
LOG=log.db

# GPIO (numérotation BCM)
SOIL_SENSOR_PIN=4
SOIL_DRY_WHEN_HIGH=true
RELAY_PIN=17
RELAY_ACTIVE_HIGH=false
```

---

## Installation sur Raspberry Pi 3

### 1. Application Python
```bash
sudo apt update && sudo apt install -y python3-pip python3-venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Tester les modules individuellement :
- `python soil_moisture_sensor.py` (lecture du capteur sur GPIO 4)
- `python weather.py` (prévisions météo Dakar)
- `python valve.py` (test d'ouverture/fermeture du relais sur GPIO 17)
- `python app.py` (cycle complet météo + capteur + arrosage)

### 2. Lancer l'API Web Flask (Port `5000`)
```bash
source venv/bin/activate
cd web/api
../../venv/bin/flask run --host=0.0.0.0 --no-debugger
```

### 3. Routes de l'API disponibles
Accessible sur `http://<IP_DU_RPI>:5000` :
- `GET /api/time` : vérifie que le serveur répond
- `GET /api/sensor` : lit l'état actuel du capteur GPIO 4 (`sensor_value`, `is_dry`, `raw`, `pin`)
- `GET /api/weather` : récupère les prévisions météo Open-Meteo pour Dakar
- `GET|POST /api/auto` (ou `/api/irrigate`) : évalue le capteur + l'API météo et ouvre le relais si nécessaire (`?dry_run=1` pour simuler sans ouvrir le relais)
- `GET /api/valve` : état actuel du relais (`isValveOn`)
- `GET /api/valve/on` et `GET /api/valve/off` : ouverture / fermeture manuelle du relais
- `GET /api/log` : historique des arrosages (`log.db`)

### 4. Interface Web React (Port `3000` en développement)
```bash
cd web
yarn install
yarn start
```
Pour compiler l'interface pour la production (`web/build`) :
```bash
cd web
yarn build
```
