# motionforge para Cabalab

motionforge (MIT, https://github.com/aykutucesai/motionforge) arma los videos de Reels/Shorts con escenas en código (HyperFrames + GSAP), QA y entrega. No se copia acá: cada corrida lo clona fresco.

## Setup en cada corrida (gratis, sin claves)

```bash
git clone --depth 1 https://github.com/aykutucesai/motionforge /tmp/motionforge
mkdir -p /tmp/mfwork && cd /tmp/mfwork && npm init -y >/dev/null
npm i -D hyperframes gsap @fontsource/inter @fontsource/jetbrains-mono
```

Leé `/tmp/motionforge/AGENTS.md` y seguí `skills/motion-director/SKILL.md`.

## Marca

`motionforge/brand/cabalab.brand.json` (colores, fuentes, logo, marca de agua, outro con +18, palabras prohibidas). Validar con:

```bash
python3 /tmp/motionforge/skills/brand-kit/scripts/brand.py check motionforge/brand/cabalab.brand.json
```

Outfit no viene en Fontsource por defecto de motionforge: copiá `tools/fonts/outfit-latin-800-normal.woff` y `outfit-latin-600-normal.woff` a `assets/fonts/` de la escena y declarales `@font-face`.

## Templates útiles

| Formato | Template | Uso |
|---|---|---|
| IA normal vs. tu IA con Cabalab | `chat-thread` (dos escenas) | Pro (martes, jueves, domingo) |
| Jugada del día | `kinetic-title` + `stat-counter` | Jugadas |
| Calculadora "¿cuánto poner?" | `phone-ui` | Pro |
| Subtítulos palabra por palabra | `word-captions` | Cualquier video con voz |

```bash
bash /tmp/motionforge/engines/hyperframes/scripts/new-scene.sh <nombre> --template chat-thread --params params.json
cd scenes/<nombre> && npx hyperframes lint && npx hyperframes render -o renders/<nombre>.mp4
```

## Reglas

- Sin llamadas pagas (TTS, video IA, lip-sync): solo rutas gratis y locales.
- 12–15 s, 1080x1920, +18 visible, sin jerga, mascotas solo `caba-guino` o `caba-segura`.
- QA de motionforge (`skills/qa-review`) antes de subir.
- Tiempo de render en el entorno cloud: ~5 min cada 7 s de video. Si falla o pasa de 20 min, usar `tools/render_video.py` como respaldo.
