# Haliculus

Генератор коротких вертикальных роликов для YouTube-канала ManKlip: диалог двух 3D-персонажей о нейросетях и программах.

```bash
./setup.sh
.venv/bin/python make.py 0002-pochemu-vret
```

- `episodes/ID.json`: сценарий, `videos/ID.mp4`: готовый ролик
- `make.py`: озвучка (девушка: ElevenLabs, робот и запасной голос: Supertonic 3), проверка речи (Whisper), карточки, субтитры, монтаж (FFmpeg)
- `anim/`: живая анимация. `stage.js` (скелет, мимика, речь, жесты), `hair.js` (волоски с физикой), `render.cjs` (кадры через Chromium). После правок запустить `anim/build.sh`
- `assets/`: фоны комнат и кадры для карточек, `scene/scene.py`: 3D-сцена этих комнат для Blender (`bpy`), `scene/vrm/`: модель героини (CC0)
- `published.json`: журнал публикаций
- `DAILY.md`: порядок ежедневного выпуска
