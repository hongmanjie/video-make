const layouts = require('./cover-layouts.json');

function landscapeCoverSize(data) {
  const profile = data.landscapeProfile === undefined ? 'legacy-1146x716' : data.landscapeProfile;
  const size = Object.hasOwn(layouts.landscapeProfiles, profile) ? layouts.landscapeProfiles[profile] : null;
  if (!size) throw new Error(`Unknown landscape cover profile: ${profile}`);
  return {...size};
}

function bilibili43CoverSize() { return {...layouts.bilibili43}; }
function usesBilibiliDualCover(data) { return data.deliveryProfile === layouts.deliveryProfile; }
module.exports = {landscapeCoverSize, bilibili43CoverSize, usesBilibiliDualCover};
