# TSTU Travel — новый дизайн

Статический сайт (редизайн tstutravel.com). Без сборки и без базы данных.

- `index.html` — весь сайт (5 языков, тёмная тема, 360° панорамы на Pannellum)
- `p/` — фото в полном размере, `s/` — уменьшенные фото для телефонов
- `v/` — короткие видео, `pano/` — 360° панорамы
- `vercel.json` — настройки для Vercel

## Деплой на Vercel

1. vercel.com → Add New → Project → Import `jokhacom/new-dizayn-ststu-travel`.
2. Framework Preset: **Other**. Build Command и Output Directory оставить пустыми.
3. Deploy. Каждый push в `main` обновляет сайт автоматически.
4. Settings → Domains → добавить `tstutravel.com` и `www.tstutravel.com`, затем прописать DNS-записи, которые покажет Vercel.
