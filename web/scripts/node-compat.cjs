'use strict';

const util = require('util');

// Évite l'avertissement DEP0060 (util._extend déprécié dans Node >= 22)
// utilisé par http-proxy / webpack-dev-server dans react-scripts 4.
if (typeof util._extend === 'function') {
  util._extend = function extend(origin, add) {
    if (!add || typeof add !== 'object') {
      return origin;
    }
    return Object.assign(origin, add);
  };
}
