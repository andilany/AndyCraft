from __future__ import annotations

import re
from dataclasses import dataclass

import typer

from andycraft import terminal
from andycraft.ides import IDE_LABELS
from andycraft.models import Detection, DetectionConfidence, ProjectManifest
from andycraft.terminal import tr


@dataclass(frozen=True, slots=True)
class Choice:
    key: str
    en: str
    ru: str = ""

    @property
    def label(self) -> str:
        return tr(self.ru or self.en, self.en)


@dataclass(frozen=True, slots=True)
class WizardSelection:
    ides: tuple[str, ...]
    backend: tuple[str, ...] = ()
    frontend: tuple[str, ...] = ()
    ml: tuple[str, ...] = ()
    data: tuple[str, ...] = ()
    messaging: tuple[str, ...] = ()
    infrastructure: tuple[str, ...] = ()
    security: tuple[str, ...] = ()


AREA_CHOICES = (
    Choice("backend", "Backend", "Серверная часть"),
    Choice("frontend", "Frontend", "Клиентская часть"),
    Choice("ml", "ML / AI / GPU"),
    Choice("data", "Databases / data stores", "Базы и хранилища данных"),
    Choice("messaging", "Messaging / task queues", "Обмен сообщениями и очереди задач"),
    Choice(
        "infrastructure",
        "Infrastructure / Docker / Kubernetes",
        "Инфраструктура / Docker / Kubernetes",
    ),
    Choice("security", "Authentication / application security", "Аутентификация и безопасность"),
)
BACKEND_CHOICES = (
    Choice("fastapi", "FastAPI"),
    Choice("django", "Django"),
    Choice("python", "Generic Python backend / API", "Серверная часть и API на Python"),
)
FRONTEND_CHOICES = (
    Choice(
        "nextjs",
        "Next.js (includes React + TypeScript rules)",
        "Next.js (включает React и TypeScript)",
    ),
    Choice("react", "React (includes TypeScript rules)", "React (включает TypeScript)"),
    Choice("typescript", "TypeScript only", "Только TypeScript"),
    Choice("tailwind", "Tailwind CSS"),
    Choice("shadcn", "shadcn/ui + Radix"),
    Choice("tanstack-query", "TanStack Query"),
    Choice("zustand", "Zustand"),
    Choice("forms-zod", "React Hook Form + Zod"),
    Choice("api-client", "Frontend API client", "Клиент API для фронтенда"),
)
ML_CHOICES = (
    Choice(
        "general",
        "ML service boundaries, batching and pipelines",
        "Границы ML-сервисов, пакетная обработка и конвейеры",
    ),
    Choice("gpu", "CUDA / GPU / VRAM"),
    Choice("llm", "LLM integrations", "Подключение языковых моделей (LLM)"),
    Choice("agent-tools", "Agent tools and MCP", "Инструменты агентов и MCP"),
    Choice("evaluations", "Model and agent evaluations", "Оценка моделей и агентов"),
)
DATA_CHOICES = (
    Choice("postgresql", "PostgreSQL"),
    Choice("sqlalchemy", "SQLAlchemy"),
    Choice("alembic", "Alembic"),
    Choice("django_orm", "Django ORM + migrations", "Django ORM и миграции"),
    Choice("redis", "Redis"),
    Choice("mongodb", "MongoDB"),
)
MESSAGING_CHOICES = (
    Choice("rabbitmq", "RabbitMQ"),
    Choice("aio_pika", "aio-pika"),
    Choice("aiormq", "aiormq"),
    Choice("celery", "Celery"),
    Choice("kafka", "Kafka"),
)
INFRA_CHOICES = (
    Choice("docker", "Docker"),
    Choice("compose", "Docker Compose"),
    Choice("kubernetes", "Kubernetes"),
    Choice("helm", "Helm"),
    Choice("caddy", "Caddy"),
    Choice("nginx", "Nginx"),
    Choice("ci-cd", "CI/CD"),
    Choice("healthchecks", "Health checks", "Проверки работоспособности"),
    Choice("observability", "Observability", "Наблюдаемость"),
    Choice("opentelemetry", "OpenTelemetry"),
    Choice("prometheus-grafana", "Prometheus + Grafana"),
    Choice("gitops", "GitOps"),
    Choice("ansible", "Ansible"),
    Choice("linux", "Linux operations", "Эксплуатация Linux"),
    Choice("windows", "Windows development / operations", "Разработка и эксплуатация в Windows"),
)
SECURITY_CHOICES = (
    Choice(
        "auth",
        "Authentication + OAuth2/OIDC + JWT + RBAC",
        "Аутентификация, OAuth2/OIDC, JWT и RBAC",
    ),
    Choice(
        "keycloak",
        "Keycloak (includes auth/OIDC/JWT/RBAC rules)",
        "Keycloak (включает аутентификацию, OIDC, JWT и RBAC)",
    ),
)
IDE_CHOICES = tuple(Choice(key, label) for key, label in IDE_LABELS.items())


