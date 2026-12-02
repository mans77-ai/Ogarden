import React from 'react';
import { Line } from 'react-chartjs-2';

import Card from 'react-bootstrap/Card';


export default function ChartCard({ log }) {

  const temperature = [];
  log.map(l => temperature.push(l.ave_temperature));

  const water = [];
  log.map(l => water.push(l.water_amount));

  const dates = [];
  log.map(l => dates.push(new Date(l.isodatetime)));

  const days_ago = [];
  dates.map(d => days_ago.push((Date.now() - d) / 1000 / 60 / 60 / 24));

  const days_ago_fixed = [];
  days_ago.map(d => days_ago_fixed.push(Number.parseFloat(d).toPrecision(3)));

  const maxDays = days_ago_fixed.length > 0 ? Math.round(Math.max(...days_ago_fixed)) : 0;

  const data = {
    labels: days_ago_fixed,
    datasets: [
      {
        label: 'Température prévue',
        data: temperature,
        borderColor: '#ff8a00',
        yAxisID: 'yAxisTemp',
      },
      {
        label: "Eau appliquée",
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
    <div style={{ 'marginTop': '0.7rem' }}>
      <Card>
        <Card.Body>
          <Card.Title>
            <span>{maxDays} derniers jours</span>
          </Card.Title>
          <Card.Text>
            <Line data={data} options={options} />
          </Card.Text>
        </Card.Body>
      </Card>
    </div>
  );
}
