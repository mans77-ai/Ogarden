import React, { useState, useEffect, useCallback } from 'react';

import useInterval from '../hooks/useInterval.js';

import Card from 'react-bootstrap/Card';


export default function Sensor({ onSensorUpdate }) {
  const [sensorData, setSensorData] = useState(null);
  const [error, setError] = useState(null);

  const fetchSensor = useCallback(() => {
    fetch('/api/sensor')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(data => {
        setSensorData(data);
        setError(null);
        if (onSensorUpdate) {
          onSensorUpdate(data);
        }
      })
      .catch(err => {
        console.error('Erreur lecture /api/sensor:', err);
        setError('API capteur inaccessible');
      });
  }, [onSensorUpdate]);

  useInterval(() => {
    fetchSensor();
  }, 2000);

  useEffect(() => {
    fetchSensor();
  }, [fetchSensor]);

  const label = error
    ? error
    : sensorData
      ? `${sensorData.sensor_value}% — ${sensorData.is_dry ? 'Sol sec (arrosage requis)' : 'Sol humide (ok)'}`
      : 'Chargement...';

  return (
    <div style={{ marginTop: '0.7rem' }}>
      <Card>
        <Card.Body>
          <Card.Title>Capteur d'humidité du sol</Card.Title>
          <Card.Text as="div">
            <div><strong>État actuel :</strong> {label}</div>
            {sensorData && (
              <small className="text-muted">
                GPIO {sensorData.pin} | Signal brut : {sensorData.raw}
                {sensorData.simulated ? ' | Mode simulé (sans matériel GPIO)' : ' | Matériel RPi'}
              </small>
            )}
          </Card.Text>
        </Card.Body>
      </Card>
    </div>
  );
}
