/** Where the game is served from: '/' by default, '/racer/' when built with --base=/racer/. Node (tests) gets '/'. */
export const ROOT_URL = import.meta.env?.BASE_URL ?? '/';
