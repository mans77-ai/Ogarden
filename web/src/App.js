import React, { useState, useEffect, useCallback } from 'react';
import 'bootstrap/dist/css/bootstrap.css';
import Container from 'react-bootstrap/Container';
import Card from 'react-bootstrap/Card';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';

import Navigation from './components/Navigation.js';
import Sensor from './components/Sensor.js';
import ChartCard from './components/ChartCard.js';
import WeatherCard from './components/WeatherCard.js';


export default function App() {
  const [log, setLog] = useState([]);
  const [isValveOn, setIsValveOn] = useState(false);
  const [sensorSimulated, setSensorSimulated] = useState(false);
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const loadLog = useCallback(() => {
    fetch('/api/log')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(data => {
        setLog(Object.values(data));
      })
      .catch(err => {
        console.error('Erreur chargement /api/log:', err);
        setErrorMsg("Impossible de joindre l'API (/api/log). Vérifiez que le serveur Flask tourne sur le port 5000.");
      });
  }, []);

  const refreshValve = useCallback(() => {
    fetch('/api/valve')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(data => {
        setIsValveOn(Boolean(data.isValveOn));
      })
      .catch(err => {
        console.error('Erreur lecture /api/valve:', err);
      });
  }, []);

  useEffect(() => {
    loadLog();
    refreshValve();
  }, [loadLog, refreshValve]);

  const runAutoEvaluation = (dryRun) => {
    setBusy(true);
    setErrorMsg(null);
    setStatusMsg(null);
    const url = dryRun ? '/api/auto?dry_run=1' : '/api/irrigate';
    const method = dryRun ? 'GET' : 'POST';

    fetch(url, { method })
      .then(async res => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.error || `HTTP ${res.status}`);
        }
        return data;
      })
      .then(data => {
        setIsValveOn(Boolean(data.isValveOn));
        if (!dryRun) {
          loadLog();
        }
        const etat = data.is_dry ? 'Sol sec' : 'Sol humide';
        const vanne = data.isValveOn
          ? `Vanne OUVERTE (${data.valve_duration}s)`
          : 'Vanne FERMÉE';
        setStatusMsg(
          `${dryRun ? '[Test à blanc] ' : ''}${etat} | Eau: ${data.water_amount}mm | ${vanne}`
        );
      })
      .catch(err => {
        console.error('Erreur évaluation auto:', err);
        setErrorMsg(`Échec de l'évaluation (/api/auto) : ${err.message}`);
      })
      .finally(() => {
        setBusy(false);
      });
  };

  const simulateSensor = (isDry) => {
    setErrorMsg(null);
    fetch('/api/sensor/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ is_dry: isDry }),
    })
      .then(async res => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        return data;
      })
      .then(data => {
        setIsValveOn(Boolean(data.isValveOn));
        setStatusMsg(
          `Simulation capteur : ${data.is_dry ? 'Sol sec' : "Sol humide (dans l'eau)"} | Vanne ${data.isValveOn ? 'OUVERTE' : 'FERMÉE'}`
        );
      })
      .catch(err => {
        setErrorMsg(`Erreur simulation capteur : ${err.message}`);
      });
  };

  const handleSensorUpdate = useCallback((data) => {
    setSensorSimulated(Boolean(data.simulated));
    refreshValve();
  }, [refreshValve]);

  return (
    <div>
      <Navigation
        isValveOn={isValveOn}
        onValveChange={setIsValveOn}
        onError={setErrorMsg}
      />
      <Container>
        {errorMsg && (
          <Alert variant="danger" style={{ marginTop: '0.7rem' }} dismissible onClose={() => setErrorMsg(null)}>
            {errorMsg}
          </Alert>
        )}
        {statusMsg && (
          <Alert variant="info" style={{ marginTop: '0.7rem' }} dismissible onClose={() => setStatusMsg(null)}>
            {statusMsg}
          </Alert>
        )}

        <Sensor onSensorUpdate={handleSensorUpdate} />

        <div style={{ marginTop: '0.7rem' }}>
          <Card>
            <Card.Body>
              <Card.Title>Contrôle et test d'arrosage</Card.Title>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
                <Button
                  variant="success"
                  disabled={busy}
                  onClick={() => runAutoEvaluation(false)}
                >
                  {busy ? 'Évaluation...' : 'Évaluer et arroser maintenant'}
                </Button>
                <Button
                  variant="outline-primary"
                  disabled={busy}
                  onClick={() => runAutoEvaluation(true)}
                >
                  Tester sans ouvrir la vanne
                </Button>
                {sensorSimulated && (
                  <>
                    <Button
                      variant="outline-warning"
                      disabled={busy}
                      onClick={() => simulateSensor(true)}
                    >
                      Simuler sol sec
                    </Button>
                    <Button
                      variant="outline-info"
                      disabled={busy}
                      onClick={() => simulateSensor(false)}
                    >
                      Simuler capteur dans l'eau
                    </Button>
                  </>
                )}
              </div>
            </Card.Body>
          </Card>
        </div>

        <ChartCard log={log} />
        <hr />
        <h2>Historique</h2>
        {log.length === 0 ? (
          <p className="text-muted">
            Aucun historique enregistré pour le moment. Cliquez sur « Évaluer et arroser maintenant » pour créer une première mesure.
          </p>
        ) : (
          log.slice(0).reverse().map(l => (
            <WeatherCard key={l.isodatetime} data={l} />
          ))
        )}
      </Container>
    </div>
  );
}
