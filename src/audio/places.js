// Which air, echo and road a map gets. A map can say so itself: env.sound = {place}. Otherwise it is read from its words and weather.
const PLACE = [['snow', /snow|yuki|frost|winter|alpine|glacier|fjord|雪/], ['desert', /desert|dune|canyon|mesa|sahara|oasis|砂/], ['forest', /forest|wood|dawn|river|maple|autumn|bamboo|valley|sakura|blossom|temple|touge|onsen|cedar|pass\b|森|峠|京/], ['mountain', /mountain|ridge|summit|hairpin|col\b/], ['coast', /coast|sea|harbou?r|bay|island|riviera|amalf|cliff|beach|port\b|mediterr|costa|海|湾/], ['city', /city|neon|street|downtown|loop|tower/]];
export function placeOf(id, env = {}, meta = {}) {
  const S = env.sound || meta.sound || {}, w = `${id} ${meta.name || ''} ${meta.jp || ''} ${meta.place || ''}`.toLowerCase(); let place = S.place;
  if (!place) { const hit = PLACE.find(p => p[1].test(w))?.[0]; place = env.snow > .25 ? 'snow' : env.rain > .4 && (!hit || hit === 'coast') ? 'city' : hit || (env.sun?.intensity > 2 ? 'coast' : 'city'); }
  return { place, night: !(env.sun?.intensity > 1), wet: env.wet ?? 0, snow: env.snow ?? 0, rain: env.rain ?? 0 };
}
