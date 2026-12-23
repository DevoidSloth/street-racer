# Neon Drift
Drifting in the browser: four maps, 20 cars, races, time attack, free roam and multiplayer for up to 8. Three.js on WebGL2 with its own drift physics. Cars, towns and people are built by Blender scripts; music and many sounds are made from real recordings; the remaining engines are synthesised.

    npm install
    npm start          # builds, then serves the game and multiplayer on http://localhost:8787
    npm run dev        # Vite dev server on :5173 (multiplayer server on :8787)
    npm test

Friends on the same network can open `http://<your-ip>:8787` and join with the room code. To play over the internet, host the repo on any Node 22 machine (the `PORT` variable is respected).

## Maps
Shinko (rainy neon city), Porto Amalfa (Mediterranean coast at sunset), Akagane Pass (Japanese mountain pass in autumn), Nordlys (snowy old town under the aurora; folder name `nordhavn`).

## Controls
| Action | Keyboard | Gamepad |
|---|---|---|
| Steer, throttle, brake | WASD or arrows | Left stick, RT, LT |
| Handbrake | Space | A |
| Nitro | Shift | X |
| Change camera (includes the driver's seat) | C | Y |
| Look back | B | R3 |
| Replay (solo) | V | |
| Photo mode | P | |
| Reset to road | R | Back |
| Wash the car | G | |
| Horn | H | |
| Pause, chat | Esc, Enter | Start |

Settings has three handling levels (arcade, sport, pro) and picture quality.

## Rebuilding assets (Blender 5.3)
    blender/cars.sh [ids...]       # car bodies; --preview for quick look renders (SHOT=/dir)
    blender/people/build.sh        # people
Each car has a shape file (`blender/cage_<id>.py`) and an interior (`blender/cabin_<id>.py`). Shinko is in `blender/city`, the other maps in `blender/maps`. Music scores and their renderer are in `tools/music`. `tools/film.mjs` films the game frame by frame. Jobs that use the graphics chip can be run through `python3 tools/gpu.py <command>` so that they take turns.

## Layout
`src/render` picture pipeline, reflections, light. `src/car` car paint, dirt, cabins. `src/fx` smoke, spray, sparks, weather. `src/sim` physics, AI, scoring, race. `src/world` maps and people. `src/audio.js`, `src/audio` sound and music. `src/director.js` replays and opening shots. `src/net.js` and `server/` multiplayer. `src/ui` menus and HUD. Interfaces are in `CONTRACT.md`.

## Licences
Sources are listed on the credits screen and in the `CREDITS.md` files under `public/assets`.

## Hosting (vrep.org/racer)
The game files are on Vercel (project `street-racer`; `vrep` forwards `/racer` to it) and multiplayer runs on Cloudflare (`cloudflare/`, worker `neon-drift-net`).

    npx wrangler deploy -c cloudflare/wrangler.jsonc        # multiplayer server
    VITE_NET_URL=wss://neon-drift-net.topple.workers.dev/ws npx vite build --base=/racer/ --outDir site/racer
    cp vercel.site.json site/vercel.json && (cd site && npx vercel deploy --prod --project street-racer)
    node tools/net-check.mjs wss://neon-drift-net.topple.workers.dev/ws   # end-to-end check