def parse_multiselect(raw: str, count: int, defaults: tuple[int, ...]) -> tuple[int, ...]:
    value = raw.strip().lower()
    if not value:
        return defaults
    if value in {"all", "все", "всё"}:
        return tuple(range(count))
    if value in {"none", "нет"}:
        return ()
    selected: dict[int, None] = {}
    value = re.sub(r"(?<=[0-9])\s*-\s*(?=[0-9])", "-", value)
    for token in re.split(r"\s*,\s*|\s+", value):
        match = re.fullmatch(r"([0-9]{1,3})(?:-([0-9]{1,3}))?", token)
        if not match:
            raise ValueError(tr("Укажите номера или диапазоны.", "Enter numbers or ranges."))
        start, end = int(match[1]), int(match[2] or match[1])
        if not 1 <= start <= end <= count:
            raise ValueError(
                tr(
                    f"Укажите номера от 1 до {count}. Диапазон задаётся по возрастанию.",
                    f"Use numbers from 1 to {count} and ascending ranges.",
                )
            )
        for index in range(start - 1, end):
            selected[index] = None
    return tuple(selected)


def _detected_keys(detections: tuple[Detection, ...]) -> set[str]:
    return {
        item.key for item in detections if item.confidence is not DetectionConfidence.NOT_DETECTED
    }


def _defaults_for_choices(
    choices: tuple[Choice, ...],
    keys: set[str],
    aliases: dict[str, set[str]] | None = None,
) -> tuple[int, ...]:
    aliases = aliases or {}
    defaults: list[int] = []
    for index, choice in enumerate(choices):
        signals = aliases.get(choice.key, {choice.key})
        if keys.intersection(signals):
            defaults.append(index)
    return tuple(defaults)


def _area_defaults(detections: tuple[Detection, ...]) -> tuple[int, ...]:
    keys = _detected_keys(detections)
    area_signals = {
        "backend": {"python", "fastapi", "django"},
        "frontend": {"nextjs", "react", "typescript"},
        "ml": {"ml", "gpu-cuda", "llm", "agent-tools"},
        "data": {"postgresql", "sqlalchemy", "alembic", "redis"},
        "messaging": {"rabbitmq", "aio-pika", "aiormq", "celery", "kafka"},
        "infrastructure": {"docker", "docker-compose", "kubernetes", "helm"},
    }
    return tuple(
        index
        for index, choice in enumerate(AREA_CHOICES)
        if keys.intersection(area_signals.get(choice.key, set()))
    )


def prompt_multiselect(
    title: str,
    choices: tuple[Choice, ...],
    *,
    defaults: tuple[int, ...] = (),
    require_one: bool = False,
) -> tuple[str, ...]:
    if terminal.keyboard_enabled():
        selected = terminal.multiselect(
            title, [choice.label for choice in choices], defaults, require_one=require_one
        )
        if selected is None:
            raise typer.Abort()
        return tuple(choices[index].key for index in selected)

    typer.echo(f"\n{title}")
    for index, choice in enumerate(choices, start=1):
        suffix = tr(" [предложено]", " [suggested]") if index - 1 in defaults else ""
        typer.echo(f"  {index}. {choice.label}{suffix}")
    typer.echo(
        tr(
            "Номера через запятую или пробел (1,3-5), «все» или «нет». Enter оставит выбор.",
            "Enter numbers or ranges (1,3-5), 'all' or 'none'. Enter keeps the current selection.",
        )
    )
    default_text = ",".join(str(index + 1) for index in defaults)
    while True:
        raw = typer.prompt(
            tr("Выбор", "Select"), default=default_text, show_default=bool(default_text)
        )
        try:
            selected = parse_multiselect(raw, len(choices), defaults)
        except ValueError as exc:
            typer.echo(str(exc), err=True)
            continue
        if require_one and not selected:
            typer.echo(tr("Выберите хотя бы один пункт.", "Select at least one option."), err=True)
            continue
        return tuple(choices[index].key for index in selected)


