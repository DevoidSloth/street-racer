// Every file in ./maps is a map: { meta, createMap({renderer, loadGLB, uniforms, base, data}) }
const mods = import.meta.glob('./maps/*.js', { eager: true });
export const MAPS = Object.values(mods).filter(m => m.meta && m.createMap).sort((a, b) => a.meta.order-b.meta.order);
export const mapById = id => MAPS.find(m => m.meta.id === id) ?? MAPS.find(m => m.meta.id === 'shinko');
