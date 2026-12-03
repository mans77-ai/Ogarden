import React, { useState, useEffect } from 'react';

import logo from './logo.svg';

import Navbar from 'react-bootstrap/Navbar';
import Nav from 'react-bootstrap/Nav';
import Form from 'react-bootstrap/Form';
import Container from 'react-bootstrap/Container';

export default function Navigation({ isValveOn: controlledValveOn, onValveChange, onError }) {
  const [localValveOn, setLocalValveOn] = useState(false);
  const [pending, setPending] = useState(false);

  const isControlled = typeof controlledValveOn === 'boolean';
  const isValveOn = isControlled ? controlledValveOn : localValveOn;

  useEffect(() => {
    if (isControlled) return;
    fetch('/api/valve')
      .then(res => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(data => {
        setLocalValveOn(Boolean(data.isValveOn));
      })
      .catch(err => {
        console.error('Erreur lecture /api/valve:', err);
      });
  }, [isControlled]);

  const onSwitchAction = () => {
    if (pending) return;
    setPending(true);
    const cmd = !isValveOn ? 'on' : 'off';
    fetch('/api/valve/' + cmd, { method: 'POST' })
      .then(async res => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.error || `HTTP ${res.status}`);
        }
        return data;
      })
      .then(data => {
        const nextState = Boolean(data.isValveOn);
        if (onValveChange) {
          onValveChange(nextState);
        } else {
          setLocalValveOn(nextState);
        }
      })
      .catch(err => {
        console.error('Erreur commande vanne:', err);
        if (onError) {
          onError(`L'API de la vanne ne répond pas (/api/valve/${cmd}) : ${err.message}`);
        }
      })
      .finally(() => {
        setPending(false);
      });
  };

  return (
    <Navbar bg="light" expand="lg">
      <Container>
        <Navbar.Brand href="#home">
          <img
            src={logo}
            width="30"
            height="30"
            className="d-inline-block align-top"
            style={{ paddingRight: 10 }}
            alt=""
          />
          Ogarden
        </Navbar.Brand>
        <Navbar.Toggle aria-controls="basic-navbar-nav" />
        <Navbar.Collapse id="basic-navbar-nav">
          <Nav className="me-auto">
            <Navbar.Text>
              <Form>
                <Form.Check
                  id="switch-1"
                  type="switch"
                  label={isValveOn ? 'Vanne ouverte (test manuel)' : 'Contrôle de la vanne (fermée)'}
                  checked={isValveOn}
                  disabled={pending}
                  onChange={onSwitchAction}
                />
              </Form>
            </Navbar.Text>
          </Nav>
        </Navbar.Collapse>
      </Container>
    </Navbar>
  );
}