def _include(manifest: ProjectManifest, *modules: str) -> None:
    for module in modules:
        if module not in manifest.include_modules:
            manifest.include_modules.append(module)


def build_manifest(selection: WizardSelection, *, rules_version: str) -> ProjectManifest:
    manifest = ProjectManifest(
        profile="custom",
        rules_version=rules_version,
        ides=list(selection.ides),
    )

    if selection.backend or {"general", "gpu"}.intersection(selection.ml):
        manifest.language["python"] = True

    for backend in selection.backend:
        if backend == "fastapi":
            manifest.backend["fastapi"] = True
        elif backend == "django":
            manifest.backend["django"] = True
            manifest.data["django_orm"] = True
        elif backend == "python":
            _include(manifest, "backend.api-design")

    for frontend in selection.frontend:
        if frontend == "nextjs":
            manifest.frontend["nextjs"] = True
            _include(manifest, "frontend.typescript", "frontend.react")
        elif frontend == "react":
            _include(manifest, "frontend.typescript", "frontend.react")
        elif frontend == "typescript":
            _include(manifest, "frontend.typescript")
        elif frontend == "tailwind":
            _include(manifest, "frontend.tailwind")
        elif frontend == "shadcn":
            _include(manifest, "frontend.shadcn-radix")
        elif frontend == "tanstack-query":
            _include(manifest, "frontend.tanstack-query")
        elif frontend == "zustand":
            _include(manifest, "frontend.zustand")
        elif frontend == "forms-zod":
            _include(manifest, "frontend.forms-zod")
        elif frontend == "api-client":
            _include(manifest, "frontend.api-client")

    if "general" in selection.ml:
        _include(
            manifest,
            "ml.service-boundaries",
            "ml.batching",
            "ml.parallel-processing",
            "ml.pipelines",
        )
    if "gpu" in selection.ml:
        manifest.ml["gpu"] = True
    if "llm" in selection.ml:
        _include(manifest, "ml.llm-integrations")
    if "agent-tools" in selection.ml:
        _include(manifest, "ml.agent-tools")
    if "evaluations" in selection.ml:
        _include(manifest, "ml.evaluations")

    for key in selection.data:
        manifest.data[key] = True
    for key in selection.messaging:
        manifest.messaging[key] = True

    mapped_infra = {"docker", "compose", "kubernetes", "helm", "caddy", "nginx"}
    infra_modules = {
        "ci-cd": "infrastructure.ci-cd",
        "gitops": "infrastructure.gitops",
        "healthchecks": "infrastructure.healthchecks",
        "observability": "infrastructure.observability",
        "opentelemetry": "infrastructure.opentelemetry",
        "prometheus-grafana": "infrastructure.prometheus-grafana",
        "ansible": "infrastructure.ansible",
        "linux": "infrastructure.linux",
        "windows": "infrastructure.windows",
    }
    for key in selection.infrastructure:
        if key in mapped_infra:
            manifest.infrastructure[key] = True
        elif key in infra_modules:
            _include(manifest, infra_modules[key])

    if "auth" in selection.security:
        _include(
            manifest,
            "security.auth",
            "security.oauth2-oidc",
            "security.jwt",
            "security.rbac",
        )
    if "keycloak" in selection.security:
        manifest.security["keycloak"] = True
        _include(
            manifest,
            "security.auth",
            "security.oauth2-oidc",
            "security.jwt",
            "security.rbac",
        )
    return manifest


