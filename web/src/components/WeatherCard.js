import React from 'react';

import Container from 'react-bootstrap/Container';
import Row from 'react-bootstrap/Row';
import Col from 'react-bootstrap/Col';
import Card from 'react-bootstrap/Card';


export default function WeatherCard({ data }) {

  const d = {};

  d.date = new Date(data.isodatetime);
  const format = { dateStyle: 'full', timeStyle: 'short' };

  d.ave_temperature = Number(data.ave_temperature).toFixed(1);
  d.ave_probability_of_precipitation = Math.round(
    data.ave_probability_of_precipitation
  );
  d.total_precipitation = Number(data.total_precipitation).toFixed(1);
  d.ave_relative_humidity = Math.round(data.ave_relative_humidity);
  d.ave_sky_cover = Math.round(data.ave_sky_cover);
  d.ave_wind_gust = Number(data.ave_wind_gust).toFixed(1);
  d.ave_wind_speed = Number(data.ave_wind_speed).toFixed(1);
  d.sensor_value = Math.round(data.sensor_value);
  d.valve_duration = Math.round(data.valve_duration);
  d.water_amount = Number(data.water_amount).toFixed(1);

  const measTitle = {
    'whiteSpace': 'noWrap',
  };

  const measValue = {
    'color': '#11844e',
    'fontWeight': 'bold',
    'whiteSpace': 'noWrap',
  };

  return (
    <div style={{ 'marginTop': '0.7rem' }}>
      <Card>
        <Card.Body>
          <Card.Title>
            {Intl.DateTimeFormat('fr-FR', format).format(d.date)}
          </Card.Title>
          <Card.Text as="div">
            <Container>
              <Row xs={1} sm={2} md={3} lg={4}>
                <Col>
                  <span style={measTitle}>Température </span>
                  <span style={measValue}>{d.ave_temperature}&deg;C</span>
                </Col>
                <Col>
                  <span style={measTitle}>Prob. de pluie </span>
                  <span style={measValue}>{d.ave_probability_of_precipitation}% </span>
                </Col>
                <Col>
                  <span style={measTitle}>Précipitations </span>
                  <span style={measValue}>{d.total_precipitation}mm</span>
                </Col>
                <Col>
                  <span style={measTitle}>Humidité relative </span>
                  <span style={measValue}>{d.ave_relative_humidity}% </span>
                </Col>
                <Col>
                  <span style={measTitle}>Couverture nuageuse </span>
                  <span style={measValue}>{d.ave_sky_cover}% </span>
                </Col>
                <Col>
                  <span style={measTitle}>Rafales de vent </span>
                  <span style={measValue}>{d.ave_wind_gust} km/h </span>
                </Col>
                <Col>
                  <span style={measTitle}>Vitesse du vent </span>
                  <span style={measValue}>{d.ave_wind_speed} km/h </span>
                </Col>
                <Col>
                  <span style={measTitle}>Humidité du sol </span>
                  <span style={measValue}>{d.sensor_value}% </span>
                </Col>
                <Col>
                  <span style={measTitle}>Durée de la vanne </span>
                  <span style={measValue}>{d.valve_duration}s </span>
                </Col>
                <Col>
                  <span style={measTitle}>Eau appliquée </span>
                  <span style={measValue}>{d.water_amount}mm </span>
                </Col>
              </Row>
            </Container>
          </Card.Text>
        </Card.Body>
      </Card>
    </div>
  );
}
