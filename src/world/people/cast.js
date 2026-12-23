import { grip } from './rig.js';
// Who walks where, in what colours, carrying what. Colours are sRGB hex; everything else follows from the models.
const C = s => s.split(' ').map(x => '#'+x);
const DARK = C('17191f 23262e 2b2f3a 3a3d45 1d2433 2e2723 40352c'), DENIM = C('2c3c57 3b4f70 53688a 1f2a3e 6b7f9c'), SOFT = C('d9d3c5 c8bfae a99c86 8e8474 b8b2a4 e6e1d6'), SHOE = C('1a1614 2c1d14 4a3020 101114 5a4632'), SNEAK = C('e8e6e1 d5d3ce 2a2c31 8d9299 b9443c 3e5f86'), LINEN = C('f0ebe0 e4dccb dfe6ea c9d6df f2e3cf d8dccb e9d3c4'), SHIRT = C('eef1f5 dfe7f1 cfd9e6 f3ece4 e6e9ea b9c7d8'), BRIGHT = C('b23a3a d98032 e0b13c 3f7d5a 2f6f94 7a4a86 c35a74 4a8f98'), MUTED = C('7a3f3a 8a6a3c 5d6b4a 3f5b63 4c4a68 7c5a68 6a5a4c 456074'), WOOL = C('8c3b34 34516b 2f5a4a c79a4a 6b4a60 d8d0c0 3a3f49 a65f3a');
const COAT = C('b59d74 2d3340 565a4e 8a7a62 1e2027 6f6a60 94866e 5c3f36 7b8894'), TECH = C('c2542f 2f6f8c 4e6b45 d0a02e 34435e 7d3340 5d6a72 2b8074 a8553f 3b3e46'), PALE = C('f4efe4 e8d8c4 d9e2ea cfd8c6 f0d9cf e4dff0 f5e6bd'), KIMONO = C('26324f 3c4a5e 4d5a4c 5a3f4c 6b5a48 2f3a3a 7a6a72'), YUKATA = C('f3ede2 e6ddf0 d7e4ee f4dcd8 dfe8d6 e9e4c8 f0d2c4'), OBI = C('8a2f3a c79a3a 2f4a6e 3f6a55 6b4a7a d8c7a0 b8583a'), HAORI = C('4a4038 2d3444 5d4a50 3b4a42 6e5f4c 37323c'), DENIMS = DENIM, KHAKI = C('8b7c62 5e5a4a 6f6656 3f4438 9c8f78 4a4e57 2e3036');
/** outfit -> colours of each surface, what may be carried or worn with it, how often a hat, and (rarely) which faces only */
export const OUTFITS = {
  trench: { outer: COAT, top: SHIRT, bottom: DARK, shoes: SHOE, gear: 'briefcase shut phone umb' },
  blazer: { outer: C('262a35 3b3f48 7d766a 55434a 2f3d4a a39684'), top: SHIRT, bottom: C('1e2129 2b2d33 50463f 3c4250'), shoes: SHOE, gear: 'handbag tote phone umb cross' },
  suit: { outer: C('1f2430 2f333c 3a3632 252b3a 4a4d55'), top: SHIRT, bottom: C('1f2430 2f333c 3a3632 252b3a'), accent: C('6d2230 2a4a78 3f5a48 7a6234 4b3a66'), shoes: SHOE, gear: 'briefcase shut phone umb' },
  raincoat: { outer: C('e2b530 c23a34 3f7f92 e8e3d8 6f8f6a d98ba0 34508a'), top: SHIRT, bottom: DENIM, shoes: C('2a2d33 7a2a30 2f4a5e d8c36a'), gear: 'tote cross umb phone' },
  hoodie: { outer: C('6b6f78 23262d 7c3436 3c5a4c c4bba8 45506e a8743a'), bottom: DENIM.concat(DARK), shoes: SNEAK, gear: 'backpack phone headphones cap beanie umb', hat: .35 },
  longcoat: { outer: C('b09a80 3a3c44 7a4a44 5a6a74 c9beac 2c2a30'), top: C('e6dccb 3a3a42 a3603c 6a7a86 8a8f7a'), bottom: DARK, shoes: SHOE, gear: 'handbag tote umb phone scarf' },
  bomber: { outer: C('3c4a3a 24262e 8a5a6a 6a4a8a b8b2a8 a34a34'), top: C('f0ece4 23252b c8a0a8 8a9ab8'), bottom: C('b0423c 5a6a86 8a8478 4a6a56'), shoes: SHOE, gear: 'headphones phone cross backpack umb shopper cap', hat: .2 },
  cook: { top: C('e9e6de 23262e 5a6a7c 7a3a34'), bottom: DARK, accent: C('28344e 6a2a2a 2c2c30 3f5444 b8a888'), shoes: C('1c1c1f 33302c'), gear: 'umb shopper', walk: .5 },
  cardigan: { outer: C('7a5a44 4a5a52 5a4a5e 8a7f6a 3f4a62 6e3f3a'), top: C('dfe3e6 e8dfd0 cfd6cf'), bottom: C('4a4640 5a564c 33363e 6a5f50'), shoes: SHOE, gear: 'stick umb shopper cap', hat: .3 },
  linen: { top: LINEN, bottom: C('cdbfa4 8b9bab 5a6a7c 3e4654 b5a589 7d7463'), shoes: C('8a6242 5b3d28 c4b59c 30343c'), gear: 'panama shades camera backpack' },
  sundress: { bottom: C('fbf4ea f4d9c6 dbe8ee f6e8b8 e9d5e4 cfe3d4 f3c9b4'), shoes: C('a87850 7a4f32 d7c3a2 b0503c'), gear: 'sunhat shades handbag basket phone' },
  polo: { top: C('f2efe6 2f4a6e a8443c 5a7a5e d8b04a 7a8a9a e6b8a4'), bottom: C('c9b896 3a4456 8a7a60 a8a49a 5c6470'), shoes: C('6a4630 d8d2c4 2f3a4c'), gear: 'shades camera phone cap crossbag', hat: .25 },
  shorts: { top: C('f6f2ea e8e2d2 dfe8f0 f2dcd0'), bottom: C('b8a888 4a5c78 7a7464 9a5a44 c8c0ae'), shoes: SNEAK, gear: 'backpack cap camera shades phone', hat: .4 },
  blouse: { top: C('fbf7ee d8604a 5a8fb0 f0c858 e8d0d8 6a8a6a'), bottom: C('f0eadc d8c8a8 3f5068 8a9a86 b8765a'), shoes: C('a87850 e0d2b8 3a3230'), gear: 'sunhat shades handbag tote phone' },
  grandma: { outer: C('6a4a5a 3f5a66 8a7a5a 5a5a6a 8a4a44 a8a090'), top: C('f0eae0 e0d8e0'), bottom: C('d8d0c8 8a8aa0 6a7a7a a89a90'), shoes: SHOE, gear: 'basket handbag stick shut scarf', hat: .3 },
  nonno: { outer: C('4a4038 5a5648 3a4048 6a5a44'), top: C('f4f0e6 e6ecf0'), bottom: C('6a604e 4a4a48 8a7e68 3f4650'), shoes: SHOE, gear: 'cap stick panama', hat: .75 },
  waiter: { top: C('fbfaf6 f2efe8'), bottom: C('1c1d21 2a2826'), accent: C('1f2024 5a1f28 e8e4da 2f4438'), shoes: C('141416'), gear: '', walk: .5 },
  maxi: { top: C('fbf6ec 2a2c33 e0b89a 8aa8b8 c85a4a'), bottom: C('c8573f 3f6a7a d8a84a 6a7f58 f0e2cc 8a5a7a'), shoes: C('a87850 7a4f32 d7c3a2'), gear: 'sunhat shades tote basket phone' },
  shirtdress: { top: C('fbf8f0 dce8f2 f8e6dc e6f0e0'), accent: C('7a4a30 2f4a6a b8503c c8a870'), shoes: SNEAK, gear: 'shades crossbag cross camera tote sunhat', hat: .35 },
  yukata_m: { outer: KIMONO, top: HAORI, accent: OBI, gear: 'shut phone cup', heads: 1 },
  yukata_f: { outer: YUKATA, accent: OBI, gear: 'handbag phone lantern camera', heads: 1 },
  okami: { outer: C('8a93a4 a88a94 9a9a7c 7c8a8a b09a7c'), top: C('5a4a5c 3f4a5a 6a4a44 4a5a4c'), accent: OBI, gear: 'lantern shopper', heads: 2, walk: .6 },
  yukata_e: { outer: C('2f3f60 3f5a5c 4a4a5a 6a6456'), accent: OBI, gear: 'stick shut', heads: 1 },
  happi: { outer: C('2a3c66 7a2a2c 2f5a4c 3a3a44'), top: C('f0ece2 d8d4ca'), bottom: C('23262e 2c3444 3a3632'), accent: C('e8e2d2 c79a3a 8a2f3a'), gear: 'lantern shopper', heads: 2, walk: .7 },
  hiker: { outer: TECH, bottom: KHAKI, shoes: C('5a4632 3a3a3e 6a5a48 4a3a30'), gear: 'backpack stick cap bucket beanie camera scarf', hat: .7, pack: .85 },
  fleece: { outer: TECH.concat(C('d8c8b8 8a6a8a e0d8cc')), bottom: C('23252c 3a3f4a 4a3a4a 2f4048'), shoes: C('6a5a48 4a4e58 7a4a44'), gear: 'backpack camera beanie bobble phone scarf bucket cup', hat: .6, pack: .6 },
  traveller: { outer: C('6a5a40 4a5244 3a4252 7a4f34 57504a'), top: WOOL, bottom: KHAKI, shoes: SHOE, gear: 'camera suitcase cap scarf crossbag cup', hat: .4 },
  parka: { outer: C('3f4a3a 23304a 6a5a44 8a3a30 4a4e56 2f5a66 b8862f'), bottom: DENIM.concat(DARK), shoes: SHOE, gear: 'beanie bobble scarf backpack phone cup', hat: .75 },
  downcoat: { outer: C('22252d d8d0c2 7a2f3a 4a6a7a 6a4a6a b89a4a 3f5a4a'), bottom: DARK, shoes: SHOE, gear: 'bobble beanie scarf handbag shopper phone cup', hat: .7 },
  peacoat: { outer: C('1f2838 2c2c30 4a4238 5a5f66 5a2f2c'), top: WOOL, bottom: DARK.concat(DENIM), shoes: SHOE, gear: 'scarf beanie cap briefcase phone', hat: .6 },
  woolcoat: { outer: C('b08a5a 5a6a78 8a3f3c c8c0b0 3a3c44 6a7a5a'), top: WOOL, bottom: DARK, shoes: SHOE, gear: 'scarf bobble beanie handbag tote phone cup', hat: .5 },
  sweater: { top: C('7a2c2c 2c3c56 4a5a4c 6a6e76 a8743a'), bottom: DENIM.concat(KHAKI), shoes: SHOE, gear: 'beanie bobble scarf cup backpack', hat: .7 },
  eldercoat: { outer: C('5a3f4a 3f4a5e 6a5a4a 4a5a52 7a7068'), bottom: C('3a3a40 4a4048 55504a'), shoes: SHOE, gear: 'scarf beanie handbag stick basket', hat: .75 },
  skijacket: { outer: C('c8432f 2f7a9a e0b03a 5a4a9a 2c3a4a 3f8a6a e6e2da'), bottom: C('22252d 4a5260 6a3f4a c8c0b0'), shoes: C('3a3a3e 6a5a48 d8d2c4'), gear: 'bobble beanie backpack phone cup scarf', hat: .8 },
};
/** faces usual in each place; everyone else turns up as a visitor */
export const LOCAL = { shinko: 'aoi ren yuki kenji haru mei takeshi fumiko shoji naomi', amalfa: 'luca sofia marco giulia nonna aldo omar priya zola jonas', akagane: 'aoi ren yuki kenji haru mei takeshi fumiko shoji naomi', nordhavn: 'erik ingrid freja lars astrid olav amara kwame jonas nonna aldo' };
export const MAPS = { shinko: { n: 130, umbrella: .72, walk: .74 }, amalfa: { n: 105, umbrella: 0, walk: .62 }, akagane: { n: 70, umbrella: .06, walk: .6 }, nordhavn: { n: 95, umbrella: 0, walk: .66 } };
export const UMB = C('1b1d22 23304a 7a2230 2f5a4c d9d6cc e0b240 c7486a 3f7fae 6d5a94 e27a3a 8fa9b8 4a4038'), BAG = C('5a3a26 1d1e22 8c6a45 b5503c 38506b 6d7a52 d2c2a2 7a4d62 c99a3c'), KNIT = WOOL, ACC = BRIGHT, MUTE = MUTED;
export const WALKS = { m: ['w_02_01', 'w_07_01', 'w_08_01', 'w_12_01', 'w_16_15', 'w_35_01', 'w_38_01', 'w_39_01', 'w_82_12', 'w_104_02', 'w_05_01'], f: ['w_06_01', 'w_07_12', 'w_08_03', 'w_32_01', 'w_37_01', 'w_43_01', 'w_49_01', 'w_82_13', 'w_07_01', 'w_39_01'], old: ['w_old', 'w_behind', 'w_small'] };
export const IDLES = { bag: ['i_neutral', 'i_bus2', 'i_lookup'], alone: ['i_neutral', 'i_bus1', 'i_bus2', 'i_pocket', 'i_folded', 'i_behind', 'i_lookup'], talk: ['i_talk1', 'i_talk2', 'i_palm', 'i_folded', 'i_pocket', 'i_bus2', 'i_laugh', 'i_akimbo', 'i_direct'], cheer: ['i_elated', 'i_waving', 'i_happy'], old: ['i_old', 'i_behind', 'i_bus1'] };
const UM = grip([-.45, .10, .9], [0, 1, .05], 1.35), PH = grip([-.45, .78, .5], [.55, .35, -.1], .35), CA = grip([-.75, .3, .55], [.1, .9, .3], .7), CU = grip([-.6, .05, .8], [0, 1, 0], 1.0);
export const HOLDS = { umbL: [{ side: 1, p: [.13, .06, .27], ...UM }], umbR: [{ side: -1, p: [.13, .06, .27], ...UM }], phone: [{ side: -1, p: [.10, .04, .33], ...PH }], photo: [{ side: -1, p: [.10, .30, .30], ...CA }, { side: 1, p: [.10, .28, .32], ...CA }], cup: [{ side: -1, p: [.10, .02, .30], ...CU }] };