def run_wizard(
    detections: tuple[Detection, ...],
    *,
    rules_version: str,
    default_ides: tuple[str, ...] = (),
) -> tuple[ProjectManifest, WizardSelection]:
    keys = _detected_keys(detections)
    typer.echo("\n" + tr("Настройка AndyCraft", "Interactive AndyCraft setup"))
    typer.echo(
        tr(
            "Найденные в проекте технологии уже отмечены. Выбор можно изменить.",
            "Detected technologies are preselected where possible.",
        )
    )

    areas = prompt_multiselect(
        tr(
            "Какие части проекта нужно настроить?",
            "Which parts of this project should receive rules?",
        ),
        AREA_CHOICES,
        defaults=_area_defaults(detections),
    )

    backend: tuple[str, ...] = ()
    frontend: tuple[str, ...] = ()
    ml: tuple[str, ...] = ()
    data: tuple[str, ...] = ()
    messaging: tuple[str, ...] = ()
    infrastructure: tuple[str, ...] = ()
    security: tuple[str, ...] = ()

    if "backend" in areas:
        backend_defaults = _defaults_for_choices(BACKEND_CHOICES, keys)
        if not backend_defaults and "python" in keys:
            backend_defaults = (2,)
        backend = prompt_multiselect(
            tr("Серверная часть", "Backend rules"),
            BACKEND_CHOICES,
            defaults=backend_defaults,
            require_one=True,
        )
    if "frontend" in areas:
        frontend = prompt_multiselect(
            tr("Клиентская часть", "Frontend rules"),
            FRONTEND_CHOICES,
            defaults=_defaults_for_choices(FRONTEND_CHOICES, keys),
            require_one=True,
        )
    if "ml" in areas:
        ml_defaults = _defaults_for_choices(
            ML_CHOICES,
            keys,
            aliases={
                "general": {"ml"},
                "gpu": {"gpu-cuda"},
                "evaluations": {"llm", "agent-tools"},
            },
        )
        ml = prompt_multiselect(
            tr("Машинное обучение и ИИ", "ML / AI rules"),
            ML_CHOICES,
            defaults=ml_defaults,
            require_one=True,
        )
    if "data" in areas:
        data = prompt_multiselect(
            tr("Базы и хранилища данных", "Database / data rules"),
            DATA_CHOICES,
            defaults=_defaults_for_choices(DATA_CHOICES, keys),
            require_one=True,
        )
    if "messaging" in areas:
        messaging = prompt_multiselect(
            tr("Обмен сообщениями и очереди задач", "Messaging rules"),
            MESSAGING_CHOICES,
            defaults=_defaults_for_choices(
                MESSAGING_CHOICES,
                keys,
                aliases={"aio_pika": {"aio-pika"}},
            ),
            require_one=True,
        )
    if "infrastructure" in areas:
        infrastructure = prompt_multiselect(
            tr("Инфраструктура", "Infrastructure rules"),
            INFRA_CHOICES,
            defaults=_defaults_for_choices(
                INFRA_CHOICES,
                keys,
                aliases={"compose": {"docker-compose"}},
            ),
            require_one=True,
        )
    if "security" in areas:
        security = prompt_multiselect(
            tr("Аутентификация и безопасность", "Authentication / security rules"),
            SECURITY_CHOICES,
            require_one=True,
        )

    ides = prompt_multiselect(
        tr(
            "Для каких ИИ-агентов настроить AndyCraft?",
            "Which AI coding agents should AndyCraft configure?",
        ),
        IDE_CHOICES,
        defaults=_defaults_for_choices(IDE_CHOICES, set(default_ides)),
        require_one=True,
    )
    selection = WizardSelection(
        ides=ides,
        backend=backend,
        frontend=frontend,
        ml=ml,
        data=data,
        messaging=messaging,
        infrastructure=infrastructure,
        security=security,
    )
    return build_manifest(selection, rules_version=rules_version), selection


def render_selection_summary(selection: WizardSelection) -> str:
    lines = [tr("Выбранные настройки AndyCraft", "Selected AndyCraft configuration:")]
    for label, values, choices in (
        (tr("Серверная часть", "Backend"), selection.backend, BACKEND_CHOICES),
        (tr("Клиентская часть", "Frontend"), selection.frontend, FRONTEND_CHOICES),
        ("ML / AI", selection.ml, ML_CHOICES),
        (tr("Данные", "Data"), selection.data, DATA_CHOICES),
        (tr("Сообщения", "Messaging"), selection.messaging, MESSAGING_CHOICES),
        (tr("Инфраструктура", "Infrastructure"), selection.infrastructure, INFRA_CHOICES),
        (tr("Безопасность", "Security"), selection.security, SECURITY_CHOICES),
        (tr("Агенты", "Agents"), selection.ides, IDE_CHOICES),
    ):
        labels = {choice.key: choice.label for choice in choices}
        names = ", ".join(labels.get(value, value) for value in values)
        lines.append(f"  {label}: {names or tr('нет', 'none')}")
    return "\n".join(lines) + "\n"
