import React from 'react';
import { Line } from 'react-chartjs-2';

import Card from 'react-bootstrap/Card';


export default function ChartCard({ log }) {

  const temperature = log.map(l => l.ave_temperature);
  const water = log.map(l => l.water_amount);
  const dates = log.map(l => new Date(l.isodatetime));

  const timeFormatter = new Intl.DateTimeFormat('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
  const labels = dates.map(d => (Number.isNaN(d.getTime()) ? '' : timeFormatter.format(d)));

  const daysAgo = dates
    .map(d => (Date.now() - d.getTime()) / 1000 / 60 / 60 / 24)
    .filter(n => Number.isFinite(n) && n >= 0);

  const maxDays = daysAgo.length > 0 ? Math.max(1, Math.ceil(Math.max(...daysAgo))) : 0;

  const data = {
    labels,
    datasets: [
      {
        label: 'Température prévue',
        data: temperature,
        borderColor: '#ff8a00',
        yAxisID: 'yAxisTemp',
      },
      {
        label: 'Eau appliquée',
        data: water,
        borderColor: '#006cff',
        yAxisID: 'yAxisWater',
      },
    ],
  };

  const options = {
    scales: {
      yAxisTemp: {
        position: 'left',
        suggestedMax: 40,
        suggestedMin: 0,
        title: {
          display: true,
          text: 'Température prévue (°C)',
          color: '#ff8a00',
        },
      },
      yAxisWater: {
        position: 'right',
        suggestedMax: 10,
        suggestedMin: 0,
        title: {
          display: true,
          text: 'Eau appliquée (mm)',
          color: '#006cff',
        },
      },
    },
  };

  return (
    <div style={{ marginTop: '0.7rem' }}>
      <Card>
        <Card.Body>
          <Card.Title>
            <span>
              {log.length > 0
                ? `${maxDays} dernier${maxDays > 1 ? 's' : ''} jour${maxDays > 1 ? 's' : ''}`
                : 'Graphique météo & arrosage'}
            </span>
          </Card.Title>
          <Card.Text as="div">
            {log.length === 0 ? (
              <p className="text-muted mb-0">
                Aucune donnée enregistrée pour le moment. Lancez une évaluation d'arrosage pour afficher la courbe.
              </p>
            ) : (
              <Line data={data} options={options} />
            )}
          </Card.Text>
        </Card.Body>
      </Card>
    </div>
  );
}
