# Haliculus

Генератор коротких вертикальных роликов для YouTube-канала ManKlip: диалог двух 3D-персонажей о нейросетях и программах.

```bash
./setup.sh
.venv/bin/python make.py 0002-pochemu-vret
```

- `episodes/ID.json`: сценарий, `videos/ID.mp4`: готовый ролик
- `make.py`: озвучка (Supertonic 3), проверка речи (Whisper), карточки, субтитры, монтаж (FFmpeg)
- `assets/`: готовые кадры персонажей 1440×2560, `scene/scene.py`: 3D-сцена для Blender (`bpy`), `scene/vrm/`: модель героини (CC0)
- `published.json`: журнал публикаций
- `DAILY.md`: порядок ежедневного выпуска
