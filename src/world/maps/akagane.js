import { ROOT_URL } from '../../base.js';
import { build } from '../akagane/index.js';
export const meta = { id: 'akagane', order: 2, name: 'Akagane Pass', jp: '銅峠', place: 'Onsen town below a copper-red mountain, first light', base: `${ROOT_URL}assets/maps/akagane/`, color: '#ff6a2a',
  env: { flat: false, wet: .40, wetCar: .35, rain: 0, snow: 0, fogColor: [.225, .325, .465], fogDensity: .0014, exposure: .80, sat: 1.0, headlights: .35, ambient: [.42, .50, .64], sun: { dir: [.865, .272, .422], color: [1, .70, .42], intensity: 4.6 }, hemi: ['#a9c0e6', '#6b4a38', 1.5],
    look: { skyA: [.40, .50, .68], skyB: [.20, .15, .12], insc: [1.05, .60, .31], glow: [5.2, 3.5, 2.0] } } };
export const createMap = build;
