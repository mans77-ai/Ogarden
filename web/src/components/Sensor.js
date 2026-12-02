import React, { useState, useEffect } from 'react';

import useInterval from '../hooks/useInterval.js';

import Card from 'react-bootstrap/Card';


export default function Sensor() {
  const [sensorData, setSensorData] = useState(null);

  function fetchSensor() {
    fetch('/api/sensor')
      .then(res => res.json())
      .then(data => {
        setSensorData(data);
      });
  }

  useInterval(() => {
    fetchSensor();
  }, 2000);

  useEffect(() => {
    fetchSensor();
  }, []);

  const label = sensorData
    ? `${sensorData.sensor_value}% (${sensorData.is_dry ? 'Sol sec' : 'Sol humide'})`
    : 'Chargement...';

  return (
    <div style={{ 'marginTop': '0.7rem' }}>
      <Card>
        <Card.Body>
          <Card.Title>Capteur d'humidité du sol</Card.Title>
          <Card.Text>
            État actuel : {label}
          </Card.Text>
        </Card.Body>
      </Card>
    </div>
  );
}
