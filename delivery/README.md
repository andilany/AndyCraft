# Публикация установщика AndyCraft

Соберите пакет в чистом каталоге артефактов из той ревизии, которую хотите опубликовать. В Bash с установленным uv 0.11.32 и Node.js 22 или новее выполните следующие команды из корня репозитория.

```bash
uv build
uv run --isolated --no-project --with dist/andycraft-*.whl python scripts/smoke_wheel.py
uv export --locked --no-dev --no-emit-project --no-annotate --no-header > dist/runtime.txt
uv run --locked python scripts/build_installer.py
node --test delivery/worker.test.mjs
bash delivery/smoke.sh dist
```

Скрипт сборки помещает в `dist/delivery/worker.mjs` установщик, wheel и список зависимостей со сверкой SHA-256. В тесте Bash временный профиль изолирован. Запрос пакета поступает к локальной копии wheel, зависимости устанавливаются через uv. Сверяйте контрольные суммы архивов uv с [официальным выпуском](https://github.com/astral-sh/uv/releases/tag/0.11.32) при смене версии.

Публикуйте собранный модуль как ES module Worker `andycraft-install` с доменом `andycraft.andyforge.com`. Исходный `delivery/worker.mjs` без встроенных данных для публикации не подходит. Поддомен обслуживает только текущую сборку. При выпуске новой сборки ранее сохранённый скрипт может ссылаться на недоступный wheel. Скачайте свежий `/install`. Для отката восстановите предыдущую версию Worker целиком.

После развёртывания в отдельном временном каталоге выполните проверку, затем протестируйте интерактивный запуск в чистом профиле Bash.

```bash
curl -fsSL https://andycraft.andyforge.com/install -o install
curl -fsSL https://andycraft.andyforge.com/install.sha256 | sha256sum -c -
bash -n install
```

Контрольная сумма с того же домена позволяет обнаружить повреждение при загрузке. Для независимой сверки сравните полученный скрипт с `dist/delivery/install` из проверенной локальной сборки. Изменения в GitHub не обновляют Worker автоматически.
