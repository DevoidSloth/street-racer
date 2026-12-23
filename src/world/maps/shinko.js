import { ROOT_URL } from '../../base.js';
import { createCity } from '../city.js';
const shots = [
  { name: 'Avenue', p: [-150, 1.2, 55], t: [40, 14, 40], fov: 32 }, { name: 'Harbour', p: [-60, 9, 300], t: [60, 16, 60], fov: 38 }, { name: 'Bend', p: [42, .8, -126], t: [109, 5, -229], fov: 34 },
  { name: 'Sign tower', p: [64.2, 1.1, 51.5], t: [-33, 40, 42], fov: 40 }, { name: 'Great wheel', p: [-9.6, 1.1, 210.8], t: [66, 26, 352], fov: 40 }, { name: 'Lattice tower', p: [213, 1.1, -296.4], t: [300, 80, -238], fov: 42 },
  { name: 'Golden stupa', p: [285.7, 1.1, 44.2], t: [277, 14, 130], fov: 38 }, { name: 'Danchi mural', p: [-207.6, 1.1, -312.6], t: [-262, 17, -266], fov: 40 }, { name: 'Pagoda', p: [-84.3, 1.1, 55], t: [-169, 13, 63], fov: 34 }, { name: 'Side street', p: [-198.3, 2.4, -9], t: [-172, 11, 60], fov: 38 }
];
export const meta = { id: 'shinko', order: 0, name: 'Shinko', jp: '新港', place: 'Rain-soaked megacity, 2 a.m.', shots, base: `${ROOT_URL}assets/city/`, json: 'city.json', color: '#ff2d87',
  env: { flat: true, wet: .85, wetCar: .9, rain: .75, snow: 0, fogColor: [.020, .024, .046], fogDensity: .0042, exposure: 1.45, sun: { dir: [38, 78, 26], color: '#9db4e8', intensity: .32 }, hemi: ['#26304e', '#0b0a10', .55], headlights: 1, sat: 1.12 } };
export const createMap = createCity;
